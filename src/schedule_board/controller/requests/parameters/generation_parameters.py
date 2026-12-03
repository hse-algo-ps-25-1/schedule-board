from pydantic import BaseModel, ConfigDict


class GenerationParameters(BaseModel):
    """Общие параметры генерации: число вершин, число компонентов и признак цикла"""

    model_config = ConfigDict(extra="forbid")

    vertex_count: int
    component_count: int
    has_cycle: bool
