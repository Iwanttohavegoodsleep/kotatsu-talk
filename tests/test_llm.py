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
