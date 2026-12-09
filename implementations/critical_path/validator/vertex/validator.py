"""Валидатор метода критического пути команды vertex."""

from collections import deque

import networkx as nx

from schedule_board.domain.roles import CriticalPathGraphValidator as CriticalPathGraphValidatorBase

_WHITE = 0
_GRAY = 1
_BLACK = 2


class CriticalPathGraphValidator(CriticalPathGraphValidatorBase):
    """Валидатор графа для метода критического пути"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число компонентов слабой связности орграфа"""
        _, matrix = _adjacency_matrix(graph)
        n = len(matrix)
        visited = set()
        count = 0
        for start in range(n):
            if start in visited:
                continue
            count += 1
            visited.add(start)
            queue = deque([start])
            while queue:
                vertex = queue.popleft()
                for neighbor in range(n):
                    if neighbor not in visited and (
                        matrix[vertex][neighbor] or matrix[neighbor][vertex]
                    ):
                        visited.add(neighbor)
                        queue.append(neighbor)
        return count

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        vertices, matrix = _adjacency_matrix(graph)
        return [str(vertices[i]) for i in _find_cycle(matrix)]

    def critical_path(self, graph: nx.DiGraph) -> tuple[list[str], float]:
        """Возвращает один критический путь и его длительность.

        Критический путь — ориентированный путь с наибольшей суммой длительностей
        работ. Список содержит имена работ этого пути от его начала к концу.
        Число равно этой сумме. Длительность работы записана в атрибуте вершины
        ``duration``. При нескольких таких путях годится любой. Если в орграфе есть
        цикл, критического пути нет: метод возвращает пустой список и число 0.
        """
        vertices, matrix = _adjacency_matrix(graph)
        order = _topological_order(matrix)
        if not order:
            return [], 0

        n = len(vertices)
        durations = [graph.nodes[vertex]["duration"] for vertex in vertices]
        best = durations.copy()
        previous = [None] * n
        for vertex in order:
            for parent in range(n):
                if matrix[parent][vertex]:
                    candidate = best[parent] + durations[vertex]
                    if candidate > best[vertex]:
                        best[vertex] = candidate
                        previous[vertex] = parent

        end = max(order, key=lambda vertex: best[vertex])
        path = []
        vertex = end
        while vertex is not None:
            path.append(str(vertices[vertex]))
            vertex = previous[vertex]
        path.reverse()
        return path, best[end]


def _adjacency_matrix(graph: nx.DiGraph) -> tuple[list, list[list[int]]]:
    vertices = list(graph.nodes)
    matrix = nx.to_numpy_array(graph, nodelist=vertices, dtype=int, weight=None).tolist()
    return vertices, matrix


def _find_cycle(matrix: list[list[int]]) -> list[int]:
    """Обход в глубину с тремя цветами вершин"""
    n = len(matrix)
    color = [_WHITE] * n
    for root in range(n):
        if color[root] != _WHITE:
            continue
        stack = [root]
        iterators = {root: iter(enumerate(matrix[root]))}
        color[root] = _GRAY
        while stack:
            vertex = stack[-1]
            edge = next(iterators[vertex], None)
            if edge is None:
                color[vertex] = _BLACK
                stack.pop()
                continue
            child, connected = edge
            if not connected:
                continue
            if color[child] == _GRAY:
                start = stack.index(child)
                return stack[start:] + [child]
            if color[child] == _WHITE:
                color[child] = _GRAY
                iterators[child] = iter(enumerate(matrix[child]))
                stack.append(child)
    return []


def _topological_order(matrix: list[list[int]]) -> list[int] | None:
    """Топологическая сортировка алгоритмом Демукрона"""
    n = len(matrix)
    in_degree = [sum(matrix[i][j] for i in range(n)) for j in range(n)]
    order = []
    while len(order) < n:
        level = [i for i in range(n) if in_degree[i] == 0]
        if not level:
            return None
        order.extend(level)
        for vertex in level:
            in_degree[vertex] = -1
            for child in range(n):
                if matrix[vertex][child]:
                    in_degree[child] -= 1
    return order
