"""Проверка демо-валидатора уровневой стратегии"""

import networkx as nx

from .validator import LevelGraphValidator


def test_demo_validator_returns_report_values():
    """Методы возвращают число компонентов, цикл и признак нарушения структуры"""
    validator = LevelGraphValidator()
    graph = nx.DiGraph()
    assert isinstance(validator.component_count(graph), int)
    cycle = validator.cycle(graph)
    assert isinstance(cycle, list)
    value = validator.has_structure_violation(graph)
    assert isinstance(value, bool)
