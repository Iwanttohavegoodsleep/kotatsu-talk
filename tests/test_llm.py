import json

import httpx
import pytest

from tutor.config import load_settings
from tutor.llm import LLMError, OllamaClient, OpenAIClient


def client_with(handler):
    return OllamaClient("http://ollama", "m:1", 5, transport=httpx.MockTransport(handler))


async def test_sends_system_and_messages():
    seen = {}

    def h(req):
        seen.update(json.loads(req.content))
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "こんにちは"}})

    out = await client_with(h).chat("SYS", [{"role": "user", "content": "hi"}])
    assert out == "こんにちは"
    assert seen["model"] == "m:1" and seen["stream"] is False
    assert seen["messages"][0] == {"role": "system", "content": "SYS"}
    assert seen["messages"][1] == {"role": "user", "content": "hi"}


async def test_strips_think_block():
    h = lambda req: httpx.Response(200, json={"message": {"content": "<think>\nhmm\n</think>\n\nはい。"}})
    assert await client_with(h).chat("S", []) == "はい。"


async def test_connect_error_message():
    def h(req):
        raise httpx.ConnectError("refused")

    with pytest.raises(LLMError, match="ollama serve"):
        await client_with(h).chat("S", [])


async def test_missing_model_message():
    h = lambda req: httpx.Response(404, json={"error": "model 'm:1' not found"})
    with pytest.raises(LLMError, match="ollama pull m:1"):
        await client_with(h).chat("S", [])


async def test_timeout_message():
    def h(req):
        raise httpx.ReadTimeout("slow")

    with pytest.raises(LLMError, match="took too long"):
        await client_with(h).chat("S", [])


async def test_thinking_is_switched_off():
    # Thinking models (Qwen3.5, Shisa 8B) take over a minute or return nothing when they think first.
    seen = {}

    def h(req):
        seen.update(json.loads(req.content))
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "はい。"}})

    await client_with(h).chat("SYS", [{"role": "user", "content": "hi"}])
    assert seen["think"] is False


async def test_chat_json_sends_format_and_returns_parsed_dict():
    seen = {}
    schema = {"type": "object", "properties": {"fixes": {"type": "array"}}}

    def h(req):
        seen.update(json.loads(req.content))
        return httpx.Response(200, json={"message": {"role": "assistant", "content": '{"fixes": [], "phrases": []}'}})

    out = await client_with(h).chat_json("SYS", [{"role": "user", "content": "hi"}], schema, 30)
    assert out == {"fixes": [], "phrases": []}
    assert seen["format"] == schema
    assert seen["think"] is False
    assert seen["options"]["temperature"] == 0.2
    assert seen["options"]["num_ctx"] == 8192
    assert seen["messages"][0] == {"role": "system", "content": "SYS"}
    assert seen["messages"][1] == {"role": "user", "content": "hi"}


async def test_chat_json_unreadable_json():
    h = lambda req: httpx.Response(200, json={"message": {"content": "not json"}})
    with pytest.raises(LLMError, match="The review couldn't be read"):
        await client_with(h).chat_json("S", [], {}, 5)


async def test_chat_json_timeout_message():
    def h(req):
        raise httpx.ReadTimeout("slow")

    with pytest.raises(LLMError, match="The review took too long"):
        await client_with(h).chat_json("S", [], {}, 5)


async def test_chat_json_connect_error_behaves_like_chat():
    def h(req):
        raise httpx.ConnectError("refused")

    with pytest.raises(LLMError, match="ollama serve"):
        await client_with(h).chat_json("S", [], {}, 5)


async def test_chat_json_missing_model_behaves_like_chat():
    h = lambda req: httpx.Response(404, json={"error": "model 'm:1' not found"})
    with pytest.raises(LLMError, match="ollama pull m:1"):
        await client_with(h).chat_json("S", [], {}, 5)


async def test_chat_json_non_object_is_unreadable():
    h = lambda req: httpx.Response(200, json={"message": {"content": "[1, 2]"}})
    with pytest.raises(LLMError, match="The review couldn't be read"):
        await client_with(h).chat_json("S", [], {}, 5)


async def test_model_stays_loaded():
    # Ollama unloads an idle model after 5 min; reloading it makes the next reply 10-30 s slow.
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        content = '{"fixes": []}' if "format" in seen[-1] else "はい。"
        return httpx.Response(200, json={"message": {"role": "assistant", "content": content}})

    c = client_with(h)
    await c.chat("SYS", [{"role": "user", "content": "hi"}])
    await c.chat_json("SYS", [{"role": "user", "content": "hi"}], {"type": "object"}, 30)
    assert [b["keep_alive"] for b in seen] == [-1, -1]


# --- OpenAIClient (cloud, Plan 7 Task 1) ---

CLOUD_KEY = "sk-test-secret-key"


def cloud_client(handler):
    return OpenAIClient(
        "https://api.test/v1", CLOUD_KEY, "cloud-model", 5, transport=httpx.MockTransport(handler)
    )


def cloud_ok(content):
    return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": content}}]})


async def test_cloud_chat_posts_to_chat_completions_with_bearer_header():
    seen = {}

    def h(req):
        assert req.url.path == "/v1/chat/completions"
        assert req.headers["authorization"] == f"Bearer {CLOUD_KEY}"
        seen.update(json.loads(req.content))
        return cloud_ok("こんにちは")

    out = await cloud_client(h).chat("SYS", [{"role": "user", "content": "hi"}])
    assert out == "こんにちは"
    assert seen["model"] == "cloud-model"
    assert seen["messages"][0] == {"role": "system", "content": "SYS"}
    assert seen["messages"][1] == {"role": "user", "content": "hi"}


async def test_cloud_strips_think_block():
    h = lambda req: cloud_ok("<think>\nhmm\n</think>\n\nはい。")
    assert await cloud_client(h).chat("S", []) == "はい。"


async def test_cloud_chat_json_sends_json_schema_response_format():
    seen = {}
    schema = {"type": "object", "properties": {"fixes": {"type": "array"}}}

    def h(req):
        seen.update(json.loads(req.content))
        return cloud_ok('{"fixes": [], "phrases": []}')

    out = await cloud_client(h).chat_json("SYS", [{"role": "user", "content": "hi"}], schema, 30)
    assert out == {"fixes": [], "phrases": []}
    assert seen["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "reply", "schema": schema},
    }
    assert seen["messages"][0] == {"role": "system", "content": "SYS"}


async def test_cloud_chat_json_schema_rejected_falls_back_to_prompt_json():
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        if len(seen) == 1:
            return httpx.Response(400, json={"error": {"message": "response_format is not supported"}})
        return cloud_ok('{"fixes": []}')

    out = await cloud_client(h).chat_json("SYS", [], {"type": "object"}, 5)
    assert out == {"fixes": []}
    assert len(seen) == 2
    assert "response_format" in seen[0]
    assert "response_format" not in seen[1]
    assert "JSON" in seen[1]["messages"][0]["content"]


async def test_cloud_chat_json_unreadable_json():
    h = lambda req: cloud_ok("not json")
    with pytest.raises(LLMError, match="The review couldn't be read"):
        await cloud_client(h).chat_json("S", [], {}, 5)


async def test_cloud_chat_json_sends_temperature_02_in_both_requests():
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        if len(seen) == 1:
            return httpx.Response(400, json={"error": {"message": "response_format not supported"}})
        return cloud_ok('{"mood": "happy"}')

    out = await cloud_client(h).chat_json("SYS", [], {"type": "object"}, 5)
    assert out == {"mood": "happy"}
    assert seen[0]["temperature"] == 0.2
    assert seen[1]["temperature"] == 0.2


async def test_cloud_chat_json_fallback_strips_markdown_fences():
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        if len(seen) == 1:
            return httpx.Response(400, json={"error": {"message": "response_format json_schema rejected"}})
        return cloud_ok('```json\n{"mood": "happy"}\n```')

    out = await cloud_client(h).chat_json("S", [], {"type": "object"}, 5)
    assert out == {"mood": "happy"}


async def test_cloud_chat_json_strips_fences_without_fallback():
    h = lambda req: cloud_ok('```\n{"fixes": []}\n```')
    assert await cloud_client(h).chat_json("S", [], {}, 5) == {"fixes": []}


async def test_cloud_401_key_rejected():
    h = lambda req: httpx.Response(401, json={"error": {"message": "bad key"}})
    with pytest.raises(LLMError, match="TUTOR_CLOUD_API_KEY"):
        await cloud_client(h).chat("S", [])


async def test_cloud_403_key_rejected():
    h = lambda req: httpx.Response(403, json={"error": {"message": "forbidden"}})
    with pytest.raises(LLMError, match="TUTOR_CLOUD_API_KEY"):
        await cloud_client(h).chat("S", [])


async def test_cloud_404_model_not_found():
    h = lambda req: httpx.Response(404, json={"error": {"message": "model not found"}})
    with pytest.raises(LLMError, match="TUTOR_CLOUD_MODEL"):
        await cloud_client(h).chat("S", [])


async def test_cloud_429_rate_limited():
    h = lambda req: httpx.Response(429, json={"error": {"message": "quota"}})
    with pytest.raises(LLMError, match="limit.*Wait a minute.*spending limit"):
        await cloud_client(h).chat("S", [])


async def test_cloud_500_other_error():
    h = lambda req: httpx.Response(500, text="boom")
    with pytest.raises(LLMError, match="500"):
        await cloud_client(h).chat("S", [])


async def test_cloud_timeout_message():
    def h(req):
        raise httpx.ReadTimeout("slow")

    with pytest.raises(LLMError, match="took too long"):
        await cloud_client(h).chat("S", [])


async def test_cloud_chat_json_timeout_message():
    def h(req):
        raise httpx.ReadTimeout("slow")

    with pytest.raises(LLMError, match="The review took too long"):
        await cloud_client(h).chat_json("S", [], {}, 5)


async def test_cloud_connect_error_message():
    def h(req):
        raise httpx.ConnectError("refused")

    with pytest.raises(LLMError, match="TUTOR_CLOUD_BASE_URL") as exc:
        await cloud_client(h).chat("S", [])
    assert "api.test" in str(exc.value)  # host named…
    assert "https://api.test/v1" not in str(exc.value)  # …never the full URL


async def test_cloud_key_never_appears_in_any_error_message():
    cases = [
        (lambda req: httpx.Response(401, json={"error": {"message": "bad key"}}), "both"),
        (lambda req: httpx.Response(403, json={"error": {"message": "forbidden"}}), "both"),
        (lambda req: httpx.Response(404, json={"error": {"message": "no model"}}), "both"),
        (lambda req: httpx.Response(429, json={"error": {"message": "quota"}}), "both"),
        (lambda req: httpx.Response(500, text=f"upstream echoed {CLOUD_KEY}"), "both"),
        (lambda req: cloud_ok("not json"), "json"),
        (lambda req: (_ for _ in ()).throw(httpx.ReadTimeout("slow")), "both"),
        (lambda req: (_ for _ in ()).throw(httpx.ConnectError(f"refused, key={CLOUD_KEY}")), "both"),
    ]
    for h, which in cases:
        c = cloud_client(h)
        calls = [lambda: c.chat_json("S", [], {}, 5)] if which == "json" else [
            lambda: c.chat("S", []),
            lambda: c.chat_json("S", [], {}, 5),
        ]
        for call in calls:
            with pytest.raises(LLMError) as exc:
                await call()
            assert CLOUD_KEY not in str(exc.value)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={"choices": [{"message": {"content": None, "refusal": "no"}}]}),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, text="<html>captive portal</html>"),
    ],
    ids=["content-null-refusal", "empty-choices", "html-200"],
)
async def test_cloud_chat_malformed_200_raises_llmerror(response):
    with pytest.raises(LLMError):
        await cloud_client(lambda req: response).chat("S", [])


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={"choices": [{"message": {"content": None, "refusal": "no"}}]}),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, text="<html>captive portal</html>"),
    ],
    ids=["content-null-refusal", "empty-choices", "html-200"],
)
async def test_cloud_chat_json_malformed_200_raises_llmerror(response):
    with pytest.raises(LLMError, match="The review couldn't be read"):
        await cloud_client(lambda req: response).chat_json("S", [], {}, 5)


async def test_cloud_protocol_error_raises_llmerror():
    def h(req):
        raise httpx.RemoteProtocolError("connection dropped mid-response")

    with pytest.raises(LLMError, match="cloud LLM"):
        await cloud_client(h).chat("S", [])


async def test_cloud_chat_json_400_not_about_format_does_not_retry():
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        return httpx.Response(400, json={"error": {"message": "context length exceeded"}})

    with pytest.raises(LLMError, match="HTTP 400"):
        await cloud_client(h).chat_json("S", [], {"type": "object"}, 5)
    assert len(seen) == 1  # no second request without response_format


def test_cloud_settings_defaults(monkeypatch):
    for var in ("TUTOR_CLOUD_BASE_URL", "TUTOR_CLOUD_API_KEY", "TUTOR_CLOUD_MODEL"):
        monkeypatch.delenv(var, raising=False)
    s = load_settings()
    assert s.cloud_base_url == "https://api.openai.com/v1"
    assert s.cloud_api_key == ""
    assert s.cloud_model == ""


def test_cloud_settings_from_env(monkeypatch):
    monkeypatch.setenv("TUTOR_CLOUD_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setenv("TUTOR_CLOUD_API_KEY", "sk-xyz")
    monkeypatch.setenv("TUTOR_CLOUD_MODEL", "some/model")
    s = load_settings()
    assert s.cloud_base_url == "https://openrouter.ai/api/v1"
    assert s.cloud_api_key == "sk-xyz"
    assert s.cloud_model == "some/model"
