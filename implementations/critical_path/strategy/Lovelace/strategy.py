"""Стратегия метода критического пути команды Lovelace.

Алгоритм тот же, что при ручном решении третьей модельной задачи:
1. топологическая сортировка алгоритмом Демукрона;
2. расчётная таблица: начало и окончание каждой работы;
3. раскладка работ по исполнителям.
"""

import networkx as nx

from schedule_board.domain.roles import ScheduleBuilder as ScheduleBuilderBase
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task

CYCLE_MESSAGE = "В орграфе есть цикл, расписания нет."
EMPTY_MESSAGE = "В орграфе нет работ, расписание строить не из чего."


def demukron(matrix: list[list[int]]) -> list[int]:
    """Топологическая сортировка алгоритмом Демукрона.

    Принимает матрицу смежности, возвращает номера вершин (индексы строк матрицы)
    в топологическом порядке. Вершины ничего не удаляем: храним полустепени захода
    и при «удалении» источника уменьшаем их у его потомков.
    """
    size = len(matrix)
    # полустепень захода вершины = сумма её столбца
    in_degree = [sum(matrix[row][column] for row in range(size)) for column in range(size)]
    numbered = [False] * size
    order = []
    while len(order) < size:
        # источники текущего шага: ещё без номера и ни одной входящей дуги
        sources = [v for v in range(size) if not numbered[v] and in_degree[v] == 0]
        if not sources:
            # все оставшиеся вершины имеют предков, значит, они лежат на цикле
            raise ValueError(CYCLE_MESSAGE)
        for source in sources:
            numbered[source] = True
            order.append(source)
        # «удаляем» источники вместе с исходящими дугами
        for source in sources:
            for child in range(size):
                if matrix[source][child]:
                    in_degree[child] -= 1
    return order


class ScheduleBuilder(ScheduleBuilderBase):
    """Стратегия метода критического пути"""

    def build(self, graph: nx.DiGraph) -> Schedule:
        """Возвращает расписание по графу предшествования"""
        if graph.number_of_nodes() == 0:
            raise ValueError(EMPTY_MESSAGE)
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError(CYCLE_MESSAGE)

        # имена по порядку: a, b, ..., z, aa, ... (сначала короткие)
        names = sorted(graph.nodes, key=lambda name: (len(name), name))
        matrix = self._adjacency_matrix(graph, names)
        durations = [graph.nodes[name]["duration"] for name in names]

        order = demukron(matrix)
        start, finish = self._fill_table(matrix, durations, order)
        schedule_duration = max(finish)
        lanes = self._distribute(names, durations, start, order, schedule_duration)
        return Schedule(schedule_duration, len(lanes), lanes)

    def _adjacency_matrix(self, graph: nx.DiGraph, names: list[str]) -> list[list[int]]:
        """Матрица смежности: 1 в строке u и столбце v, если есть дуга u -> v.

        weight=None, чтобы атрибуты дуг не превращались в веса: нужна только сама дуга.
        """
        return nx.to_numpy_array(graph, nodelist=names, weight=None, dtype=int).tolist()

    def _fill_table(
        self,
        matrix: list[list[int]],
        durations: list[float],
        order: list[int],
    ) -> tuple[list[float], list[float]]:
        """Расчётная таблица: начало и окончание каждой работы.

        Работы идут в порядке Демукрона, поэтому все предшественники уже посчитаны.
        Начало = наибольшее окончание среди предшественников, без них 0.
        """
        size = len(matrix)
        start = [0] * size
        finish = [0] * size
        for work in order:
            # предшественники работы = единицы в её столбце
            predecessors = [row for row in range(size) if matrix[row][work]]
            start[work] = max((finish[p] for p in predecessors), default=0)
            finish[work] = start[work] + durations[work]
        return start, finish

    def _distribute(
        self,
        names: list[str],
        durations: list[float],
        start: list[float],
        order: list[int],
        schedule_duration: float,
    ) -> list[list[ScheduleItem]]:
        """Раскладывает работы по лентам исполнителей.

        Работы берём по времени начала (при равном начале по номеру Демукрона).
        Работу получает исполнитель с наименьшим номером, который к её началу
        освободился. Если свободных нет, подключаем нового. Так исполнителей ровно
        столько, сколько работ идёт одновременно, и готовую работу никто не откладывает.
        """
        lanes: list[list[ScheduleItem]] = []
        lane_ends: list[float] = []  # когда исполнитель заканчивает свою последнюю работу
        for work in sorted(order, key=lambda w: start[w]):
            executor = self._free_executor(lane_ends, start[work])
            if executor is None:
                lanes.append([])
                lane_ends.append(0)
                executor = len(lanes) - 1
            self._add_downtime(lanes[executor], lane_ends[executor], start[work])
            task = Task(names[work], durations[work])
            lanes[executor].append(ScheduleItem(task, start[work], durations[work]))
            lane_ends[executor] = start[work] + durations[work]
        # после последней работы исполнитель простаивает до конца расписания
        for lane, lane_end in zip(lanes, lane_ends):
            self._add_downtime(lane, lane_end, schedule_duration)
        return lanes

    def _free_executor(self, lane_ends: list[float], moment: float) -> int | None:
        """Номер первого исполнителя, свободного к моменту ``moment``, либо None"""
        for executor, lane_end in enumerate(lane_ends):
            if lane_end <= moment:
                return executor
        return None

    def _add_downtime(self, lane: list[ScheduleItem], since: float, until: float) -> None:
        """Добавляет на ленту простой с ``since`` до ``until``, если промежуток есть"""
        if since < until:
            lane.append(ScheduleItem(None, since, until - since))
