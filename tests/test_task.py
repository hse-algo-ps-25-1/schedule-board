import pytest

from schedule_board.domain.task import Task


def test_task_name_duration_and_equality():
    task = Task("a", 1)
    assert task.name == "a"
    assert task.duration == 1
    assert Task("a", 1) == Task("a", 1)
    with pytest.raises(ValueError):
        Task("", 1)
    with pytest.raises(ValueError):
        Task("a", 0)
