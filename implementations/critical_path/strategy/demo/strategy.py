"""Демо-заглушка стратегии метода критического пути."""

import networkx as nx

from schedule_board.domain.roles import ScheduleBuilder as ScheduleBuilderBase
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class ScheduleBuilder(ScheduleBuilderBase):
    """Стратегия метода критического пути"""

    def build(self, graph: nx.DiGraph) -> Schedule:
        """Возвращает расписание по графу предшествования"""
        name = next(iter(graph))
        duration = graph.nodes[name]["duration"]
        lane = [ScheduleItem(Task(name, duration), 0, duration)]
        return Schedule(duration, 1, [lane])
