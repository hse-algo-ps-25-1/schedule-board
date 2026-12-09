import networkx as nx

from schedule_board.application_service import ApplicationService, InvalidStep
from schedule_board.controller.requests.generation_request import GenerationRequest
from schedule_board.controller.requests.level_schedule_request import (
    LevelScheduleRequest,
)
from schedule_board.controller.requests.lexicographic_schedule_request import (
    LexicographicScheduleRequest,
)
from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.controller.requests.validation_request import ValidationRequest
from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.domain.schedule import Schedule
from schedule_board.graph_codec import GraphCodec
from schedule_board.step_process import StepExecutionError


class FakeStep:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def run(self, payload):
        self.calls.append(payload)
        if self.error is not None:
            raise self.error
        return self.result


class RecordingGantt:
    def __init__(self):
        self.schedule = None

    def render(self, schedule):
        self.schedule = schedule
        return b"\x89PNG\r\n\x1a\n"


def _level_parameters(**overrides):
    values = {
        "vertex_count": 2,
        "component_count": 1,
        "has_cycle": False,
        "has_structure_violation": False,
    }
    values.update(overrides)
    return LevelGenerationParameters(**values)


def _graph(nodes=("a",)):
    graph = nx.DiGraph()
    graph.add_nodes_from(nodes)
    return GraphCodec().serialize(graph)


def test_generation_returns_step_image_and_graph():
    serialized = _graph()
    step = FakeStep({"image": "abc", "graph": serialized.root})
    service = ApplicationService(step)
    request = GenerationRequest(
        team="demo",
        model=SchedulingModel.level,
        parameters=_level_parameters(),
    )
    result = service.generate(request)
    assert step.calls[0]["parameters"]["vertex_count"] == 2
    assert result.image == "abc"
    assert result.graph.root == serialized.root


def test_step_does_not_start_for_invalid_request():
    step = FakeStep({"image": "abc", "graph": {}})
    service = ApplicationService(step)
    graph = _graph(("a",))
    requests = [
        GenerationRequest(
            team="", model=SchedulingModel.level, parameters=_level_parameters()
        ),
        GenerationRequest(
            team="demo",
            model=SchedulingModel.level,
            parameters=LexicographicGenerationParameters(
                vertex_count=1,
                component_count=1,
                has_cycle=False,
                has_transitive_edges=False,
            ),
        ),
        GenerationRequest(
            team="demo",
            model=SchedulingModel.level,
            parameters=_level_parameters(vertex_count=0),
        ),
        ValidationRequest(
            team="demo", model=SchedulingModel.level, graph={"nodes": "bad"}
        ),
        LevelScheduleRequest(
            team="demo",
            model=SchedulingModel.level,
            graph=graph,
            executor_count=0,
        ),
        LevelScheduleRequest(
            team="demo",
            model=SchedulingModel.level,
            graph=graph,
            executor_count=2,
        ),
    ]
    for request in requests:
        step.calls.clear()
        with __import__("pytest").raises(InvalidStep):
            if isinstance(request, GenerationRequest):
                service.generate(request)
            elif isinstance(request, ValidationRequest):
                service.validate(request)
            else:
                service.build_schedule(request)
        assert step.calls == []


def test_validation_report_uses_graph_and_step_values():
    graph = _graph(("a", "b"))
    step = FakeStep(
        {
            "component_count": 1,
            "cycle": [],
            "extra": False,
        }
    )
    service = ApplicationService(step)
    empty = service.validate(
        ValidationRequest(team="demo", model=SchedulingModel.level, graph=graph)
    )
    assert "Количество вершин: 2" in empty.report
    assert "цикла нет" in empty.report
    assert "a" not in empty.report.split("Цикл:", 1)[1]

    step.result = {"component_count": 1, "cycle": ["a", "b"], "extra": True}
    filled = service.validate(
        ValidationRequest(team="demo", model=SchedulingModel.level, graph=graph)
    )
    cycle_line = filled.report.split("Цикл: ", 1)[1].split("\n", 1)[0]
    assert cycle_line == "a → b → a"


def test_critical_path_report_names_path_and_duration():
    graph = _graph(("a", "b"))
    step = FakeStep({"component_count": 1, "cycle": [], "extra": [["a", "b"], 6]})
    service = ApplicationService(step)
    report = service.validate(
        ValidationRequest(team="demo", model=SchedulingModel.critical_path, graph=graph)
    ).report
    assert "Критический путь: a → b" in report
    assert "Длительность критического пути: 6" in report

    step.result = {"component_count": 1, "cycle": ["a", "b"], "extra": [[], 0]}
    absent = service.validate(
        ValidationRequest(team="demo", model=SchedulingModel.critical_path, graph=graph)
    ).report
    assert "Критический путь: нет" in absent
    assert "Длительность критического пути" not in absent


def test_step_error_names_role_and_team():
    step = FakeStep(error=StepExecutionError(Role.generator, "demo"))
    service = ApplicationService(step)
    request = GenerationRequest(
        team="demo",
        model=SchedulingModel.level,
        parameters=_level_parameters(),
    )
    with __import__("pytest").raises(StepExecutionError) as caught:
        service.generate(request)
    assert caught.value.role is Role.generator
    assert caught.value.team == "demo"


def test_schedule_assembles_schedule_for_render():
    graph = _graph(("a",))
    step = FakeStep(
        {
            "duration": 2,
            "executor_count": 1,
            "lanes": [
                [
                    {"task_name": "a", "start": 0, "duration": 1, "is_downtime": False},
                    {"task_name": "", "start": 1, "duration": 1, "is_downtime": True},
                ]
            ],
        }
    )
    gantt = RecordingGantt()
    service = ApplicationService(step, gantt_builder=gantt)
    result = service.build_schedule(
        LevelScheduleRequest(
            team="demo",
            model=SchedulingModel.level,
            graph=graph,
            executor_count=1,
        )
    )
    assert isinstance(gantt.schedule, Schedule)
    assert gantt.schedule.duration == 2
    assert result.duration == gantt.schedule.duration
    assert result.image


def test_lexicographic_validation_returns_transitive_edges():
    graph = _graph(("a", "b"))
    step = FakeStep({"component_count": 1, "cycle": [], "extra": [["a", "b"]]})
    service = ApplicationService(step)
    result = service.validate(
        ValidationRequest(team="demo", model=SchedulingModel.lexicographic, graph=graph)
    )
    assert result.transitive_edges == [["a", "b"]]
    assert "a → b" in result.report

    step.result = {"component_count": 1, "cycle": [], "extra": False}
    level = service.validate(
        ValidationRequest(team="demo", model=SchedulingModel.level, graph=graph)
    )
    assert level.transitive_edges == []


def test_lexicographic_schedule_passes_edges_and_rejects_a_bad_list():
    graph = _graph(("a",))
    step = FakeStep(
        {
            "duration": 1,
            "executor_count": 2,
            "lanes": [
                [{"task_name": "a", "start": 0, "duration": 1, "is_downtime": False}],
                [],
            ],
        }
    )
    service = ApplicationService(step, gantt_builder=RecordingGantt())
    service.build_schedule(
        LexicographicScheduleRequest(
            team="demo",
            model=SchedulingModel.lexicographic,
            graph=graph,
            transitive_edges=[["a", "b"]],
        )
    )
    assert step.calls[0]["transitive_edges"] == [["a", "b"]]
    step.calls.clear()
    with __import__("pytest").raises(InvalidStep):
        service.build_schedule(
            LexicographicScheduleRequest(
                team="demo",
                model=SchedulingModel.lexicographic,
                graph=graph,
                transitive_edges=[[""]],
            )
        )
    assert step.calls == []
