import pytest

from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


def test_schedule_item_bounds_and_downtime():
    work = ScheduleItem(Task("a", 1), 0, 1)
    downtime = ScheduleItem(None, 1, 2)
    assert work.start == 0
    assert work.duration == 1
    assert work.is_downtime is False
    assert work.task_name == "a"
    assert downtime.is_downtime is True
    assert downtime.task_name == "downtime"
    with pytest.raises(ValueError):
        ScheduleItem(Task("a", 1), -1, 1)
    with pytest.raises(ValueError):
        ScheduleItem(Task("a", 1), 0, 0)
