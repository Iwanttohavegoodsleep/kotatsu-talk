import json

import httpx
import pytest

from tutor.llm import LLMError, OllamaClient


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
