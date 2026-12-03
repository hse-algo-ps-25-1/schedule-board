from enum import Enum


class SchedulingModel(Enum):
    """Вид задачи: уровневая стратегия, лексикографическая или метод критического пути"""

    level = "level"
    lexicographic = "lexicographic"
    critical_path = "critical_path"
