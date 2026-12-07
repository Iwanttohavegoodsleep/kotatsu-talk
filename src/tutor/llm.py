"""Talks to the local LLM through Ollama's HTTP API."""

import json
import re

import httpx

REVIEW_TIMEOUT_MSG = "The review took too long. Try this scenario again, or start a new conversation."
REVIEW_UNREADABLE_MSG = "The review couldn't be read. Try this scenario again, or start a new conversation."


class LLMError(Exception):
    """A problem with the LLM. str(error) is a plain message safe to show the learner."""


def _strip_think(text: str) -> str:
    # Reasoning models put hidden thoughts in <think>…</think>; the learner never sees them.
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


class OllamaClient:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_s: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s
        self._transport = transport  # tests pass a fake Ollama here

    async def _post(self, body: dict, timeout_s: float, timeout_msg: str) -> httpx.Response:
        try:
            async with httpx.AsyncClient(timeout=timeout_s, transport=self._transport) as client:
                return await client.post(f"{self.base_url}/api/chat", json=body)
        except httpx.ConnectError as e:
            raise LLMError(f"Can't reach Ollama at {self.base_url}. Start it with: ollama serve") from e
        except httpx.TimeoutException as e:
            raise LLMError(timeout_msg) from e

    def _check_status(self, r: httpx.Response) -> None:
        if r.status_code == 404:
            raise LLMError(f"Model '{self.model}' isn't installed. Run: ollama pull {self.model}")
        if r.status_code != 200:
            try:
                detail = r.json().get("error") or r.status_code
            except ValueError:
                detail = r.status_code
            raise LLMError(f"Ollama error: {detail}")

    async def chat(self, system: str, messages: list[dict[str, str]]) -> str:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "think": False,  # thinking first makes replies far too slow (or empty) for a conversation
            "keep_alive": -1,  # stay loaded: Ollama unloads after 5 idle min, and reloading costs 10-30 s
            "options": {"temperature": 0.7, "num_ctx": 8192},
        }
        r = await self._post(body, self.timeout_s, f"The tutor took too long to answer (over {self.timeout_s:.0f}s).")
        self._check_status(r)
        return _strip_think(r.json()["message"]["content"])

    async def chat_json(self, system: str, messages: list[dict[str, str]], schema: dict, timeout_s: float) -> dict:
        # Same call as chat, but with a JSON schema as "format" and a low temperature,
        # so the review answer comes back as structured data.
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "think": False,
            "keep_alive": -1,
            "format": schema,
            "options": {"temperature": 0.2, "num_ctx": 8192},
        }
        r = await self._post(body, timeout_s, REVIEW_TIMEOUT_MSG)
        self._check_status(r)
        content = _strip_think(r.json()["message"]["content"])
        try:
            data = json.loads(content)
        except ValueError as e:
            raise LLMError(REVIEW_UNREADABLE_MSG) from e
        if not isinstance(data, dict):
            raise LLMError(REVIEW_UNREADABLE_MSG)
        return data
