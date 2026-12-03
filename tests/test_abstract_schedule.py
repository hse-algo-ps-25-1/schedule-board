from schedule_board.domain.abstract_schedule import AbstractSchedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class _StubSchedule(AbstractSchedule):
    def __init__(self) -> None:
        self._lanes = [
            [ScheduleItem(Task("a", 1), 0, 1), ScheduleItem(None, 1, 1)],
            [ScheduleItem(Task("b", 2), 0, 2)],
        ]

    @property
    def duration(self) -> float:
        return 3

    @property
    def executor_count(self) -> int:
        return 2

    def get_schedule_for_executor(self, executor_index: int):
        return self._lanes[executor_index]


def test_abstract_schedule_reads_duration_count_and_lanes():
    schedule = _StubSchedule()
    assert schedule.duration == 3
    assert schedule.executor_count == 2
    first = schedule.get_schedule_for_executor(0)
    second = schedule.get_schedule_for_executor(1)
    assert first[0].task_name == "a"
    assert first[1].is_downtime is True
    assert second[0].task_name == "b"
    assert schedule.executor_count - 1 == 1
