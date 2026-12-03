from pydantic import BaseModel


class ValidationResult(BaseModel):
    """Результат проверки: текст заключения и перечень транзитивных дуг.

    Для лексикографической стратегии перечень приходит из валидатора. Для двух
    других задач он пуст.
    """

    report: str
    transitive_edges: list[list[str]]
