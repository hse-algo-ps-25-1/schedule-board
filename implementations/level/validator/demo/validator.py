"""Демо-заглушка валидатора уровневой стратегии.

Занимает роль и алгоритм задачи не выполняет. Команда заменяет тела методов.
"""

import networkx as nx

from schedule_board.domain.roles import LevelGraphValidator as LevelGraphValidatorBase


class LevelGraphValidator(LevelGraphValidatorBase):
    """Валидатор графа для уровневой стратегии"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число деревьев леса, ориентированного к корню"""
        return 1

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        return []

    def has_structure_violation(self, graph: nx.DiGraph) -> bool:
        """Признак нарушения структуры обратно ориентированного дерева"""
        return False
