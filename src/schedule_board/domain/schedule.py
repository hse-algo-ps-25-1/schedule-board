from schedule_board.domain.abstract_schedule import AbstractSchedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class Schedule(AbstractSchedule):
    """Расписание из длительности, числа исполнителей и лент"""

    def __init__(
        self,
        duration: float,
        executor_count: int,
        lanes: list[list[ScheduleItem]],
    ) -> None:
        """Записывает длительность, число исполнителей и ленты"""
        self._duration = duration
        self._executor_count = executor_count
        self._lanes = lanes

    @property
    def duration(self) -> float:
        """Длина расписания"""
        return self._duration

    @property
    def executor_count(self) -> int:
        """Число исполнителей"""
        return self._executor_count

    @property
    def tasks(self) -> list[Task]:
        """Работы всех лент, кроме простоев"""
        found: list[Task] = []
        for lane in self._lanes:
            for item in lane:
                if item.is_downtime:
                    continue
                found.append(Task(item.task_name, item.duration))
        return found

    def get_schedule_for_executor(self, executor_index: int) -> list[ScheduleItem]:
        """Лента исполнителя с индексом от 0 до executor_count - 1"""
        return list(self._lanes[executor_index])
