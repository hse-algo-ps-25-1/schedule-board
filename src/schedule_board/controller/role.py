from enum import Enum


class Role(Enum):
    """Роль шага: генератор, валидатор или стратегия"""

    generator = "generator"
    validator = "validator"
    strategy = "strategy"
