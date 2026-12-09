from base64 import b64encode

from schedule_board.controller.requests.generation_request import GenerationRequest
from schedule_board.controller.requests.level_schedule_request import (
    LevelScheduleRequest,
)
from schedule_board.controller.requests.lexicographic_schedule_request import (
    LexicographicScheduleRequest,
)
from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.controller.requests.schedule_request import ScheduleRequest
from schedule_board.controller.requests.validation_request import ValidationRequest
from schedule_board.controller.results.generation_result import GenerationResult
from schedule_board.controller.results.schedule_result import ScheduleResult
from schedule_board.controller.results.validation_result import ValidationResult
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task
from schedule_board.gantt_builder import GanttBuilder
from schedule_board.graph_codec import GraphCodec, GraphRestoreError
from schedule_board.step_process import MissingImplementation, StepProcess, StepRefusal

_PARAMETER_TYPES = {
    SchedulingModel.level: LevelGenerationParameters,
    SchedulingModel.lexicographic: LexicographicGenerationParameters,
    SchedulingModel.critical_path: CriticalPathGenerationParameters,
}


class InvalidStep(Exception):
    """Шаг не начат"""

    def __init__(self, detail: str) -> None:
        """Сохраняет пояснение, которое контроллер отдаёт в ответе"""
        self.detail = detail
        super().__init__(detail)


class ApplicationService:
    """Проверяет запрос шага и запускает роль в дочернем процессе"""

    def __init__(
        self,
        step_process: StepProcess | None = None,
        codec: GraphCodec | None = None,
        gantt_builder: GanttBuilder | None = None,
    ) -> None:
        """Подставляет процесс шага, кодек и построитель диаграммы"""
        self._step = step_process if step_process is not None else StepProcess()
        self._codec = codec if codec is not None else GraphCodec()
        self._gantt = gantt_builder if gantt_builder is not None else GanttBuilder()

    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Запускает генератор и возвращает изображение и сериализованный граф"""
        self._require_team(request.team)
        expected = _PARAMETER_TYPES[request.model]
        if type(request.parameters) is not expected:
            raise InvalidStep("Класс параметров не совпадает с видом задачи.")
        self._require_generation_bounds(request)
        outcome = self._run(
            {
                "operation": "generate",
                "model": request.model.value,
                "team": request.team,
                "parameters": request.parameters.model_dump(mode="json"),
            }
        )
        return GenerationResult(image=outcome["image"], graph=outcome["graph"])

    def validate(self, request: ValidationRequest) -> ValidationResult:
        """Запускает валидатор и возвращает текст заключения"""
        self._require_team(request.team)
        graph = self._restore(request.graph)
        vertex_count = graph.number_of_nodes()
        outcome = self._run(
            {
                "operation": "validate",
                "model": request.model.value,
                "team": request.team,
                "graph": request.graph.root,
            }
        )
        report = _report(
            request.model,
            vertex_count,
            outcome["component_count"],
            outcome["cycle"],
            outcome["extra"],
        )
        edges = []
        if request.model is SchedulingModel.lexicographic:
            edges = [list(pair) for pair in outcome["extra"]]
        return ValidationResult(report=report, transitive_edges=edges)

    def build_schedule(self, request: ScheduleRequest) -> ScheduleResult:
        """Запускает стратегию и возвращает длительность и изображение диаграммы"""
        self._require_team(request.team)
        self._require_schedule_class(request)
        executor_count = None
        if request.model is SchedulingModel.level:
            executor_count = request.executor_count
            if not _positive_int(executor_count):
                raise InvalidStep("Число исполнителей — целое не меньше одного.")
        if request.model is SchedulingModel.lexicographic and not _edge_pairs(
            request.transitive_edges
        ):
            raise InvalidStep("Перечень транзитивных дуг задан недопустимым значением.")
        graph = self._restore(request.graph)
        if (
            request.model is SchedulingModel.level
            and executor_count > graph.number_of_nodes()
        ):
            raise InvalidStep("Число исполнителей больше числа вершин графа.")
        payload = {
            "operation": "build_schedule",
            "model": request.model.value,
            "team": request.team,
            "graph": request.graph.root,
        }
        if executor_count is not None:
            payload["executor_count"] = executor_count
        if request.model is SchedulingModel.lexicographic:
            payload["transitive_edges"] = [
                list(pair) for pair in request.transitive_edges
            ]
        outcome = self._run(payload)
        schedule = _schedule_from_outcome(outcome)
        image = b64encode(self._gantt.render(schedule)).decode("ascii")
        return ScheduleResult(duration=schedule.duration, image=image)

    def _run(self, payload: dict) -> dict:
        """Запускает процесс шага.

        Отсутствие реализации становится ``InvalidStep``. Текст исключения роли
        тоже становится ``InvalidStep``.
        """
        try:
            return self._step.run(payload)
        except MissingImplementation:
            raise InvalidStep("Реализация не найдена.") from None
        except StepRefusal as error:
            raise InvalidStep(error.detail) from None

    def _restore(self, serialized):
        """Восстанавливает граф запроса"""
        try:
            return self._codec.restore(serialized)
        except GraphRestoreError:
            raise InvalidStep("Сериализованный граф не восстанавливается.") from None

    def _require_team(self, team: str) -> None:
        """Требует непустое имя реализации"""
        if not isinstance(team, str) or team == "":
            raise InvalidStep("Не передано имя реализации.")

    def _require_generation_bounds(self, request: GenerationRequest) -> None:
        """Проверяет числовые границы параметров генерации"""
        parameters = request.parameters
        if not _in_range(parameters.vertex_count, 1, 50):
            raise InvalidStep("Количество вершин — целое от 1 до 50 включительно.")
        if (
            not _in_range(parameters.component_count, 1, 10)
            or parameters.component_count > parameters.vertex_count
        ):
            raise InvalidStep(
                "Количество компонентов связности — целое от 1 до 10 и не больше количества вершин."
            )
        if request.model is not SchedulingModel.critical_path:
            return
        durations_ok = _in_range(parameters.min_duration, 1, 20) and _in_range(
            parameters.max_duration, 1, 20
        )
        if not durations_ok:
            raise InvalidStep("Длительности работ — целые от 1 до 20 включительно.")
        if parameters.min_duration > parameters.max_duration:
            raise InvalidStep("Минимальная длительность не превосходит максимальную.")

    def _require_schedule_class(self, request: ScheduleRequest) -> None:
        """Проверяет, что класс запроса совпадает с видом задачи"""
        if request.model is SchedulingModel.level:
            if type(request) is not LevelScheduleRequest:
                raise InvalidStep("Класс запроса не совпадает с видом задачи.")
            return
        if request.model is SchedulingModel.lexicographic:
            if type(request) is not LexicographicScheduleRequest:
                raise InvalidStep("Класс запроса не совпадает с видом задачи.")
            return
        if type(request) is not ScheduleRequest:
            raise InvalidStep("Класс запроса не совпадает с видом задачи.")


def _edge_pairs(value) -> bool:
    """Перечень пар непустых строк. Логическое значение строкой не считается."""
    if not isinstance(value, list):
        return False
    for pair in value:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            return False
        left, right = pair
        if (
            not isinstance(left, str)
            or not isinstance(right, str)
            or left == ""
            or right == ""
        ):
            return False
    return True


def _positive_int(value) -> bool:
    """Целое не меньше одного. Логическое значение числом не считается."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _in_range(value, low: int, high: int) -> bool:
    """Целое в закрытом диапазоне. Логическое значение числом не считается."""
    return (
        isinstance(value, int) and not isinstance(value, bool) and low <= value <= high
    )


def _schedule_from_outcome(outcome: dict) -> Schedule:
    """Собирает расписание из длительности, числа исполнителей и лент ответа"""
    lanes = []
    for raw_lane in outcome["lanes"]:
        lane = [
            ScheduleItem(
                (
                    None
                    if item["is_downtime"]
                    else Task(item["task_name"], item["duration"])
                ),
                item["start"],
                item["duration"],
            )
            for item in raw_lane
        ]
        lanes.append(lane)
    return Schedule(outcome["duration"], outcome["executor_count"], lanes)


def _report(model, vertex_count, component_count, cycle, extra) -> str:
    """Собирает текст заключения из числа вершин и значений методов валидатора"""
    lines = [
        f"Количество вершин: {vertex_count}",
        f"Количество компонентов связности: {component_count}",
    ]
    names = list(cycle)
    if names:
        shown = (
            names if names[0] == names[-1] and len(names) > 1 else [*names, names[0]]
        )
        lines.append("Цикл: " + " → ".join(shown))
    else:
        lines.append("Цикл: цикла нет")
    if model is SchedulingModel.level:
        mark = "есть" if extra else "нет"
        lines.append(f"Нарушение структуры обратно ориентированного дерева: {mark}")
    elif model is SchedulingModel.lexicographic:
        if extra:
            pairs = ", ".join(f"{left} → {right}" for left, right in extra)
            lines.append(f"Транзитивные дуги: {pairs}")
        else:
            lines.append("Транзитивные дуги: нет")
    else:
        path, length = extra
        if path:
            lines.append("Критический путь: " + " → ".join(path))
            lines.append(f"Длительность критического пути: {length}")
        else:
            lines.append("Критический путь: нет")
    return "\n".join(lines)
