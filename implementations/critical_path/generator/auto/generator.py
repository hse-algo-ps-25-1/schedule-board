from io import BytesIO

import random
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.domain.roles import GraphGenerator as GraphGeneratorBase


def _job_name(index: int) -> str:
    """Имя работы по номеру вершины: a, b, …, z, aa, …"""
    letters = []
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        letters.append(chr(ord("a") + remainder))
    return "".join(reversed(letters))


def _image(graph: nx.DiGraph) -> bytes:
    """Рисует переданный граф и возвращает байты PNG"""
    count = graph.number_of_nodes()
    side = 8 if count <= 12 else 11 if count <= 24 else 14
    figure, axes = plt.subplots(figsize=(side, side))
    if count:
        colors = [graph.nodes[node]["color"] for node in graph]
        nx.draw_networkx(
            graph,
            nx.circular_layout(graph),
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
        """Возвращает граф и его изображение в формате PNG.

        В ``parameters`` приходят поля этой задачи. ``vertex_count`` — целое число
        вершин от 1 до 50. ``component_count`` — целое число компонентов связности
        от 1 до 10 и не больше числа вершин. ``has_cycle`` — признак цикла.
        ``min_duration`` и ``max_duration`` — целые границы длительности работы
        от 1 до 20, минимум не превосходит максимум. Имя вершины — одна латинская
        буква или последовательность латинских букв; имена одного графа различны.
        Длительность каждой работы генератор записывает в атрибут вершины
        ``duration``. Значение лежит внутри переданных границ.
        """

        graph = nx.DiGraph()

        for index in range(parameters.vertex_count):
            graph.add_node(
                _job_name(index),
                color="#3d6f9c",
                duration=random.randint(parameters.min_duration, parameters.max_duration),
            )

        components = self._get_components(graph, parameters.component_count)

        for component in components:
            graph.update(self._generate_edges(component))

        if parameters.has_cycle:
            edge = next(iter(graph.edges), None)

            if edge is None:
                node = next(iter(graph))
                graph.add_edge(node, node)
            else:
                source, target = edge
                graph.add_edge(target, source)
                
        return GeneratedGraph(graph, _image(graph))


    def _get_components(self, graph: nx.DiGraph, component_count: int) -> list[nx.DiGraph]:
        result = []
        graph_copy = graph.copy()

        for i in range(component_count - 1, 0, -1):
            component = nx.DiGraph()
            buffer_2 = random.randint(1, len(graph_copy) - i)

            for k in range(buffer_2):
                node = random.choice(list(graph_copy))
                component.add_node(node)
                graph_copy.remove_node(node)

            result.append(component)
        
        result.append(graph_copy)
        return result


    def _generate_edges(self, graph):
        if len(graph) == 1:
            return graph

        fronts = []
        nodes = list(graph)
        fronts_count = random.randint(2, len(graph))
        front_sizes = []
        buffer = 0

        for i in range(fronts_count, 1, -1):
            size = random.randint(1, len(nodes) - buffer - i + 1)
            front_sizes.append(size)
            buffer += size

        front_sizes.append(len(nodes) - buffer)

        for i in range(fronts_count):
            front = []

            for k in range(front_sizes[i]):
                front.append(nodes.pop(random.randint(0, len(nodes) - 1)))

            fronts.append(front)

        for index in range(1, fronts_count):
            for node in fronts[index]:
                parent = random.choice(fronts[index - 1])
                graph.add_edge(parent, node)

        common_child = random.choice(fronts[1])

        for node in fronts[0]:
            graph.add_edge(node, common_child)

        return graph
