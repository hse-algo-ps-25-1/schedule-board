from pydantic import BaseModel


class ProblemDetails(BaseModel):
    """Описание ошибки по RFC 9457: тип, заголовок, статус и пояснение"""

    type: str
    title: str
    status: int
    detail: str
