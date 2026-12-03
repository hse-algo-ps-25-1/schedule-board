from schedule_board.controller.requests.parameters.generation_parameters import (
    GenerationParameters,
)


class LexicographicGenerationParameters(GenerationParameters):
    """Параметры лексикографической стратегии. Добавлен признак транзитивных дуг."""

    has_transitive_edges: bool
