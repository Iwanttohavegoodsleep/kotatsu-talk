"""Talks to the local LLM through Ollama's HTTP API."""

import re

import httpx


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

    async def chat(self, system: str, messages: list[dict[str, str]]) -> str:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "think": False,  # thinking first makes replies far too slow (or empty) for a conversation
            "options": {"temperature": 0.7, "num_ctx": 8192},
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_s, transport=self._transport) as client:
                r = await client.post(f"{self.base_url}/api/chat", json=body)
        except httpx.ConnectError as e:
            raise LLMError(f"Can't reach Ollama at {self.base_url}. Start it with: ollama serve") from e
        except httpx.TimeoutException as e:
            raise LLMError(f"The tutor took too long to answer (over {self.timeout_s:.0f}s).") from e

        if r.status_code == 404:
            raise LLMError(f"Model '{self.model}' isn't installed. Run: ollama pull {self.model}")
        if r.status_code != 200:
            try:
                detail = r.json().get("error") or r.status_code
            except ValueError:
                detail = r.status_code
            raise LLMError(f"Ollama error: {detail}")

        return _strip_think(r.json()["message"]["content"])
