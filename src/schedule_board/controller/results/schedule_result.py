from pydantic import BaseModel


class ScheduleResult(BaseModel):
    """Результат построения: длительность расписания и изображение диаграммы"""

    duration: float
    image: str
