"""Проверка генератора уровневой стратегии"""

from collections import deque

import networkx as nx
import pytest

from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator, _image


def make_parameters(vertex_count, component_count, has_cycle=False, violation=False):
    return LevelGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle,
        has_structure_violation=violation,
    )


def get_matrix(graph):
    names = list(graph.nodes)
    matrix = nx.to_numpy_array(graph, nodelist=names, dtype=int).tolist()
    return names, matrix


def count_components(matrix):
    visited = set()
    count = 0

    for start in range(len(matrix)):
        if start in visited:
            continue

        count += 1
        visited.add(start)
        queue = deque([start])

        while queue:
            vertex = queue.popleft()
            for neighbour in range(len(matrix)):
                connected = matrix[vertex][neighbour] or matrix[neighbour][vertex]
                if connected and neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)

    return count


def has_cycle(matrix):
    incoming = []
    for column in range(len(matrix)):
        count = 0
        for row in range(len(matrix)):
            count += matrix[row][column]
        incoming.append(count)

    queue = deque()
    for vertex in range(len(matrix)):
        if incoming[vertex] == 0:
            queue.append(vertex)

    removed = 0
    while queue:
        vertex = queue.popleft()
        removed += 1

        for neighbour in range(len(matrix)):
            if matrix[vertex][neighbour] == 1:
                incoming[neighbour] -= 1
                if incoming[neighbour] == 0:
                    queue.append(neighbour)

    return removed != len(matrix)


def check_component_colors(graph, matrix):
    names = list(graph.nodes)
    visited = set()
    colors = []

    for start in range(len(matrix)):
        if start in visited:
            continue

        queue = deque([start])
        visited.add(start)
        component_colors = set()

        while queue:
            vertex = queue.popleft()
            component_colors.add(graph.nodes[names[vertex]]["color"])

            for neighbour in range(len(matrix)):
                connected = matrix[vertex][neighbour] or matrix[neighbour][vertex]
                if connected and neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)

        assert len(component_colors) == 1
        colors.append(component_colors.pop())

    assert len(colors) == len(set(colors))


def test_generator_returns_graph_and_png():
    result = GraphGenerator().generate(make_parameters(8, 2))

    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")


def test_normal_graph_is_a_forest():
    result = GraphGenerator().generate(make_parameters(20, 4))
    names, matrix = get_matrix(result.graph)

    assert len(names) == 20
    assert count_components(matrix) == 4
    assert not has_cycle(matrix)
    assert all(sum(row) <= 1 for row in matrix)
    assert sum(sum(row) for row in matrix) == 20 - 4
    check_component_colors(result.graph, matrix)


def test_names_are_different_latin_letters_and_have_no_duration():
    result = GraphGenerator().generate(make_parameters(50, 5))
    names = list(result.graph.nodes)

    assert len(names) == 50
    assert len(set(names)) == 50
    assert all(name.isascii() and name.isalpha() for name in names)
    assert "z" in names
    assert "aa" in names

    for name in names:
        assert "duration" not in result.graph.nodes[name]


def test_one_vertex_and_one_component():
    result = GraphGenerator().generate(make_parameters(1, 1))
    names, matrix = get_matrix(result.graph)

    assert len(names) == 1
    assert matrix == [[0]]
    assert count_components(matrix) == 1


def test_each_vertex_can_be_its_own_component():
    result = GraphGenerator().generate(make_parameters(6, 6))
    names, matrix = get_matrix(result.graph)

    assert len(names) == 6
    assert count_components(matrix) == 6
    assert all(sum(row) == 0 for row in matrix)
    check_component_colors(result.graph, matrix)


def test_requested_cycle_is_present():
    result = GraphGenerator().generate(make_parameters(15, 3, has_cycle=True))
    _, matrix = get_matrix(result.graph)

    assert count_components(matrix) == 3
    assert has_cycle(matrix)
    assert all(sum(row) <= 1 for row in matrix)


def test_structure_violation_without_cycle():
    result = GraphGenerator().generate(make_parameters(12, 2, violation=True))
    _, matrix = get_matrix(result.graph)

    assert count_components(matrix) == 2
    assert not has_cycle(matrix)
    assert max(sum(row) for row in matrix) > 1


def test_cycle_and_structure_violation_together():
    result = GraphGenerator().generate(
        make_parameters(10, 2, has_cycle=True, violation=True)
    )
    _, matrix = get_matrix(result.graph)

    assert count_components(matrix) == 2
    assert has_cycle(matrix)
    assert max(sum(row) for row in matrix) > 1


def test_error_when_cycle_or_violation_cannot_be_built():
    with pytest.raises(ValueError, match="хотя бы три вершины"):
        GraphGenerator().generate(make_parameters(4, 3, violation=True))


def test_error_when_cycle_and_violation_need_four_vertices():
    with pytest.raises(ValueError, match="хотя бы четыре вершины"):
        GraphGenerator().generate(make_parameters(4, 2, has_cycle=True, violation=True))


def test_graph_changes_between_runs():
    graphs = set()
    for number in range(6):
        result = GraphGenerator().generate(make_parameters(18, 3))
        graphs.add(frozenset(result.graph.edges))

    assert len(graphs) > 1


def test_image_function_can_be_called_separately():
    result = GraphGenerator().generate(make_parameters(10, 2))
    picture = _image(result.graph)

    assert isinstance(picture, bytes)
    assert picture.startswith(b"\x89PNG\r\n\x1a\n")


def test_image_function_accepts_empty_graph():
    picture = _image(nx.DiGraph())

    assert isinstance(picture, bytes)
    assert picture.startswith(b"\x89PNG\r\n\x1a\n")


def test_large_graph_has_expected_number_of_components():
    result = GraphGenerator().generate(make_parameters(50, 10))
    _, matrix = get_matrix(result.graph)

    assert len(result.graph.nodes) == 50
    assert count_components(matrix) == 10
    assert not has_cycle(matrix)
    assert all(sum(row) <= 1 for row in matrix)
    check_component_colors(result.graph, matrix)
