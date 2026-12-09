"""Валидатор лексикографической стратегии, NaChille"""

import networkx as nx

from schedule_board.domain.roles import (
    LexicographicGraphValidator as LexicographicGraphValidatorBase,
)


class LexicographicGraphValidator(LexicographicGraphValidatorBase):
    """Валидатор графа для лексикографической стратегии"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число компонентов слабой связности орграфа"""
        return nx.number_weakly_connected_components(graph)

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        try:
            edges = nx.find_cycle(graph)
        except nx.NetworkXNoCycle:
            return []

        cycle = [edges[0][0]]
        for start, end in edges:
            cycle.append(end)

        return cycle

    def transitive_edges(self, graph: nx.DiGraph) -> list[tuple[str, str]]:
        """Пары имён транзитивных дуг.

        Пустой перечень означает, что таких дуг нет.
        """
        result = []
        copy = graph.copy()

        for start, end in graph.edges:
            copy.remove_edge(start, end)

            for neighbor in copy.successors(start):
                if neighbor != start and nx.has_path(copy, neighbor, end):
                    result.append((start, end))
                    break
            copy.add_edge(start, end)

        return result
