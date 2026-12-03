from schedule_board.controller.requests.parameters.generation_parameters import (
    GenerationParameters,
)


class CriticalPathGenerationParameters(GenerationParameters):
    """Параметры метода критического пути. Добавлены границы длительности работы."""

    min_duration: int
    max_duration: int
