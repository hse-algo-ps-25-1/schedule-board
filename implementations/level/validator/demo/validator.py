"""Демо-заглушка валидатора уровневой стратегии.

Занимает роль и алгоритм задачи не выполняет. Команда заменяет тела методов.
"""

import networkx as nx

from schedule_board.domain.roles import LevelGraphValidator as LevelGraphValidatorBase


class LevelGraphValidator(LevelGraphValidatorBase):
    """Валидатор графа для уровневой стратегии"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число деревьев леса, ориентированного к корню"""
        return nx.number_weakly_connected_components(graph)

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        try:
            edges = nx.find_cycle(graph)
        except nx.NetworkXNoCycle:
            return []

        if not edges:
            return []

        return [edges[0][0]] + [edge[1] for edge in edges]

    def has_structure_violation(self, graph: nx.DiGraph) -> bool:
        """Признак нарушения структуры обратно ориентированного дерева."""
        if any(degree > 1 for _, degree in graph.out_degree()):
            return True

        if self.cycle(graph):
            return True

        for component in nx.weakly_connected_components(graph):
            subgraph = graph.subgraph(component)
            undirected = subgraph.to_undirected()

            if undirected.number_of_edges() != undirected.number_of_nodes() - 1:
                return True

            sinks = [
                node
                for node in component
                if subgraph.out_degree(node) == 0
            ]

            if len(sinks) != 1:
                return True

        return False