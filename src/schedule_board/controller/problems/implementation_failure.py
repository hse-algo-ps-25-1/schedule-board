from schedule_board.controller.problems.problem_details import ProblemDetails


class ImplementationFailure(ProblemDetails):
    """Роль не завершила шаг. Статус 500, указаны роль и команда."""

    type: str = "/problems/implementation-failure"
    title: str = "Реализация не завершила шаг"
    status: int = 500
    role: str
    team: str
