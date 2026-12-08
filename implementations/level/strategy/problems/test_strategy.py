"""Проверка стратегии команды problems уровневой стратегии"""

import unittest

import networkx as nx

from .strategy import LevelScheduleBuilder


class TestLevelStrategy(unittest.TestCase):
    def test_in_tree_schedule_with_two_executors(self):
        """Проверяет построение оптимального расписания
        для ориентированного к корню дерева из 15 задач."""
        builder = LevelScheduleBuilder()

        graph = nx.DiGraph()
        edges = [
            ("A", "L"),
            ("B", "N"),
            ("C", "O"),
            ("D", "G"),
            ("E", "I"),
            ("F", "G"),
            ("H", "C"),
            ("I", "K"),
            ("J", "N"),
            ("K", "A"),
            ("L", "O"),
            ("M", "H"),
            ("N", "O"),
            ("O", "G"),
        ]
        graph.add_edges_from(edges)

        schedule = builder.build(graph, executor_count=2)
        self.assertEqual(schedule.duration, 8)

        lane_0 = schedule.get_schedule_for_executor(0)
        lane_1 = schedule.get_schedule_for_executor(1)

        self.assertEqual(len(lane_0), 8)
        self.assertEqual(len(lane_1), 8)

        all_items = lane_0 + lane_1
        scheduled_tasks = [item.task_name for item in all_items if not item.is_downtime]
        downtime_items = [item for item in all_items if item.is_downtime]

        self.assertEqual(sorted(scheduled_tasks), sorted(graph.nodes()))
        self.assertEqual(len(downtime_items), 1)

        task_end_times = {
            item.task_name: item.start + item.duration for item in all_items if not item.is_downtime
        }
        task_start_times = {
            item.task_name: item.start for item in all_items if not item.is_downtime
        }

        for parent, child in edges:
            self.assertLessEqual(task_end_times[parent], task_start_times[child])

        self.assertEqual(task_start_times["G"], 7)

        self.assertEqual(
            [item.task_name for item in lane_0],
            ["E", "I", "K", "A", "N", "C", "O", "G"],
        )

        self.assertEqual(
            [item.task_name for item in lane_1 if not item.is_downtime],
            ["M", "J", "B", "H", "L", "F", "D"],
        )

    def test_single_node_graph(self):
        """Проверяет, что граф из одной изолированной вершины выполняется за 1 такт без простоев."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph()
        graph.add_node("A")

        schedule = builder.build(graph, executor_count=1)

        self.assertEqual(schedule.duration, 1)
        self.assertEqual(schedule.executor_count, 1)
        lane = schedule.get_schedule_for_executor(0)
        self.assertEqual(len(lane), 1)
        self.assertEqual(lane[0].task_name, "A")
        self.assertEqual(lane[0].start, 0)
        self.assertEqual(lane[0].duration, 1)

    def test_forest_schedule(self):
        """Проверяет, что для леса из нескольких несвязных деревьев
        расписание строится по критическому пути."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C"), ("D", "E")])

        schedule = builder.build(graph, executor_count=2)

        self.assertEqual(schedule.duration, 3)

        all_items = schedule.get_schedule_for_executor(0) + schedule.get_schedule_for_executor(1)
        downtimes = [item for item in all_items if item.is_downtime]
        self.assertEqual(len(downtimes), 1)

    def test_chain_graph_downtime_for_extra_executors(self):
        """Проверяет, что при последовательной цепочке задач
        лишним исполнителям назначаются простои."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "B"), ("B", "C")])

        schedule = builder.build(graph, executor_count=3)

        self.assertEqual(schedule.duration, 3)
        all_items = (
            schedule.get_schedule_for_executor(0)
            + schedule.get_schedule_for_executor(1)
            + schedule.get_schedule_for_executor(2)
        )
        downtimes = [item for item in all_items if item.is_downtime]
        self.assertEqual(len(downtimes), 6)

    def test_independent_tasks_parallel_execution(self):
        """Проверяет, что независимые задачи распределяются между исполнителями параллельно."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph()
        graph.add_nodes_from(["A", "B", "C", "D"])

        schedule = builder.build(graph, executor_count=2)

        self.assertEqual(schedule.duration, 2)
        all_items = schedule.get_schedule_for_executor(0) + schedule.get_schedule_for_executor(1)
        self.assertFalse(any(item.is_downtime for item in all_items))

    def test_raises_on_cyclic_graph(self):
        """Проверяет, что при передаче графа с циклом выбрасывается исключение."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "B"), ("B", "C"), ("C", "A")])

        with self.assertRaises(ValueError) as error:
            builder.build(graph, executor_count=1)

        self.assertEqual(str(error.exception), "В орграфе есть цикл, расписания нет.")

    def test_raises_on_out_tree_structure(self):
        """Проверяет, что при нарушении структуры
        обратно ориентированного дерева выбрасывается исключение."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "B"), ("A", "C")])

        with self.assertRaises(ValueError) as error:
            builder.build(graph, executor_count=2)

        self.assertEqual(
            str(error.exception),
            "Граф не является лесом, ориентированным к корню: из работы выходит больше одной дуги.",
        )

    def test_invalid_executor_count_type(self):
        """Проверяет, при передаче количества исполнителей
        типа не целого числа выбрасывается исключение."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "B")])

        for invalid_count in (1.5, "2", True):
            with self.subTest(invalid_count=invalid_count):
                with self.assertRaises(TypeError) as error:
                    builder.build(graph, executor_count=invalid_count)
                self.assertEqual(
                    str(error.exception), "Количество исполнителей должно быть целым числом."
                )

        for invalid_count in (3, 100):
            with self.subTest(invalid_count=invalid_count):
                with self.assertRaises(ValueError) as error:
                    builder.build(graph, executor_count=invalid_count)
                self.assertEqual(
                    str(error.exception),
                    "Количество исполнителей не может быть больше числа работ.",
                )

    def test_executor_count_more_than_task_count(self):
        """Проверяет, что при передаче количества исполнителей больше
        количества вершин графа выбрасывается исключение."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "B")])

        with self.assertRaises(Exception):
            builder.build(graph, executor_count=3)

    def test_sinks_get_priorities_by_name(self):
        """Проверяет, что стоки получают приоритеты по возрастанию имени."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph()
        graph.add_nodes_from(["C", "A", "B"])

        schedule = builder.build(graph, executor_count=1)

        lane = schedule.get_schedule_for_executor(0)
        self.assertEqual([item.task_name for item in lane], ["C", "B", "A"])

    def test_equal_child_priority_takes_smaller_name(self):
        """Проверяет, что при одинаковом приоритете потомка приоритет получает
        работа с меньшим именем: D = 2, F = 3, O = 4."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("O", "G"), ("D", "G"), ("F", "G")])

        schedule = builder.build(graph, executor_count=1)

        lane = schedule.get_schedule_for_executor(0)
        self.assertEqual([item.task_name for item in lane], ["O", "F", "D", "G"])

    def test_higher_priority_goes_to_smaller_executor(self):
        """Проверяет, что работа большего приоритета попадает к исполнителю
        с меньшим номером."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph()
        graph.add_nodes_from(["B", "C", "A"])

        schedule = builder.build(graph, executor_count=3)

        self.assertEqual(schedule.get_schedule_for_executor(0)[0].task_name, "C")
        self.assertEqual(schedule.get_schedule_for_executor(1)[0].task_name, "B")
        self.assertEqual(schedule.get_schedule_for_executor(2)[0].task_name, "A")

    def test_forest_priorities_assigned_at_once(self):
        """Проверяет, что приоритеты назначаются всему лесу сразу:
        B = 1, E = 2, A = 3, D = 4, C = 5."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "B"), ("C", "D"), ("D", "E")])

        schedule = builder.build(graph, executor_count=1)

        lane = schedule.get_schedule_for_executor(0)
        self.assertEqual([item.task_name for item in lane], ["C", "D", "A", "E", "B"])

    def test_executor_count_not_positive(self):
        """Проверяет, что количество исполнителей меньше 1 вызывает исключение."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "B")])

        for invalid_count in (0, -1):
            with self.subTest(invalid_count=invalid_count):
                with self.assertRaises(ValueError) as error:
                    builder.build(graph, executor_count=invalid_count)
                self.assertEqual(
                    str(error.exception),
                    "Количество исполнителей должно быть больше нуля.",
                )

    def test_raises_on_empty_graph(self):
        """Проверяет, что для графа без вершин выбрасывается исключение."""
        builder = LevelScheduleBuilder()

        with self.assertRaises(ValueError) as error:
            builder.build(nx.DiGraph(), executor_count=1)
        self.assertEqual(str(error.exception), "В графе нет работ, расписание построить нельзя.")

    def test_executor_count_equal_to_task_count(self):
        """Проверяет границу: исполнителей столько же, сколько работ."""
        builder = LevelScheduleBuilder()
        graph = nx.DiGraph([("A", "C"), ("B", "C")])

        schedule = builder.build(graph, executor_count=3)

        self.assertEqual(schedule.duration, 2)
