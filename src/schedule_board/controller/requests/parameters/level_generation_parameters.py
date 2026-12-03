from schedule_board.controller.requests.parameters.generation_parameters import (
    GenerationParameters,
)


class LevelGenerationParameters(GenerationParameters):
    """Параметры уровневой стратегии. Добавлен признак нарушения структуры."""

    has_structure_violation: bool
