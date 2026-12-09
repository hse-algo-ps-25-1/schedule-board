"""Тесты стратегии метода критического пути команды Lovelace"""

import random

import networkx as nx
import pytest

from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.domain.abstract_schedule import AbstractSchedule
from schedule_board.domain.roles import ScheduleBuilder as ScheduleBuilderBase
from schedule_board.importer import ImplementationImporter

from .strategy import CYCLE_MESSAGE, EMPTY_MESSAGE, ScheduleBuilder, demukron

# ---------- вспомогательные функции ----------


def make_graph(durations: dict[str, int], arcs: list[tuple[str, str]]) -> nx.DiGraph:
    """Граф работ: длительности в атрибуте duration, дуги предшествования"""
    graph = nx.DiGraph()
    for name, duration in durations.items():
        graph.add_node(name, duration=duration)
    graph.add_edges_from(arcs)
    return graph


def lanes_of(schedule: AbstractSchedule) -> list[list[tuple[str, float, float]]]:
    """Ленты в виде (имя, начало, длительность), простой называется downtime"""
    return [
        [
            (item.task_name, item.start, item.duration)
            for item in schedule.get_schedule_for_executor(index)
        ]
        for index in range(schedule.executor_count)
    ]


def work_items(schedule: AbstractSchedule) -> dict[str, tuple[float, float]]:
    """Начало и окончание каждой работы расписания"""
    found = {}
    for lane in lanes_of(schedule):
        for name, start, duration in lane:
            if name != "downtime":
                found[name] = (start, start + duration)
    return found


# ---------- алгоритм Демукрона ----------


def test_demukron_numbers_sources_level_by_level():
    """Дуги A->C, B->C, B->D, D->E, F->E (вершины A..F — индексы 0..5).

    Источники A, B, F. После их «удаления» источниками становятся C и D, потом E.
    """
    matrix = [
        [0, 0, 1, 0, 0, 0],
        [0, 0, 1, 1, 0, 0],
        [0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 1, 0],
        [0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 1, 0],
    ]
    assert demukron(matrix) == [0, 1, 5, 2, 3, 4]


def test_demukron_chain_goes_from_source_to_sink():
    """Цепочка 2 -> 1 -> 0: порядок противоположен индексам"""
    matrix = [
        [0, 0, 0],
        [1, 0, 0],
        [0, 1, 0],
    ]
    assert demukron(matrix) == [2, 1, 0]


def test_demukron_without_arcs_takes_all_vertices_at_once():
    """Без дуг все вершины источники с первого шага"""
    assert demukron([[0, 0, 0], [0, 0, 0], [0, 0, 0]]) == [0, 1, 2]


def test_demukron_empty_matrix():
    """Пустой граф даёт пустой порядок"""
    assert demukron([]) == []


def test_demukron_raises_on_cycle():
    """Вершины цикла 1 -> 2 -> 1 никогда не станут источниками"""
    matrix = [
        [0, 1, 0],
        [0, 0, 1],
        [0, 1, 0],
    ]
    with pytest.raises(ValueError, match=CYCLE_MESSAGE):
        demukron(matrix)


# ---------- примеры из задания 10, решённые у доски ----------


def test_board_example_ps_25_1_variant_2():
    """Вариант 2 ПС-25-1 с семинара 14: 12 работ длительности 2.

    На доске длительность 12 и три исполнителя. В момент 2 одновременно готовы
    B, H, L: мы раздаём их по возрастанию имени, на доске порядок был H, B, L,
    поэтому ленты 1 и 2 в этот момент поменялись местами.
    """
    arcs = [
        ("A", "G"), ("A", "K"), ("B", "E"), ("C", "A"), ("E", "C"), ("E", "D"),
        ("F", "B"), ("F", "H"), ("H", "G"), ("J", "L"), ("L", "I"),
    ]  # fmt: skip
    graph = make_graph({name: 2 for name in "ABCDEFGHIJKL"}, arcs)

    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 12
    assert schedule.executor_count == 3
    assert lanes_of(schedule) == [
        [("F", 0, 2), ("B", 2, 2), ("E", 4, 2), ("C", 6, 2), ("A", 8, 2), ("G", 10, 2)],
        [("J", 0, 2), ("H", 2, 2), ("I", 4, 2), ("D", 6, 2), ("downtime", 8, 2), ("K", 10, 2)],
        [("downtime", 0, 2), ("L", 2, 2), ("downtime", 4, 8)],
    ]


def test_board_example_ps_25_2_variant_2():
    """Вариант 2 ПС-25-2 с семинара 14: длительность 8, пять исполнителей.

    H ждёт B и C, поэтому начинается в max(4, 6) = 6.
    """
    arcs = [
        ("A", "C"), ("A", "J"), ("B", "H"), ("C", "H"), ("F", "K"), ("I", "D"),
        ("I", "E"), ("K", "G"), ("L", "A"), ("L", "B"), ("L", "I"),
    ]  # fmt: skip
    graph = make_graph({name: 2 for name in "ABCDEFGHIJKL"}, arcs)

    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 8
    assert schedule.executor_count == 5
    assert work_items(schedule)["H"] == (6, 8)


# ---------- расчётная таблица и раскладка по исполнителям ----------


def test_start_is_latest_finish_of_predecessors():
    """C ждёт A (окончание 3) и B (окончание 1): начало C = 3.

    D зависит только от B и стартует в 1, раньше C, хотя по Демукрону идёт после
    неё: работы раздаются по времени начала. Исполнитель 2 после B берёт D.
    """
    graph = make_graph({"A": 3, "B": 1, "C": 2, "D": 4}, [("A", "C"), ("B", "C"), ("B", "D")])

    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 5
    assert schedule.executor_count == 2
    assert lanes_of(schedule) == [
        [("A", 0, 3), ("C", 3, 2)],
        [("B", 0, 1), ("D", 1, 4)],
    ]


def test_free_executor_waits_with_downtime():
    """Исполнитель 1 закончил A в момент 1 и простаивает, пока C ждёт B"""
    graph = make_graph({"A": 1, "B": 3, "C": 1}, [("A", "C"), ("B", "C")])

    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 4
    assert lanes_of(schedule) == [
        [("A", 0, 1), ("downtime", 1, 2), ("C", 3, 1)],
        [("B", 0, 3), ("downtime", 3, 1)],
    ]


def test_independent_works_start_together_on_different_executors():
    """Работы без дуг (каждая — свой компонент) готовы сразу, никто их не откладывает"""
    graph = make_graph({"a": 2, "b": 5, "c": 1}, [])

    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 5
    assert schedule.executor_count == 3
    assert lanes_of(schedule) == [
        [("a", 0, 2), ("downtime", 2, 3)],
        [("b", 0, 5)],
        [("c", 0, 1), ("downtime", 1, 4)],
    ]


def test_single_work():
    """Одна работа: один исполнитель, длина равна её длительности"""
    schedule = ScheduleBuilder().build(make_graph({"x": 7}, []))

    assert schedule.duration == 7
    assert schedule.executor_count == 1
    assert lanes_of(schedule) == [[("x", 0, 7)]]


def test_names_order_short_names_first():
    """При одинаковом начале исполнители достаются в порядке a, b, ..., z, aa"""
    schedule = ScheduleBuilder().build(make_graph({"aa": 1, "b": 1, "a": 1}, []))

    assert [lane[0][0] for lane in lanes_of(schedule)] == ["a", "b", "aa"]


def test_arc_attributes_do_not_change_matrix():
    """Атрибут дуги weight=0 не убирает дугу: b всё равно ждёт a"""
    graph = make_graph({"a": 2, "b": 1}, [])
    graph.add_edge("a", "b", weight=0)

    schedule = ScheduleBuilder().build(graph)

    assert work_items(schedule)["b"] == (2, 3)
    assert schedule.executor_count == 1


# ---------- ошибки ----------


@pytest.mark.parametrize(
    "arcs",
    [
        [("a", "b"), ("b", "c"), ("c", "a")],
        [("a", "a")],
        [("a", "b"), ("c", "d"), ("d", "c")],
    ],
    ids=["цикл из трёх", "петля", "цикл во втором компоненте"],
)
def test_cycle_raises_exact_message(arcs):
    """При цикле расписания нет, текст исключения задан условием"""
    graph = make_graph({name: 1 for name in "abcd"}, arcs)

    with pytest.raises(ValueError) as error:
        ScheduleBuilder().build(graph)

    assert str(error.value) == "В орграфе есть цикл, расписания нет."
    assert str(error.value) == CYCLE_MESSAGE


def test_empty_graph_raises():
    """Без работ строить нечего"""
    with pytest.raises(ValueError, match=EMPTY_MESSAGE):
        ScheduleBuilder().build(nx.DiGraph())


# ---------- связь с оболочкой ----------


def test_builder_fits_shell():
    """Класс создаётся без аргументов, оболочка находит его по имени команды"""
    loaded = ImplementationImporter().load(SchedulingModel.critical_path, Role.strategy, "Lovelace")

    assert isinstance(loaded, ScheduleBuilderBase)
    assert isinstance(ScheduleBuilder().build(make_graph({"a": 1}, [])), AbstractSchedule)


# ---------- свойства расписания на случайных графах ----------


def random_dag(rng: random.Random) -> nx.DiGraph:
    """Случайный ациклический граф: дуги идут только вперёд по перемешанному порядку"""
    count = rng.randint(1, 30)
    names = [chr(ord("a") + i % 26) * (i // 26 + 1) for i in range(count)]
    rng.shuffle(names)
    graph = make_graph({name: rng.randint(1, 20) for name in names}, [])
    for later in range(count):
        for earlier in range(later):
            if rng.random() < 0.15:
                graph.add_edge(names[earlier], names[later])
    return graph


def critical_path_length(graph: nx.DiGraph) -> float:
    """Длина критического пути, посчитанная независимо от стратегии (перебором с памятью)"""
    longest: dict[str, float] = {}

    def ending_at(name: str) -> float:
        if name not in longest:
            before = [ending_at(p) for p in graph.predecessors(name)]
            longest[name] = max(before, default=0) + graph.nodes[name]["duration"]
        return longest[name]

    return max(ending_at(name) for name in graph.nodes)


@pytest.mark.parametrize("seed", range(40))
def test_schedule_properties_on_random_graphs(seed):
    """Требования условия на случайных графах.

    Каждая работа выполнена один раз со своей длительностью. Работа начинается
    ровно в момент окончания последнего предшественника (готовую не откладывают).
    На ленте ничего не пересекается, лента от 0 до конца без дыр. Исполнителей
    столько, сколько работ идёт одновременно. Длина равна критическому пути.
    """
    graph = random_dag(random.Random(seed))

    schedule = ScheduleBuilder().build(graph)
    works = work_items(schedule)

    assert sorted(works) == sorted(graph.nodes)
    for name, (start, finish) in works.items():
        assert finish - start == graph.nodes[name]["duration"]
        expected_start = max((works[p][1] for p in graph.predecessors(name)), default=0)
        assert start == expected_start

    for lane in lanes_of(schedule):
        moment = 0
        for _, start, duration in lane:
            assert start == moment
            moment = start + duration
        assert moment == schedule.duration

    busiest = max(sum(1 for s, f in works.values() if s <= t < f) for t, _ in works.values())
    assert schedule.executor_count == busiest
    assert schedule.duration == critical_path_length(graph)


@pytest.mark.parametrize("seed", range(20))
def test_demukron_puts_every_arc_forward(seed):
    """В порядке Демукрона начало любой дуги стоит раньше её конца"""
    graph = random_dag(random.Random(seed))
    names = list(graph.nodes)
    matrix = nx.to_numpy_array(graph, nodelist=names, weight=None, dtype=int).tolist()

    order = demukron(matrix)
    position = {vertex: index for index, vertex in enumerate(order)}

    assert sorted(order) == list(range(len(names)))
    for u, v in graph.edges:
        assert position[names.index(u)] < position[names.index(v)]
