"""Проверки генератора команды TheBoys."""

from io import BytesIO
from random import Random
from string import ascii_letters

import networkx as nx
import numpy as np
import pytest
from PIL import Image, ImageColor

from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.importer import ImplementationImporter

from . import generator
from .generator import GraphGenerator


@pytest.fixture(autouse=True)
def seeded_generator(monkeypatch):
    monkeypatch.setattr(generator, "random", Random(42))


def _generate(
    vertices: int, components: int, cycle: bool = False, transitive: bool = False
) -> GeneratedGraph:
    return GraphGenerator().generate(
        LexicographicGenerationParameters(
            vertex_count=vertices,
            component_count=components,
            has_cycle=cycle,
            has_transitive_edges=transitive,
        )
    )


def _reachability(matrix: np.ndarray) -> np.ndarray:
    reachable = matrix.copy()
    for middle in range(len(matrix)):
        reachable |= reachable[:, middle, None] & reachable[None, middle, :]
    return reachable


def _weak_components(matrix: np.ndarray) -> list[list[int]]:
    reachable = _reachability(matrix | matrix.T)
    np.fill_diagonal(reachable, True)
    remaining = set(range(len(matrix)))
    components = []
    while remaining:
        component = np.flatnonzero(reachable[min(remaining)]).tolist()
        components.append(component)
        remaining.difference_update(component)
    return components


def _transitive_edges(matrix: np.ndarray) -> list[tuple[int, int]]:
    edges = []
    for source, target in zip(*matrix.nonzero(), strict=True):
        without_edge = matrix.copy()
        without_edge[source, target] = False
        if _reachability(without_edge)[source, target]:
            edges.append((source, target))
    return edges


@pytest.mark.parametrize("cycle", [False, True])
@pytest.mark.parametrize("transitive", [False, True])
def test_generate_matches_requested_graph_properties(cycle, transitive):
    result = _generate(18, 3, cycle=cycle, transitive=transitive)
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert len(result.graph) == 18

    matrix = nx.to_numpy_array(result.graph, dtype=bool)
    assert len(_weak_components(matrix)) == 3
    assert bool(_reachability(matrix).diagonal().any()) == cycle
    shortcuts = _transitive_edges(matrix)
    assert bool(shortcuts) == transitive

    for source, target in shortcuts:
        matrix[source, target] = False
    assert len(_weak_components(matrix)) == 3
    assert bool(_reachability(matrix).diagonal().any()) == cycle
    assert not matrix.diagonal().any()
    assert not (matrix & matrix.T).any()


@pytest.mark.parametrize(
    ("vertices", "components", "minimum_cycle_size"),
    [(1, 1, 1), (10, 10, 1), (2, 1, 2), (6, 5, 2), (5, 3, 3)],
)
def test_cycle_and_shortcuts_with_few_vertices_per_component(
    vertices, components, minimum_cycle_size
):
    matrix = nx.to_numpy_array(_generate(vertices, components, True, True).graph, dtype=bool)
    assert len(_weak_components(matrix)) == components
    assert _reachability(matrix).diagonal().any()
    shortcuts = _transitive_edges(matrix)
    assert len(shortcuts) == int(minimum_cycle_size == 3)
    for source, target in shortcuts:
        matrix[source, target] = False

    assert int(matrix.diagonal().sum()) == int(minimum_cycle_size == 1)
    assert int((matrix & matrix.T).sum() - matrix.diagonal().sum()) == (
        2 if minimum_cycle_size == 2 else 0
    )


@pytest.mark.parametrize(("vertices", "components"), [(1, 1), (2, 1), (6, 5)])
def test_shortcuts_require_at_least_three_vertices_in_a_component(vertices, components):
    matrix = nx.to_numpy_array(_generate(vertices, components, transitive=True).graph, dtype=bool)
    assert len(_weak_components(matrix)) == components
    assert not _reachability(matrix).diagonal().any()
    assert _transitive_edges(matrix) == []


def test_three_vertices_can_get_a_shortcut_without_a_cycle():
    matrix = nx.to_numpy_array(_generate(3, 1, transitive=True).graph, dtype=bool)
    assert len(_transitive_edges(matrix)) == 1
    assert not _reachability(matrix).diagonal().any()


def test_maximum_graph_has_component_colors_and_a_png():
    result = _generate(50, 10, cycle=True, transitive=True)
    names = list(result.graph)
    assert len(set(names)) == len(names) == 50
    assert all(name and set(name) <= set(ascii_letters) for name in names)
    assert all("duration" not in attributes for _, attributes in result.graph.nodes(data=True))

    components = _weak_components(nx.to_numpy_array(result.graph, nodelist=names, dtype=bool))
    assert len(components) == 10
    colors = set()
    for component in components:
        component_colors = {result.graph.nodes[names[index]]["color"] for index in component}
        assert len(component_colors) == 1
        colors.update(component_colors)
    assert len(colors) == 10

    with Image.open(BytesIO(result.image)) as picture:
        assert picture.format == "PNG"
        pixels = np.asarray(picture.convert("RGB"))
        for color in colors:
            assert (pixels == ImageColor.getrgb(color)).all(axis=2).any()


def test_equal_parameters_vary_the_structure_and_number_of_shortcuts():
    component_sizes = set()
    degree_sequences = set()
    shortcut_counts = set()
    for _ in range(6):
        result = _generate(20, 3, transitive=True)
        matrix = nx.to_numpy_array(result.graph, dtype=bool)
        component_sizes.add(tuple(sorted(map(len, _weak_components(matrix)))))
        degree_sequences.add(tuple(sorted(matrix.sum(axis=1).tolist())))
        shortcut_counts.add(len(_transitive_edges(matrix)))
    assert len(component_sizes) > 1
    assert len(degree_sequences) > 1
    assert len(shortcut_counts) > 1


def test_app_can_load_the_team_generator():
    importer = ImplementationImporter()
    model = SchedulingModel.lexicographic
    assert "TheBoys" in importer.team_names(model, Role.generator)
    implementation = importer.load(model, Role.generator, "TheBoys")
    result = implementation.generate(
        LexicographicGenerationParameters(
            vertex_count=1, component_count=1, has_cycle=False, has_transitive_edges=False
        )
    )
    assert len(result.graph) == 1
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")
