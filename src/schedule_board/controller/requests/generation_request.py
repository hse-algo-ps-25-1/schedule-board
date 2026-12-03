from pydantic import BaseModel, ConfigDict

from schedule_board.controller.requests.parameters.generation_parameters import (
    GenerationParameters,
)
from schedule_board.controller.scheduling_model import SchedulingModel


class GenerationRequest(BaseModel):
    """Запрос генерации: команда, вид задачи и параметры"""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    team: str
    model: SchedulingModel
    parameters: GenerationParameters
