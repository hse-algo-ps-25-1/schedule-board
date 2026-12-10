"""Генератор орграфа для метода критического пути (команда Brainstorm).

Граф состоит ровно из ``component_count`` слабо связных компонентов. Если цикл
не запрошен, граф ацикличен. Если запрошен, в одном из компонентов лежит
направленный цикл. Длительность каждой работы лежит в ``[min_duration, max_duration]``.
"""

import random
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

_EXTRA_EDGE_PROBABILITY = 0.25
_NODE_COLOR = "#3d6f9c"
_CYCLE_COLOR = "#c0392b"


def _job_name(index: int) -> str:
    """Имя работы по номеру вершины: a, b, …, z, aa, …"""
    letters = []
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        letters.append(chr(ord("a") + remainder))
    return "".join(reversed(letters))


def _component_sizes(
    vertex_count: int, component_count: int, rng: random.Random
) -> list[int]:
    """Случайное разбиение числа вершин на ``component_count`` положительных частей"""
    sizes = [1] * component_count
    for _ in range(vertex_count - component_count):
        sizes[rng.randrange(component_count)] += 1
    return sizes


def _acyclic_component(
    names: list[str], rng: random.Random, graph: nx.DiGraph
) -> list[str]:
    """Добавляет в граф слабо связный ациклический компонент и возвращает порядок вершин.

    Порядок вершин — случайный топологический порядок: все дуги идут слева направо.
    Каждая вершина, кроме первой, получает дугу от случайной предыдущей, поэтому
    компонент связен. Остальные дуги добавляются с небольшой вероятностью.
    """
    order = names[:]
    rng.shuffle(order)
    for position, name in enumerate(order):
        if position == 0:
            continue
        graph.add_edge(order[rng.randrange(position)], name)
        for earlier in order[:position]:
            if rng.random() < _EXTRA_EDGE_PROBABILITY:
                graph.add_edge(earlier, name)
    return order


def _add_cycle(graph: nx.DiGraph, order: list[str], rng: random.Random) -> None:
    """Замыкает направленный цикл по случайным вершинам компонента.

    В компоненте из одной вершины цикл — петля: иначе его не построить.
    """
    if len(order) == 1:
        graph.add_edge(order[0], order[0])
        return
    length = rng.randint(2, len(order))
    ring = rng.sample(order, length)
    for index, name in enumerate(ring):
        graph.add_edge(name, ring[(index + 1) % length])


def _cycle_edges(graph: nx.DiGraph) -> set[tuple[str, str]]:
    """Дуги, лежащие на циклах: внутри сильно связных компонент и петли"""
    edges = set()
    for members in nx.strongly_connected_components(graph):
        for source, target in graph.subgraph(members).edges:
            edges.add((source, target))
    return edges


def _layout(graph: nx.DiGraph) -> dict[str, tuple[float, float]]:
    """Положения вершин: слабые компоненты лежат в своих горизонтальных полосах.

    Ациклический компонент раскладывается по слоям топологической сортировки,
    компонент с циклом — по окружности.
    """
    positions = {}
    offset = 0.0
    for members in nx.weakly_connected_components(graph):
        part = graph.subgraph(members)
        if nx.is_directed_acyclic_graph(part):
            layers = list(nx.topological_generations(part))
            height = max(len(layer) for layer in layers)
            for x, layer in enumerate(layers):
                for row, name in enumerate(sorted(layer)):
                    positions[name] = (float(x), offset + (row - (len(layer) - 1) / 2))
            offset -= height + 1.0
        else:
            centered = nx.circular_layout(part, scale=1.5)
            for name, (x, y) in centered.items():
                positions[name] = (float(x), offset + float(y))
            offset -= 4.0
    return positions


def _image(graph: nx.DiGraph) -> bytes:
    """Рисует граф вместе с длительностями работ и возвращает байты PNG.

    Дуги цикла выделены красным.
    """
    count = graph.number_of_nodes()
    positions = _layout(graph)
    width = max(8.0, 1.5 * (max(x for x, _ in positions.values()) + 2))
    height = max(6.0, -0.9 * min(y for _, y in positions.values()) + 3)
    figure, axes = plt.subplots(figsize=(min(width, 24.0), min(height, 24.0)))
    on_cycle = _cycle_edges(graph)
    # Обычная дуга и дуга цикла рисуются раздельно: у них разный цвет
    regular = [edge for edge in graph.edges if edge not in on_cycle]
    cyclic = [edge for edge in graph.edges if edge in on_cycle]
    size = 1500 if count <= 12 else 900 if count <= 24 else 520
    labels = {name: f"{name}\n{graph.nodes[name]['duration']}" for name in graph}
    nx.draw_networkx_nodes(
        graph, positions, ax=axes, node_color=_NODE_COLOR, edgecolors="#1d1a16", node_size=size
    )
    for edges, color in ((regular, "#444444"), (cyclic, _CYCLE_COLOR)):
        nx.draw_networkx_edges(
            graph,
            positions,
            edgelist=edges,
            ax=axes,
            edge_color=color,
            node_size=size,
            arrows=True,
            arrowsize=16,
            connectionstyle="arc3,rad=0.12",
        )
    nx.draw_networkx_labels(
        graph,
        positions,
        labels=labels,
        ax=axes,
        font_size=11 if count <= 24 else 8,
        font_color="white",
    )
    axes.set_axis_off()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight", dpi=110)
    plt.close(figure)
    return buffer.getvalue()


class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для задачи на метод критического пути"""

    def __init__(self, seed: int | None = None) -> None:
        """Источник случайности. Фиксированное ``seed`` даёт повторяемый граф."""
        self._random = random.Random(seed)

    def generate(self, parameters: CriticalPathGenerationParameters) -> GeneratedGraph:
        """Возвращает граф и его изображение в формате PNG.

        Граф имеет ровно ``component_count`` слабо связных компонентов и ``vertex_count``
        вершин. Без ``has_cycle`` он ацикличен. С ``has_cycle`` содержит цикл в одном
        из компонентов: петля — только когда все компоненты из одной вершины.
        Длительность вершины записана в атрибут ``duration`` как целое число.
        """
        rng = self._random
        names = [_job_name(index) for index in range(parameters.vertex_count)]
        sizes = _component_sizes(parameters.vertex_count, parameters.component_count, rng)
        graph = nx.DiGraph()
        orders = []
        start = 0
        for size in sizes:
            members = names[start : start + size]
            start += size
            graph.add_nodes_from(members)
            orders.append(_acyclic_component(members, rng, graph))
        if parameters.has_cycle:
            roomy = [order for order in orders if len(order) > 1]
            _add_cycle(graph, rng.choice(roomy or orders), rng)
        for name in names:
            graph.nodes[name]["duration"] = rng.randint(
                parameters.min_duration, parameters.max_duration
            )
        return GeneratedGraph(graph, _image(graph))
