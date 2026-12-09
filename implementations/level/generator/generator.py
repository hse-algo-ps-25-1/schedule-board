"""Случайные графы работ для уровневой стратегии (вариант 1)."""

import math
import random
from io import BytesIO

import networkx as nx
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.domain.roles import GraphGenerator as GraphGeneratorBase

_COLORS = (
    "#89B4E2",
    "#F2B880",
    "#93C9A1",
    "#D6A1C4",
    "#B6A8DE",
    "#E2CE82",
    "#8ACBC9",
    "#E99999",
    "#B9C784",
    "#C6B3A1",
)


def _job_name(index: int) -> str:
    """Имя работы по номеру вершины: a, b, …, z, aa, …"""
    letters = []
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        letters.append(chr(ord("a") + remainder))
    return "".join(reversed(letters))


def _partition(vertex_count: int, component_count: int, minimum_size: int) -> list[list[int]]:
    """Делит вершины на непустые группы; одна группа имеет нужный минимальный размер."""
    vertices = list(range(vertex_count))
    random.shuffle(vertices)
    cuts = [0, *sorted(random.sample(range(1, vertex_count), component_count - 1)), vertex_count]
    components = [vertices[left:right] for left, right in zip(cuts, cuts[1:])]

    largest_size = max(map(len, components))
    if largest_size < minimum_size:
        target = random.choice([group for group in components if len(group) == largest_size])
        while len(target) < minimum_size:
            donors = [group for group in components if group is not target and len(group) > 1]
            donor = random.choice(donors)
            target.append(donor.pop())
    return components


def _forest(vertex_count: int, components: list[list[int]]) -> list[list[int]]:
    """Строит деревья слоями: каждая новая вершина указывает на предыдущий слой."""
    matrix = [[0] * vertex_count for _ in range(vertex_count)]
    for vertices in components:
        previous_level = [vertices[0]]
        offset = 1
        while offset < len(vertices):
            width = random.randint(1, len(vertices) - offset)
            level = vertices[offset : offset + width]
            for vertex in level:
                parent = random.choice(previous_level)
                matrix[vertex][parent] = 1
            previous_level = level
            offset += width
    return matrix


def _add_cycle(matrix: list[list[int]], vertices: list[int]) -> list[tuple[int, int]]:
    """Добавляет случайный цикл длины >= 3, если размер компоненты это позволяет."""
    length = random.randint(min(3, len(vertices)), len(vertices))
    cycle = random.sample(vertices, length)
    edges = list(zip(cycle, cycle[1:] + cycle[:1]))
    for source, target in edges:
        matrix[source][target] = 1
    return edges


def _add_violation(matrix: list[list[int]], vertices: list[int]) -> list[tuple[int, int]]:
    """Добавляет вторую исходящую дугу, сохраняя порядок построения и ацикличность."""
    candidates = [
        (source, target)
        for index, source in enumerate(vertices)
        for target in vertices[:index]
        if index >= 2 and matrix[source][target] == 0
    ]
    source, target = random.choice(candidates)
    matrix[source][target] = 1
    return [(source, target)]


def _tree_layout(
    tree: list[list[int]], vertices: list[int]
) -> tuple[dict[int, tuple[float, float]], float, float]:
    """Размещает листья слева направо, а их родителей — под серединой поддеревьев."""
    children = {vertex: [] for vertex in vertices}
    for source in vertices:
        for target in vertices:
            if tree[source][target]:
                children[target].append(source)

    positions = {}
    leaf_count = 0

    def place(vertex: int, depth: int) -> float:
        nonlocal leaf_count
        if children[vertex]:
            child_positions = [place(child, depth + 1) for child in children[vertex]]
            x = (child_positions[0] + child_positions[-1]) / 2
        else:
            x = float(leaf_count)
            leaf_count += 1
        positions[vertex] = (x, float(depth))
        return x

    place(vertices[0], 0)
    width = max(3.0, leaf_count + 1.0)
    height = max(y for _, y in positions.values()) + 2.0
    padding = (width - leaf_count + 1) / 2
    positions = {vertex: (x + padding, y + 1) for vertex, (x, y) in positions.items()}
    return positions, width, height


def _image(
    graph: nx.DiGraph,
    tree: list[list[int]],
    components: list[list[int]],
    highlighted: list[tuple[int, int]],
) -> bytes:
    """Рисует все дуги итогового графа, размещая компоненты отдельно по исходному лесу."""
    layouts = [_tree_layout(tree, vertices) for vertices in components]
    target_width = max(
        max(width for _, width, _ in layouts),
        math.sqrt(sum((width + 1) * (height + 1) for _, width, height in layouts)) * 1.3,
    )
    positions = {}
    captions = []
    left = bottom = row_height = total_width = 0.0
    for index, (local_positions, width, height) in enumerate(layouts):
        if left and left + width > target_width:
            left = 0.0
            bottom += row_height + 1.0
            row_height = 0.0
        for vertex, (x, y) in local_positions.items():
            positions[_job_name(vertex)] = (left + x, bottom + y)
        captions.append((left + width / 2, bottom + 0.1, index + 1))
        total_width = max(total_width, left + width)
        row_height = max(row_height, height)
        left += width + 1.0
    total_height = bottom + row_height

    figure = Figure(
        figsize=(max(7, min(30, total_width * 0.68)), max(4.5, min(28, total_height * 0.68)))
    )
    FigureCanvasAgg(figure)
    axes = figure.subplots()
    node_size = 900 if len(graph) <= 24 else 650
    font_size = 12 if len(graph) <= 24 else 10
    special_edges = {(_job_name(source), _job_name(target)) for source, target in highlighted}
    ordinary_edges = [edge for edge in graph.edges if edge not in special_edges]

    nx.draw_networkx_nodes(
        graph,
        positions,
        ax=axes,
        node_color=[graph.nodes[node]["color"] for node in graph],
        edgecolors="#263442",
        linewidths=1.1,
        node_size=node_size,
    )
    nx.draw_networkx_labels(graph, positions, ax=axes, font_size=font_size, font_color="#17212B")
    nx.draw_networkx_edges(
        graph,
        positions,
        ax=axes,
        edgelist=ordinary_edges,
        node_size=node_size,
        arrows=True,
        arrowstyle="-|>",
        arrowsize=17,
        edge_color="#697786",
        width=1.3,
    )
    for edge in sorted(special_edges):
        distance = math.dist(positions[edge[0]], positions[edge[1]])
        curvature = min(0.65, 1.2 / max(1.0, distance))
        arrows = nx.draw_networkx_edges(
            graph,
            positions,
            ax=axes,
            edgelist=[edge],
            node_size=node_size,
            arrows=True,
            arrowstyle="-|>",
            arrowsize=19,
            edge_color="#B52D3C",
            width=1.9,
            connectionstyle=f"arc3,rad={curvature}",
        )
        for arrow in arrows:
            # Длинная обратная дуга или петля может выходить за область исходного дерева.
            # tight-bbox включает всю стрелку в PNG, если её не обрезать границами осей.
            arrow.set_clip_on(False)
    for x, y, number in captions:
        axes.text(x, y, f"Компонента {number}", ha="center", fontsize=10, color="#526170")
    axes.set_title("Граф работ · Algorithmica", fontsize=15, pad=18)
    note = "Дуги направлены от предшественника к следующей работе. Длительности равны 1."
    if highlighted:
        note += "\nКрасным выделены дуги запрошенного цикла или нарушения структуры."
    axes.text(0.5, -0.035, note, transform=axes.transAxes, ha="center", va="top", fontsize=9)
    axes.set_xlim(-0.2, total_width + 0.2)
    axes.set_ylim(-0.2, total_height + 0.6)
    axes.set_axis_off()
    with BytesIO() as buffer:
        figure.savefig(buffer, format="png", bbox_inches="tight", dpi=120)
        return buffer.getvalue()


class GraphGenerator(GraphGeneratorBase):
    """Генератор уровневой стратегии с собственным алгоритмом построения графа."""

    def generate(self, parameters: LevelGenerationParameters) -> GeneratedGraph:
        """Возвращает точные n вершин, k слабых компонент и PNG с теми же дугами.

        Диапазоны числовых параметров уже проверены оболочкой. Невозможное
        ациклическое нарушение при n - k < 2 объясняется через ValueError.
        Запрошенный цикл сам является нарушением структуры при любом значении
        has_structure_violation. Для n = k необходима петля, для n = k + 1 —
        цикл из двух вершин; во всех остальных случаях цикл имеет длину >= 3.
        """
        vertex_count = parameters.vertex_count
        component_count = parameters.component_count
        if (
            parameters.has_structure_violation
            and not parameters.has_cycle
            and vertex_count - component_count < 2
        ):
            raise ValueError(
                "Нарушение структуры без цикла невозможно: для него нужна компонента "
                "хотя бы из трёх вершин. Число вершин должно быть не меньше числа компонент + 2."
            )

        minimum_size = 1
        if parameters.has_cycle or parameters.has_structure_violation:
            minimum_size = min(3, vertex_count - component_count + 1)
        components = _partition(vertex_count, component_count, minimum_size)
        matrix = _forest(vertex_count, components)
        tree = [row[:] for row in matrix]
        highlighted = []
        if parameters.has_cycle or parameters.has_structure_violation:
            eligible = [vertices for vertices in components if len(vertices) >= minimum_size]
            vertices = random.choice(eligible)
            if parameters.has_cycle:
                highlighted = _add_cycle(matrix, vertices)
            else:
                highlighted = _add_violation(matrix, vertices)

        graph = nx.DiGraph()
        colors = random.sample(_COLORS, component_count)
        for vertices, color in zip(components, colors):
            for vertex in vertices:
                graph.add_node(_job_name(vertex), color=color, duration=1)
        for source, row in enumerate(matrix):
            for target, connected in enumerate(row):
                if connected:
                    graph.add_edge(_job_name(source), _job_name(target))
        return GeneratedGraph(graph, _image(graph, tree, components, highlighted))
