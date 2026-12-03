from typing import Any

from pydantic import RootModel


class SerializedGraph(RootModel[dict[str, Any]]):
    """Сериализованный граф. Контроллер его содержимое не разбирает."""
