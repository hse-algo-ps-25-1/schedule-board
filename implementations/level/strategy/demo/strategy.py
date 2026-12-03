"""Демо-заглушка стратегии уровневой стратегии.
"""

import networkx as nx

from schedule_board.domain.roles import LevelScheduleBuilder as LevelScheduleBuilderBase
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class LevelScheduleBuilder(LevelScheduleBuilderBase):
    """Стратегия уровневой стратегии"""

    def build(self, graph: nx.DiGraph, executor_count: int) -> Schedule:
        """Возвращает расписание с ``executor_count`` лентами.

        Число исполнителей — целое от 1 до числа вершин графа.
        """
        name = next(iter(graph))
        lane = [ScheduleItem(Task(name, 1), 0, 1), ScheduleItem(None, 1, 1)]
        return Schedule(2, executor_count, [lane for _ in range(executor_count)])
