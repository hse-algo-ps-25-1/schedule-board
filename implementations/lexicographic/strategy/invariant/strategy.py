import networkx as nx

from schedule_board.domain.roles import (
    LexicographicScheduleBuilder as LexicographicScheduleBuilderBase,
)
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task

EXECUTOR_COUNT = 2
JOB_DURATION = 1
NO_PRIORITY = 0


class LexicographicScheduleBuilder(LexicographicScheduleBuilderBase):
    """Стратегия лексикографической стратегии"""

    def build(self, graph: nx.DiGraph, transitive_edges: list[tuple[str, str]]) -> Schedule:
        """Возвращает расписание. У этой задачи ленты две.

        ``transitive_edges`` — пары имён транзитивных дуг, которые передаёт оболочка.
        """
        reduced_graph = graph.copy()
        reduced_graph.remove_edges_from(transitive_edges)
        self._validate_acyclic(reduced_graph)
        job_names = sorted(reduced_graph)
        adjacency_matrix = nx.to_numpy_array(
            reduced_graph, nodelist=job_names, dtype=bool, weight=None
        ).tolist()
        priorities = self._assign_priorities(adjacency_matrix, job_names)
        return self._build_schedule(adjacency_matrix, job_names, priorities)

    def _validate_acyclic(self, graph: nx.DiGraph) -> None:
        """Выбрасывает ValueError, если в графе есть цикл"""
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("В орграфе есть цикл, расписания нет.")

    def _assign_priorities(
        self,
        adjacency_matrix: list[list[bool]],
        job_names: list[str],
    ) -> list[int]:
        """Приоритеты от 1 до n, первыми их получают стоки по возрастанию имени"""
        priorities = [NO_PRIORITY] * len(job_names)
        next_priority = 1
        for job_index, outgoing_edges in enumerate(adjacency_matrix):
            if not any(outgoing_edges):
                priorities[job_index] = next_priority
                next_priority += 1

        while next_priority <= len(job_names):
            candidates = self._find_candidates(adjacency_matrix, job_names, priorities)
            _, _, selected_job_index = min(candidates)
            priorities[selected_job_index] = next_priority
            next_priority += 1

        return priorities

    def _find_candidates(
        self,
        adjacency_matrix: list[list[bool]],
        job_names: list[str],
        priorities: list[int],
    ) -> list[tuple[list[int], str, int]]:
        """Работы без приоритета, все потомки которых пронумерованы, со строками их приоритетов"""
        candidates = []
        for job_index, outgoing_edges in enumerate(adjacency_matrix):
            if priorities[job_index] != NO_PRIORITY:
                continue
            successor_priorities = [
                priorities[successor_index]
                for successor_index, has_edge in enumerate(outgoing_edges)
                if has_edge
            ]
            if NO_PRIORITY not in successor_priorities:
                successor_priorities.sort(reverse=True)
                candidates.append((successor_priorities, job_names[job_index], job_index))
        return candidates

    def _build_schedule(
        self,
        adjacency_matrix: list[list[bool]],
        job_names: list[str],
        priorities: list[int],
    ) -> Schedule:
        """Заполняет ленты по тактам готовыми работами наибольших приоритетов"""
        unfinished_jobs = set(range(len(job_names)))
        lanes: list[list[ScheduleItem]] = [[] for _ in range(EXECUTOR_COUNT)]
        current_time = 0
        while unfinished_jobs:
            ready_jobs = self._find_ready_jobs(adjacency_matrix, unfinished_jobs)
            ready_jobs.sort(key=lambda job_index: priorities[job_index], reverse=True)
            jobs_to_run = ready_jobs[:EXECUTOR_COUNT]
            for executor_index, lane in enumerate(lanes):
                task = None
                if executor_index < len(jobs_to_run):
                    task = Task(job_names[jobs_to_run[executor_index]], JOB_DURATION)
                lane.append(ScheduleItem(task, current_time, JOB_DURATION))

            unfinished_jobs.difference_update(jobs_to_run)
            current_time += JOB_DURATION

        return Schedule(current_time, EXECUTOR_COUNT, lanes)

    def _find_ready_jobs(
        self,
        adjacency_matrix: list[list[bool]],
        unfinished_jobs: set[int],
    ) -> list[int]:
        """Невыполненные работы, у которых выполнены все предшественники"""
        return [
            job_index
            for job_index in unfinished_jobs
            if all(
                predecessor_index not in unfinished_jobs
                for predecessor_index in range(len(adjacency_matrix))
                if adjacency_matrix[predecessor_index][job_index]
            )
        ]
