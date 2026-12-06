import json

import httpx
import pytest

from tutor.config import load_settings
from tutor.voice import VoiceError, VoicevoxClient


def client_with(handler, base_url="http://v"):
    return VoicevoxClient(base_url, 2, 5, transport=httpx.MockTransport(handler))


async def test_speak_sends_query_then_synthesis():
    seen = {}

    def h(req):
        if req.url.path == "/audio_query":
            seen["query_params"] = dict(req.url.params)
            return httpx.Response(200, json={"speedScale": 1.0, "accentPhrases": []})
        assert req.url.path == "/synthesis"
        seen["synthesis_params"] = dict(req.url.params)
        seen["synthesis_body"] = json.loads(req.content)
        return httpx.Response(200, content=b"RIFF....WAVE")

    out = await client_with(h).speak("こんにちは。", "slow")
    assert out == b"RIFF....WAVE"
    assert seen["query_params"] == {"text": "こんにちは。", "speaker": "2"}
    assert seen["synthesis_params"] == {"speaker": "2"}
    assert seen["synthesis_body"]["speedScale"] == 0.85


async def test_normal_speed_is_1():
    seen = {}

    def h(req):
        if req.url.path == "/audio_query":
            return httpx.Response(200, json={"speedScale": 0.85})
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, content=b"RIFF")

    await client_with(h).speak("はい。", "normal")
    assert seen["body"]["speedScale"] == 1.0


async def test_unreachable_engine():
    def h(req):
        raise httpx.ConnectError("refused")

    with pytest.raises(VoiceError, match="Can't reach the voice engine at http://v\\. Start VOICEVOX \\(see README\\)\\."):
        await client_with(h).speak("はい。", "slow")


async def test_timeout():
    def h(req):
        raise httpx.ReadTimeout("slow")

    with pytest.raises(VoiceError, match=r"took too long.*Try a shorter reply or restart VOICEVOX"):
        await client_with(h).speak("はい。", "slow")


async def test_engine_error_status():
    h = lambda req: httpx.Response(500, json={"detail": "x"})
    with pytest.raises(VoiceError, match=r"^Voice engine error: x\. Restart VOICEVOX and try again\.$"):
        await client_with(h).speak("はい。", "slow")


async def test_engine_error_message_key():
    h = lambda req: httpx.Response(500, json={"message": "y"})
    with pytest.raises(VoiceError, match=r"^Voice engine error: y\. Restart VOICEVOX and try again\.$"):
        await client_with(h).speak("はい。", "slow")


async def test_engine_error_status_non_json():
    h = lambda req: httpx.Response(500, content=b"<html>oops</html>")
    with pytest.raises(VoiceError, match=r"^Voice engine error: 500\. Restart VOICEVOX and try again\.$"):
        await client_with(h).speak("はい。", "slow")


async def test_unknown_speaker_422_message_body():
    # The real engine (0.26.2) answers an unknown speaker ID with 422 and a "message" key.
    h = lambda req: httpx.Response(422, json={"message": "指定されたスタイルが見つかりませんでした。"})
    with pytest.raises(VoiceError, match=r"no voice with speaker ID 2\. Set TUTOR_VOICE"):
        await client_with(h).speak("はい。", "slow")


async def test_audio_query_200_non_json():
    h = lambda req: httpx.Response(200, content=b"not json")
    with pytest.raises(VoiceError, match="unexpected reply.*Restart VOICEVOX"):
        await client_with(h).speak("はい。", "slow")


async def test_error_body_json_list():
    h = lambda req: httpx.Response(500, json=["oops"])
    with pytest.raises(VoiceError, match="unexpected reply.*Restart VOICEVOX"):
        await client_with(h).speak("はい。", "slow")


def test_voice_timeout_from_env(monkeypatch):
    monkeypatch.setenv("TUTOR_VOICE_TIMEOUT", "12.5")
    assert load_settings().voice_timeout_s == 12.5


def test_voice_timeout_default(monkeypatch):
    monkeypatch.delenv("TUTOR_VOICE_TIMEOUT", raising=False)
    assert load_settings().voice_timeout_s == 30
