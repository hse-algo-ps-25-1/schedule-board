import importlib.util
import os
import sys
from pathlib import Path

from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.domain.roles import (
    CriticalPathGraphValidator,
    GraphGenerator,
    LevelGraphValidator,
    LevelScheduleBuilder,
    LexicographicGraphValidator,
    LexicographicScheduleBuilder,
    ScheduleBuilder,
)

_ROLE_FILE = {
    Role.generator: "generator.py",
    Role.validator: "validator.py",
    Role.strategy: "strategy.py",
}

_ROLE_CLASS = {
    (SchedulingModel.level, Role.generator): ("GraphGenerator", GraphGenerator),
    (SchedulingModel.lexicographic, Role.generator): ("GraphGenerator", GraphGenerator),
    (SchedulingModel.critical_path, Role.generator): ("GraphGenerator", GraphGenerator),
    (SchedulingModel.level, Role.validator): (
        "LevelGraphValidator",
        LevelGraphValidator,
    ),
    (SchedulingModel.lexicographic, Role.validator): (
        "LexicographicGraphValidator",
        LexicographicGraphValidator,
    ),
    (SchedulingModel.critical_path, Role.validator): (
        "CriticalPathGraphValidator",
        CriticalPathGraphValidator,
    ),
    (SchedulingModel.level, Role.strategy): (
        "LevelScheduleBuilder",
        LevelScheduleBuilder,
    ),
    (SchedulingModel.lexicographic, Role.strategy): (
        "LexicographicScheduleBuilder",
        LexicographicScheduleBuilder,
    ),
    (SchedulingModel.critical_path, Role.strategy): (
        "ScheduleBuilder",
        ScheduleBuilder,
    ),
}


def implementations_root() -> Path:
    """Каталог реализаций: переменная окружения либо каталог проекта"""
    override = os.environ.get("SCHEDULE_BOARD_IMPLEMENTATIONS")
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "implementations"


class ImplementationImporter:
    """Загрузка класса роли по задаче, роли и имени команды"""

    def team_names(self, model: SchedulingModel, role: Role) -> list[str]:
        """Имена каталогов реализаций. Модули команд не импортируются."""
        directory = implementations_root() / model.value / role.value
        if not directory.is_dir():
            return []
        names = [
            child.name
            for child in directory.iterdir()
            if child.is_dir() and _is_team_name(child.name)
        ]
        return sorted(names)

    def load(self, model: SchedulingModel, role: Role, team: str):
        """Создаёт объект роли без аргументов. Если реализации нет, возвращает ``None``."""
        if not _is_team_name(team):
            return None
        directory = implementations_root() / model.value / role.value / team
        role_file = directory / _ROLE_FILE[role]
        if not directory.is_dir() or not role_file.is_file():
            return None
        class_name, base = _ROLE_CLASS[(model, role)]
        module = _import_role_module(directory, role_file, model, role, team)
        candidate = getattr(module, class_name, None)
        if not isinstance(candidate, type) or not issubclass(candidate, base):
            return None
        return candidate()


def _is_team_name(name: str) -> bool:
    """Имя каталога команды пригодно как часть пути.

    Первый символ — буква или цифра.
    """
    if not name or name in {".", ".."} or not (name[0].isalpha() or name[0].isdigit()):
        return False
    return "/" not in name and "\\" not in name and "\x00" not in name


def _import_role_module(
    directory: Path,
    role_file: Path,
    model: SchedulingModel,
    role: Role,
    team: str,
):
    """Импортирует файл роли из каталога команды"""
    package_name = f"schedule_board_team_{model.value}_{role.value}_{team}"
    init_file = directory / "__init__.py"
    package_spec = importlib.util.spec_from_file_location(
        package_name,
        init_file if init_file.is_file() else role_file,
        submodule_search_locations=[str(directory)],
    )
    if package_spec is None or package_spec.loader is None:
        return _empty_module()
    package = importlib.util.module_from_spec(package_spec)
    sys.modules[package_name] = package
    if init_file.is_file():
        package_spec.loader.exec_module(package)
    module_name = f"{package_name}.{role.value}"
    spec = importlib.util.spec_from_file_location(module_name, role_file)
    if spec is None or spec.loader is None:
        return _empty_module()
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _empty_module():
    """Пустой модуль, если файл роли не загрузился"""
    import types

    return types.ModuleType("schedule_board_team_empty")
