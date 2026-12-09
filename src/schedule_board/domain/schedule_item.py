from schedule_board.domain.task import Task


class ScheduleItem:
    """Элемент ленты исполнителя: работа в течение заданного интервала либо простой"""

    def __init__(self, task: Task | None, start: float, duration: float) -> None:
        """Создаёт элемент ленты.

        ``task`` — выполняемая работа. ``None`` означает простой.
        ``start`` — момент начала, число не меньше нуля.
        ``duration`` — продолжительность, число больше нуля.
        """
        if task is not None and not isinstance(task, Task):
            raise ValueError("Работа — объект Task либо отсутствие работы для простоя.")
        if isinstance(start, bool) or not isinstance(start, (int, float)) or start < 0:
            raise ValueError("Начало — число не меньше нуля.")
        if (
            isinstance(duration, bool)
            or not isinstance(duration, (int, float))
            or duration <= 0
        ):
            raise ValueError("Длительность — число больше нуля.")
        self._task = task
        self._start = start
        self._duration = duration

    @property
    def task_name(self) -> str:
        """Имя работы. Для простоя — ``downtime``."""
        if self._task is None:
            return "downtime"
        return self._task.name

    @property
    def is_downtime(self) -> bool:
        """Истина, если работа не передана"""
        return self._task is None

    @property
    def start(self) -> float:
        """Момент начала элемента"""
        return self._start

    @property
    def duration(self) -> float:
        """Продолжительность элемента"""
        return self._duration
