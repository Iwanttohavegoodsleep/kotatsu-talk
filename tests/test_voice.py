import json

import httpx
import pytest

from tutor.config import load_settings
from tutor.voice import VoiceError, VoicevoxClient, mouth_timeline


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
    with pytest.raises(
        VoiceError,
        match=r"no voice with speaker ID 2\. Set TUTOR_VOICE to a valid ID "
        r"\(list them with: curl http://v/speakers\) or remove it to use the default\.",
    ):
        await client_with(h).speak("はい。", "slow")


async def test_audio_query_422_validation_detail_is_generic():
    # A FastAPI validation error on /audio_query must not be blamed on the speaker ID.
    h = lambda req: httpx.Response(422, json={"detail": [{"loc": ["query", "text"], "msg": "field required"}]})
    with pytest.raises(VoiceError) as excinfo:
        await client_with(h).speak("はい。", "slow")
    assert "speaker ID" not in str(excinfo.value)
    assert "Voice engine error" in str(excinfo.value)
    assert "Restart VOICEVOX and try again." in str(excinfo.value)


async def test_422_message_without_style_is_generic():
    # Only the engine's own スタイル message counts as a speaker problem.
    h = lambda req: httpx.Response(422, json={"message": "speaker invalid"})
    with pytest.raises(VoiceError) as excinfo:
        await client_with(h).speak("はい。", "slow")
    assert "speaker ID" not in str(excinfo.value)


async def test_non_string_detail_falls_back_to_message():
    h = lambda req: httpx.Response(500, json={"detail": [{"msg": "boom"}], "message": "x"})
    with pytest.raises(VoiceError) as excinfo:
        await client_with(h).speak("はい。", "slow")
    assert "x" in str(excinfo.value)
    assert "boom" not in str(excinfo.value)


async def test_non_string_detail_falls_back_to_status():
    h = lambda req: httpx.Response(500, json={"detail": [{"msg": "boom"}]})
    with pytest.raises(VoiceError) as excinfo:
        await client_with(h).speak("はい。", "slow")
    assert "500" in str(excinfo.value)
    assert "boom" not in str(excinfo.value)


async def test_audio_query_200_non_json():
    h = lambda req: httpx.Response(200, content=b"not json")
    with pytest.raises(VoiceError, match="unexpected reply.*Restart VOICEVOX"):
        await client_with(h).speak("はい。", "slow")


async def test_error_body_json_list():
    h = lambda req: httpx.Response(500, json=["oops"])
    with pytest.raises(VoiceError, match="unexpected reply.*Restart VOICEVOX"):
        await client_with(h).speak("はい。", "slow")


def mora(text, consonant, consonant_length, vowel, vowel_length):
    return {
        "text": text,
        "consonant": consonant,
        "consonant_length": consonant_length,
        "vowel": vowel,
        "vowel_length": vowel_length,
        "pitch": 5.0,
    }


# 「こんにちは、ラーメン。」-shaped query: pre 0.1, mora ko (k 0.05, o 0.1), mora N (0.08), pause 0.3.
KO_N_PAUSE_QUERY = {
    "accent_phrases": [
        {
            "moras": [
                mora("コ", "k", 0.05, "o", 0.1),
                mora("ン", None, None, "N", 0.08),
            ],
            "accent": 1,
            "pause_mora": mora("、", None, None, "pau", 0.3),
        }
    ],
    "speedScale": 1.0,
    "pitchScale": 0.0,
    "intonationScale": 1.0,
    "volumeScale": 1.0,
    "prePhonemeLength": 0.1,
    "postPhonemeLength": 0.1,
    "pauseLengthScale": 1.0,
    "outputSamplingRate": 24000,
}


def test_mouth_timeline_vowels_and_times():
    # t=0.10 start; +0.05 k -> "o" at 150; +0.10 -> 250; N -> "-" at 250; +0.08 -> 330;
    # pause -> "-" at 330; +0.30 -> 630; end -> "-" at 630.
    assert mouth_timeline(KO_N_PAUSE_QUERY) == [(150, "o"), (250, "-"), (330, "-"), (630, "-")]


def test_mouth_timeline_slow_speed_stretches():
    slow = dict(KO_N_PAUSE_QUERY, speedScale=0.8)
    base = mouth_timeline(KO_N_PAUSE_QUERY)
    stretched = mouth_timeline(slow)
    assert [v for _, v in stretched] == [v for _, v in base]
    for (t_base, _), (t_slow, _) in zip(base, stretched):
        assert abs(t_slow - t_base / 0.8) <= 1


def test_mouth_timeline_devoiced_and_cl():
    query = {
        "accent_phrases": [
            {
                "moras": [
                    mora("ス", "s", 0.04, "U", 0.09),  # devoiced u
                    mora("ッ", "cl", 0.06, "cl", 0.12),  # 促音
                ],
                "accent": 1,
            }
        ],
        "speedScale": 1.0,
        "prePhonemeLength": 0.1,
    }
    # t=0.10; +0.04 -> "u" at 140; +0.09 -> 230; +0.06 -> "-" at 290; +0.12 -> 410; end "-" at 410.
    assert mouth_timeline(query) == [(140, "u"), (290, "-"), (410, "-")]


def test_mouth_timeline_empty_query():
    assert mouth_timeline({"accent_phrases": [], "speedScale": 1.0, "prePhonemeLength": 0.1}) == [(100, "-")]
    assert mouth_timeline({"speedScale": 1.0, "prePhonemeLength": 0.1}) == [(100, "-")]


async def test_speak_with_mouth_returns_wav_and_timeline():
    seen = {}

    def h(req):
        if req.url.path == "/audio_query":
            return httpx.Response(200, json=KO_N_PAUSE_QUERY)
        assert req.url.path == "/synthesis"
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, content=b"RIFF....WAVE")

    wav, timeline = await client_with(h).speak_with_mouth("こんにちは、", "normal")
    assert wav == b"RIFF....WAVE"
    assert timeline == [(150, "o"), (250, "-"), (330, "-"), (630, "-")]
    assert seen["body"]["speedScale"] == 1.0  # one query, reused for synthesis


def test_voice_timeout_from_env(monkeypatch):
    monkeypatch.setenv("TUTOR_VOICE_TIMEOUT", "12.5")
    assert load_settings().voice_timeout_s == 12.5


def test_voice_timeout_default(monkeypatch):
    monkeypatch.delenv("TUTOR_VOICE_TIMEOUT", raising=False)
    assert load_settings().voice_timeout_s == 30
