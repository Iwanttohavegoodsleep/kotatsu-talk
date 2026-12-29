import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

import tutor.app as app_module
from tutor.app import app, get_llm
from tutor.llm import OllamaClient, OpenAIClient

client = TestClient(app)

CLOUD_NOT_SETUP = "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart."
TEST_KEY = "sk-test-secret-123"


@pytest.fixture(autouse=True)
def clean_cloud_env(monkeypatch):
    # Cloud settings come from the env; tests must not depend on the developer's real key.
    for var in ("TUTOR_CLOUD_API_KEY", "TUTOR_CLOUD_MODEL", "TUTOR_CLOUD_BASE_URL"):
        monkeypatch.delenv(var, raising=False)
    app_module._clients.clear()
    yield
    app_module._clients.clear()


def make_request(provider=None):
    headers = [] if provider is None else [(b"x-tutor-provider", provider.encode())]
    scope = {"type": "http", "method": "POST", "path": "/api/chat", "headers": headers}
    return Request(scope)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "cloud_available": False, "cloud_host": "api.openai.com"}


def test_health_cloud_available_only_when_key_and_model(monkeypatch):
    monkeypatch.setenv("TUTOR_CLOUD_API_KEY", TEST_KEY)
    r = client.get("/api/health")
    assert r.json()["cloud_available"] is False  # model still missing
    monkeypatch.setenv("TUTOR_CLOUD_MODEL", "gpt-test")
    r = client.get("/api/health")
    assert r.json()["cloud_available"] is True


def test_health_cloud_host_is_host_name_only(monkeypatch):
    monkeypatch.setenv("TUTOR_CLOUD_BASE_URL", "https://llm.example.com/v1")
    monkeypatch.setenv("TUTOR_CLOUD_API_KEY", TEST_KEY)
    monkeypatch.setenv("TUTOR_CLOUD_MODEL", "gpt-test")
    r = client.get("/api/health")
    assert r.json()["cloud_host"] == "llm.example.com"
    # The key and the full URL never appear in any response.
    assert TEST_KEY not in r.text
    assert "https://llm.example.com/v1" not in r.text
    assert "llm.example.com/v1" not in r.text


def test_index_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "Kotatsu Talk" in r.text


def test_get_llm_without_header_is_ollama():
    llm = get_llm(make_request())
    assert isinstance(llm, OllamaClient)
    assert get_llm(make_request("local")) is llm  # one client cached per provider


def test_get_llm_cloud_builds_openai_client(monkeypatch):
    monkeypatch.setenv("TUTOR_CLOUD_API_KEY", TEST_KEY)
    monkeypatch.setenv("TUTOR_CLOUD_MODEL", "gpt-test")
    monkeypatch.setenv("TUTOR_CLOUD_BASE_URL", "https://llm.example.com/v1")
    llm = get_llm(make_request("cloud"))
    assert isinstance(llm, OpenAIClient)
    assert llm.api_key == TEST_KEY and llm.model == "gpt-test"
    assert llm.base_url == "https://llm.example.com/v1"
    assert get_llm(make_request("cloud")) is llm  # cached, not rebuilt per request


def test_get_llm_cloud_without_key_or_model_is_400():
    with pytest.raises(HTTPException) as exc:
        get_llm(make_request("cloud"))
    assert exc.value.status_code == 400
    assert exc.value.detail == CLOUD_NOT_SETUP


def test_get_llm_cloud_with_key_but_no_model_is_400(monkeypatch):
    monkeypatch.setenv("TUTOR_CLOUD_API_KEY", TEST_KEY)
    with pytest.raises(HTTPException) as exc:
        get_llm(make_request("cloud"))
    assert exc.value.status_code == 400
    assert exc.value.detail == CLOUD_NOT_SETUP


def test_get_llm_unknown_provider_is_400():
    with pytest.raises(HTTPException) as exc:
        get_llm(make_request("bogus"))
    assert exc.value.status_code == 400


def test_chat_unknown_provider_header_is_400():
    # No dependency override here: the real get_llm runs and rejects the header.
    r = client.post(
        "/api/chat",
        json={"level": "N5", "messages": []},
        headers={"X-Tutor-Provider": "bogus"},
    )
    assert r.status_code == 400


def test_chat_cloud_without_key_is_400_with_setup_message():
    r = client.post(
        "/api/chat",
        json={"level": "N5", "messages": []},
        headers={"X-Tutor-Provider": "cloud"},
    )
    assert r.status_code == 400
    assert r.json() == {"detail": CLOUD_NOT_SETUP}


def _cloud_client_with_transport(monkeypatch, handler):
    # Build the real routed cloud client, then give it a fake transport: no network, real error path.
    monkeypatch.setenv("TUTOR_CLOUD_API_KEY", TEST_KEY)
    monkeypatch.setenv("TUTOR_CLOUD_MODEL", "gpt-test")
    monkeypatch.setenv("TUTOR_CLOUD_BASE_URL", "https://llm.example.com/v1")
    llm = get_llm(make_request("cloud"))
    llm._transport = httpx.MockTransport(handler)
    return llm


def test_chat_cloud_connect_error_names_host_only(monkeypatch):
    def fail(req):
        raise httpx.ConnectError("refused")

    _cloud_client_with_transport(monkeypatch, fail)
    r = client.post("/api/chat", json={"level": "N5", "messages": []}, headers={"X-Tutor-Provider": "cloud"})
    assert r.status_code == 503
    assert "llm.example.com" in r.json()["detail"]  # the host is named…
    assert TEST_KEY not in r.text  # …but never the key or the full URL
    assert "llm.example.com/v1" not in r.text
    assert "https://" not in r.text


def test_chat_cloud_timeout_hides_key_and_full_url(monkeypatch):
    def slow(req):
        raise httpx.ReadTimeout("slow")

    _cloud_client_with_transport(monkeypatch, slow)
    r = client.post("/api/chat", json={"level": "N5", "messages": []}, headers={"X-Tutor-Provider": "cloud"})
    assert r.status_code == 503
    assert TEST_KEY not in r.text
    assert "llm.example.com/v1" not in r.text
    assert "https://" not in r.text


def test_no_response_leaks_key_or_full_url(monkeypatch):
    monkeypatch.setenv("TUTOR_CLOUD_API_KEY", TEST_KEY)
    monkeypatch.setenv("TUTOR_CLOUD_MODEL", "gpt-test")
    monkeypatch.setenv("TUTOR_CLOUD_BASE_URL", "https://llm.example.com/v1")
    r = client.get("/api/health")
    assert TEST_KEY not in r.text and "llm.example.com/v1" not in r.text
    r = client.post(
        "/api/chat",
        json={"level": "N5", "messages": []},
        headers={"X-Tutor-Provider": "bogus"},
    )
    assert r.status_code == 400
    assert TEST_KEY not in r.text and "llm.example.com/v1" not in r.text


def test_page_files_are_checked_for_updates():
    # Without this a browser keeps running old code for hours after an update.
    for path in ("/", "/app.js", "/style.css", "/avatar.js"):
        r = client.get(path)
        assert r.status_code == 200
        assert r.headers["cache-control"] == "no-cache", path
        again = client.get(path, headers={"If-None-Match": r.headers["etag"]})
        assert again.status_code == 304, path  # unchanged: not sent again
        assert again.headers["cache-control"] == "no-cache", path
