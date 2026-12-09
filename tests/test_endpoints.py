import json

from fastapi.testclient import TestClient

from schedule_board.controller.app import create_app
from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel


def test_page_lists_demo_for_every_role():
    response = TestClient(create_app()).get("/")
    assert response.status_code == 200
    start = response.text.index('type="application/json">') + len(
        'type="application/json">'
    )
    catalog = json.loads(response.text[start:].split("</script>", 1)[0])
    for model in SchedulingModel:
        for role in Role:
            assert "demo" in catalog[model.value][role.value]


def test_endpoints_honor_success_contract():
    client = TestClient(create_app())
    generated = client.post(
        "/generate",
        json={
            "model": "level",
            "team": "demo",
            "parameters": {
                "vertex_count": 1,
                "component_count": 1,
                "has_cycle": False,
                "has_structure_violation": False,
            },
        },
    )
    assert generated.status_code == 200
    body = generated.json()
    assert body["image"]
    assert body["graph"]

    checked = client.post(
        "/validate",
        json={"model": "level", "team": "demo", "graph": body["graph"]},
    )
    assert checked.status_code == 200
    assert isinstance(checked.json()["report"], str)
    assert checked.json()["report"]

    scheduled = client.post(
        "/schedule",
        json={
            "model": "level",
            "team": "demo",
            "graph": body["graph"],
            "executor_count": 1,
        },
    )
    assert scheduled.status_code == 200
    scheduled_body = scheduled.json()
    assert "duration" in scheduled_body
    assert scheduled_body["image"]

    lex_graph = client.post(
        "/generate",
        json={
            "model": "lexicographic",
            "team": "demo",
            "parameters": {
                "vertex_count": 1,
                "component_count": 1,
                "has_cycle": False,
                "has_transitive_edges": False,
            },
        },
    ).json()["graph"]
    lex_check = client.post(
        "/validate",
        json={"model": "lexicographic", "team": "demo", "graph": lex_graph},
    )
    assert lex_check.status_code == 200
    assert lex_check.json()["transitive_edges"] == []
    lex_schedule = client.post(
        "/schedule",
        json={
            "model": "lexicographic",
            "team": "demo",
            "graph": lex_graph,
            "transitive_edges": lex_check.json()["transitive_edges"],
        },
    )
    assert lex_schedule.status_code == 200
    missing_edges = client.post(
        "/schedule",
        json={"model": "lexicographic", "team": "demo", "graph": lex_graph},
    )
    assert missing_edges.status_code == 422
    assert missing_edges.json()["detail"] == "Перечень транзитивных дуг не задан."


def test_body_over_256_kib_is_422_without_role():
    client = TestClient(create_app())
    response = client.post("/generate", content=b"{" + b" " * 300_000)
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["type"] == "/problems/invalid-step-request"
    assert body["status"] == 422
    assert "role" not in body
    assert "team" not in body


def _boom_team(tmp_path, body: str):
    team = tmp_path / "level" / "generator" / "boom"
    team.mkdir(parents=True)
    (team / "__init__.py").write_text("", encoding="utf-8")
    (team / "generator.py").write_text(body, encoding="utf-8")


def _generate_boom(monkeypatch, tmp_path):
    monkeypatch.setenv("SCHEDULE_BOARD_IMPLEMENTATIONS", str(tmp_path))
    client = TestClient(create_app())
    return client.post(
        "/generate",
        json={
            "model": "level",
            "team": "boom",
            "parameters": {
                "vertex_count": 1,
                "component_count": 1,
                "has_cycle": False,
                "has_structure_violation": False,
            },
        },
    )


def test_role_exception_text_is_shown(monkeypatch, tmp_path):
    _boom_team(
        tmp_path,
        "from schedule_board.domain.roles import GraphGenerator as Base\n\n"
        "class GraphGenerator(Base):\n"
        "    def generate(self, parameters):\n"
        '        raise ValueError("В орграфе есть цикл, расписания нет.")\n',
    )
    response = _generate_boom(monkeypatch, tmp_path)
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["type"] == "/problems/invalid-step-request"
    assert body["status"] == 422
    assert body["detail"] == "В орграфе есть цикл, расписания нет."
    assert "role" not in body
    assert "team" not in body


def test_role_exception_without_text_is_500(monkeypatch, tmp_path):
    _boom_team(
        tmp_path,
        "from schedule_board.domain.roles import GraphGenerator as Base\n\n"
        "class GraphGenerator(Base):\n"
        "    def generate(self, parameters):\n"
        "        raise RuntimeError()\n",
    )
    response = _generate_boom(monkeypatch, tmp_path)
    assert response.status_code == 500
    body = response.json()
    assert body["type"] == "/problems/implementation-failure"
    assert body["role"] == "generator"
    assert body["team"] == "boom"
