"""Проверка демо-валидатора лексикографической стратегии"""

import networkx as nx

from .validator import LexicographicGraphValidator


def test_demo_validator_returns_report_values():
    """Методы возвращают число компонентов, цикл и транзитивные дуги"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    assert isinstance(validator.component_count(graph), int)
    cycle = validator.cycle(graph)
    assert isinstance(cycle, list)
    value = validator.transitive_edges(graph)
    assert isinstance(value, list)
