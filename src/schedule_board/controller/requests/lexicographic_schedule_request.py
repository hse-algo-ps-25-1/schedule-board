from schedule_board.controller.requests.schedule_request import ScheduleRequest


class LexicographicScheduleRequest(ScheduleRequest):
    """Запрос построения лексикографической стратегии. Добавлен перечень транзитивных дуг."""

    transitive_edges: list[list[str]]
