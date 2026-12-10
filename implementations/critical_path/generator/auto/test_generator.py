import networkx as nx

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from .generator import GraphGenerator


def test_generate_six_jobs():
    params = CriticalPathGenerationParameters(
        vertex_count=6, component_count=1, has_cycle=False, min_duration=1, max_duration=5
    )
    graph = GraphGenerator().generate(params).graph
    assert len(graph) == 6


def test_three_components_without_cycle():
    params = CriticalPathGenerationParameters(
        vertex_count=10, component_count=3, has_cycle=False, min_duration=1, max_duration=5
    )
    graph = GraphGenerator().generate(params).graph
    assert nx.number_weakly_connected_components(graph) == 3
    assert nx.is_directed_acyclic_graph(graph)


def test_three_components_with_cycle():
    params = CriticalPathGenerationParameters(
        vertex_count=10, component_count=3, has_cycle=True, min_duration=1, max_duration=5
    )
    graph = GraphGenerator().generate(params).graph
    assert nx.number_weakly_connected_components(graph) == 3
    assert not nx.is_directed_acyclic_graph(graph)


def test_single_job_without_cycle():
    params = CriticalPathGenerationParameters(
        vertex_count=1, component_count=1, has_cycle=False, min_duration=1, max_duration=5
    )
    graph = GraphGenerator().generate(params).graph
    assert len(graph) == 1
    assert graph.number_of_edges() == 0


def test_equal_duration_limits():
    params = CriticalPathGenerationParameters(
        vertex_count=5, component_count=1, has_cycle=False, min_duration=7, max_duration=7
    )
    graph = GraphGenerator().generate(params).graph
    assert len(graph) == 5
    for node in graph:
        assert graph.nodes[node]["duration"] == 7
