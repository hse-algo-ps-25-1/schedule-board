"""Проверка демо-стратегии лексикографической стратегии"""

import networkx as nx

from schedule_board.domain.abstract_schedule import AbstractSchedule

from .strategy import LexicographicScheduleBuilder


def test_demo_strategy_returns_schedule():
    """Расписание строится по вершине графа и содержит две ленты"""
    builder = LexicographicScheduleBuilder()
    graph = nx.DiGraph()
    graph.add_node("b")
    schedule = builder.build(graph, [])
    assert isinstance(schedule, AbstractSchedule)
    assert schedule.duration == 2
    assert schedule.executor_count == 2
    lane = schedule.get_schedule_for_executor(0)
    assert lane[0].task_name == "b"
    assert lane[0].start == 0
    assert lane[0].duration == 1
    assert lane[1].is_downtime
