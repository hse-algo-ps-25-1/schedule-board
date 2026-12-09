"""Демо-заглушка валидатора метода критического пути.

Занимает роль и алгоритм задачи не выполняет. Команда заменяет тела методов.
"""

import networkx as nx

from schedule_board.domain.roles import (
    CriticalPathGraphValidator as CriticalPathGraphValidatorBase,
)


class CriticalPathGraphValidator(CriticalPathGraphValidatorBase):
    """Валидатор графа для метода критического пути"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число компонентов слабой связности орграфа"""
        return 1

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        return []

    def critical_path(self, graph: nx.DiGraph) -> tuple[list[str], float]:
        """Возвращает один критический путь и его длительность.

        Критический путь — ориентированный путь с наибольшей суммой длительностей
        работ. Список содержит имена работ этого пути от его начала к концу.
        Число равно этой сумме. Длительность работы записана в атрибуте вершины
        ``duration``. При нескольких таких путях годится любой. Если в орграфе есть
        цикл, критического пути нет: метод возвращает пустой список и число 0.
        """
        return ["a"], 1
