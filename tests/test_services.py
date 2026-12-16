"""Acceptance tests: the app checks its services and starts them on request
(spec docs/specs/2026-12-16-app-manages-services-design.md).

No real processes, no network: a fake spawner and httpx.MockTransport stand in.
"""

import httpx
import pytest
from fastapi.testclient import TestClient

from tutor.app import app, get_services
from tutor.services import ServiceManager

VOICE_URL = "http://127.0.0.1:50021"
OLLAMA_URL = "http://127.0.0.1:11434"


class FakeProc:
    def __init__(self, args):
        self.args = args
        self.terminated = False
        self.exit_code = None  # None = still running

    def poll(self):
        return self.exit_code

    def terminate(self):
        self.terminated = True
        self.exit_code = 0

    def wait(self, timeout=None):
        return self.exit_code

    def kill(self):
        self.terminate()


class World:
    """What is 'running' on this fake computer."""

    def __init__(self, voice_up=False, ollama_up=False, models=("qwen3.5:9b",), voice_installed=True, ollama_installed=True):
        self.voice_up = voice_up
        self.ollama_up = ollama_up
        self.models = list(models)
        self.voice_installed = voice_installed
        self.ollama_installed = ollama_installed
        self.spawned: list[FakeProc] = []

    def handler(self, req: httpx.Request) -> httpx.Response:
        if req.url.port == 50021:
            if not self.voice_up:
                raise httpx.ConnectError("refused", request=req)
            return httpx.Response(200, json="0.26.2")
        if req.url.port == 11434:
            if not self.ollama_up:
                raise httpx.ConnectError("refused", request=req)
            return httpx.Response(200, json={"models": [{"name": m} for m in self.models]})
        raise AssertionError(f"unexpected request {req.url}")

    def spawn(self, args, log_path):
        p = FakeProc(list(args))
        self.spawned.append(p)
        return p

    def which(self, name):
        return "/usr/bin/ollama" if (name == "ollama" and self.ollama_installed) else None

    def manager(self, tmp_path):
        vdir = tmp_path / "voicevox_engine"
        if self.voice_installed:
            vdir.mkdir()
            run = vdir / "run"
            run.write_text("#!/bin/sh\n")
            run.chmod(0o755)
        return ServiceManager(
            voicevox_url=VOICE_URL,
            voicevox_dir=vdir,
            ollama_url=OLLAMA_URL,
            model="qwen3.5:9b",
            log_dir=tmp_path / "logs",
            transport=httpx.MockTransport(self.handler),
            spawn=self.spawn,
            which=self.which,
        )


async def test_nothing_started_on_check(tmp_path):
    w = World()
    m = w.manager(tmp_path)
    assert await m.status() == {"voice": "off", "local_llm": "off"}
    assert w.spawned == []  # checking never starts anything


async def test_all_running(tmp_path):
    w = World(voice_up=True, ollama_up=True)
    assert await w.manager(tmp_path).status() == {"voice": "ok", "local_llm": "ok"}


async def test_not_installed(tmp_path):
    w = World(voice_installed=False, ollama_installed=False)
    assert await w.manager(tmp_path).status() == {"voice": "not_installed", "local_llm": "not_installed"}


async def test_model_missing(tmp_path):
    w = World(voice_up=True, ollama_up=True, models=["other:1b"])
    assert (await w.manager(tmp_path).status())["local_llm"] == "no_model"


async def test_start_voice_binds_localhost_then_ok(tmp_path):
    w = World()
    m = w.manager(tmp_path)
    await m.start("voice")
    assert len(w.spawned) == 1
    args = w.spawned[0].args
    assert args[0].endswith("voicevox_engine/run")
    assert args[args.index("--host") + 1] == "127.0.0.1"
    assert args[args.index("--port") + 1] == "50021"
    assert "0.0.0.0" not in " ".join(args)
    assert (await m.status())["voice"] == "starting"
    w.voice_up = True
    assert (await m.status())["voice"] == "ok"


async def test_start_ollama_runs_serve(tmp_path):
    w = World()
    m = w.manager(tmp_path)
    await m.start("local_llm")
    assert w.spawned[0].args[:2] == ["/usr/bin/ollama", "serve"]
    assert (await m.status())["local_llm"] == "starting"


async def test_start_when_already_running_does_nothing(tmp_path):
    w = World(voice_up=True, ollama_up=True)
    m = w.manager(tmp_path)
    await m.start("voice")
    await m.start("local_llm")
    assert w.spawned == []


async def test_start_twice_spawns_once(tmp_path):
    w = World()
    m = w.manager(tmp_path)
    await m.start("voice")
    await m.start("voice")
    assert len(w.spawned) == 1


async def test_process_exits_is_failed(tmp_path):
    w = World()
    m = w.manager(tmp_path)
    await m.start("voice")
    w.spawned[0].exit_code = 1
    assert (await m.status())["voice"] == "failed"


async def test_failed_start_can_be_retried_by_pressing_again(tmp_path):
    w = World()
    m = w.manager(tmp_path)
    await m.start("voice")
    w.spawned[0].exit_code = 1
    assert (await m.status())["voice"] == "failed"
    await m.start("voice")
    assert len(w.spawned) == 2
    assert (await m.status())["voice"] == "starting"


async def test_start_not_installed_spawns_nothing(tmp_path):
    w = World(voice_installed=False)
    m = w.manager(tmp_path)
    await m.start("voice")
    assert w.spawned == []
    assert (await m.status())["voice"] == "not_installed"


async def test_stop_started_stops_only_ours(tmp_path):
    w = World(ollama_up=True)  # Ollama was already running: not ours
    m = w.manager(tmp_path)
    await m.start("voice")
    await m.start("local_llm")
    assert len(w.spawned) == 1
    m.stop_started()
    assert w.spawned[0].terminated


async def test_unknown_service_raises(tmp_path):
    with pytest.raises(ValueError):
        await World().manager(tmp_path).start("nope")


# --- HTTP layer -------------------------------------------------------------


@pytest.fixture
def http(tmp_path):
    w = World()
    m = w.manager(tmp_path)
    app.dependency_overrides[get_services] = lambda: m
    yield TestClient(app), w
    app.dependency_overrides.pop(get_services, None)


def test_api_services_reports_status_without_paths(http, tmp_path):
    c, _ = http
    r = c.get("/api/services")
    assert r.status_code == 200
    assert r.json() == {"voice": "off", "local_llm": "off"}
    assert str(tmp_path) not in r.text


def test_api_start_voice(http):
    c, w = http
    r = c.post("/api/services/voice/start")
    assert r.status_code == 200
    assert r.json()["voice"] == "starting"
    assert len(w.spawned) == 1


def test_api_start_unknown_is_404(http):
    c, w = http
    assert c.post("/api/services/nope/start").status_code == 404
    assert w.spawned == []


def test_api_health_unchanged(http):
    c, _ = http
    assert set(c.get("/api/health").json()) == {"status", "cloud_available", "cloud_host"}
