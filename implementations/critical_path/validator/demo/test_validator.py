"""Проверка демо-валидатора метода критического пути"""

import networkx as nx

from .validator import CriticalPathGraphValidator


def test_demo_validator_returns_report_values():
    """Методы возвращают число компонентов, цикл и критический путь"""
    validator = CriticalPathGraphValidator()
    graph = nx.DiGraph()
    assert isinstance(validator.component_count(graph), int)
    cycle = validator.cycle(graph)
    assert isinstance(cycle, list)
    path, duration = validator.critical_path(graph)
    assert isinstance(path, list)
    assert all(isinstance(name, str) for name in path)
    assert isinstance(duration, (int, float)) and not isinstance(duration, bool)
