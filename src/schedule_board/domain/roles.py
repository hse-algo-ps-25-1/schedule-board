from abc import ABC, abstractmethod

import networkx as nx

from schedule_board.controller.requests.parameters.generation_parameters import (
    GenerationParameters,
)
from schedule_board.domain.abstract_schedule import AbstractSchedule
from schedule_board.domain.graph import GeneratedGraph


class GraphGenerator(ABC):
    """Интерфейс генератора графа"""

    @abstractmethod
    def generate(self, parameters: GenerationParameters) -> GeneratedGraph:
        """Строит граф и возвращает его вместе с изображением"""


class GraphValidator(ABC):
    """Интерфейс валидатора графа"""

    @abstractmethod
    def component_count(self, graph: nx.DiGraph) -> int:
        """Число компонентов связности, которое сообщает валидатор"""

    @abstractmethod
    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла либо пустой список"""


class LevelGraphValidator(GraphValidator):
    """Валидатор графа уровневой стратегии"""

    @abstractmethod
    def has_structure_violation(self, graph: nx.DiGraph) -> bool:
        """Признак нарушения структуры обратно ориентированного дерева"""


class LexicographicGraphValidator(GraphValidator):
    """Валидатор графа лексикографической стратегии"""

    @abstractmethod
    def transitive_edges(self, graph: nx.DiGraph) -> list[tuple[str, str]]:
        """Пары имён транзитивных дуг"""


class CriticalPathGraphValidator(GraphValidator):
    """Валидатор графа метода критического пути"""

    @abstractmethod
    def critical_path(self, graph: nx.DiGraph) -> tuple[list[str], float]:
        """Возвращает один критический путь и его длительность.

        Критический путь — ориентированный путь с наибольшей суммой длительностей
        работ. Список содержит имена работ этого пути от его начала к концу.
        Число равно этой сумме. Длительность работы записана в атрибуте вершины
        ``duration``. При нескольких таких путях годится любой. Если в орграфе есть
        цикл, критического пути нет: метод возвращает пустой список и число 0.
        """


class ScheduleBuilder(ABC):
    """Интерфейс построителя расписания"""

    @abstractmethod
    def build(self, graph: nx.DiGraph) -> AbstractSchedule:
        """Строит расписание по графу"""


class LexicographicScheduleBuilder(ABC):
    """Построитель расписания лексикографической стратегии"""

    @abstractmethod
    def build(
        self,
        graph: nx.DiGraph,
        transitive_edges: list[tuple[str, str]],
    ) -> AbstractSchedule:
        """Строит расписание, удалив переданные транзитивные дуги"""


class LevelScheduleBuilder(ABC):
    """Построитель расписания уровневой стратегии"""

    @abstractmethod
    def build(self, graph: nx.DiGraph, executor_count: int) -> AbstractSchedule:
        """Строит расписание с заданным числом исполнителей"""
