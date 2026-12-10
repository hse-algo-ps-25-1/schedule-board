"""Проверка генератора метода критического пути команды Brainstorm"""

import networkx as nx

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator, _job_name

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _parameters(
    vertex_count=6,
    component_count=1,
    has_cycle=False,
    min_duration=1,
    max_duration=5,
) -> CriticalPathGenerationParameters:
    """Параметры генерации с заданными полями"""
    return CriticalPathGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle,
        min_duration=min_duration,
        max_duration=max_duration,
    )


def _generate(seed=0, **fields) -> GeneratedGraph:
    """Результат генератора с фиксированным источником случайности"""
    return GraphGenerator(seed).generate(_parameters(**fields))


def test_returns_graph_and_png_image():
    """Возвращает орграф и изображение PNG"""
    result = _generate()
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
    assert result.image.startswith(PNG_SIGNATURE)


def test_default_constructor_without_seed():
    """Генератор создаётся без аргументов, как требует оболочка"""
    result = GraphGenerator().generate(_parameters())
    assert result.graph.number_of_nodes() == 6


def test_job_names_are_letters_and_continue_after_z():
    """Имена: a…z, затем aa, ab…"""
    assert _job_name(0) == "a"
    assert _job_name(25) == "z"
    assert _job_name(26) == "aa"
    assert _job_name(27) == "ab"
    assert _job_name(51) == "az"
    assert _job_name(52) == "ba"


def test_vertex_count_and_distinct_latin_names():
    """Число вершин совпадает с параметром, имена различны и латинские"""
    for vertex_count in (1, 2, 5, 26, 27, 50):
        graph = _generate(vertex_count=vertex_count).graph
        names = list(graph.nodes)
        assert len(names) == vertex_count
        assert len(set(names)) == vertex_count
        assert all(name.isascii() and name.isalpha() and name.islower() for name in names)


def test_component_count_is_exact():
    """Число слабо связных компонентов равно параметру"""
    for seed in range(15):
        for vertex_count, component_count in [(1, 1), (6, 1), (6, 3), (6, 6), (50, 10), (10, 10)]:
            graph = _generate(
                seed=seed, vertex_count=vertex_count, component_count=component_count
            ).graph
            assert nx.number_weakly_connected_components(graph) == component_count


def test_acyclic_when_cycle_not_requested():
    """Без признака цикла граф ацикличен"""
    for seed in range(30):
        for vertex_count, component_count in [(1, 1), (2, 1), (8, 2), (50, 3)]:
            graph = _generate(
                seed=seed, vertex_count=vertex_count, component_count=component_count
            ).graph
            assert nx.is_directed_acyclic_graph(graph)


def test_cycle_present_when_requested():
    """С признаком цикла граф содержит направленный цикл"""
    for seed in range(30):
        for vertex_count, component_count in [(2, 1), (3, 2), (8, 2), (50, 10), (50, 1)]:
            graph = _generate(
                seed=seed,
                vertex_count=vertex_count,
                component_count=component_count,
                has_cycle=True,
            ).graph
            assert not nx.is_directed_acyclic_graph(graph)
            assert nx.number_weakly_connected_components(graph) == component_count


def test_cycle_is_self_loop_when_every_component_is_single_vertex():
    """Если все компоненты из одной вершины, цикл — петля"""
    for vertex_count, component_count in [(1, 1), (4, 4)]:
        graph = _generate(
            vertex_count=vertex_count, component_count=component_count, has_cycle=True
        ).graph
        assert len(list(nx.selfloop_edges(graph))) == 1
        assert not nx.is_directed_acyclic_graph(graph)
        assert nx.number_weakly_connected_components(graph) == component_count


def test_no_self_loops_when_cycle_has_room():
    """Петля нужна только в крайнем случае"""
    for seed in range(20):
        graph = _generate(seed=seed, vertex_count=5, component_count=2, has_cycle=True).graph
        assert list(nx.selfloop_edges(graph)) == []


def test_durations_are_integers_within_bounds():
    """Длительность — целое внутри переданных границ"""
    for min_duration, max_duration in [(1, 1), (1, 5), (3, 7), (20, 20), (1, 20)]:
        graph = _generate(
            vertex_count=30, min_duration=min_duration, max_duration=max_duration
        ).graph
        for name in graph:
            duration = graph.nodes[name]["duration"]
            assert type(duration) is int
            assert min_duration <= duration <= max_duration


def test_durations_actually_vary_in_range():
    """Если границы различны, значения не одинаковы у всех работ"""
    graph = _generate(vertex_count=50, min_duration=1, max_duration=20).graph
    assert len({graph.nodes[name]["duration"] for name in graph}) > 1


def test_same_seed_gives_same_graph():
    """Одинаковое ``seed`` даёт одинаковый граф"""
    first = _generate(seed=7, vertex_count=12, component_count=2, has_cycle=True).graph
    second = _generate(seed=7, vertex_count=12, component_count=2, has_cycle=True).graph
    assert nx.utils.graphs_equal(first, second)


def test_different_seeds_give_different_graphs():
    """Разные ``seed`` дают разные графы"""
    graphs = [_generate(seed=seed, vertex_count=15).graph for seed in range(5)]
    assert any(not nx.utils.graphs_equal(graphs[0], other) for other in graphs[1:])


def test_consecutive_calls_of_one_generator_differ():
    """Один объект при повторных вызовах выдаёт новые графы"""
    generator = GraphGenerator(3)
    parameters = _parameters(vertex_count=15)
    graphs = [generator.generate(parameters).graph for _ in range(4)]
    assert any(not nx.utils.graphs_equal(graphs[0], other) for other in graphs[1:])


def test_graph_survives_node_link_round_trip():
    """Граф с длительностями переносится через JSON node-link без потерь"""
    from networkx.readwrite import json_graph

    graph = _generate(vertex_count=10, component_count=2).graph
    payload = json_graph.node_link_data(graph, edges="links")
    restored = json_graph.node_link_graph(payload, edges="links")
    assert nx.utils.graphs_equal(graph, restored)


def test_images_for_small_medium_and_large_graphs():
    """Изображение строится при всех размерах: до 12, до 24 и больше вершин"""
    for vertex_count in (1, 12, 13, 24, 25, 50):
        result = _generate(vertex_count=vertex_count)
        assert result.image.startswith(PNG_SIGNATURE)


def test_images_for_acyclic_and_cyclic_graphs_with_components():
    """Изображение строится для ациклических и циклических графов из нескольких компонентов"""
    for has_cycle in (False, True):
        for vertex_count, component_count in [(7, 3), (50, 10), (3, 3)]:
            result = _generate(
                vertex_count=vertex_count, component_count=component_count, has_cycle=has_cycle
            )
            assert result.image.startswith(PNG_SIGNATURE)


def test_two_vertex_cycle_image():
    """Цикл из двух вершин (встречные дуги) рисуется без ошибок"""
    result = _generate(vertex_count=2, component_count=1, has_cycle=True)
    assert result.graph.has_edge("a", "b") and result.graph.has_edge("b", "a")
    assert result.image.startswith(PNG_SIGNATURE)
