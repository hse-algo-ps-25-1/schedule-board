import json
import logging
import os
import signal
import subprocess
import sys
import traceback
from base64 import b64encode
from typing import Any

import networkx as nx

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.controller.requests.serialized_graph import SerializedGraph
from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.graph_codec import GraphCodec
from schedule_board.importer import ImplementationImporter

TIMEOUT_SECONDS = 5 * 60
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_MISSING = 2

_PARAMETER_TYPES = {
    SchedulingModel.level: LevelGenerationParameters,
    SchedulingModel.lexicographic: LexicographicGenerationParameters,
    SchedulingModel.critical_path: CriticalPathGenerationParameters,
}

_ROLE_BY_OPERATION = {
    "generate": Role.generator,
    "validate": Role.validator,
    "build_schedule": Role.strategy,
}

logger = logging.getLogger("schedule_board.step")


class MissingImplementation(Exception):
    """Реализация роли в каталоге не найдена"""


class StepRefusal(Exception):
    """Роль завершилась исключением с текстом для страницы"""

    def __init__(self, detail: str) -> None:
        """Сохраняет текст исключения"""
        self.detail = detail
        super().__init__(detail)


class StepExecutionError(Exception):
    """Роль не завершила шаг"""

    def __init__(self, role: Role, team: str) -> None:
        """Сохраняет роль и команду неудавшегося шага"""
        self.role = role
        self.team = team
        super().__init__(role.value)


class StepProcess:
    """Запускает дочерний процесс роли и ждёт не дольше заданного времени"""

    def __init__(self, timeout_seconds: float = TIMEOUT_SECONDS) -> None:
        """Запоминает предел ожидания. По умолчанию он равен пяти минутам."""
        self._timeout_seconds = timeout_seconds

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Передаёт запрос в дочерний процесс и возвращает данные оболочки"""
        role = _ROLE_BY_OPERATION[payload["operation"]]
        team = payload.get("team") or ""
        process = subprocess.Popen(
            [sys.executable, "-m", "schedule_board.step_process"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        raw = json.dumps(payload).encode("utf-8")
        try:
            stdout, stderr = process.communicate(raw, timeout=self._timeout_seconds)
        except subprocess.TimeoutExpired:
            _kill_group(process)
            raise StepExecutionError(role, team) from None
        if stderr:
            text = stderr.decode("utf-8", "replace")
            logger.error("step stderr role=%s team=%s\n%s", role.value, team, text)
        if process.returncode == EXIT_MISSING:
            raise MissingImplementation
        if process.returncode == EXIT_ERROR:
            detail = _refusal_detail(stdout)
            if detail:
                raise StepRefusal(detail)
            raise StepExecutionError(role, team)
        if process.returncode != EXIT_OK:
            raise StepExecutionError(role, team)
        try:
            result = json.loads(stdout.decode("utf-8"))
        except json.JSONDecodeError as error:
            raise StepExecutionError(role, team) from error
        if not isinstance(result, dict):
            raise StepExecutionError(role, team)
        return result


def execute(payload: dict[str, Any]) -> dict[str, Any]:
    """Выполняет шаг внутри дочернего процесса"""
    operation = payload["operation"]
    model = SchedulingModel(payload["model"])
    team = payload["team"]
    importer = ImplementationImporter()
    codec = GraphCodec()
    if operation == "generate":
        return _generate(importer, codec, model, team, payload)
    if operation == "validate":
        return _validate(importer, codec, model, team, payload)
    if operation == "build_schedule":
        return _schedule(importer, codec, model, team, payload)
    raise RuntimeError(operation)


def _generate(importer, codec, model, team, payload) -> dict[str, Any]:
    """Вызывает генератор и возвращает изображение и сериализованный граф"""
    generator = importer.load(model, Role.generator, team)
    if generator is None:
        raise MissingImplementation
    parameters = _PARAMETER_TYPES[model].model_validate(payload["parameters"])
    generated = generator.generate(parameters)
    if not isinstance(generated.graph, nx.DiGraph) or not isinstance(
        generated.image, bytes
    ):
        raise TypeError("generate")
    return {
        "image": b64encode(generated.image).decode("ascii"),
        "graph": codec.serialize(generated.graph).root,
    }


def _validate(importer, codec, model, team, payload) -> dict[str, Any]:
    """Вызывает валидатор и возвращает число компонентов, цикл и метод задачи"""
    validator = importer.load(model, Role.validator, team)
    if validator is None:
        raise MissingImplementation
    graph = codec.restore(SerializedGraph.model_validate(payload["graph"]))
    component_count = validator.component_count(graph)
    cycle = validator.cycle(graph)
    if isinstance(component_count, bool) or not isinstance(component_count, int):
        raise TypeError("component_count")
    if not isinstance(cycle, (list, tuple)) or not all(
        isinstance(name, str) for name in cycle
    ):
        raise TypeError("cycle")
    extra = _model_value(validator, model, graph)
    return {
        "component_count": component_count,
        "cycle": list(cycle),
        "extra": extra,
    }


def _schedule(importer, codec, model, team, payload) -> dict[str, Any]:
    """Вызывает стратегию и возвращает длительность, число исполнителей и ленты"""
    builder = importer.load(model, Role.strategy, team)
    if builder is None:
        raise MissingImplementation
    graph = codec.restore(SerializedGraph.model_validate(payload["graph"]))
    if model is SchedulingModel.level:
        schedule = builder.build(graph, payload["executor_count"])
    elif model is SchedulingModel.lexicographic:
        edges = [tuple(pair) for pair in payload["transitive_edges"]]
        schedule = builder.build(graph, edges)
    else:
        schedule = builder.build(graph)
    lanes = []
    for index in range(schedule.executor_count):
        lane = []
        for item in schedule.get_schedule_for_executor(index):
            lane.append(
                {
                    "task_name": item.task_name,
                    "start": item.start,
                    "duration": item.duration,
                    "is_downtime": item.is_downtime,
                }
            )
        lanes.append(lane)
    return {
        "duration": schedule.duration,
        "executor_count": schedule.executor_count,
        "lanes": lanes,
    }


def _model_value(validator, model: SchedulingModel, graph: nx.DiGraph):
    """Вызывает метод выбранной модели и проверяет тип результата"""
    if model is SchedulingModel.level:
        value = validator.has_structure_violation(graph)
        if not isinstance(value, bool):
            raise TypeError("has_structure_violation")
        return value
    if model is SchedulingModel.lexicographic:
        value = validator.transitive_edges(graph)
        if not _pairs(value, str, str):
            raise TypeError("transitive_edges")
        return [list(pair) for pair in value]
    value = validator.critical_path(graph)
    if not _critical_path(value):
        raise TypeError("critical_path")
    path, duration = value
    return [list(path), duration]


def _critical_path(value) -> bool:
    """Пара из списка имён пути и его длительности"""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return False
    path, duration = value
    if not isinstance(path, (list, tuple)):
        return False
    if not all(isinstance(name, str) and name != "" for name in path):
        return False
    if isinstance(duration, bool) or not isinstance(duration, (int, float)):
        return False
    if not path:
        return duration == 0
    return duration > 0


def _pairs(value, first, second) -> bool:
    """Проверяет, что значение — перечень пар допустимых типов"""
    if not isinstance(value, (list, tuple)):
        return False
    for pair in value:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            return False
        left_ok = isinstance(pair[0], first)
        right = pair[1]
        right_ok = not isinstance(right, bool) and isinstance(right, second)
        if not left_ok or not right_ok:
            return False
    return True


def _refusal_detail(stdout: bytes) -> str:
    """Текст исключения из ответа процесса. Пустая строка, если текста нет."""
    try:
        body = json.loads(stdout.decode("utf-8"))
    except UnicodeError, json.JSONDecodeError:
        return ""
    if not isinstance(body, dict):
        return ""
    detail = body.get("detail")
    if not isinstance(detail, str):
        return ""
    return detail.strip()


def _kill_group(process: subprocess.Popen) -> None:
    """Посылает SIGKILL группе процесса и дожидается завершения"""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def main() -> int:
    """Читает запрос из стандартного ввода и пишет результат в стандартный вывод"""
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        result = execute(payload)
    except MissingImplementation:
        json.dump({"outcome": "missing"}, sys.stdout)
        return EXIT_MISSING
    except Exception as error:
        traceback.print_exc(file=sys.stderr)
        json.dump({"outcome": "error", "detail": str(error).strip()}, sys.stdout)
        return EXIT_ERROR
    json.dump(result, sys.stdout)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
