from schedule_board.controller.problems.problem_details import ProblemDetails


class InvalidStepRequest(ProblemDetails):
    """Шаг не начат. Статус 422."""

    type: str = "/problems/invalid-step-request"
    title: str = "Запрос шага не принят"
    status: int = 422
