"""Демо-заглушка валидатора лексикографической стратегии.
"""

import networkx as nx

from schedule_board.domain.roles import (
    LexicographicGraphValidator as LexicographicGraphValidatorBase,
)


class LexicographicGraphValidator(LexicographicGraphValidatorBase):
    """Валидатор графа для лексикографической стратегии"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число компонентов слабой связности орграфа"""
        return 1

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        return []

    def transitive_edges(self, graph: nx.DiGraph) -> list[tuple[str, str]]:
        """Пары имён транзитивных дуг.

        Пустой перечень означает, что таких дуг нет.
        """
        return []
