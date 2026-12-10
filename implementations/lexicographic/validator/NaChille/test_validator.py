"""Проверка демо-валидатора лексикографической стратегии"""

import networkx as nx

from .validator import LexicographicGraphValidator


def test_component_count():
    """Проверяем, что A, B и C образуют одну компоненту, а D вторую"""
    graph = nx.DiGraph()
    graph.add_edges_from([("A", "B"), ("C", "B")])
    graph.add_node("D")

    validator = LexicographicGraphValidator()
    assert validator.component_count(graph) == 2


def test_cycle():
    """Проверяем, что найденный цикл идёт по стрелкам и возвращается в начало"""
    graph = nx.DiGraph()
    graph.add_edges_from([("A", "B"), ("B", "C"), ("C", "A")])

    validator = LexicographicGraphValidator()
    cycle = validator.cycle(graph)

    assert len(cycle) == 4
    assert cycle[0] == cycle[-1]
    for start, end in zip(cycle, cycle[1:]):
        assert graph.has_edge(start, end)


def test_transitive_edge():
    """Проверяем, что дуга из A в C транзитивна, из A в C можно пройти через B"""
    graph = nx.DiGraph()
    graph.add_edges_from([("A", "B"), ("B", "C"), ("A", "C")])

    validator = LexicographicGraphValidator()
    assert validator.cycle(graph) == []
    assert validator.transitive_edges(graph) == [("A", "C")]
    assert graph.has_edge("A", "C")


def test_no_transitive_edges():
    """Проверяем, что в цепочке A B C нет транзитивных дуг"""
    graph = nx.DiGraph()
    graph.add_edges_from([("A", "B"), ("B", "C")])

    validator = LexicographicGraphValidator()
    assert validator.transitive_edges(graph) == []


def test_single_loop():
    """Проверяем, что петля A в A даёт цикл, а список транзитивных дуг пуст"""
    graph = nx.DiGraph()
    graph.add_edge("A", "A")

    validator = LexicographicGraphValidator()
    assert validator.cycle(graph) == ["A", "A"]
    assert validator.transitive_edges(graph) == []
