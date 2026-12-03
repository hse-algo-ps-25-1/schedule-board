from pydantic import BaseModel

from schedule_board.controller.requests.serialized_graph import SerializedGraph
from schedule_board.controller.scheduling_model import SchedulingModel


class ScheduleRequest(BaseModel):
    """Запрос построения: команда, вид задачи и сериализованный граф"""

    team: str
    model: SchedulingModel
    graph: SerializedGraph
