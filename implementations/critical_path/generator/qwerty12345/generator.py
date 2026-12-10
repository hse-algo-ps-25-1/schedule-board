"""Генератор орграфа для метода критического пути."""

import math
from collections import deque
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.domain.roles import GraphGenerator as GraphGeneratorBase

_COLORS = (
    "#a8c4dd",
    "#a8d8e4",
    "#a8e0cc",
    "#d3e3a8",
    "#e6dc9e",
    "#fad0a0",
    "#e8b0ae",
    "#eac0d8",
    "#c9b6dd",
    "#b4bce4",
)


def _job_name(index: int) -> str:
    """Имя работы по номеру вершины: a, b, …, z, aa, …"""
    letters = []
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        letters.append(chr(ord("a") + remainder))
    return "".join(reversed(letters))


def _component_groups(vertex_count: int, component_count: int) -> list[list[int]]:
    """Делит вершины на компоненты: по одной вершине, остаток по кругу."""
    sizes = [1] * component_count
    for index in range(vertex_count - component_count):
        sizes[index % component_count] += 1
    groups = []
    start = 0
    for size in sizes:
        groups.append(list(range(start, start + size)))
        start += size
    return groups


def _adjacency_matrix(vertex_count: int, edges: list[tuple[int, int]]) -> list[list[int]]:
    """Строит матрицу смежности по списку дуг."""
    matrix = [[0] * vertex_count for _ in range(vertex_count)]
    for source, target in edges:
        matrix[source][target] = 1
    return matrix


def _weak_components(matrix: list[list[int]]) -> list[list[int]]:
    """Компоненты слабой связности обходом в ширину по матрице."""
    count = len(matrix)
    seen = [False] * count
    components = []
    for start in range(count):
        if seen[start]:
            continue
        seen[start] = True
        queue = deque([start])
        component = []
        while queue:
            vertex = queue.popleft()
            component.append(vertex)
            for other in range(count):
                if seen[other]:
                    continue
                if matrix[vertex][other] or matrix[other][vertex]:
                    seen[other] = True
                    queue.append(other)
        components.append(component)
    return components


def _kahn_order(matrix: list[list[int]]) -> list[int]:
    """Топологический порядок алгоритмом Кана."""
    count = len(matrix)
    indegree = [0] * count
    for source in range(count):
        for target in range(count):
            if matrix[source][target]:
                indegree[target] += 1
    queue = deque(vertex for vertex in range(count) if indegree[vertex] == 0)
    order = []
    while queue:
        vertex = queue.popleft()
        order.append(vertex)
        for target in range(count):
            if matrix[vertex][target]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    queue.append(target)
    return order


def _edges(groups: list[list[int]], has_cycle: bool) -> list[tuple[int, int]]:
    """Дуги: цепь и хорды в каждой компоненте, обратная дуга для цикла."""
    edges = []
    for group in groups:
        for left, right in zip(group, group[1:]):
            edges.append((left, right))
        for index in range(len(group) - 2):
            edges.append((group[index], group[index + 2]))
    if has_cycle:
        group = next((item for item in groups if len(item) >= 2), groups[0])
        edges.append((group[-1], group[0]))
    return edges


def _colors(components: list[list[int]]) -> list[str]:
    """Цвет компоненты: один на все её вершины, разные у разных компонент."""
    colors = [""] * sum(len(component) for component in components)
    for index, component in enumerate(components):
        color = _COLORS[index]
        for vertex in component:
            colors[vertex] = color
    return colors


def _durations(vertex_count: int, minimum: int, maximum: int) -> list[int]:
    """Длительности в переданных границах."""
    span = maximum - minimum + 1
    return [minimum + (index * 7) % span for index in range(vertex_count)]


def _layout(components: list[list[int]], names: list[str]) -> dict[str, tuple[float, float]]:
    """Раскладка: каждая компонента — окружность в своей ячейке."""
    positions = {}
    columns = min(5, len(components)) or 1
    cell = 4.0
    for index, component in enumerate(components):
        row, column = divmod(index, columns)
        center_x = column * cell
        center_y = -row * cell
        if len(component) == 1:
            positions[names[component[0]]] = (center_x, center_y)
            continue
        radius = 0.7 + 0.04 * len(component)
        for order, vertex in enumerate(component):
            angle = 2 * math.pi * order / len(component)
            positions[names[vertex]] = (
                center_x + radius * math.cos(angle),
                center_y + radius * math.sin(angle),
            )
    return positions


def _labels(graph: nx.DiGraph) -> dict[str, str]:
    """Метки вершин: имя работы и её длительность на следующей строке."""
    return {name: f"{name}\n{graph.nodes[name]['duration']}" for name in graph}


def _image(
    graph: nx.DiGraph,
    components: list[list[int]],
    names: list[str],
) -> bytes:
    """Рисует граф с подписями длительностей и возвращает байты PNG."""
    count = graph.number_of_nodes()
    side = 8 if count <= 12 else 11 if count <= 24 else 14
    figure, axes = plt.subplots(figsize=(side, side))
    if count:
        colors = [graph.nodes[node]["color"] for node in graph]
        nx.draw_networkx(
            graph,
            _layout(components, names),
            labels=_labels(graph),
            ax=axes,
            node_color=colors,
            edgecolors="#1d1a16",
            node_size=1800 if count <= 12 else 1100 if count <= 24 else 700,
            font_size=14 if count <= 12 else 12,
        )
    axes.set_axis_off()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight", dpi=120)
    plt.close(figure)
    return buffer.getvalue()


class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для задачи на метод критического пути"""

    def generate(self, parameters: CriticalPathGenerationParameters) -> GeneratedGraph:
        """Возвращает орграф работ и его изображение в формате PNG.

        В ``parameters`` приходят поля этой задачи. ``vertex_count`` — целое число
        вершин от 1 до 50. ``component_count`` — целое число компонентов связности
        от 1 до 10 и не больше числа вершин. ``has_cycle`` — признак цикла.
        ``min_duration`` и ``max_duration`` — целые границы длительности работы
        от 1 до 20, минимум не превосходит максимум. Имя вершины — одна латинская
        буква или последовательность латинских букв; имена одного графа различны.
        Длительность каждой работы записывается в атрибут вершины ``duration``.
        """
        names = [_job_name(index) for index in range(parameters.vertex_count)]
        groups = _component_groups(parameters.vertex_count, parameters.component_count)
        edges = _edges(groups, parameters.has_cycle)
        matrix = _adjacency_matrix(parameters.vertex_count, edges)
        components = _weak_components(matrix)
        order = _kahn_order(matrix)
        if len(order) == parameters.vertex_count:
            if parameters.has_cycle:
                raise RuntimeError("Цикл не построен.")
        elif not parameters.has_cycle:
            raise RuntimeError("В графе появился цикл.")

        colors = _colors(components)
        durations = _durations(
            parameters.vertex_count,
            parameters.min_duration,
            parameters.max_duration,
        )
        graph = nx.DiGraph()
        for vertex, name in enumerate(names):
            graph.add_node(name, color=colors[vertex], duration=durations[vertex])
        for source in range(parameters.vertex_count):
            for target in range(parameters.vertex_count):
                if matrix[source][target]:
                    graph.add_edge(names[source], names[target])

        if parameters.has_cycle:
            nx.find_cycle(graph)
        elif not nx.is_directed_acyclic_graph(graph):
            raise RuntimeError("В графе появился цикл.")
        return GeneratedGraph(graph, _image(graph, components, names))
