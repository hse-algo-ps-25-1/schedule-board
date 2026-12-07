"""Проверка свойств графа и запуска генератора через оболочку."""

import json
from base64 import b64decode
from collections import Counter
from io import BytesIO
from random import Random
from string import ascii_letters

import networkx as nx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from schedule_board.controller.app import create_app
from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from . import generator


def _reachable(start: str, edges: set[tuple[str, str]]) -> set[str]:
    """Вершины, достижимые непустым маршрутом по заданным дугам."""
    frontier = {start}
    reached = set()
    while frontier:
        frontier = {target for source, target in edges if source in frontier} - reached
        reached.update(frontier)
    return reached


def _weak_components(graph: nx.DiGraph) -> list[set[str]]:
    """Считает компоненты по дугам, не используя их направление."""
    undirected = set(graph.edges) | {(target, source) for source, target in graph.edges}
    remaining = set(graph)
    components = []
    while remaining:
        start = next(iter(remaining))
        component = {start} | _reachable(start, undirected)
        components.append(component)
        remaining.difference_update(component)
    return components


def _transitive_edges(edges: set[tuple[str, str]]) -> set[tuple[str, str]]:
    """Ищет обходной путь после удаления каждой проверяемой дуги."""
    return {edge for edge in edges if edge[1] in _reachable(edge[0], edges - {edge})}


@pytest.fixture
def graph_only(monkeypatch):
    """Проверки структуры не тратят время на отрисовку PNG."""
    monkeypatch.setattr(generator, "_draw", lambda graph, positions: b"")
    return generator.GraphGenerator()


@pytest.mark.parametrize(
    ("vertices", "count"),
    [(1, 1), (2, 1), (2, 2), (3, 1), (3, 2), (5, 3), (10, 10), (12, 3), (50, 1), (50, 10)],
)
@pytest.mark.parametrize("with_cycle", [False, True])
@pytest.mark.parametrize("with_transitive_edges", [False, True])
def test_graph_properties(
    graph_only,
    monkeypatch,
    vertices: int,
    count: int,
    with_cycle: bool,
    with_transitive_edges: bool,
):
    """Число вершин и компонент, длительности, цвета и оба флага независимы."""
    monkeypatch.setattr(generator, "Random", lambda: Random(50 * count + vertices))
    result = graph_only.generate(
        LexicographicGenerationParameters(
            vertex_count=vertices,
            component_count=count,
            has_cycle=with_cycle,
            has_transitive_edges=with_transitive_edges,
        )
    )
    assert isinstance(result, GeneratedGraph)
    graph = result.graph
    assert isinstance(graph, nx.DiGraph)
    assert graph.number_of_nodes() == vertices
    assert all(name and set(name) <= set(ascii_letters) for name in graph)
    assert all("duration" not in graph.nodes[name] for name in graph)

    components = _weak_components(graph)
    assert len(components) == count
    colors = [{graph.nodes[name]["color"] for name in component} for component in components]
    assert all(len(palette) == 1 for palette in colors)
    assert len(set.union(*colors)) == count

    edges = set(graph.edges)
    has_cycle = any(node in _reachable(node, edges) for node in graph)
    assert has_cycle == with_cycle
    if with_cycle and not with_transitive_edges and vertices >= count + 2:
        assert all((target, source) not in edges for source, target in edges)

    for component in components:
        internal = {(source, target) for source, target in edges if source in component}
        assert bool(_transitive_edges(internal)) == (with_transitive_edges and len(component) >= 3)

    if with_transitive_edges and vertices >= count + 2:
        assert any(len(component) >= 3 for component in components)


def test_same_parameters_can_produce_different_graphs(graph_only, monkeypatch):
    """Меняются и группы, и дуги, а не только расположение на рисунке."""
    seeds = iter((1, 2, 3, 4))
    monkeypatch.setattr(generator, "Random", lambda: Random(next(seeds)))
    parameters = LexicographicGenerationParameters(
        vertex_count=20,
        component_count=3,
        has_cycle=True,
        has_transitive_edges=True,
    )
    graphs = [graph_only.generate(parameters).graph for _ in range(4)]
    groups = {
        frozenset(frozenset(component) for component in _weak_components(graph)) for graph in graphs
    }
    assert len(groups) > 1
    assert len({frozenset(graph.edges) for graph in graphs}) > 1


def test_transitive_edge_count_can_vary_in_small_component(graph_only, monkeypatch):
    """Когда есть выбор, даже в малой компоненте число транзитивных дуг меняется."""
    seeds = iter(range(12))
    monkeypatch.setattr(generator, "Random", lambda: Random(next(seeds)))
    parameters = LexicographicGenerationParameters(
        vertex_count=4,
        component_count=1,
        has_cycle=False,
        has_transitive_edges=True,
    )
    counts = set()
    for _ in range(12):
        graph = graph_only.generate(parameters).graph
        counts.add(len(_transitive_edges(set(graph.edges))))
    assert counts == {1, 2}


def test_single_large_component_renders(monkeypatch):
    """На плотной схеме проверяет разнесение вершин и настоящий PNG."""
    monkeypatch.setattr(generator, "Random", lambda: Random(52))
    draw = generator._draw

    def draw_with_spacing_check(graph, positions):
        columns = Counter(x for x, _ in positions[0].values())
        assert len(columns) >= 7 and max(columns.values()) <= 8
        return draw(graph, positions)

    monkeypatch.setattr(generator, "_draw", draw_with_spacing_check)
    result = generator.GraphGenerator().generate(
        LexicographicGenerationParameters(
            vertex_count=50,
            component_count=1,
            has_cycle=False,
            has_transitive_edges=True,
        )
    )
    with Image.open(BytesIO(result.image)) as image:
        assert image.format == "PNG"
        image.verify()


@pytest.mark.parametrize(("vertices", "count"), [(1, 1), (50, 10)])
def test_application_discovers_nexus_and_returns_png(vertices: int, count: int):
    """Проверяет выбор роли, сериализацию и PNG через штатный HTTP-маршрут."""
    client = TestClient(create_app())
    page = client.get("/")
    assert page.status_code == 200
    catalog = json.loads(page.text.split('type="application/json">', 1)[1].split("</script>", 1)[0])
    assert "Nexus" in catalog["lexicographic"]["generator"]

    response = client.post(
        "/generate",
        json={
            "model": "lexicographic",
            "team": "Nexus",
            "parameters": {
                "vertex_count": vertices,
                "component_count": count,
                "has_cycle": True,
                "has_transitive_edges": True,
            },
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    graph = result["graph"]
    assert graph["directed"]
    assert len(graph["nodes"]) == vertices
    palette = {node["color"] for node in graph["nodes"]}
    assert len(palette) == count

    with Image.open(BytesIO(b64decode(result["image"], validate=True))) as image:
        assert image.format == "PNG"
        assert image.width > 100 and image.height > 100
        pixels = image.convert("RGB").getcolors(image.width * image.height)
        assert pixels is not None
        actual_colors = {f"#{red:02x}{green:02x}{blue:02x}" for _, (red, green, blue) in pixels}
        assert palette <= actual_colors
