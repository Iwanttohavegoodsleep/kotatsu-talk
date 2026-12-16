"""Cloud LLM compatibility with real providers (OpenAI reasoning models, OpenRouter, Gemini).

Error bodies mirror what the providers document or users report; no network calls.
"""

import json

import httpx
import pytest

from tutor.llm import LLMError, OpenAIClient

OPENAI_TEMP_400 = {
    "error": {
        "message": "Unsupported value: 'temperature' does not support 0.2 with this model. "
        "Only the default (1) value is supported.",
        "type": "invalid_request_error",
        "param": "temperature",
        "code": "unsupported_value",
    }
}


def cloud_client(handler):
    return OpenAIClient("https://api.test/v1", "sk-test", "m", 5, transport=httpx.MockTransport(handler))


def cloud_ok(content):
    return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": content}}]})


@pytest.mark.parametrize(
    "base_url",
    [
        "https://api.openai.com/v1",
        "https://openrouter.ai/api/v1",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
    ],
)
async def test_provider_base_urls_post_to_chat_completions(base_url):
    seen = []

    def h(req):
        seen.append(str(req.url))
        return cloud_ok("はい。")

    c = OpenAIClient(base_url, "sk-test", "m", 5, transport=httpx.MockTransport(h))
    assert await c.chat("S", []) == "はい。"
    assert seen == [base_url.rstrip("/") + "/chat/completions"]


async def test_temperature_rejected_retries_without_it():
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        if len(seen) == 1:
            return httpx.Response(400, json=OPENAI_TEMP_400)
        return cloud_ok('{"fixes": []}')

    assert await cloud_client(h).chat_json("S", [], {"type": "object"}, 5) == {"fixes": []}
    assert len(seen) == 2
    assert "temperature" not in seen[1]
    assert "response_format" in seen[1]  # only the rejected field is dropped


async def test_temperature_then_format_rejected_drops_both():
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        if len(seen) == 1:
            return httpx.Response(400, json=OPENAI_TEMP_400)
        if len(seen) == 2:
            return httpx.Response(400, json={"error": {"message": "response_format is not supported"}})
        return cloud_ok('{"fixes": []}')

    assert await cloud_client(h).chat_json("S", [], {"type": "object"}, 5) == {"fixes": []}
    assert len(seen) == 3
    assert "temperature" not in seen[2] and "response_format" not in seen[2]


async def test_structured_outputs_rejected_falls_back_to_prompt_json():
    seen = []

    def h(req):
        seen.append(json.loads(req.content))
        if len(seen) == 1:
            return httpx.Response(400, json={"error": {"code": 400, "message": "This model does not support structured outputs"}})
        return cloud_ok('{"fixes": []}')

    assert await cloud_client(h).chat_json("S", [], {"type": "object"}, 5) == {"fixes": []}
    assert "response_format" not in seen[1]


async def test_unrelated_400_still_does_not_retry():
    seen = []

    def h(req):
        seen.append(1)
        return httpx.Response(400, json={"error": {"message": "context length exceeded"}})

    with pytest.raises(LLMError, match="HTTP 400"):
        await cloud_client(h).chat_json("S", [], {"type": "object"}, 5)
    assert len(seen) == 1


async def test_402_out_of_credits_says_what_to_do():
    h = lambda req: httpx.Response(402, json={"error": {"code": 402, "message": "Insufficient credits"}})
    with pytest.raises(LLMError, match="credits"):
        await cloud_client(h).chat("S", [])
