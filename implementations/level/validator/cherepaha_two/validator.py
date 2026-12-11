from typing import Any

import networkx as nx

from schedule_board.domain.roles import (
    LevelGraphValidator as LevelGraphValidatorBase,
)


class LevelGraphValidator(LevelGraphValidatorBase):
    """Валидатор графа для уровневой стратегии."""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число деревьев леса, ориентированного к корню."""
        if graph.number_of_nodes() == 0:
            return 0
        return nx.number_weakly_connected_components(graph)

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода с возвратом к начальной.
        Состояния:
        0 - Вершина не посещена
        1 - Вершина обрабатывается в текущий момент
        2 - Вершина обработана"""
        state: dict[Any, int] = {node: 0 for node in graph.nodes()}
        path: list[Any] = []

        def dfs(u: Any) -> list[str]:
            state[u] = 1
            path.append(u)

            for v in graph.successors(u):
                v_state = state.get(v, 0)
                if v_state == 1:
                    start_idx = path.index(v)
                    cycle_nodes = path[start_idx:] + [v]
                    return [str(n) for n in cycle_nodes]
                if v_state == 0:
                    found = dfs(v)
                    if found:
                        return found

            path.pop()
            state[u] = 2
            return []

        for node in graph.nodes():
            if state[node] == 0:
                found_cycle = dfs(node)
                if found_cycle:
                    return found_cycle

        return []

    def has_structure_violation(self, graph: nx.DiGraph) -> bool:
        """Признак нарушения структуры обратно ориентированного дерева."""
        if self.cycle(graph):
            return True

        if graph.number_of_nodes() == 0:
            return False

        for node in graph.nodes():
            if graph.out_degree(node) > 1:
                return True

        for comp_nodes in nx.weakly_connected_components(graph):
            sub = graph.subgraph(comp_nodes)
            node_count = sub.number_of_nodes()

            if sub.number_of_edges() != node_count - 1:
                return True

            sinks = [n for n in sub.nodes() if sub.out_degree(n) == 0]
            if len(sinks) != 1:
                return True

        return False
