"""Строит орграфы единичных работ для лексикографической стратегии."""

from io import BytesIO
from itertools import pairwise
from math import ceil, cos, sin, sqrt, tau
from random import Random

import networkx as nx
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.domain.roles import GraphGenerator as GraphGeneratorBase

_COLORS = (
    "#9bd0f5",
    "#f8c08f",
    "#9bdbb3",
    "#f4a9b5",
    "#c3b0eb",
    "#d7ba9b",
    "#f2b8dc",
    "#ced3df",
    "#e3d987",
    "#8cdbd7",
)


class GraphGenerator(GraphGeneratorBase):
    """Формирует компоненты, дуги и изображение орграфа."""

    def generate(self, parameters: LexicographicGenerationParameters) -> GeneratedGraph:
        """Возвращает граф и PNG; длительность работы 1 задана моделью задачи."""
        random = Random()
        groups = _split_components(parameters, random)
        cycle_index = _select_cycle_component(groups, random) if parameters.has_cycle else None

        graph = nx.DiGraph()
        positions = []
        for index, names in enumerate(groups):
            matrix, coordinates = _build_component(
                len(names),
                cyclic=index == cycle_index,
                with_transitive_edges=parameters.has_transitive_edges,
                random=random,
            )
            graph.add_nodes_from(names, color=_COLORS[index])
            graph.add_edges_from(
                (names[source], names[target])
                for source, row in enumerate(matrix)
                for target, has_edge in enumerate(row)
                if has_edge
            )
            positions.append({name: coordinates[node] for node, name in enumerate(names)})
        return GeneratedGraph(graph, _draw(graph, positions))


def _unit_name(index: int) -> str:
    """Нумерует работы латинскими буквами: a, ..., z, aa, ..."""
    name = []
    number = index + 1
    while number:
        number, letter = divmod(number - 1, 26)
        name.append(chr(ord("a") + letter))
    return "".join(reversed(name))


def _split_components(
    parameters: LexicographicGenerationParameters, random: Random
) -> list[list[str]]:
    """Оставляет по вершине на компоненту, затем случайно распределяет остальные."""
    names = [_unit_name(index) for index in range(parameters.vertex_count)]
    random.shuffle(names)
    count = parameters.component_count
    groups = [[name] for name in names[:count]]
    remaining = names[count:]

    # Когда хватает вершин, оставляем место для цикла из трёх вершин или для короткой дуги.
    if len(remaining) >= 2 and (parameters.has_cycle or parameters.has_transitive_edges):
        random.choice(groups).extend(remaining[:2])
        remaining = remaining[2:]

    for name in remaining:
        random.choice(groups).append(name)
    return groups


def _select_cycle_component(groups: list[list[str]], random: Random) -> int:
    """Выбирает компоненту, в которой помещается цикл наибольшего нужного размера."""
    minimum_size = min(3, max(map(len, groups)))
    return random.choice(
        [index for index, names in enumerate(groups) if len(names) >= minimum_size]
    )


def _build_component(
    size: int, *, cyclic: bool, with_transitive_edges: bool, random: Random
) -> tuple[list[list[bool]], dict[int, tuple[float, float]]]:
    """Строит исходные дуги в матрице смежности, затем добавляет транзитивные."""
    matrix = [[False] * size for _ in range(size)]
    # Петля и встречная пара нужны только когда цикл из трёх вершин невозможен.
    cycle_size = random.randint(min(3, size), min(6, size)) if cyclic else 0
    for node in range(cycle_size):
        matrix[node][(node + 1) % cycle_size] = True

    # Связь с циклом проходит через одну вершину; остальные дуги идут между
    # соседними слоями. До добавления коротких дуг обходного пути нет.
    layers = [[0], *_layers(max(1, cycle_size), size, random)]
    for previous, current in pairwise(layers):
        for target in current:
            parent_count = random.randint(1, min(3, len(previous)))
            for source in random.sample(previous, parent_count):
                matrix[source][target] = True

    if with_transitive_edges and size >= 3:
        _add_transitive_edges(matrix, random)

    coordinates = {
        node: (1.7 * level, (len(nodes) - 1) / 2 - row)
        for level, nodes in enumerate(layers)
        for row, node in enumerate(nodes)
    }
    if cycle_size > 1:
        for node in range(cycle_size):
            angle = tau * node / cycle_size
            coordinates[node] = (cos(angle) - 1, sin(angle))
    return matrix, coordinates


def _layers(start: int, stop: int, random: Random) -> list[list[int]]:
    """Разбивает вершины за первой на непустые слои, не сводя их к одной цепи."""
    size = stop - start
    if not size:
        return []
    # Ограничиваем ширину слоя: на больших графах подписи не должны перекрываться.
    minimum = min(size, max(2, ceil(size / 8)))
    maximum = min(size, 7, max(2, size - 1))
    count = random.randint(minimum, maximum)
    width, remainder = divmod(size, count)
    widths = [width + 1] * remainder + [width] * (count - remainder)
    random.shuffle(widths)

    layers = []
    for layer_width in widths:
        end = start + layer_width
        layers.append(list(range(start, end)))
        start = end
    return layers


def _add_transitive_edges(matrix: list[list[bool]], random: Random) -> None:
    """Добавляет случайное число дуг, где уже есть путь между концами."""
    candidates = []
    for source, row in enumerate(matrix):
        pending = [source]
        visited = {source}
        while pending:
            vertex = pending.pop()
            for target, has_edge in enumerate(matrix[vertex]):
                if has_edge and target not in visited:
                    visited.add(target)
                    pending.append(target)
        candidates.extend(
            (source, target)
            for target in range(len(matrix))
            if target != source and target in visited and not row[target]
        )

    # При трёх вершинах есть либо три слоя, либо направленный цикл с путём в два шага.
    count = random.randint(1, min(len(candidates), max(2, len(matrix) // 3)))
    for source, target in random.sample(candidates, count):
        matrix[source][target] = True


def _draw(graph: nx.DiGraph, positions: list[dict[str, tuple[float, float]]]) -> bytes:
    """Рисует компоненты по отдельности, в тех же цветах, что и в графе."""
    columns = min(3, ceil(sqrt(len(positions))))
    rows = ceil(len(positions) / columns)
    largest_size = max(map(len, positions))
    width, height = (8.5, 6) if largest_size > 14 else (6, 3.8)
    figure = Figure(figsize=(width * columns, height * rows), layout="constrained")
    canvas = FigureCanvasAgg(figure)
    axes = list(figure.subplots(rows, columns, squeeze=False).flat)
    for axis in axes:
        axis.set_axis_off()

    for index, (axis, component_positions) in enumerate(zip(axes, positions), start=1):
        component = graph.subgraph(component_positions)
        size = len(component_positions)
        nx.draw_networkx(
            component,
            component_positions,
            ax=axis,
            node_color=[component.nodes[node]["color"] for node in component],
            edgecolors="#344657",
            edge_color="#536477",
            linewidths=1.1,
            node_size=760 if size <= 14 else 360,
            font_size=11 if size <= 14 else 9,
            arrowsize=15 if size <= 14 else 11,
            connectionstyle="arc3,rad=0.17",
        )
        axis.margins(0.20)
        axis.set_title(f"Компонента {index}", fontsize=11, color="#344657")

    with BytesIO() as buffer:
        canvas.print_png(buffer)
        return buffer.getvalue()
