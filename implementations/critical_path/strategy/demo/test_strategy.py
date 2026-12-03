"""Проверка демо-стратегии метода критического пути"""

import networkx as nx

from schedule_board.domain.abstract_schedule import AbstractSchedule

from .strategy import ScheduleBuilder


def test_demo_strategy_returns_schedule():
    """Расписание строится по вершине графа и её длительности"""
    builder = ScheduleBuilder()
    graph = nx.DiGraph()
    graph.add_node("b", duration=4)
    schedule = builder.build(graph)
    assert isinstance(schedule, AbstractSchedule)
    assert schedule.duration == 4
    assert schedule.executor_count == 1
    lane = schedule.get_schedule_for_executor(0)
    assert len(lane) == 1
    assert lane[0].task_name == "b"
    assert lane[0].start == 0
    assert lane[0].duration == 4
