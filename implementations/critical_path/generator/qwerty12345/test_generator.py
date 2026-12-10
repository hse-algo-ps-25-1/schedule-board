"""Проверка генератора метода критического пути."""

import re

import networkx as nx
import pytest

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator, _labels


def _generate(
    vertex_count: int,
    component_count: int,
    has_cycle: bool,
    min_duration: int = 1,
    max_duration: int = 5,
) -> GeneratedGraph:
    """Собирает параметры и запускает генератор."""
    return GraphGenerator().generate(
        CriticalPathGenerationParameters(
            vertex_count=vertex_count,
            component_count=component_count,
            has_cycle=has_cycle,
            min_duration=min_duration,
            max_duration=max_duration,
        )
    )


def test_returns_graph_and_png() -> None:
    """Генератор возвращает орграф и PNG."""
    result = _generate(1, 1, False, 1, 1)
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.parametrize(
    ("vertex_count", "component_count"),
    [(1, 1), (2, 1), (2, 2), (7, 3), (10, 10), (26, 10), (50, 10)],
)
def test_component_count(vertex_count: int, component_count: int) -> None:
    """Число компонент слабой связности равно запрошенному."""
    graph = _generate(vertex_count, component_count, False).graph
    assert graph.number_of_nodes() == vertex_count
    assert nx.number_weakly_connected_components(graph) == component_count


@pytest.mark.parametrize("vertex_count", [1, 2, 3, 26, 27, 50])
def test_names(vertex_count: int) -> None:
    """Имена уникальны и состоят из латинских букв."""
    graph = _generate(vertex_count, 1 if vertex_count < 10 else 10, False).graph
    names = list(graph.nodes)
    assert len(names) == vertex_count
    assert len(set(names)) == vertex_count
    assert all(re.fullmatch(r"[a-z]+", name) for name in names)


def test_names_continue_after_z() -> None:
    """После z идёт aa."""
    graph = _generate(27, 1, False).graph
    assert "aa" in graph


@pytest.mark.parametrize(("minimum", "maximum"), [(1, 1), (3, 7), (20, 20), (1, 20)])
def test_durations(minimum: int, maximum: int) -> None:
    """Длительность каждой работы лежит в переданных границах."""
    graph = _generate(20, 4, False, minimum, maximum).graph
    for _, data in graph.nodes(data=True):
        assert isinstance(data["duration"], int)
        assert minimum <= data["duration"] <= maximum


@pytest.mark.parametrize("has_cycle", [False, True])
def test_cycle(has_cycle: bool) -> None:
    """Признак цикла соответствует запросу."""
    graph = _generate(8, 3, has_cycle).graph
    if has_cycle:
        assert list(nx.find_cycle(graph))
    else:
        assert nx.is_directed_acyclic_graph(graph)


@pytest.mark.parametrize(
    ("vertex_count", "component_count"),
    [(2, 1), (8, 1), (50, 1), (50, 10)],
)
def test_cycle_in_large_components(vertex_count: int, component_count: int) -> None:
    """Цикл строится и в большой компоненте, и в лесу из многих."""
    graph = _generate(vertex_count, component_count, True).graph
    assert list(nx.find_cycle(graph))
    assert nx.number_weakly_connected_components(graph) == component_count


@pytest.mark.parametrize(("vertex_count", "component_count"), [(1, 1), (5, 5), (10, 10)])
def test_cycle_with_single_vertex_components(vertex_count: int, component_count: int) -> None:
    """Петля строит цикл, когда все компоненты из одной вершины."""
    graph = _generate(vertex_count, component_count, True).graph
    assert nx.number_weakly_connected_components(graph) == component_count
    assert list(nx.find_cycle(graph))


@pytest.mark.parametrize(("vertex_count", "component_count"), [(1, 1), (5, 5), (10, 10)])
def test_no_cycle_with_single_vertex_components(vertex_count: int, component_count: int) -> None:
    """Без цикла изолированные вершины остаются без дуг."""
    graph = _generate(vertex_count, component_count, False).graph
    assert graph.number_of_edges() == 0
    assert nx.number_weakly_connected_components(graph) == component_count
    assert nx.is_directed_acyclic_graph(graph)


@pytest.mark.parametrize("has_cycle", [False, True])
def test_colors_match_components(has_cycle: bool) -> None:
    """Одна компонента — один цвет, разные компоненты — разные цвета."""
    graph = _generate(12, 4, has_cycle).graph
    colors = []
    for component in nx.weakly_connected_components(graph):
        component_colors = {graph.nodes[name]["color"] for name in component}
        assert len(component_colors) == 1
        colors.append(component_colors.pop())
    assert len(set(colors)) == len(colors)


@pytest.mark.parametrize("vertex_count", [1, 12, 13, 24, 25, 50])
def test_image_for_different_sizes(vertex_count: int) -> None:
    """Картинка строится для всех ветвей размера."""
    component_count = 1 if vertex_count <= 10 else 5
    result = _generate(vertex_count, component_count, False)
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(result.image) > 100


def test_every_node_has_color_and_duration() -> None:
    """У каждой вершины есть цвет и длительность."""
    graph = _generate(9, 3, True).graph
    assert all("color" in data and "duration" in data for _, data in graph.nodes(data=True))


def test_labels_show_name_and_duration() -> None:
    """Метка вершины содержит имя работы и её длительность."""
    graph = _generate(9, 3, False, 2, 6).graph
    labels = _labels(graph)
    assert set(labels) == set(graph.nodes)
    for name, text in labels.items():
        assert text == f"{name}\n{graph.nodes[name]['duration']}"
