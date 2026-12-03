from abc import ABC, abstractmethod

from schedule_board.domain.schedule_item import ScheduleItem


class AbstractSchedule(ABC):
    """Общий контракт построенного расписания"""

    @property
    @abstractmethod
    def duration(self) -> float:
        """Длина расписания"""

    @property
    @abstractmethod
    def executor_count(self) -> int:
        """Число исполнителей"""

    @abstractmethod
    def get_schedule_for_executor(self, executor_index: int) -> list[ScheduleItem]:
        """Лента исполнителя с индексом от 0 до executor_count - 1"""
