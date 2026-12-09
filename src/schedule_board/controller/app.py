import json
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from schedule_board.application_service import ApplicationService, InvalidStep
from schedule_board.controller.problems.implementation_failure import (
    ImplementationFailure,
)
from schedule_board.controller.problems.invalid_step_request import InvalidStepRequest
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
from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.importer import ImplementationImporter
from schedule_board.step_process import StepExecutionError

MAX_BODY_BYTES = 256 * 1024

_PARAMETER_TYPES = {
    SchedulingModel.level: LevelGenerationParameters,
    SchedulingModel.lexicographic: LexicographicGenerationParameters,
    SchedulingModel.critical_path: CriticalPathGenerationParameters,
}

logger = logging.getLogger("schedule_board.controller")
_PAGE = Path(__file__).resolve().parent.parent / "page" / "index.html"


class Controller:
    """Принимает запрос страницы или шага и возвращает ответ"""

    def __init__(
        self, service: ApplicationService, importer: ImplementationImporter
    ) -> None:
        self._service = service
        self._importer = importer

    def deliver_page(self) -> HTMLResponse:
        """Отдаёт страницу вместе с именами команд"""
        catalog = {
            model.value: {
                role.value: self._importer.team_names(model, role) for role in Role
            }
            for model in SchedulingModel
        }
        html = _PAGE.read_text(encoding="utf-8")
        html = html.replace("__TEAM_CATALOG__", json.dumps(catalog, ensure_ascii=True))
        return HTMLResponse(html)

    def generate(self, body: bytes) -> JSONResponse:
        """Принимает генерацию и возвращает результат либо описание проблемы"""
        refused = self._refuse_large(body)
        if refused is not None:
            return refused
        try:
            request = _generation_request(_json_object(body))
            result = self._service.generate(request)
        except InvalidStep as error:
            return _invalid(error.detail)
        except StepExecutionError as error:
            return _failure(error)
        return JSONResponse(result.model_dump(mode="json"))

    def validate(self, body: bytes) -> JSONResponse:
        """Принимает проверку и возвращает заключение либо описание проблемы"""
        refused = self._refuse_large(body)
        if refused is not None:
            return refused
        try:
            request = _validation_request(_json_object(body))
            result = self._service.validate(request)
        except InvalidStep as error:
            return _invalid(error.detail)
        except StepExecutionError as error:
            return _failure(error)
        return JSONResponse(result.model_dump(mode="json"))

    def build_schedule(self, body: bytes) -> JSONResponse:
        """Принимает построение и возвращает длительность и диаграмму либо описание проблемы"""
        refused = self._refuse_large(body)
        if refused is not None:
            return refused
        try:
            request = _schedule_request(_json_object(body))
            result = self._service.build_schedule(request)
        except InvalidStep as error:
            return _invalid(error.detail)
        except StepExecutionError as error:
            return _failure(error)
        return JSONResponse(result.model_dump(mode="json"))

    def _refuse_large(self, body: bytes) -> JSONResponse | None:
        """Отказывает запросу, тело которого больше 256 КБ"""
        if len(body) > MAX_BODY_BYTES:
            return _invalid("Тело запроса больше 256 КБ.")
        return None


def create_app(
    service: ApplicationService | None = None,
    importer: ImplementationImporter | None = None,
) -> FastAPI:
    """Собирает приложение с маршрутами страницы и трёх шагов"""
    controller = Controller(
        service if service is not None else ApplicationService(),
        importer if importer is not None else ImplementationImporter(),
    )
    app = FastAPI()

    @app.get("/")
    def deliver_page() -> HTMLResponse:
        """Отдаёт страницу"""
        return controller.deliver_page()

    @app.post("/generate")
    def generate(body: bytes = Depends(_read_body)) -> JSONResponse:
        """Выполняет генерацию"""
        return controller.generate(body)

    @app.post("/validate")
    def validate(body: bytes = Depends(_read_body)) -> JSONResponse:
        """Выполняет проверку"""
        return controller.validate(body)

    @app.post("/schedule")
    def build_schedule(body: bytes = Depends(_read_body)) -> JSONResponse:
        """Выполняет построение расписания"""
        return controller.build_schedule(body)

    page = Path(__file__).resolve().parent.parent / "page"
    app.mount("/static", StaticFiles(directory=page), name="static")
    return app


async def _read_body(request: Request) -> bytes:
    """Читает тело запроса до обработчика шага"""
    return await request.body()


def _json_object(body: bytes) -> dict:
    """Разбирает тело как объект JSON запроса шага"""
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise InvalidStep("Тело запроса не является запросом шага.") from None
    if not isinstance(data, dict):
        raise InvalidStep("Тело запроса не является запросом шага.")
    return data


def _generation_request(data: dict) -> GenerationRequest:
    """Собирает запрос генерации из полей объекта"""
    model = _model(data)
    team = _team(data)
    raw = data.get("parameters")
    if not isinstance(raw, dict):
        raise InvalidStep("Параметры генерации не заданы.")
    parameter_type = _PARAMETER_TYPES[model]
    if set(raw) != set(parameter_type.model_fields):
        raise InvalidStep("Класс параметров не совпадает с видом задачи.")
    try:
        parameters = parameter_type.model_validate(raw)
    except ValidationError:
        raise InvalidStep(
            "Параметры генерации заданы недопустимым значением."
        ) from None
    return GenerationRequest(team=team, model=model, parameters=parameters)


def _validation_request(data: dict) -> ValidationRequest:
    """Собирает запрос проверки из полей объекта"""
    if not isinstance(data.get("graph"), dict):
        raise InvalidStep("Сериализованный граф не восстанавливается.")
    return ValidationRequest(team=_team(data), model=_model(data), graph=data["graph"])


def _schedule_request(data: dict) -> ScheduleRequest:
    """Собирает запрос построения из полей объекта"""
    model = _model(data)
    team = _team(data)
    if not isinstance(data.get("graph"), dict):
        raise InvalidStep("Сериализованный граф не восстанавливается.")
    if model is SchedulingModel.level:
        if "transitive_edges" in data:
            raise InvalidStep("Класс запроса не совпадает с видом задачи.")
        if "executor_count" not in data:
            raise InvalidStep("Число исполнителей не задано.")
        count = data["executor_count"]
        if isinstance(count, bool) or not isinstance(count, int):
            raise InvalidStep("Число исполнителей — целое не меньше одного.")
        return LevelScheduleRequest(
            team=team,
            model=model,
            graph=data["graph"],
            executor_count=count,
        )
    if model is SchedulingModel.lexicographic:
        if "executor_count" in data:
            raise InvalidStep("Класс запроса не совпадает с видом задачи.")
        if "transitive_edges" not in data:
            raise InvalidStep("Перечень транзитивных дуг не задан.")
        edges = data["transitive_edges"]
        if not _edge_pairs(edges):
            raise InvalidStep("Перечень транзитивных дуг задан недопустимым значением.")
        return LexicographicScheduleRequest(
            team=team,
            model=model,
            graph=data["graph"],
            transitive_edges=edges,
        )
    if "executor_count" in data or "transitive_edges" in data:
        raise InvalidStep("Класс запроса не совпадает с видом задачи.")
    return ScheduleRequest(team=team, model=model, graph=data["graph"])


def _edge_pairs(value) -> bool:
    """Перечень пар непустых строк"""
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


def _model(data: dict) -> SchedulingModel:
    """Читает вид задачи"""
    try:
        return SchedulingModel(data["model"])
    except KeyError, ValueError:
        raise InvalidStep("Неизвестный вид задачи.") from None


def _team(data: dict) -> str:
    """Читает имя реализации"""
    team = data.get("team")
    if not isinstance(team, str) or team == "":
        raise InvalidStep("Не передано имя реализации.")
    return team


def _invalid(detail: str) -> JSONResponse:
    """Ответ 422 с текстом причины"""
    body = InvalidStepRequest(detail=detail)
    return JSONResponse(
        status_code=422,
        content=body.model_dump(),
        media_type="application/problem+json",
    )


def _failure(error: StepExecutionError) -> JSONResponse:
    """Ответ 500 с ролью и командой"""
    logger.error("step failed role=%s team=%s", error.role.value, error.team)
    body = ImplementationFailure(
        detail="Реализация не завершила шаг.",
        role=error.role.value,
        team=error.team,
    )
    return JSONResponse(
        status_code=500,
        content=body.model_dump(),
        media_type="application/problem+json",
    )


app = create_app()
