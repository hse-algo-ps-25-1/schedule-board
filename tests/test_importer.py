from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.domain.roles import GraphGenerator
from schedule_board.importer import ImplementationImporter


def test_team_names_skip_python_cache():
    importer = ImplementationImporter()
    names = importer.team_names(SchedulingModel.critical_path, Role.generator)
    assert "demo" in names
    assert "__pycache__" not in names
    assert (
        importer.load(SchedulingModel.critical_path, Role.generator, "__pycache__")
        is None
    )


def test_load_demo_and_missing_name():
    importer = ImplementationImporter()
    loaded = importer.load(SchedulingModel.level, Role.generator, "demo")
    assert isinstance(loaded, GraphGenerator)
    assert importer.load(SchedulingModel.level, Role.generator, "no-such-team") is None
