"""Тесты валидатора метода критического пути команды vertex"""

import networkx as nx
import pytest

from .validator import CriticalPathGraphValidator, _topological_order


@pytest.fixture
def validator():
    return CriticalPathGraphValidator()


def make_graph(durations: dict[str, int], edges: list[tuple[str, str]]) -> nx.DiGraph:
    """Орграф работ: вершины с длительностями и дуги предшествования"""
    graph = nx.DiGraph()
    for name, duration in durations.items():
        graph.add_node(name, duration=duration)
    graph.add_edges_from(edges)
    return graph


def assert_valid_cycle(graph: nx.DiGraph, cycle: list[str]):
    """Цикл замкнут, его вершины различны и соседние соединены дугами"""
    assert len(cycle) >= 2
    assert cycle[0] == cycle[-1]
    assert len(set(cycle[:-1])) == len(cycle) - 1
    for start, end in zip(cycle, cycle[1:]):
        assert graph.has_edge(start, end)


# Компоненты слабой связности


def test_empty_graph(validator):
    graph = nx.DiGraph()
    assert validator.component_count(graph) == 0
    assert validator.cycle(graph) == []
    assert validator.critical_path(graph) == ([], 0)


def test_isolated_vertices_are_separate_components(validator):
    graph = make_graph({"a": 1, "b": 2, "c": 3}, [])
    assert validator.component_count(graph) == 3


def test_direction_of_edges_is_ignored(validator):
    # a -> c <- b: сильно связных компонентов три, слабо связный один
    graph = make_graph({"a": 1, "b": 1, "c": 1}, [("a", "c"), ("b", "c")])
    assert validator.component_count(graph) == 1


def test_several_components(validator):
    graph = make_graph(
        {"a": 1, "b": 1, "c": 1, "d": 1, "e": 1, "f": 1},
        [("a", "b"), ("b", "c"), ("d", "e")],
    )
    assert validator.component_count(graph) == 3


def test_component_with_cycle_counts_once(validator):
    graph = make_graph({"a": 1, "b": 1, "c": 1, "d": 1}, [("a", "b"), ("b", "a"), ("c", "d")])
    assert validator.component_count(graph) == 2


# Цикл


def test_acyclic_graph_has_no_cycle(validator):
    graph = make_graph(
        {"a": 1, "b": 1, "c": 1, "d": 1},
        [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")],
    )
    assert validator.cycle(graph) == []


def test_undirected_cycle_is_not_directed_cycle(validator):
    # треугольник без ориентированного цикла
    graph = make_graph({"a": 1, "b": 1, "c": 1}, [("a", "b"), ("b", "c"), ("a", "c")])
    assert validator.cycle(graph) == []


def test_self_loop(validator):
    graph = make_graph({"a": 1}, [("a", "a")])
    assert validator.cycle(graph) == ["a", "a"]


def test_two_vertex_cycle(validator):
    graph = make_graph({"a": 1, "b": 1}, [("a", "b"), ("b", "a")])
    cycle = validator.cycle(graph)
    assert_valid_cycle(graph, cycle)
    assert set(cycle) == {"a", "b"}


def test_cycle_does_not_include_tail(validator):
    # хвост x -> a ведёт в цикл a -> b -> c -> a, но в цикл не входит
    graph = make_graph(
        {"x": 1, "a": 1, "b": 1, "c": 1},
        [("x", "a"), ("a", "b"), ("b", "c"), ("c", "a")],
    )
    cycle = validator.cycle(graph)
    assert_valid_cycle(graph, cycle)
    assert "x" not in cycle


def test_cycle_in_second_component(validator):
    graph = make_graph(
        {"a": 1, "b": 1, "c": 1, "d": 1, "e": 1},
        [("a", "b"), ("c", "d"), ("d", "e"), ("e", "c")],
    )
    cycle = validator.cycle(graph)
    assert_valid_cycle(graph, cycle)
    assert set(cycle) == {"c", "d", "e"}


# Критический путь


def test_single_vertex(validator):
    graph = make_graph({"a": 4}, [])
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []
    assert validator.critical_path(graph) == (["a"], 4)


def test_chain(validator):
    graph = make_graph({"a": 2, "b": 3, "c": 1}, [("a", "b"), ("b", "c")])
    assert validator.critical_path(graph) == (["a", "b", "c"], 6)


def test_longest_branch_is_chosen(validator):
    # Три ветви длительностью 4, 7 и 5: выбираем среднюю по порядку обхода.
    graph = make_graph(
        {"a": 1, "b": 2, "c": 5, "d": 3, "e": 1},
        [("a", "b"), ("a", "c"), ("a", "d"), ("b", "e"), ("c", "e"), ("d", "e")],
    )
    assert validator.critical_path(graph) == (["a", "c", "e"], 7)


def test_critical_path_through_several_merges(validator):
    graph = make_graph(
        {"a": 2, "b": 5, "c": 1, "d": 4, "e": 2, "f": 3},
        [
            ("a", "c"),
            ("b", "c"),
            ("c", "d"),
            ("c", "e"),
            ("d", "f"),
            ("e", "f"),
        ],
    )
    assert validator.critical_path(graph) == (["b", "c", "d", "f"], 13)


def test_path_with_more_vertices_can_be_shorter(validator):
    # одна работа длительностью 10 длиннее цепочки из трёх работ по 1
    graph = make_graph({"a": 1, "b": 1, "c": 1, "big": 10}, [("a", "b"), ("b", "c")])
    assert validator.critical_path(graph) == (["big"], 10)


def test_path_in_other_component(validator):
    graph = make_graph(
        {"a": 1, "b": 1, "c": 3, "d": 4},
        [("a", "b"), ("c", "d")],
    )
    assert validator.critical_path(graph) == (["c", "d"], 7)


def test_several_critical_paths_any_is_accepted(validator):
    # a -> b -> d и a -> c -> d имеют одинаковую длительность 6
    graph = make_graph(
        {"a": 1, "b": 3, "c": 3, "d": 2},
        [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")],
    )
    path, duration = validator.critical_path(graph)
    assert duration == 6
    assert path in (["a", "b", "d"], ["a", "c", "d"])


def test_cycle_means_no_critical_path(validator):
    graph = make_graph({"a": 1, "b": 2, "c": 3}, [("a", "b"), ("b", "c"), ("c", "b")])
    assert validator.critical_path(graph) == ([], 0)


def test_self_loop_means_no_critical_path(validator):
    graph = make_graph({"a": 1, "b": 5}, [("a", "a")])
    assert validator.critical_path(graph) == ([], 0)


def test_cycle_in_other_component_means_no_critical_path(validator):
    graph = make_graph(
        {"a": 10, "b": 10, "c": 1, "d": 1},
        [("a", "b"), ("c", "d"), ("d", "c")],
    )
    assert validator.critical_path(graph) == ([], 0)


# Топологическая сортировка и граничные размеры


def test_demoucron_processes_whole_level():
    # Источники 1 и 3, затем вершина 0, затем 2.
    matrix = [
        [0, 0, 1, 0],
        [1, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 1, 0],
    ]
    assert _topological_order(matrix) == [1, 3, 0, 2]


def test_demoucron_cycle_after_first_level():
    matrix = [[0, 1, 0], [0, 0, 1], [0, 1, 0]]
    assert _topological_order(matrix) is None


def test_maximum_chain(validator):
    names = [chr(65 + i) for i in range(26)] + [f"A{chr(65 + i)}" for i in range(24)]
    edges = list(zip(names, names[1:]))
    graph = make_graph(dict.fromkeys(reversed(names), 20), edges)
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []
    assert validator.critical_path(graph) == (names, 1000)


def test_maximum_cycle(validator):
    names = [chr(65 + i) for i in range(26)] + [f"A{chr(65 + i)}" for i in range(24)]
    edges = list(zip(names, names[1:])) + [(names[-1], names[0])]
    graph = make_graph(dict.fromkeys(names, 1), edges)
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == names + [names[0]]
    assert validator.critical_path(graph) == ([], 0)
