from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


def test_schedule_returns_recorded_fields():
    lane = [ScheduleItem(Task("a", 1), 0, 1), ScheduleItem(None, 1, 1)]
    schedule = Schedule(2, 1, [lane])
    assert schedule.duration == 2
    assert schedule.executor_count == 1
    assert schedule.get_schedule_for_executor(0)[0].task_name == "a"
    assert schedule.get_schedule_for_executor(0)[1].is_downtime is True
