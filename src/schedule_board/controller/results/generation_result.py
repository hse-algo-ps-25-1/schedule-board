from pydantic import BaseModel

from schedule_board.controller.requests.serialized_graph import SerializedGraph


class GenerationResult(BaseModel):
    """Результат генерации: изображение графа и сериализованный граф"""

    image: str
    graph: SerializedGraph
