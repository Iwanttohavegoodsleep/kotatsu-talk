import pytest
from fastapi.testclient import TestClient

from tutor.app import app, get_llm, get_voice
from tutor.config import VOICE_CREDIT
from tutor.llm import LLMError
from tutor.prompts import OPENING_CUE
from tutor.voice import VoiceError


class FakeLLM:
    def __init__(self, reply="いらっしゃいませ！", error=None):
        self.reply, self.error, self.calls = reply, error, []

    async def chat(self, system, messages):
        self.calls.append((system, messages))
        if self.error:
            raise self.error
        return self.reply


class FakeVoice:
    def __init__(self, wav=b"RIFF...", error=None):
        self.wav, self.error, self.calls = wav, error, []

    async def speak(self, text, speed):
        self.calls.append((text, speed))
        if self.error:
            raise self.error
        return self.wav


def make(fake):
    app.dependency_overrides[get_llm] = lambda: fake
    return TestClient(app)


def make_voice(fake):
    app.dependency_overrides[get_voice] = lambda: fake
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def test_chat_opening():
    fake = FakeLLM()
    r = make(fake).post("/api/chat", json={"level": "N5", "scenario": "ramen", "messages": []})
    assert r.status_code == 200
    assert r.json()["reply"]["text"] == "いらっしゃいませ！"
    assert isinstance(r.json()["reply"]["segments"], list)
    system, msgs = fake.calls[0]
    assert "ramen" in system and "N5" in system
    assert msgs == [{"role": "user", "content": OPENING_CUE}]


def test_history_trimmed_to_last_40():
    fake = FakeLLM()
    hist = [{"role": "user" if i % 2 else "assistant", "content": f"m{i}"} for i in range(50)]
    make(fake).post("/api/chat", json={"level": "N4", "scenario": "", "messages": hist})
    sent = fake.calls[0][1]
    assert sent[0]["content"] == OPENING_CUE and len(sent) == 41 and sent[-1]["content"] == "m49"


def test_bad_level_rejected():
    assert make(FakeLLM()).post("/api/chat", json={"level": "N6", "messages": []}).status_code == 422


def test_scenario_too_long_rejected():
    r = make(FakeLLM()).post("/api/chat", json={"level": "N5", "scenario": "x" * 501, "messages": []})
    assert r.status_code == 422


def test_blank_message_rejected():
    r = make(FakeLLM()).post("/api/chat", json={"level": "N5", "messages": [{"role": "user", "content": "   "}]})
    assert r.status_code == 422


def test_chat_llm_error_returns_503():
    r = make(FakeLLM(error=LLMError("Start it with: ollama serve"))).post(
        "/api/chat", json={"level": "N5", "messages": []})
    assert r.status_code == 503 and "ollama serve" in r.json()["detail"]


def test_translate():
    fake = FakeLLM(reply="Welcome!")
    r = make(fake).post("/api/translate", json={"text": "いらっしゃいませ！"})
    assert r.json() == {"english": "Welcome!"}


def test_chat_strips_romaji_asides_before_furigana():
    fake = FakeLLM(reply="こんにちは。(Konnichiwa.)")
    r = make(fake).post("/api/chat", json={"level": "N5", "scenario": "", "messages": []})
    reply = r.json()["reply"]
    assert reply["text"] == "こんにちは。"
    assert "".join(s["text"] for s in reply["segments"]) == "こんにちは。"


def test_speak_returns_wav():
    fake = FakeVoice(wav=b"RIFF....WAVE")
    r = make_voice(fake).post("/api/speak", json={"text": "こんにちは。", "speed": "slow"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/wav")
    assert r.content == b"RIFF....WAVE"
    assert fake.calls == [("こんにちは。", "slow")]


def test_speak_rejects_empty_and_bad_speed():
    client = make_voice(FakeVoice())
    assert client.post("/api/speak", json={"text": "   ", "speed": "slow"}).status_code == 422
    assert client.post("/api/speak", json={"text": "こんにちは。", "speed": "fast"}).status_code == 422


def test_speak_voice_error_is_503():
    r = make_voice(FakeVoice(error=VoiceError("msg"))).post(
        "/api/speak", json={"text": "こんにちは。", "speed": "normal"})
    assert r.status_code == 503 and r.json() == {"detail": "msg"}


def test_voice_credit():
    r = make_voice(FakeVoice()).get("/api/voice")
    assert r.status_code == 200 and r.json() == {"credit": VOICE_CREDIT}
