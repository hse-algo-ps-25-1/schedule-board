from schedule_board.controller.requests.schedule_request import ScheduleRequest


class LevelScheduleRequest(ScheduleRequest):
    """Запрос построения уровневой стратегии. Добавлено число исполнителей."""

    executor_count: int
