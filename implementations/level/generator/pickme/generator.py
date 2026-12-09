"""Генератор pickme уровневой стратегии.

Занимает роль и выполняет алгоритм задачи. Команда уже заменила тело ``generate``.
"""

from io import BytesIO
from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.domain.roles import GraphGenerator as GraphGeneratorBase

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
matplotlib.use("Agg")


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
        components = {}
        for name in graph:
            color = graph.nodes[name]["color"]
            if color not in components:
                components[color] = []
            components[color].append(name)

        positions = {}
        largest_component = 1

        for component_number, component in enumerate(components.values()):
            largest_component = max(largest_component, len(component))
            part = graph.subgraph(component)
            layout = nx.spring_layout(
                part,
                seed=component_number + 1,
                k=2 / (len(component) ** 0.5),
                iterations=100,
            )

            for name in component:
                x = layout[name][0] + component_number * 3
                y = layout[name][1]
                positions[name] = (x, y)

        figure_width = max(8, len(components) * 3.8, largest_component * 0.55)
        figure_height = max(5, min(14, largest_component * 0.45))
        figure.set_size_inches(figure_width, figure_height)

        if count <= 8:
            node_size = 1100
            font_size = 12
        elif count <= 16:
            node_size = 650
            font_size = 10
        elif count <= 30:
            node_size = 400
            font_size = 8
        else:
            node_size = 250
            font_size = 7

        colors = [graph.nodes[name]["color"] for name in graph]
        nx.draw_networkx(
            graph,
            positions,
            ax=axes,
            node_color=colors,
            edgecolors="#1d1a16",
            node_size=node_size,
            font_size=font_size,
            arrows=True,
            arrowsize=18,
        )

    axes.set_axis_off()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight", dpi=120)
    plt.close(figure)
    return buffer.getvalue()


class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для уровневой стратегии"""

    def generate(self, parameters: LevelGenerationParameters) -> GeneratedGraph:
        """Возвращает граф и его изображение в формате PNG.
        В ``parameters`` приходят поля этой задачи. ``vertex_count`` — целое число
        вершин от 1 до 50. ``component_count`` — целое число компонентов связности
        от 1 до 10 и не больше числа вершин. ``has_cycle`` — признак цикла.
        ``has_structure_violation`` — признак нарушения структуры обратно
        ориентированного дерева. Имя вершины — латинские буквы, имена одного графа
        различны. Длительность каждой работы равна 1.
        """
        vertex_count = parameters.vertex_count
        component_count = parameters.component_count
        has_cycle = parameters.has_cycle
        has_violation = parameters.has_structure_violation

        if has_cycle and has_violation and vertex_count < component_count + 3:
            raise ValueError(
                "Для цикла и нарушения структуры нужно хотя бы четыре "
                "вершины в одном компоненте."
            )
        if (has_cycle or has_violation) and vertex_count < component_count + 2:
            raise ValueError(
                "Для цикла или нарушения структуры нужно хотя бы три "
                "вершины в одном компоненте."
            )

        names = self._make_names(vertex_count)
        components, special_component = self._split_vertices(
            names, component_count, has_cycle, has_violation
        )

        matrix = self._make_matrix(vertex_count)
        indexes = {}
        for number in range(vertex_count):
            indexes[names[number]] = number

        self._build_components(
            components,
            matrix,
            indexes,
            special_component,
            has_cycle,
            has_violation,
        )

        graph = self._make_graph(names, components, matrix)
        return GeneratedGraph(graph, _image(graph))

    def _make_names(self, vertex_count):
        names = []
        for number in range(vertex_count):
            names.append(_job_name(number))
        return names

    def _split_vertices(self, names, component_count, has_cycle, has_violation):
        import random

        shuffled_names = names.copy()
        random.shuffle(shuffled_names)

        components = []
        for number in range(component_count):
            components.append([shuffled_names[number]])

        special_component = None
        next_vertex = component_count

        if has_cycle or has_violation:
            special_component = random.randrange(component_count)
            if has_cycle and has_violation:
                extra_vertices = 3
            else:
                extra_vertices = 2

            for number in range(extra_vertices):
                components[special_component].append(shuffled_names[next_vertex])
                next_vertex += 1

        for number in range(next_vertex, len(shuffled_names)):
            component_number = random.randrange(component_count)
            components[component_number].append(shuffled_names[number])

        for component in components:
            random.shuffle(component)

        return components, special_component

    def _make_matrix(self, vertex_count):
        matrix = []
        for number in range(vertex_count):
            matrix.append([0] * vertex_count)
        return matrix

    def _add_edge(self, matrix, indexes, start, end):
        matrix[indexes[start]][indexes[end]] = 1

    def _make_cycle(self, component, matrix, indexes, has_violation):
        import random

        if has_violation:
            cycle_size = random.randint(3, len(component) - 1)
        else:
            cycle_size = random.randint(3, len(component))

        cycle_vertices = component[:cycle_size]

        for number in range(cycle_size):
            current = cycle_vertices[number]
            next_vertex = cycle_vertices[(number + 1) % cycle_size]
            self._add_edge(matrix, indexes, current, next_vertex)

        if has_violation:
            branch = component[cycle_size]
            source = random.choice(cycle_vertices)
            self._add_edge(matrix, indexes, source, branch)
            previous_level = [branch]
            remaining = component[cycle_size + 1:]
        else:
            previous_level = cycle_vertices
            remaining = component[cycle_size:]

        return previous_level, remaining

    def _make_violation(self, component, matrix, indexes):
        first = component[0]
        second = component[1]
        third = component[2]

        self._add_edge(matrix, indexes, first, second)
        self._add_edge(matrix, indexes, second, third)
        self._add_edge(matrix, indexes, first, third)

        return [third], component[3:]

    def _connect_levels(self, remaining, previous_level, matrix, indexes):
        import random

        first_level = True
        while len(remaining) > 0:
            maximum = min(4, len(remaining))

            if first_level and len(remaining) >= 2:
                level_size = random.randint(2, maximum)
            else:
                level_size = random.randint(1, maximum)

            current_level = remaining[:level_size]

            for name in current_level:
                parent = random.choice(previous_level)
                self._add_edge(matrix, indexes, name, parent)

            previous_level = current_level
            remaining = remaining[level_size:]
            first_level = False

    def _build_components(
        self,
        components,
        matrix,
        indexes,
        special_component,
        has_cycle,
        has_violation,
    ):
        for component_number in range(len(components)):
            component = components[component_number]

            if component_number == special_component and has_cycle:
                previous_level, remaining = self._make_cycle(
                    component, matrix, indexes, has_violation
                )
            elif component_number == special_component and has_violation:
                previous_level, remaining = self._make_violation(
                    component, matrix, indexes
                )
            else:
                previous_level = [component[0]]
                remaining = component[1:]

            self._connect_levels(remaining, previous_level, matrix, indexes)

    def _make_graph(self, names, components, matrix):
        graph = nx.DiGraph()

        colors = [
            "#4e79a7",
            "#f28e2b",
            "#e15759",
            "#76b7b2",
            "#59a14f",
            "#edc949",
            "#af7aa1",
            "#ff9da7",
            "#9c755f",
            "#bab0ab",
        ]

        for component_number in range(len(components)):
            for name in components[component_number]:
                graph.add_node(name, color=colors[component_number])

        for row in range(len(matrix)):
            for column in range(len(matrix)):
                if matrix[row][column] == 1:
                    graph.add_edge(names[row], names[column])

        return graph
