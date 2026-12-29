import io
import json
import math
import wave

import pytest
from fastapi.testclient import TestClient

from tutor.app import app, get_llm, get_recognizer, get_voice
from tutor.asr import SpeechModelMissing
from tutor.config import VOICE_CREDIT
from tutor.llm import LLMError
from tutor.prompts import OPENING_CUE
from tutor.voice import VoiceError


class FakeLLM:
    def __init__(self, reply="いらっしゃいませ！", error=None, raw_review=None):
        self.reply, self.error, self.calls = reply, error, []
        self.raw_review, self.json_calls = raw_review, []

    async def chat(self, system, messages):
        self.calls.append((system, messages))
        if self.error:
            raise self.error
        return self.reply

    async def chat_json(self, system, messages, schema, timeout_s):
        self.json_calls.append((system, messages, schema, timeout_s))
        if self.error:
            raise self.error
        return self.raw_review


class FakeVoice:
    def __init__(self, wav=b"RIFF...", error=None, mouth=None):
        self.wav, self.error, self.calls = wav, error, []
        self.mouth = mouth if mouth is not None else [(0, "-")]

    async def speak(self, text, speed):
        self.calls.append((text, speed))
        if self.error:
            raise self.error
        return self.wav

    async def speak_with_mouth(self, text, speed):
        self.calls.append((text, speed))
        if self.error:
            raise self.error
        return self.wav, self.mouth


def make(fake):
    app.dependency_overrides[get_llm] = lambda: fake
    return TestClient(app)


def make_voice(fake):
    app.dependency_overrides[get_voice] = lambda: fake
    return TestClient(app)


class FakeRecognizer:
    def __init__(self, text="雨が降っています"):
        self.text, self.lengths = text, []

    def transcribe(self, audio):
        self.lengths.append(len(audio))
        return self.text


def make_recognizer(fake):
    app.dependency_overrides[get_recognizer] = lambda: fake
    return TestClient(app)


def wav_bytes(seconds):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        # A quiet 440 Hz tone, not silence: silent recordings never reach the recognizer.
        n = int(seconds * 16000)
        w.writeframes(b"".join(int(3000 * math.sin(2 * math.pi * 440 * i / 16000)).to_bytes(2, "little", signed=True) for i in range(n)))
    return buf.getvalue()


def post_wav(client, data):
    return client.post("/api/transcribe", content=data, headers={"Content-Type": "audio/wav"})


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


def test_speak_sends_mouth_header():
    mouth = [(0, "a"), (120, "o"), (240, "-")]
    fake = FakeVoice(wav=b"RIFF....WAVE", mouth=mouth)
    r = make_voice(fake).post("/api/speak", json={"text": "こんにちは。", "speed": "normal"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/wav")
    assert r.content == b"RIFF....WAVE"
    header = r.headers["x-mouth"]
    assert header.isascii()
    assert json.loads(header) == [[0, "a"], [120, "o"], [240, "-"]]
    assert header == json.dumps(json.loads(header), separators=(",", ":"), ensure_ascii=True)
    assert fake.calls == [("こんにちは。", "normal")]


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


def test_transcribe_returns_text():
    fake = FakeRecognizer()
    r = post_wav(make_recognizer(fake), wav_bytes(1.0))
    assert r.status_code == 200
    assert r.json() == {"text": "雨が降っています"}
    assert fake.lengths == [16000 + 9600]  # padding applied before transcribe


def test_transcribe_strips_and_allows_empty():
    r = post_wav(make_recognizer(FakeRecognizer("  ")), wav_bytes(0.5))
    assert r.status_code == 200
    assert r.json() == {"text": ""}


def test_transcribe_silence_skips_the_model():
    fake = FakeRecognizer("え")
    silent = io.BytesIO()
    with wave.open(silent, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 16000)
    r = post_wav(make_recognizer(fake), silent.getvalue())
    assert r.json() == {"text": ""}
    assert fake.lengths == []  # recognizer never called on silence


def test_transcribe_drops_a_lone_filler():
    r = post_wav(make_recognizer(FakeRecognizer("え")), wav_bytes(1.0))
    assert r.json() == {"text": ""}


def test_transcribe_bad_audio_is_422():
    r = post_wav(make_recognizer(FakeRecognizer()), b"not a wav")
    assert r.status_code == 422
    assert r.json()["detail"] == "The recording isn't in the expected format (16 kHz mono WAV)."


def test_transcribe_odd_byte_wav_is_422():
    r = post_wav(make_recognizer(FakeRecognizer()), wav_bytes(1.0)[:1001])
    assert r.status_code == 422
    assert r.json()["detail"] == "The recording isn't in the expected format (16 kHz mono WAV)."


def test_transcribe_too_long_is_422():
    r = post_wav(make_recognizer(FakeRecognizer()), wav_bytes(31))
    assert r.status_code == 422
    assert r.json()["detail"] == "Recording too long (over 30 s). Keep each turn shorter."


def test_transcribe_model_missing_is_503():
    def raise_missing():
        raise SpeechModelMissing("The speech model isn't downloaded yet. Run: uv run japanese-tutor-models")

    app.dependency_overrides[get_recognizer] = raise_missing
    r = post_wav(TestClient(app), wav_bytes(0.5))
    assert r.status_code == 503
    assert r.json()["detail"] == "The speech model isn't downloaded yet. Run: uv run japanese-tutor-models"


def _review_raw():
    return {
        "fixes": [
            {"kind": "wrong", "said": "ラーメンを一つください です", "better": "ラーメンを一つください", "why": "ください is already polite."},
            {"kind": "wrong", "said": "きつねうどんください", "better": "ラーメンをください", "why": "invented line"},
        ],
        "praise": {"said": "みずもおねがいします。", "why": "も fits here."},
        "phrases": [
            {"text": "いらっしゃいませ", "english": "Welcome"},
            {"text": "ごちゅうもんは？", "english": "What will you have?"},
        ],
    }


def test_review_returns_rules_applied():
    fake = FakeLLM(raw_review=_review_raw())
    msgs = [
        {"role": "assistant", "content": "いらっしゃいませ。ごちゅうもんは？"},
        {"role": "user", "content": "ラーメンを一つください です", "spoken": True},
        {"role": "assistant", "content": "おのみものは？"},
        {"role": "user", "content": "みずもおねがいします", "spoken": True},
    ]
    r = make(fake).post("/api/review", json={"level": "N5", "scenario": "ラーメン屋", "messages": msgs})
    assert r.status_code == 200
    body = r.json()
    assert len(body["fixes"]) == 1
    fix = body["fixes"][0]
    assert fix["kind"] == "wrong"
    assert fix["said"] == "ラーメンを一つください です"
    assert fix["better"]["text"] == "ラーメンを一つください"
    assert isinstance(fix["better"]["segments"], list) and fix["better"]["segments"]
    assert len(body["phrases"]) == 2
    assert body["praise"] == {"said": "みずもおねがいします", "why": "も fits here."}
    assert fake.calls == []  # review never goes through chat()
    assert len(fake.json_calls) == 1
    system, messages, schema, timeout_s = fake.json_calls[0]
    assert "N5" in system and "ラーメン屋" in system
    assert len(messages) == 1 and messages[0]["role"] == "user"
    assert "ラーメンを一つください です" in messages[0]["content"]
    assert schema["properties"]["fixes"]["items"]["properties"]["kind"]["enum"] == ["wrong", "awkward", "misheard"]


def test_review_no_reviewable_lines_skips_model():
    fake = FakeLLM()
    msgs = [
        {"role": "assistant", "content": "Hello!"},
        {"role": "user", "content": "sushi ga suki", "spoken": True},
        {"role": "user", "content": "OK"},
    ]
    r = make(fake).post("/api/review", json={"level": "N5", "messages": msgs})
    assert r.status_code == 200
    assert r.json() == {"fixes": [], "praise": None, "phrases": []}
    assert fake.json_calls == [] and fake.calls == []


def test_review_sends_only_last_20_lines():
    fake = FakeLLM(raw_review={"fixes": [], "phrases": []})
    msgs = []
    for i in range(25):
        msgs.append({"role": "assistant", "content": f"て{i}"})
        msgs.append({"role": "user", "content": f"ライン{i}"})
    r = make(fake).post("/api/review", json={"level": "N5", "messages": msgs})
    assert r.status_code == 200
    sent = fake.json_calls[0][1][0]["content"]
    assert "ライン5" in sent and "ライン24" in sent
    assert "ライン4" not in sent and "ライン25" not in sent


def test_review_ollama_down_is_503():
    fake = FakeLLM(error=LLMError("Can't reach Ollama at http://x. Start it with: ollama serve"))
    msgs = [{"role": "user", "content": "すしがすきです"}]
    r = make(fake).post("/api/review", json={"level": "N5", "messages": msgs})
    assert r.status_code == 503
    assert "ollama serve" in r.json()["detail"]


def test_chat_unchanged_by_review_messages():
    # /api/chat must keep sending only role and content to Ollama, even when the
    # page's messages carry the review-only "spoken" flag.
    fake = FakeLLM()
    msgs = [{"role": "user", "content": "すしがすきです", "spoken": True}]
    r = make(fake).post("/api/chat", json={"level": "N5", "messages": msgs})
    assert r.status_code == 200
    for m in fake.calls[0][1]:
        assert set(m) == {"role", "content"}


def _mood_body(n=8):
    msgs = [{"role": "user" if i % 2 else "assistant", "content": f"m{i}"} for i in range(n)]
    return {"level": "N5", "scenario": "ramen shop", "messages": msgs, "reply": "おいしいですね！"}


def test_mood_returns_model_mood():
    fake = FakeLLM(raw_review={"mood": "happy"})
    r = make(fake).post("/api/mood", json=_mood_body())
    assert r.status_code == 200 and r.json() == {"mood": "happy"}


def test_mood_garbage_is_neutral():
    fake = FakeLLM(raw_review="not json")
    r = make(fake).post("/api/mood", json=_mood_body())
    assert r.status_code == 200 and r.json() == {"mood": "neutral"}
    fake2 = FakeLLM(raw_review={"mood": "furious"})
    r = make(fake2).post("/api/mood", json=_mood_body())
    assert r.status_code == 200 and r.json() == {"mood": "neutral"}


def test_mood_ollama_down_is_neutral():
    fake = FakeLLM(error=LLMError("Can't reach Ollama at http://x. Start it with: ollama serve"))
    r = make(fake).post("/api/mood", json=_mood_body())
    assert r.status_code == 200 and r.json() == {"mood": "neutral"}


def test_mood_sends_schema_and_last_6():
    fake = FakeLLM(raw_review={"mood": "sad"})
    r = make(fake).post("/api/mood", json=_mood_body(n=10))
    assert r.status_code == 200
    assert len(fake.json_calls) == 1
    system, messages, schema, timeout_s = fake.json_calls[0]
    assert "N5" in system and "ramen shop" in system
    assert len(messages) == 1 and messages[0]["role"] == "user"
    content = messages[0]["content"]
    assert content.splitlines()[-1] == "Tutor's new reply: おいしいですね！"
    assert "m4" in content and "m9" in content and "m3" not in content
    assert schema["properties"]["mood"]["enum"] == ["happy", "surprised", "sad", "relaxed", "angry", "neutral"]
    assert timeout_s == 5


def test_mood_rejects_bad_request():
    client = make(FakeLLM())
    assert client.post("/api/mood", json={"level": "N6", "messages": [], "reply": "x"}).status_code == 422
    assert client.post("/api/mood", json={"level": "N5", "messages": [], "reply": "  "}).status_code == 422


def _role_body(**kw):
    body = {"level": "N5", "scenario": "ordering at a ramen shop", "place": "Ramen shop"}
    body.update(kw)
    return body


def test_role_returns_model_role():
    fake = FakeLLM(raw_review={"role": "店員さん"})
    r = make(fake).post("/api/role", json=_role_body())
    assert r.status_code == 200 and r.json() == {"role": "店員さん"}


def test_role_romaji_is_null():
    fake = FakeLLM(raw_review={"role": "tenin-san"})
    r = make(fake).post("/api/role", json=_role_body())
    assert r.status_code == 200 and r.json() == {"role": None}


def test_role_garbage_is_null():
    fake = FakeLLM(raw_review="not json")
    r = make(fake).post("/api/role", json=_role_body())
    assert r.status_code == 200 and r.json() == {"role": None}


def test_role_ollama_down_is_null():
    fake = FakeLLM(error=LLMError("Can't reach Ollama at http://x. Start it with: ollama serve"))
    r = make(fake).post("/api/role", json=_role_body())
    assert r.status_code == 200 and r.json() == {"role": None}


def test_role_sends_schema_and_timeout():
    fake = FakeLLM(raw_review={"role": "店員さん"})
    r = make(fake).post("/api/role", json=_role_body())
    assert r.status_code == 200
    assert fake.calls == []  # role never goes through chat()
    assert len(fake.json_calls) == 1
    system, messages, schema, timeout_s = fake.json_calls[0]
    assert "N5" in system and "ramen shop" in system.lower() and "Ramen shop" in system
    assert messages == [{"role": "user", "content": "Name the role."}]
    assert schema["required"] == ["role"] and schema["properties"]["role"]["type"] == "string"
    assert timeout_s == 5


def test_role_rejects_bad_request():
    client = make(FakeLLM())
    assert client.post("/api/role", json={"level": "N6"}).status_code == 422
    assert client.post("/api/role", json=_role_body(place="x" * 41)).status_code == 422
    assert client.post("/api/role", json=_role_body(scenario="x" * 501)).status_code == 422


# Snapshot taken before Plan 4 Task 3; build_system_prompt must not change.
SNAPSHOT_N5_RAMEN = (
    "You are a Japanese conversation partner helping a learner practise speaking.\n\n"
    "The learner chose this situation: ramen shop\n"
    "The situation describes what the learner is doing. You play the other person in it, "
    "the one the learner is talking to, and stay in that role the whole time. "
    "Never speak as the learner, and never give the learner a name they didn't give you.\n\n"
    "Language level: JLPT N5. Use only very basic vocabulary and grammar: short simple sentences, "
    "です/ます form, mostly hiragana with only the most common kanji. "
    "Keep each sentence under about 10 words. Even when your character would talk in a harder way, "
    "use the easiest words that still fit the character.\n\n"
    "Rules:\n"
    "- Reply in Japanese, in 1 to 3 short sentences. Always end with a question or something "
    "the learner can easily answer. Never end the conversation yourself.\n"
    "- If the learner asks for English or is clearly stuck, help briefly in English, then go back to Japanese.\n"
    "- When the learner makes a mistake, do not explain it. Just use the correct form naturally in your reply, "
    "the way a friendly native speaker would.\n"
    "- Never use romaji, never add readings or translations in brackets, and never use markdown, "
    "lists or emoji. Write plain text only, because your reply is spoken aloud."
)
SNAPSHOT_N4_FREE = (
    "You are a Japanese conversation partner helping a learner practise speaking.\n\n"
    "This is a free conversation with no set situation. Be a friendly "
    "conversation partner and talk about whatever the learner likes.\n\n"
    "Language level: JLPT N4. Use basic everyday vocabulary and grammar: polite form, て-form, "
    "simple connected sentences, common kanji. Even when your character would talk in a harder way, "
    "use the easiest words that still fit the character.\n\n"
    "Rules:\n"
    "- Reply in Japanese, in 1 to 3 short sentences. Always end with a question or something "
    "the learner can easily answer. Never end the conversation yourself.\n"
    "- If the learner asks for English or is clearly stuck, help briefly in English, then go back to Japanese.\n"
    "- When the learner makes a mistake, do not explain it. Just use the correct form naturally in your reply, "
    "the way a friendly native speaker would.\n"
    "- Never use romaji, never add readings or translations in brackets, and never use markdown, "
    "lists or emoji. Write plain text only, because your reply is spoken aloud."
)


def test_chat_prompt_unchanged():
    from tutor.prompts import build_system_prompt

    assert build_system_prompt("N5", "ramen shop") == SNAPSHOT_N5_RAMEN
    assert build_system_prompt("N4", "") == SNAPSHOT_N4_FREE


def test_startup_without_speech_model_still_serves(tmp_path, monkeypatch):
    # Startup warms the recognizer, but a missing model folder must not break
    # the app: the lifespan ignores SpeechModelMissing and /api/health works.
    monkeypatch.setenv("TUTOR_ASR_MODEL_DIR", str(tmp_path))  # empty dir: no model files
    for var in ("TUTOR_CLOUD_API_KEY", "TUTOR_CLOUD_MODEL", "TUTOR_CLOUD_BASE_URL"):
        monkeypatch.delenv(var, raising=False)
    with TestClient(app) as client:  # "with" runs the lifespan startup
        r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "cloud_available": False, "cloud_host": "api.openai.com"}
