"""Talks to the LLM: locally through Ollama's HTTP API, or to a cloud provider (opt-in, Plan 7)."""

import json
import re
from urllib.parse import urlparse

import httpx

REVIEW_TIMEOUT_MSG = "The review took too long. Try this scenario again, or start a new conversation."
REVIEW_UNREADABLE_MSG = "The review couldn't be read. Try this scenario again, or start a new conversation."


class LLMError(Exception):
    """A problem with the LLM. str(error) is a plain message safe to show the learner."""


def _strip_think(text: str) -> str:
    # Reasoning models put hidden thoughts in <think>…</think>; the learner never sees them.
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def _strip_code_fences(text: str) -> str:
    # Models often wrap JSON in markdown fences even when asked not to: ```json … ```
    text = text.strip()
    if not text.startswith("```"):
        return text
    lines = text.splitlines()
    if len(lines) > 1:
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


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


class OpenAIClient:
    """Opt-in cloud LLM with an OpenAI-style API (Plan 7). The API key never appears in error messages."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout_s: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        # Error messages name the host only: the full URL can reach the page and must not.
        self.host = urlparse(self.base_url).hostname or self.base_url
        self.api_key = api_key
        self.model = model
        self.timeout_s = timeout_s
        self._transport = transport  # tests pass a fake provider here

    async def _post(self, body: dict, timeout_s: float, timeout_msg: str) -> httpx.Response:
        try:
            async with httpx.AsyncClient(timeout=timeout_s, transport=self._transport) as client:
                return await client.post(
                    f"{self.base_url}/chat/completions",
                    json=body,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
        except httpx.ConnectError as e:
            raise LLMError(
                f"Can't reach the cloud LLM at {self.host}. Check TUTOR_CLOUD_BASE_URL."
            ) from e
        except httpx.TimeoutException as e:
            raise LLMError(timeout_msg) from e
        except httpx.HTTPError as e:
            # Dropped connection mid-response and friends: still a plain message, never a stack trace.
            raise LLMError(
                f"Couldn't talk to the cloud LLM at {self.host}. Check your connection and TUTOR_CLOUD_BASE_URL."
            ) from e

    def _check_status(self, r: httpx.Response) -> None:
        # Messages are plain English and say what to do; none of them may contain the API key.
        if r.status_code in (401, 403):
            raise LLMError("The API key was rejected. Check TUTOR_CLOUD_API_KEY.")
        if r.status_code == 402:
            raise LLMError("The cloud LLM account is out of credits. Add credits at your provider, or switch to Local.")
        if r.status_code == 404:
            raise LLMError(f"Model '{self.model}' wasn't found on the cloud service. Check TUTOR_CLOUD_MODEL.")
        if r.status_code == 429:
            raise LLMError(
                "The cloud service says you reached a limit. Wait a minute and try again. "
                "If it keeps happening, your spending limit may be used up: check it on your provider's website."
            )
        if r.status_code != 200:
            raise LLMError(
                f"The cloud LLM returned an error (HTTP {r.status_code}). Try again, or check TUTOR_CLOUD_BASE_URL."
            )

    def _messages(self, system: str, messages: list[dict[str, str]]) -> list[dict[str, str]]:
        return [{"role": "system", "content": system}, *messages]

    @staticmethod
    def _content(r: httpx.Response, error_msg: str) -> str:
        # A 200 can still be malformed: content null (refusal), empty choices, or an HTML proxy page.
        try:
            content = r.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise LLMError(error_msg) from e
        if not isinstance(content, str):
            raise LLMError(error_msg)
        return _strip_think(content)

    @staticmethod
    def _is_format_rejection(r: httpx.Response) -> bool:
        # Only retry without response_format when the 400 is about that; other 400s are real errors.
        text = r.text.lower()
        return "response_format" in text or "json_schema" in text or "structured output" in text

    @staticmethod
    def _is_temperature_rejection(r: httpx.Response) -> bool:
        # OpenAI reasoning models (o-series, GPT-5) accept only the default temperature.
        return "temperature" in r.text.lower()

    async def chat(self, system: str, messages: list[dict[str, str]]) -> str:
        body = {"model": self.model, "messages": self._messages(system, messages)}
        r = await self._post(body, self.timeout_s, f"The tutor took too long to answer (over {self.timeout_s:.0f}s).")
        self._check_status(r)
        return self._content(r, "The cloud LLM sent back an unexpected reply. Try again.")

    async def chat_json(self, system: str, messages: list[dict[str, str]], schema: dict, timeout_s: float) -> dict:
        body = {
            "model": self.model,
            "messages": self._messages(system, messages),
            # Low temperature like OllamaClient's review call, so structured answers vary less between runs.
            "temperature": 0.2,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "reply", "schema": schema},
            },
        }
        r = await self._post(body, timeout_s, REVIEW_TIMEOUT_MSG)
        # Drop only what the provider rejected, one field at a time (at most 2 retries).
        for _ in range(2):
            if r.status_code != 400:
                break
            if "temperature" in body and self._is_temperature_rejection(r):
                body.pop("temperature")
            elif "response_format" in body and self._is_format_rejection(r):
                # Some providers reject json_schema; ask for JSON in the prompt instead and parse.
                body["messages"] = self._messages(system + "\n\nReply with JSON only, no other text.", messages)
                body.pop("response_format")
            else:
                break
            r = await self._post(body, timeout_s, REVIEW_TIMEOUT_MSG)
        self._check_status(r)
        content = _strip_code_fences(self._content(r, REVIEW_UNREADABLE_MSG))
        try:
            data = json.loads(content)
        except ValueError as e:
            raise LLMError(REVIEW_UNREADABLE_MSG) from e
        if not isinstance(data, dict):
            raise LLMError(REVIEW_UNREADABLE_MSG)
        return data
