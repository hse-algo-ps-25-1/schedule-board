"""Валидатор ориентированного графа для уровневой стратегии."""

from collections import deque

import networkx as nx


class LevelGraphValidator:
    """Валидатор графа для уровневой стратегии."""

    def validate(self, graph: nx.DiGraph) -> tuple[int, list[str], bool]:
        """Возвращает (число_компонент_слабой_связности, цикл, нарушение_структуры)."""
        comp_count = self.component_count(graph)
        found_cycle = self.cycle(graph)
        structure_broken = self.has_structure_violation(graph, found_cycle)
        return comp_count, found_cycle, structure_broken

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число компонент слабой связности орграфа."""
        if graph.number_of_nodes() == 0:
            return 0
        return nx.number_weakly_connected_components(graph)

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода с возвратом к начальной.

        Пустой список означает, что цикла нет.
        """
        state: dict[str, int] = {str(node): 0 for node in graph.nodes()}
        path: list[str] = []

        def dfs(u: str) -> list[str]:
            state[u] = 1
            path.append(u)

            for v in graph.successors(u):
                sv = str(v)
                v_state = state.get(sv, 0)
                if v_state == 1:
                    start_idx = path.index(sv)
                    return path[start_idx:] + [sv]
                if v_state == 0:
                    found = dfs(sv)
                    if found:
                        return found

            path.pop()
            state[u] = 2
            return []

        for node in graph.nodes():
            snode = str(node)
            if state[snode] == 0:
                found_cycle = dfs(snode)
                if found_cycle:
                    return found_cycle

        return []

    def has_structure_violation(
        self, graph: nx.DiGraph, found_cycle: list[str] | None = None
    ) -> bool:
        """Проверяет нарушение структуры леса обратно ориентированных деревьев."""
        if found_cycle is None:
            found_cycle = self.cycle(graph)
        if found_cycle:
            return True

        if graph.number_of_nodes() == 0:
            return False

        for node in graph.nodes():
            if graph.out_degree(node) > 1:
                return True

        for comp_nodes in nx.weakly_connected_components(graph):
            comp_list = list(comp_nodes)
            comp_set = set(comp_list)

            undirected_edges = 0
            visited: set[str] = set()
            queue: deque[str] = deque([str(comp_list[0])])
            visited.add(str(comp_list[0]))

            while queue:
                curr = queue.popleft()
                neighbors = set()
                for pred in graph.predecessors(curr):
                    sp = str(pred)
                    if sp in comp_set:
                        neighbors.add(sp)
                for succ in graph.successors(curr):
                    ss = str(succ)
                    if ss in comp_set:
                        neighbors.add(ss)
                undirected_edges += len(neighbors)
                for nxt in neighbors:
                    if nxt not in visited:
                        visited.add(nxt)
                        queue.append(nxt)

            if undirected_edges // 2 != len(comp_list) - 1:
                return True

            sinks = [n for n in comp_list if graph.out_degree(n) == 0]
            if len(sinks) != 1:
                return True

        return False
