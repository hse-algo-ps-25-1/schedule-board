"""Проверка лексикографической стратегии команды invariant"""

import itertools
import random
import string

import networkx as nx
import pytest

from schedule_board.domain.abstract_schedule import AbstractSchedule

from .strategy import LexicographicScheduleBuilder

CYCLE_MESSAGE = "В орграфе есть цикл, расписания нет."
EXECUTOR_COUNT = 2
RANDOM_GRAPH_COUNT = 150
MAX_RANDOM_JOB_COUNT = 8
EDGE_DENSITIES = [0.1, 0.25, 0.5]
TEN_JOBS_EDGES = [
    ("A", "E"),
    ("B", "K"),
    ("D", "A"),
    ("D", "C"),
    ("D", "G"),
    ("F", "G"),
    ("F", "K"),
    ("G", "E"),
    ("G", "H"),
    ("J", "A"),
    ("J", "G"),
    ("J", "K"),
    ("K", "C"),
    ("K", "E"),
]
SOURCE_TARGET_EDGES = [("a", "v"), ("b", "v"), ("v", "s"), ("a", "s")]
TWO_TRANSITIVE_EDGES_GRAPH = [
    ("a", "d"),
    ("a", "e"),
    ("a", "f"),
    ("b", "e"),
    ("b", "f"),
    ("b", "g"),
    ("c", "f"),
    ("c", "h"),
    ("f", "g"),
    ("f", "h"),
]


def make_graph(edges=(), nodes=()):
    """Орграф из списка вершин и списка дуг"""
    graph = nx.DiGraph()
    graph.add_nodes_from(nodes)
    graph.add_edges_from(edges)
    return graph


def lanes_of(schedule):
    """Имена работ на лентах по тактам, простой обозначен None"""
    return [
        [
            None if item.is_downtime else item.task_name
            for item in schedule.get_schedule_for_executor(executor_index)
        ]
        for executor_index in range(schedule.executor_count)
    ]


def build_lanes(edges=(), nodes=(), transitive_edges=()):
    """Строит расписание по дугам и вершинам и возвращает его ленты"""
    graph = make_graph(edges, nodes)
    schedule = LexicographicScheduleBuilder().build(graph, list(transitive_edges))
    return lanes_of(schedule)


def start_times(schedule):
    """Такт начала каждой работы расписания"""
    starts = {}
    for lane in lanes_of(schedule):
        for tick, name in enumerate(lane):
            if name is not None:
                starts[name] = tick
    return starts


def ready_jobs_at(graph, starts, tick):
    """Работы, которые к началу такта не начаты и все предшественники которых выполнены"""
    return [
        name
        for name in graph
        if starts[name] >= tick
        and all(starts[predecessor] < tick for predecessor in graph.predecessors(name))
    ]


def shortest_schedule_length(graph):
    """Длина кратчайшего расписания на двух исполнителях, найденная перебором"""
    all_jobs = frozenset(graph)
    finished_variants = {frozenset()}
    length = 0
    while all_jobs not in finished_variants:
        next_variants = set()
        for finished in finished_variants:
            ready = [
                name
                for name in graph
                if name not in finished
                and all(predecessor in finished for predecessor in graph.predecessors(name))
            ]
            for started in itertools.combinations(ready, min(EXECUTOR_COUNT, len(ready))):
                next_variants.add(finished | frozenset(started))
        finished_variants = next_variants
        length += 1
    return length


def assert_schedule_is_valid(schedule, graph):
    """Проверяет свойства расписания, которые не зависят от приоритетов"""
    assert schedule.executor_count == EXECUTOR_COUNT
    for executor_index in range(EXECUTOR_COUNT):
        items = schedule.get_schedule_for_executor(executor_index)
        assert len(items) == schedule.duration
        assert [item.start for item in items] == list(range(len(items)))
        assert all(item.duration == 1 for item in items)

    scheduled_names = [name for lane in lanes_of(schedule) for name in lane if name is not None]
    assert sorted(scheduled_names) == sorted(graph)

    starts = start_times(schedule)
    for source, target in graph.edges:
        assert starts[source] < starts[target]

    first_lane, second_lane = lanes_of(schedule)
    for tick in range(len(first_lane)):
        busy_count = (first_lane[tick] is not None) + (second_lane[tick] is not None)
        assert busy_count == min(EXECUTOR_COUNT, len(ready_jobs_at(graph, starts, tick)))
        assert first_lane[tick] is not None or second_lane[tick] is None


@pytest.mark.parametrize(
    "edges",
    [
        [("a", "b"), ("b", "a")],
        [("a", "b"), ("b", "c"), ("c", "a")],
        [("x", "y"), ("a", "b"), ("b", "c"), ("c", "b")],
    ],
)
def test_cycle_raises_with_required_message(edges):
    """Цикл из двух вершин, цикл из трех вершин и цикл в одном из компонентов"""
    with pytest.raises(ValueError) as error:
        build_lanes(edges)

    assert str(error.value) == CYCLE_MESSAGE


def test_cycle_survives_removal_of_transitive_edge():
    """Дуга a c транзитивна из-за пути a b c, после ее удаления цикл a, b, c остается"""
    with pytest.raises(ValueError) as error:
        build_lanes([("a", "b"), ("b", "c"), ("c", "a"), ("a", "c")], transitive_edges=[("a", "c")])

    assert str(error.value) == CYCLE_MESSAGE


def test_cycle_is_checked_after_removing_passed_edges():
    """Дуга b a из перечня разрывает цикл, и расписание строится по оставшейся дуге a b"""
    lanes = build_lanes([("a", "b"), ("b", "a")], transitive_edges=[("b", "a")])

    assert lanes == [["a", "b"], [None, None]]


def test_single_job_goes_to_first_lane():
    """Единственная работа выполняется первым исполнителем, второй простаивает"""
    assert build_lanes(nodes=["a"]) == [["a"], [None]]


def test_chain_leaves_second_lane_idle():
    """В цепочке потомок не стартует в одном такте с предшественником"""
    lanes = build_lanes([("a", "b"), ("b", "c")])

    assert lanes == [["a", "b", "c"], [None, None, None]]


def test_more_ready_jobs_than_executors_take_highest_priorities():
    """Из четырех готовых работ в первый такт идут две с наибольшими приоритетами"""
    lanes = build_lanes(nodes=["a", "b", "c", "d"])

    assert lanes == [["d", "b"], ["c", "a"]]


def test_isolated_job_is_numbered_as_sink():
    """Отдельная работа a тоже сток, она получает приоритет 1 и идет после стоков b и c"""
    lanes = build_lanes([("x", "b"), ("y", "c")], nodes=["a"])

    assert lanes == [["y", "c", "a"], ["x", "b", None]]


def test_job_starts_only_after_all_predecessors_finished():
    """Работа z ждет y, хотя второй предшественник w закончен уже в первом такте"""
    lanes = build_lanes([("x", "y"), ("y", "z"), ("w", "z")])

    assert lanes == [["x", "y", "z"], ["w", None, None]]


def test_diamond():
    """Приоритеты d 1, b 2, c 3, a 4, во втором такте c идет первому исполнителю"""
    lanes = build_lanes([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])

    assert lanes == [["a", "c", "d"], [None, "b", None]]


def test_ten_jobs_on_two_executors():
    """Граф из десяти работ без транзитивных дуг укладывается в пять тактов без простоев"""
    lanes = build_lanes(TEN_JOBS_EDGES)

    assert lanes == [["J", "D", "G", "A", "E"], ["F", "B", "K", "H", "C"]]


def test_passed_transitive_edge_is_removed_and_changes_priorities():
    """Без дуги a s строки a и b равны [2], приоритеты a 3 и b 4, первой идет b"""
    lanes = build_lanes(SOURCE_TARGET_EDGES, transitive_edges=[("a", "s")])

    assert lanes == [["b", "v", "s"], ["a", None, None]]


def test_not_passed_edge_is_kept_exactly_as_given():
    """Если дугу a s не передали, строка a равна [2, 1], и первой идет a"""
    lanes = build_lanes(SOURCE_TARGET_EDGES)

    assert lanes == [["a", "v", "s"], ["b", None, None]]


def test_not_removed_transitive_edges_make_schedule_longer():
    """С удаленными дугами b g и c h расписание короче на такт, чем с ними"""
    removed = build_lanes(TWO_TRANSITIVE_EDGES_GRAPH, transitive_edges=[("b", "g"), ("c", "h")])
    kept = build_lanes(TWO_TRANSITIVE_EDGES_GRAPH)

    assert removed == [["a", "c", "f", "h"], ["b", "e", "d", "g"]]
    assert kept == [["c", "a", "f", "h", "d"], ["b", None, "e", "g", None]]


def test_only_passed_transitive_edges_are_removed():
    """Удалена только дуга b g, оставшаяся c h дает c строку [5, 4] и приоритет 8"""
    lanes = build_lanes(TWO_TRANSITIVE_EDGES_GRAPH, transitive_edges=[("b", "g")])

    assert lanes == [["c", "b", "f", "h"], ["a", "d", "e", "g"]]


def test_build_does_not_mutate_input_graph_or_edge_list():
    """Удаление дуг идет в копии, исходный граф и перечень дуг не меняются"""
    graph = make_graph([("a", "b"), ("b", "c"), ("a", "c")], nodes=["z"])
    transitive_edges = [("a", "c")]

    LexicographicScheduleBuilder().build(graph, transitive_edges)

    assert set(graph.edges) == {("a", "b"), ("b", "c"), ("a", "c")}
    assert set(graph.nodes) == {"a", "b", "c", "z"}
    assert transitive_edges == [("a", "c")]


def test_result_does_not_depend_on_node_and_edge_insertion_order():
    """Граф, собранный в обратном порядке, дает то же расписание"""
    edges = [("a", "d"), ("b", "d"), ("b", "e"), ("c", "e"), ("d", "f"), ("e", "f")]

    forward = build_lanes(edges, nodes="abcdef")
    backward = build_lanes(reversed(edges), nodes="fedcba")

    assert forward == backward == [["b", "a", "d", "f"], ["c", "e", None, None]]


def test_sinks_are_numbered_by_name_not_by_insertion_order():
    """Вершины добавлены в порядке c, a, b, а приоритеты идут по именам a 1, b 2, c 3"""
    assert build_lanes(nodes=["c", "a", "b"]) == [["c", "a"], ["b", None]]


def test_names_are_compared_as_strings():
    """Имя aa меньше имени b, поэтому сток aa получает приоритет 1, а b приоритет 2"""
    assert build_lanes(nodes=["b", "aa"]) == [["b"], ["aa"]]


def test_priority_compares_successor_lists_lexicographically():
    """Строки p [3, 2], q [3, 1], r [3] дают r 4, q 5, p 6, короткая строка меньше"""
    edges = [("p", "t"), ("p", "u"), ("q", "s"), ("q", "u"), ("r", "u")]

    lanes = build_lanes(edges)

    assert lanes == [["p", "r", "u"], ["q", "t", "s"]]


def test_priority_is_not_decided_by_sum_or_count_of_successors():
    """Строка y [3, 2, 1] меньше строки x [4, 1], хотя сумма и длина у y больше"""
    edges = [("x", "v"), ("x", "s"), ("y", "u"), ("y", "t"), ("y", "s")]

    lanes = build_lanes(edges)

    assert lanes == [["x", "v", "t"], ["y", "u", "s"]]


def test_priorities_in_list_are_compared_as_numbers():
    """Строка x [10] больше строки y [2], поэтому y получает 11, а x получает 12"""
    lanes = build_lanes([("x", "j"), ("y", "b")], nodes="abcdefghij")

    assert lanes == [["x", "j", "h", "f", "d", "b"], ["y", "i", "g", "e", "c", "a"]]


def test_job_becomes_candidate_only_when_all_successors_are_numbered():
    """Работа a ждет номера b, хотя ее потомок c пронумерован сразу, приоритеты c 1, e 2, b 3"""
    lanes = build_lanes([("a", "b"), ("a", "c"), ("b", "e"), ("y", "e")])

    assert lanes == [["a", "b", "e"], ["y", "c", None]]


@pytest.mark.parametrize("edges", [[("p", "s"), ("q", "s")], [("q", "s"), ("p", "s")]])
def test_equal_successor_lists_are_resolved_by_smaller_name(edges):
    """У p и q одинаковые строки [1], меньшее имя p получает 2 при любом порядке дуг"""
    assert build_lanes(edges) == [["q", "s"], ["p", None]]


def test_schedule_consists_of_unit_items():
    """Длительность равна числу тактов с простоями, элементы лент идут по одному такту подряд"""
    graph = make_graph([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])

    schedule = LexicographicScheduleBuilder().build(graph, [])

    assert isinstance(schedule, AbstractSchedule)
    assert schedule.duration == 3
    assert schedule.executor_count == EXECUTOR_COUNT
    for executor_index in range(EXECUTOR_COUNT):
        items = schedule.get_schedule_for_executor(executor_index)
        assert [item.start for item in items] == [0, 1, 2]
        assert [item.duration for item in items] == [1, 1, 1]


@pytest.mark.parametrize("seed", range(RANDOM_GRAPH_COUNT))
def test_random_graph_schedule_is_valid_and_shortest(seed):
    """Случайный граф без циклов после удаления транзитивных дуг дает кратчайшее расписание"""
    generator = random.Random(seed)
    names = generator.sample(string.ascii_lowercase, generator.randint(1, MAX_RANDOM_JOB_COUNT))
    density = generator.choice(EDGE_DENSITIES)
    edges = [pair for pair in itertools.combinations(names, 2) if generator.random() < density]
    graph = make_graph(edges, nodes=names)
    transitive_edges = sorted(set(graph.edges) - set(nx.transitive_reduction(graph).edges))

    schedule = LexicographicScheduleBuilder().build(graph, transitive_edges)

    assert_schedule_is_valid(schedule, graph)
    assert schedule.duration == shortest_schedule_length(graph)
