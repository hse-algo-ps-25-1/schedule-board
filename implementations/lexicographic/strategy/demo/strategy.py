"""Демо-заглушка стратегии лексикографической стратегии."""

import networkx as nx

from schedule_board.domain.roles import (
    LexicographicScheduleBuilder as LexicographicScheduleBuilderBase,
)
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class LexicographicScheduleBuilder(LexicographicScheduleBuilderBase):
    """Стратегия лексикографической стратегии"""

    def build(
        self, graph: nx.DiGraph, transitive_edges: list[tuple[str, str]]
    ) -> Schedule:
        """Возвращает расписание. У этой задачи ленты две.

        ``transitive_edges`` — пары имён транзитивных дуг, которые передаёт оболочка.
        """
        name = next(iter(graph))
        lane = [ScheduleItem(Task(name, 1), 0, 1), ScheduleItem(None, 1, 1)]
        return Schedule(2, 2, [lane, lane])
