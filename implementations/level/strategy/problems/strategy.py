"""Стратегия уровневой стратегии команды Problems"""

import networkx as nx

from schedule_board.domain.roles import LevelScheduleBuilder as LevelScheduleBuilderBase
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class LevelScheduleBuilder(LevelScheduleBuilderBase):
    """Стратегия уровневой стратегии"""

    def build(self, graph: nx.DiGraph, executor_count: int) -> Schedule:
        """Возвращает расписание с ``executor_count`` лентами.

        Число исполнителей — целое от 1 до числа вершин графа.
        """

        self.__validate_params(graph, executor_count)

        nodes = sorted(graph)
        matrix = nx.to_numpy_array(graph, nodelist=nodes, dtype=int).tolist()
        priorities = self.__set_priorities(matrix)

        return self.__create_schedule(nodes, matrix, priorities, executor_count)

    def __create_schedule(self, nodes, matrix, priorities, executor_count):
        n = len(nodes)
        completed = [False] * n
        lanes = [[] for _ in range(executor_count)]
        cur_time = 0

        while not all(completed):
            ready_tasks = []
            for i in range(n):
                if not completed[i]:
                    all_parents_completed = all(
                        completed[parent] for parent in range(n) if matrix[parent][i] == 1
                    )
                    if all_parents_completed:
                        ready_tasks.append((priorities[i], i))

            ready_tasks.sort(reverse=True)

            for exec_idx in range(executor_count):
                if exec_idx < len(ready_tasks):
                    _, task_idx = ready_tasks[exec_idx]
                    lanes[exec_idx].append(ScheduleItem(Task(nodes[task_idx], 1), cur_time, 1))
                    completed[task_idx] = True
                else:
                    lanes[exec_idx].append(ScheduleItem(None, cur_time, 1))

            cur_time += 1

        return Schedule(cur_time, executor_count, lanes)

    def __set_priorities(self, matrix):
        n = len(matrix)
        priorities = [0] * n
        processed = [False] * n

        cur_priority = 1
        for i in range(n):
            if sum(matrix[i]) == 0:
                priorities[i] = cur_priority
                cur_priority += 1
                processed[i] = True

        while not all(processed):
            chosen_node_idx = -1
            min_child_priority = float("inf")

            for i in range(n):
                if not processed[i]:
                    for j in range(n):
                        if matrix[i][j] == 1 and processed[j]:
                            if priorities[j] < min_child_priority:
                                min_child_priority = priorities[j]
                                chosen_node_idx = i
                            break

            priorities[chosen_node_idx] = cur_priority
            cur_priority += 1
            processed[chosen_node_idx] = True

        return priorities

    def __validate_params(self, graph, executor_count):
        if len(graph.nodes()) == 0:
            raise ValueError("В графе нет работ, расписание построить нельзя.")

        if not isinstance(executor_count, int) or isinstance(executor_count, bool):
            raise TypeError("Количество исполнителей должно быть целым числом.")

        if executor_count <= 0:
            raise ValueError("Количество исполнителей должно быть больше нуля.")

        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("В орграфе есть цикл, расписания нет.")

        matrix = nx.to_numpy_array(graph, dtype=int).tolist()

        if executor_count > len(matrix):
            raise ValueError("Количество исполнителей не может быть больше числа работ.")

        for node in matrix:
            if sum(node) > 1:
                raise ValueError(
                    "Граф не является лесом, ориентированным к корню: "
                    "из работы выходит больше одной дуги."
                )
