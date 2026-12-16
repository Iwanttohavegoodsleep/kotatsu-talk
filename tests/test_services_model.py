"""Fix round 1 (evaluator should-fix): the no_model hint must name the configured model."""

from fastapi.testclient import TestClient

from test_services import World
from tutor.app import app, get_services


def test_no_model_reports_which_model_is_missing(tmp_path):
    w = World(voice_up=True, ollama_up=True, models=["other:1b"])
    m = w.manager(tmp_path)
    m.model = "my-custom:7b"
    app.dependency_overrides[get_services] = lambda: m
    try:
        r = TestClient(app).get("/api/services")
    finally:
        app.dependency_overrides.pop(get_services, None)
    assert r.json()["local_llm"] == "no_model"
    assert r.json()["model"] == "my-custom:7b"


def test_model_field_only_when_missing(tmp_path):
    w = World(voice_up=True, ollama_up=True)
    m = w.manager(tmp_path)
    app.dependency_overrides[get_services] = lambda: m
    try:
        r = TestClient(app).get("/api/services")
    finally:
        app.dependency_overrides.pop(get_services, None)
    assert "model" not in r.json()
