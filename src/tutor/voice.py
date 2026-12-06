"""Talks to the local VOICEVOX engine's HTTP API."""

from typing import Literal

import httpx

SPEED_SCALE: dict[str, float] = {"slow": 0.85, "normal": 1.0}


class VoiceError(Exception):
    """A problem with the voice engine. str(error) is a plain message safe to show the learner."""


class VoicevoxClient:
    def __init__(
        self,
        base_url: str,
        speaker: int,
        timeout_s: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.speaker = speaker
        self.timeout_s = timeout_s
        self._transport = transport  # tests pass a fake engine here

    async def _post(self, path: str, **kwargs) -> httpx.Response:
        try:
            async with httpx.AsyncClient(timeout=self.timeout_s, transport=self._transport) as client:
                r = await client.post(f"{self.base_url}{path}", **kwargs)
        except httpx.ConnectError as e:
            raise VoiceError(f"Can't reach the voice engine at {self.base_url}. Start VOICEVOX (see README).") from e
        except httpx.TimeoutException as e:
            raise VoiceError(
                f"The voice engine took too long to answer (over {self.timeout_s:.0f}s). Try a shorter reply or restart VOICEVOX."
            ) from e

        if r.status_code != 200:
            raise VoiceError(self._error_message(r))
        return r

    def _error_message(self, r: httpx.Response) -> str:
        try:
            body = r.json()
        except ValueError:
            body = None
        if isinstance(body, dict):
            message = body.get("message")
            if r.status_code == 422 and isinstance(message, str) and "スタイル" in message:
                return (
                    f"The voice engine has no voice with speaker ID {self.speaker}. "
                    f"Set TUTOR_VOICE to a valid ID (list them with: curl {self.base_url}/speakers) "
                    "or remove it to use the default."
                )
            detail = body.get("detail")
            if not isinstance(detail, str):
                detail = message if isinstance(message, str) else None
            if detail:
                return f"Voice engine error: {detail}. Restart VOICEVOX and try again."
        elif body is not None:
            # JSON but not an object (list/string): unexpected body, never a bare 500.
            return "The voice engine sent an unexpected reply. Restart VOICEVOX and try again."
        return f"Voice engine error: {r.status_code}. Restart VOICEVOX and try again."

    async def audio_query(self, text: str, speed: Literal["slow", "normal"]) -> dict:
        # Kept separate from synthesis: the query carries per-mora timing, which lip sync will need later.
        r = await self._post("/audio_query", params={"text": text, "speaker": self.speaker})
        try:
            query = r.json()
        except ValueError:
            query = None
        if not isinstance(query, dict):
            raise VoiceError("The voice engine sent an unexpected reply. Restart VOICEVOX and try again.")
        query["speedScale"] = SPEED_SCALE[speed]
        return query

    async def synthesize(self, query: dict) -> bytes:
        r = await self._post("/synthesis", params={"speaker": self.speaker}, json=query)
        return r.content

    async def speak(self, text: str, speed: Literal["slow", "normal"]) -> bytes:
        return await self.synthesize(await self.audio_query(text, speed))
