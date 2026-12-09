class Task:
    """Работа, которую исполнитель выполняет в расписании"""

    def __init__(self, name: str, duration: float) -> None:
        """Создаёт работу с непустым именем и длительностью больше нуля"""
        if not isinstance(name, str) or name == "":
            raise ValueError("Имя работы — непустая строка.")
        if (
            isinstance(duration, bool)
            or not isinstance(duration, (int, float))
            or duration <= 0
        ):
            raise ValueError("Длительность — число больше нуля.")
        self.name = name
        self.duration = duration

    def __eq__(self, other: object) -> bool:
        """Равенство по имени и длительности"""
        if not isinstance(other, Task):
            return NotImplemented
        return self.name == other.name and self.duration == other.duration

    def __hash__(self) -> int:
        """Хеш по имени и длительности"""
        return hash((self.name, self.duration))
