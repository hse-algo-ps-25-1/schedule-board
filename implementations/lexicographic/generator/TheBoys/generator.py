"""Генератор графов для лексикографической стратегии."""

import random
from io import BytesIO
from itertools import accumulate, pairwise
from math import cos, isqrt, sin, sqrt, tau
from string import ascii_lowercase

import networkx as nx
from matplotlib import colormaps
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.domain.roles import GraphGenerator as GraphGeneratorBase

type Matrix = list[list[bool]]

_JOB_NAMES = [*ascii_lowercase, *(f"a{letter}" for letter in ascii_lowercase)]


class GraphGenerator(GraphGeneratorBase):
    def generate(self, parameters: LexicographicGenerationParameters) -> GeneratedGraph:
        count = parameters.vertex_count
        names = random.sample(_JOB_NAMES, count)
        matrix = [[False] * count for _ in range(count)]
        components = self._split_components(
            count,
            parameters.component_count,
            parameters.has_cycle or parameters.has_transitive_edges,
        )

        cycle = self._add_cycle(matrix, components) if parameters.has_cycle else []
        cycle_without_anchor = set(cycle[:-1])
        layers = []
        for component in components:
            # Последняя вершина цикла связывает его с остальными работами компонента.
            vertices = [vertex for vertex in component if vertex not in cycle_without_anchor]
            layers.append(self._build_layers(matrix, vertices, parameters.has_transitive_edges))

        shortcuts = []
        if parameters.has_transitive_edges:
            shortcuts = self._add_transitive_edges(matrix, cycle)

        graph = self._to_graph(matrix, names, components)
        positions = self._layout(layers, cycle)
        image = self._draw_png(graph, names, positions, shortcuts)
        return GeneratedGraph(graph, image)

    @staticmethod
    def _split_components(count: int, parts: int, reserve_path: bool) -> list[list[int]]:
        """Случайные разрезы дают непустые компоненты."""
        reserved = min(2, count - parts) if reserve_path else 0
        cuts = sorted(random.sample(range(1, count - reserved), parts - 1))
        sizes = [right - left for left, right in pairwise([0, *cuts, count - reserved])]
        sizes[random.randrange(parts)] += reserved
        return [list(range(left, right)) for left, right in pairwise(accumulate(sizes, initial=0))]

    @staticmethod
    def _add_cycle(matrix: Matrix, components: list[list[int]]) -> list[int]:
        """Замыкает путь по трём и более вершинам, когда хватает места."""
        minimum = min(3, max(map(len, components)))
        component = random.choice([vertices for vertices in components if len(vertices) >= minimum])
        maximum = min(len(component), max(minimum, (len(component) + 2) // 2))
        cycle = component[: random.randint(minimum, maximum)]
        for source, target in zip(cycle, cycle[1:] + cycle[:1], strict=True):
            matrix[source][target] = True
        return cycle

    def _build_layers(
        self, matrix: Matrix, vertices: list[int], reserve_path: bool
    ) -> list[list[int]]:
        """Дуги между соседними слоями образуют ациклическую часть без сокращений."""
        count = len(vertices)
        if count == 1:
            return [vertices]

        min_layers = max(isqrt(count), 3 if reserve_path and count >= 3 else 2)
        max_layers = max(min_layers, min(count - 1, min_layers + 2))
        sizes = [1] * random.randint(min_layers, max_layers)
        for _ in range(count - len(sizes)):
            sizes[random.randrange(len(sizes))] += 1
        layers = [vertices[left:right] for left, right in pairwise(accumulate(sizes, initial=0))]

        for parents, children in pairwise(layers):
            self._add_layer_edges(matrix, parents, children)
        return layers

    @staticmethod
    def _add_layer_edges(matrix: Matrix, parents: list[int], children: list[int]) -> None:
        """Связывает две соседние группы работ и добавляет случайные зависимости."""
        common_child = random.choice(children)
        for parent in parents:
            matrix[parent][common_child] = True
        for child in children:
            if child != common_child:
                matrix[random.choice(parents)][child] = True

        free_pairs = [
            (parent, child) for parent in parents for child in children if not matrix[parent][child]
        ]
        extra_count = random.randint(0, min(len(free_pairs), len(parents), len(children)))
        for source, target in random.sample(free_pairs, extra_count):
            matrix[source][target] = True

    def _add_transitive_edges(self, matrix: Matrix, cycle: list[int]) -> list[tuple[int, int]]:
        """Добавляет случайное число дуг между уже достижимыми вершинами."""
        cycle_vertices = set(cycle)
        cycle_without_anchor = set(cycle[:-1])
        candidates = []
        chords = []
        for source, row in enumerate(matrix):
            for target in sorted(self._reachable_vertices(matrix, source)):
                if row[target]:
                    continue
                if source in cycle_vertices and target in cycle_vertices:
                    chords.append((source, target))
                # У цикла остаётся одна точка связи с ациклической частью.
                elif source not in cycle_without_anchor:
                    candidates.append((source, target))

        # Одной хорды достаточно для транзитивности, и все дуги исходного цикла сохраняются.
        if chords:
            candidates.append(random.choice(chords))
        if not candidates:
            return []

        maximum = min(len(candidates), max(1, len(matrix) // 2))
        shortcuts = random.sample(candidates, random.randint(1, maximum))
        for source, target in shortcuts:
            matrix[source][target] = True
        return shortcuts

    @staticmethod
    def _reachable_vertices(matrix: Matrix, source: int) -> set[int]:
        visited = {source}
        stack = [source]
        while stack:
            for target, has_edge in enumerate(matrix[stack.pop()]):
                if has_edge and target not in visited:
                    visited.add(target)
                    stack.append(target)
        return visited - {source}

    @staticmethod
    def _to_graph(matrix: Matrix, names: list[str], components: list[list[int]]) -> nx.DiGraph:
        colors = colormaps["tab10"]
        graph = nx.DiGraph()
        for index, component in enumerate(components):
            color = to_hex(colors(index))
            graph.add_nodes_from((names[vertex], {"color": color}) for vertex in component)
        graph.add_edges_from(
            (names[source], names[target])
            for source, row in enumerate(matrix)
            for target, has_edge in enumerate(row)
            if has_edge
        )
        return graph

    @staticmethod
    def _layout(
        component_layers: list[list[list[int]]], cycle: list[int]
    ) -> dict[int, tuple[float, float]]:
        """Размещает слои слева направо и собирает компоненты по рядам."""
        blocks = []
        for layers in component_layers:
            positions = {
                vertex: (column * 2.4, (len(layer) - 1) / 2 - row)
                for column, layer in enumerate(layers)
                for row, vertex in enumerate(layer)
            }
            if cycle and cycle[-1] in positions:
                anchor_x, anchor_y = positions[cycle[-1]]
                radius = max(0.9, len(cycle) / 5)
                for index, vertex in enumerate(cycle[:-1], start=1):
                    angle = tau * index / len(cycle)
                    positions[vertex] = (
                        anchor_x + radius * (cos(angle) - 1),
                        anchor_y + radius * sin(angle),
                    )
            xs, ys = zip(*positions.values(), strict=True)
            width = max(xs) - min(xs) + 1.8
            height = max(ys) - min(ys) + 1.8
            blocks.append((positions, min(xs), max(ys), width, height))

        area = sum(width * height for _, _, _, width, height in blocks)
        row_width = max(1.4 * sqrt(area), *(width for _, _, _, width, _ in blocks))
        layout = {}
        left = top = row_height = 0.0
        for positions, min_x, max_y, width, height in blocks:
            if left + width > row_width:
                left = 0.0
                top -= row_height
                row_height = 0.0
            layout.update(
                (vertex, (left + x - min_x, top + y - max_y))
                for vertex, (x, y) in positions.items()
            )
            left += width
            row_height = max(row_height, height)
        return layout

    @staticmethod
    def _draw_png(
        graph: nx.DiGraph,
        names: list[str],
        layout: dict[int, tuple[float, float]],
        shortcuts: list[tuple[int, int]],
    ) -> bytes:
        positions = {names[vertex]: point for vertex, point in layout.items()}
        xs, ys = zip(*positions.values(), strict=True)
        width = max(xs) - min(xs) + 2
        height = max(ys) - min(ys) + 2
        figure = Figure(figsize=(max(3.4, width * 0.55), max(2.4, height * 0.55)), dpi=120)
        axes = figure.add_axes((0.02, 0.02, 0.96, 0.96))
        axes.set_aspect("equal")
        axes.set_axis_off()

        shortcut_edges = [(names[source], names[target]) for source, target in shortcuts]
        shortcut_set = set(shortcut_edges)
        nx.draw_networkx(
            graph,
            positions,
            ax=axes,
            edgelist=[edge for edge in graph.edges if edge not in shortcut_set],
            node_color=[graph.nodes[name]["color"] for name in graph],
            node_size=480,
            edgecolors="#1f2937",
            edge_color="#344054",
            font_size=11,
            font_weight="bold",
            arrowsize=15,
            connectionstyle="arc3,rad=0.08",
        )
        if shortcut_edges:
            nx.draw_networkx_edges(
                graph,
                positions,
                ax=axes,
                edgelist=shortcut_edges,
                node_size=480,
                edge_color="#6b4f8e",
                style="dashed",
                arrowsize=14,
                connectionstyle="arc3,rad=0.18",
            )
        axes.set_xlim(min(xs) - 1, max(xs) + 1)
        axes.set_ylim(min(ys) - 1, max(ys) + 1)
        with BytesIO() as buffer:
            FigureCanvasAgg(figure).print_png(buffer)
            return buffer.getvalue()
