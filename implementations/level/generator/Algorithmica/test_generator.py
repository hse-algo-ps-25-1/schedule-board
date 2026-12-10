"""Проверки генератора Algorithmica по свойствам полученного графа.

Обходы в тестах реализованы независимо от генератора. Готовые алгоритмы
NetworkX не используются даже для проверки результата.
"""

import random
import re
from collections import deque
from io import BytesIO

import matplotlib.pyplot as plt
import networkx as nx
import pytest
from matplotlib.colors import to_rgba
from matplotlib.patches import FancyArrowPatch
from PIL import Image

from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from . import generator as generator_module
from .generator import GraphGenerator

_IMAGE_STUB = b"image supplied by the test stub"
_SIZES = [
    (1, 1),  # Минимум: одна вершина, цикл возможен только петлёй.
    (2, 1),  # Цикл из двух вершин; ациклическое нарушение ещё невозможно.
    (3, 1),  # Минимальный размер для цикла из трёх вершин и нарушения без цикла.
    (6, 2),  # Обычный небольшой граф из нескольких компонент.
    (10, 10),  # Максимум компонент, все вершины изолированы.
    (11, 10),  # Максимум компонент и одна дополнительная вершина.
    (12, 10),  # Граница возможности ациклического нарушения при десяти компонентах.
    (20, 4),  # Обычный граф среднего размера.
    (50, 1),  # Максимум вершин в одной компоненте.
    (50, 10),  # Одновременно максимумы вершин и компонент.
]
_FLAGS = [(False, False), (False, True), (True, False), (True, True)]


@pytest.fixture(autouse=True)
def preserve_random_state():
    """Фиксированные seed тестов не меняют состояние random у остальных тестов."""
    state = random.getstate()
    yield
    random.setstate(state)


@pytest.fixture
def fast_generator(monkeypatch):
    """Проверки структуры не тратят время на отрисовку; PNG проверяется отдельно."""
    monkeypatch.setattr(generator_module, "_image", lambda *_args, **_kwargs: _IMAGE_STUB)
    return GraphGenerator()


def _parameters(n, k, has_cycle=False, has_structure_violation=False):
    return LevelGenerationParameters(
        vertex_count=n,
        component_count=k,
        has_cycle=has_cycle,
        has_structure_violation=has_structure_violation,
    )


def _adjacency(graph):
    """Строит свою матрицу только по вершинам и дугам возвращённого графа."""
    names = list(graph.nodes)
    indices = {name: index for index, name in enumerate(names)}
    matrix = [[False] * len(names) for _ in names]
    for source, target in graph.edges:
        matrix[indices[source]][indices[target]] = True
    return names, matrix


def _weak_components(matrix):
    """BFS по дугам без учёта направления, включая изолированные вершины."""
    unseen = set(range(len(matrix)))
    components = []
    while unseen:
        start = min(unseen)
        unseen.remove(start)
        queue = deque([start])
        component = [start]
        while queue:
            vertex = queue.popleft()
            for other in range(len(matrix)):
                if other in unseen and (matrix[vertex][other] or matrix[other][vertex]):
                    unseen.remove(other)
                    queue.append(other)
                    component.append(other)
        components.append(component)
    return components


def _has_cycle(matrix):
    """Последовательно удаляет источники; оставшиеся вершины означают цикл."""
    size = len(matrix)
    incoming = [sum(matrix[source][target] for source in range(size)) for target in range(size)]
    queue = deque(vertex for vertex in range(size) if incoming[vertex] == 0)
    removed = 0
    while queue:
        vertex = queue.popleft()
        removed += 1
        for target, edge in enumerate(matrix[vertex]):
            if edge:
                incoming[target] -= 1
                if incoming[target] == 0:
                    queue.append(target)
    return removed != size


def _has_cycle_of_at_least_three(matrix):
    """Ищет цикл, в котором участвуют хотя бы три разные вершины.

    Для каждой дуги a -> b ищется путь b -> ... -> a без прямой дуги b -> a.
    Поиск с множеством посещённых вершин восстанавливает только простые пути.
    """
    successors = [[target for target, edge in enumerate(row) if edge] for row in matrix]
    for start, targets in enumerate(successors):
        for second in targets:
            if second == start:
                continue
            visited = {second}
            queue = deque([second])
            while queue:
                current = queue.popleft()
                for target in successors[current]:
                    if current == second and target == start:
                        continue
                    if target == start:
                        return True
                    if target not in visited:
                        visited.add(target)
                        queue.append(target)
    return False


def _is_reverse_forest(matrix, components):
    """У каждой компоненты одно дерево, один сток и дуги направлены к стоку."""
    if _has_cycle(matrix):
        return False
    outgoing = [sum(row) for row in matrix]
    if any(degree > 1 for degree in outgoing):
        return False
    for component in components:
        edge_count = sum(matrix[source][target] for source in component for target in component)
        if edge_count != len(component) - 1:
            return False
        if sum(outgoing[vertex] == 0 for vertex in component) != 1:
            return False
    return True


def _assert_common_contract(result, n, k):
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert not result.graph.is_multigraph()
    assert isinstance(result.image, bytes)
    names, matrix = _adjacency(result.graph)
    assert len(names) == n
    assert len(set(names)) == n
    assert all(isinstance(name, str) and re.fullmatch(r"[A-Za-z]+", name) for name in names)
    assert all(
        attributes.get("duration", 1) == 1 for _, attributes in result.graph.nodes(data=True)
    )

    components = _weak_components(matrix)
    assert len(components) == k
    component_colors = []
    for component in components:
        colors = []
        for vertex in component:
            color = result.graph.nodes[names[vertex]].get("color")
            assert isinstance(color, str), "У вершины должен быть строковый атрибут color."
            colors.append(to_rgba(color))
        assert len(set(colors)) == 1, "Все вершины одной компоненты должны иметь один цвет."
        component_colors.append(colors[0])
    assert len(set(component_colors)) == k, "Разным компонентам нужны разные цвета."
    return matrix, components


@pytest.mark.parametrize("n,k", _SIZES)
@pytest.mark.parametrize("has_cycle,has_structure_violation", _FLAGS)
def test_typical_and_boundary_sizes_and_flags(
    fast_generator, n, k, has_cycle, has_structure_violation
):
    """Типичные и граничные размеры во всех четырёх режимах генерации."""
    random.seed(2026)
    parameters = _parameters(n, k, has_cycle, has_structure_violation)
    original_parameters = parameters.model_dump()

    if not has_cycle and has_structure_violation and n - k < 2:
        with pytest.raises(ValueError) as error:
            fast_generator.generate(parameters)
        message = str(error.value).lower()
        assert re.search(r"[а-яё]", message), (
            "Причина невозможности должна быть объяснена по-русски."
        )
        assert "наруш" in message and ("вершин" in message or "компонент" in message)
        assert parameters.model_dump() == original_parameters
        return

    result = fast_generator.generate(parameters)
    assert result.image == _IMAGE_STUB
    matrix, components = _assert_common_contract(result, n, k)
    assert parameters.model_dump() == original_parameters
    assert _has_cycle(matrix) is has_cycle

    if has_cycle:
        assert not _is_reverse_forest(matrix, components)
        if n == k:
            assert any(matrix[vertex][vertex] for vertex in range(n))
        elif n == k + 1:
            assert any(matrix[a][b] and matrix[b][a] for a in range(n) for b in range(a + 1, n))
            assert not any(matrix[vertex][vertex] for vertex in range(n))
        else:
            assert _has_cycle_of_at_least_three(matrix)
            assert not any(matrix[vertex][vertex] for vertex in range(n))
    else:
        assert _is_reverse_forest(matrix, components) is not has_structure_violation


@pytest.mark.parametrize("n", [1, 26, 27, 50])
def test_job_names_remain_unique_at_alphabet_boundaries(fast_generator, n):
    random.seed(41)
    result = fast_generator.generate(_parameters(n, 1))
    _assert_common_contract(result, n, 1)


def _forest_shape(matrix):
    """Каноническая форма деревьев, не зависящая от имён и порядка вершин."""

    def subtree(vertex):
        children = [source for source in range(len(matrix)) if matrix[source][vertex]]
        return "(" + "".join(sorted(subtree(child) for child in children)) + ")"

    roots = [vertex for vertex, row in enumerate(matrix) if not any(row)]
    return tuple(sorted(subtree(root) for root in roots))


def test_randomization_changes_tree_shape_not_only_job_names(fast_generator):
    shapes = set()
    has_branch = False
    has_path_of_two_edges = False
    for seed in range(8):
        random.seed(seed)
        result = fast_generator.generate(_parameters(16, 1))
        _, matrix = _adjacency(result.graph)
        shapes.add(_forest_shape(matrix))
        has_branch |= any(sum(row[column] for row in matrix) > 1 for column in range(16))
        has_path_of_two_edges |= any(
            matrix[a][b] and any(matrix[b]) for a in range(16) for b in range(16)
        )
    assert len(shapes) > 1, "Перестановки имён одного и того же дерева недостаточно."
    assert has_branch, "Генератор не должен всегда строить только цепочки."
    assert has_path_of_two_edges, "Генератор не должен всегда строить только звёзды."


@pytest.mark.parametrize("has_cycle,has_structure_violation", _FLAGS)
def test_randomization_changes_components_and_degree_profiles(
    fast_generator, has_cycle, has_structure_violation
):
    partitions = set()
    profiles = set()
    for seed in range(8):
        random.seed(seed)
        result = fast_generator.generate(_parameters(24, 5, has_cycle, has_structure_violation))
        _, matrix = _adjacency(result.graph)
        components = _weak_components(matrix)
        partitions.add(tuple(sorted(map(len, components))))
        profiles.add(
            tuple(
                sorted(
                    (sum(matrix[source][vertex] for source in range(24)), sum(matrix[vertex]))
                    for vertex in range(24)
                )
            )
        )
    assert len(partitions) > 1, "Размеры компонент тоже должны варьироваться."
    assert len(profiles) > 1, "Должна изменяться структура, а не только подписи или цвета."


def test_consecutive_calls_do_not_mutate_previous_graph(fast_generator):
    random.seed(15)
    first = fast_generator.generate(_parameters(20, 3))
    first_nodes = {name: dict(attributes) for name, attributes in first.graph.nodes(data=True)}
    first_edges = set(first.graph.edges)

    second = fast_generator.generate(_parameters(8, 2, True, True))

    assert first.graph is not second.graph
    assert dict(first.graph.nodes(data=True)) == first_nodes
    assert set(first.graph.edges) == first_edges
    _assert_common_contract(second, 8, 2)


@pytest.mark.parametrize(
    "n,k,has_cycle,has_structure_violation",
    [
        (1, 1, False, False),
        (1, 1, True, False),
        (2, 1, True, True),
        (3, 1, False, True),
        (50, 10, False, False),
        (50, 10, False, True),
        (50, 1, True, True),
    ],
)
def test_real_png_is_decodable_and_figures_are_closed(n, k, has_cycle, has_structure_violation):
    """Реальная отрисовка: минимум, максимумы, петля, двуцикл и нарушение."""
    random.seed(2026)
    figures_before = set(plt.get_fignums())
    result = GraphGenerator().generate(_parameters(n, k, has_cycle, has_structure_violation))
    _assert_common_contract(result, n, k)
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(BytesIO(result.image)) as image:
        assert image.format == "PNG"
        image.load()
        assert image.width > 0 and image.height > 0
        assert any(low < high for low, high in image.convert("RGB").getextrema())
    assert set(plt.get_fignums()) == figures_before, "После сохранения рисунок нужно закрыть."


def test_long_cycle_arrows_are_not_clipped_in_a_narrow_component(monkeypatch):
    """Длинная цепь и обратные дуги должны целиком попадать в сохранённый PNG."""
    tree = [[0] * 50 for _ in range(50)]
    graph = nx.DiGraph()
    names = [generator_module._job_name(vertex) for vertex in range(50)]
    for vertex, name in enumerate(names):
        graph.add_node(name, color="#89B4E2" if vertex < 49 else "#F2B880", duration=1)
    for vertex in range(1, 49):
        tree[vertex][vertex - 1] = 1
        graph.add_edge(names[vertex], names[vertex - 1])
    highlighted = [(0, 25), (25, 48), (48, 0)]
    graph.add_edges_from((names[source], names[target]) for source, target in highlighted)

    figures = []
    original_savefig = generator_module.Figure.savefig

    def save_and_capture(figure, *args, **kwargs):
        figures.append(figure)
        return original_savefig(figure, *args, **kwargs)

    monkeypatch.setattr(generator_module.Figure, "savefig", save_and_capture)
    image = generator_module._image(graph, tree, [list(range(49)), [49]], highlighted)
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(figures) == 1

    figure = figures[0]
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    # У Figure tight-bbox измеряется в дюймах, а у стрелок — в пикселях.
    figure_bbox = figure.get_tightbbox(renderer).transformed(figure.dpi_scale_trans)
    arrows = [
        patch
        for axes in figure.axes
        for patch in axes.patches
        if isinstance(patch, FancyArrowPatch)
    ]
    assert len(arrows) == len(graph.edges)

    def assert_contains(outer, inner):
        assert outer is not None, "Стрелка полностью обрезана."
        tolerance = 1.0
        assert outer.x0 <= inner.x0 + tolerance
        assert outer.y0 <= inner.y0 + tolerance
        assert outer.x1 >= inner.x1 - tolerance
        assert outer.y1 >= inner.y1 - tolerance

    for arrow in arrows:
        full_bbox = arrow.get_window_extent(renderer)
        assert_contains(arrow.get_tightbbox(renderer), full_bbox)
        assert_contains(figure_bbox, full_bbox)
