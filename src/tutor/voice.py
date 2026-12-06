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
            raise VoiceError(f"The voice engine took too long to answer (over {self.timeout_s:.0f}s).") from e

        if r.status_code != 200:
            try:
                detail = r.json().get("detail") or r.status_code
            except ValueError:
                detail = r.status_code
            raise VoiceError(f"Voice engine error: {detail}")
        return r

    async def audio_query(self, text: str, speed: Literal["slow", "normal"]) -> dict:
        # Kept separate from synthesis: the query carries per-mora timing, which lip sync will need later.
        r = await self._post("/audio_query", params={"text": text, "speaker": self.speaker})
        query = r.json()
        query["speedScale"] = SPEED_SCALE[speed]
        return query

    async def synthesize(self, query: dict) -> bytes:
        r = await self._post("/synthesis", params={"speaker": self.speaker}, json=query)
        return r.content

    async def speak(self, text: str, speed: Literal["slow", "normal"]) -> bytes:
        return await self.synthesize(await self.audio_query(text, speed))
