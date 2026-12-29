"""The web server: JSON API under /api, and the web page from web/."""

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from tutor.asr import MAX_SECONDS, SAMPLE_RATE, TOO_LONG_MSG, AudioError, Recognizer, ReazonRecognizer, SpeechModelMissing, clean_transcript, is_silent, pad, read_wav
from tutor.cleanup import strip_romaji_asides
from tutor.config import VOICE_CREDIT, load_settings
from tutor.furigana import to_segments
from tutor.llm import LLMError, OllamaClient, OpenAIClient
from tutor.mood import MOOD_SCHEMA, format_mood_input, pick_mood
from tutor.prompts import OPENING_CUE, TRANSLATE_SYSTEM_PROMPT, build_mood_prompt, build_review_prompt, build_role_prompt, build_system_prompt
from tutor.review import REVIEW_SCHEMA, apply_rules, fix_limit, format_transcript, select_lines, until_disconnected
from tutor.role import ROLE_SCHEMA, pick_role
from tutor.services import ServiceManager
from tutor.schemas import (
    ChatRequest,
    ChatResponse,
    MoodRequest,
    MoodResponse,
    ReviewRequest,
    RoleRequest,
    RoleResponse,
    ReviewResponse,
    SpeakRequest,
    TranscribeResponse,
    TranslateRequest,
    TranslateResponse,
    TutorReply,
    VoiceResponse,
)
from tutor.voice import VoiceError, VoicevoxClient

WEB_DIR = Path(__file__).resolve().parents[2] / "web"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Load the speech model at startup in a worker thread, so the learner's
    # first spoken turn doesn't pay the ~2.5 s load. A missing model is ignored
    # here; /api/transcribe still returns its plain 503 later.
    def warm_recognizer():
        try:
            get_recognizer()
        except SpeechModelMissing:
            pass

    await run_in_threadpool(warm_recognizer)
    yield
    # Stop only the services this app started; already-running ones are left alone.
    if _services is not None:
        await run_in_threadpool(_services.stop_started)


app = FastAPI(title="Kotatsu Talk", lifespan=lifespan)


class LLMClient(Protocol):
    """What the endpoints use: both OllamaClient and OpenAIClient satisfy this."""

    async def chat(self, system: str, messages: list[dict[str, str]]) -> str: ...

    async def chat_json(self, system: str, messages: list[dict[str, str]], schema: dict, timeout_s: float) -> dict: ...


CLOUD_NOT_SETUP_MSG = "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart."

_clients: dict[str, LLMClient] = {}
_voice: VoicevoxClient | None = None
_recognizer: ReazonRecognizer | None = None
_services: ServiceManager | None = None


def get_llm(request: Request) -> LLMClient:
    # The page sends X-Tutor-Provider on every LLM call: "local" (default) or "cloud".
    # One client per provider for the app's lifetime; tests replace this with a fake via dependency_overrides.
    provider = request.headers.get("X-Tutor-Provider", "local")
    if provider not in ("local", "cloud"):
        raise HTTPException(status_code=400, detail=f"Unknown provider '{provider}'. Use 'local' or 'cloud'.")
    if provider not in _clients:
        s = load_settings()
        if provider == "local":
            _clients[provider] = OllamaClient(s.ollama_url, s.model, s.timeout_s)
        else:
            if not s.cloud_api_key or not s.cloud_model:
                # The key never goes to the page, so the message only says which env vars to set.
                raise HTTPException(status_code=400, detail=CLOUD_NOT_SETUP_MSG)
            _clients[provider] = OpenAIClient(s.cloud_base_url, s.cloud_api_key, s.cloud_model, s.timeout_s)
    return _clients[provider]


def get_voice() -> VoicevoxClient:
    # One client for the app's lifetime; tests replace this with a fake via dependency_overrides.
    global _voice
    if _voice is None:
        s = load_settings()
        _voice = VoicevoxClient(s.voicevox_url, s.voice_speaker, s.voice_timeout_s)
    return _voice


def get_services() -> ServiceManager:
    # One manager for the app's lifetime; tests replace this with a fake via dependency_overrides.
    global _services
    if _services is None:
        s = load_settings()
        _services = ServiceManager(
            voicevox_url=s.voicevox_url,
            voicevox_dir=s.voicevox_dir,
            ollama_url=s.ollama_url,
            model=s.model,
        )
    return _services


def get_recognizer() -> Recognizer:
    # Loaded once, lazily; tests replace this with a fake via dependency_overrides.
    global _recognizer
    if _recognizer is None:
        s = load_settings()
        _recognizer = ReazonRecognizer(s.asr_model_dir)
    return _recognizer


@app.exception_handler(LLMError)
async def llm_error_handler(_req, exc: LLMError) -> JSONResponse:
    # str(LLMError) is already a plain English message saying what to do.
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(VoiceError)
async def voice_error_handler(_req, exc: VoiceError) -> JSONResponse:
    # str(VoiceError) is already a plain English message saying what to do.
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(AudioError)
async def audio_error_handler(_req, exc: AudioError) -> JSONResponse:
    # str(AudioError) is already a plain English message saying what to do.
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(SpeechModelMissing)
async def speech_model_missing_handler(_req, exc: SpeechModelMissing) -> JSONResponse:
    # str(SpeechModelMissing) is already a plain English message saying what to do.
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/api/health")
def health() -> dict[str, object]:
    s = load_settings()
    # Only whether cloud is usable and the provider's host name: never the key or the full URL.
    return {
        "status": "ok",
        "cloud_available": bool(s.cloud_api_key and s.cloud_model),
        "cloud_host": urlparse(s.cloud_base_url).hostname or "",
    }


@app.get("/api/services")
async def services_status(mgr: ServiceManager = Depends(get_services)) -> dict[str, str]:
    # Only the short state words (plus the model name when it is missing): never paths, URLs with secrets, or keys.
    return await mgr.status()


@app.post("/api/services/{name}/start")
async def services_start(name: str, mgr: ServiceManager = Depends(get_services)) -> dict[str, str]:
    try:
        await mgr.start(name)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown service '{name}'. Use 'voice' or 'local_llm'.")
    return await mgr.status()


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, llm: LLMClient = Depends(get_llm)) -> ChatResponse:
    system = build_system_prompt(req.level, req.scenario)
    # The opening cue always starts the list; only the last 40 messages are sent.
    messages = [{"role": "user", "content": OPENING_CUE}]
    messages += [m.model_dump() for m in req.messages[-40:]]
    # Cleaned before furigana, so the page, furigana and later translation all see the same text.
    text = strip_romaji_asides(await llm.chat(system, messages))
    return ChatResponse(reply=TutorReply(text=text, segments=to_segments(text)))


@app.post("/api/review", response_model=ReviewResponse)
async def review(request: Request, req: ReviewRequest, llm: LLMClient = Depends(get_llm)) -> ReviewResponse:
    lines = select_lines(req.messages)
    if not lines:
        return ReviewResponse(fixes=[], phrases=[])  # nothing reviewable: no model call
    system = build_review_prompt(req.level, req.scenario, fix_limit(req.level))
    messages = [{"role": "user", "content": format_transcript(lines)}]
    raw = await until_disconnected(
        llm.chat_json(system, messages, REVIEW_SCHEMA, load_settings().review_timeout_s),
        request.is_disconnected,
    )
    if raw is None:
        # The learner left; the client is gone, so nobody reads this response.
        raise LLMError("The review was cancelled because you left. Start a new conversation to try again.")
    return apply_rules(raw, lines, req.level)


@app.post("/api/mood", response_model=MoodResponse)
async def mood(req: MoodRequest, llm: LLMClient = Depends(get_llm)) -> MoodResponse:
    # A mood call never fails in a way the learner sees: any error or bad answer is neutral.
    system = build_mood_prompt(req.level, req.scenario)
    messages = [{"role": "user", "content": format_mood_input(req.messages, req.reply)}]
    try:
        raw = await llm.chat_json(system, messages, MOOD_SCHEMA, load_settings().mood_timeout_s)
    except LLMError:
        return MoodResponse(mood="neutral")
    return MoodResponse(mood=pick_mood(raw))


@app.post("/api/role", response_model=RoleResponse)
async def role(req: RoleRequest, llm: LLMClient = Depends(get_llm)) -> RoleResponse:
    # A role call never fails in a way the learner sees: any error or bad answer is null.
    system = build_role_prompt(req.level, req.scenario, req.place)
    messages = [{"role": "user", "content": "Name the role."}]
    try:
        raw = await llm.chat_json(system, messages, ROLE_SCHEMA, load_settings().role_timeout_s)
    except LLMError:
        return RoleResponse(role=None)
    return RoleResponse(role=pick_role(raw))


@app.post("/api/translate", response_model=TranslateResponse)
async def translate(req: TranslateRequest, llm: LLMClient = Depends(get_llm)) -> TranslateResponse:
    english = await llm.chat(TRANSLATE_SYSTEM_PROMPT, [{"role": "user", "content": req.text}])
    return TranslateResponse(english=english)


@app.post("/api/speak")
async def speak(req: SpeakRequest, voice: VoicevoxClient = Depends(get_voice)) -> Response:
    wav, mouth = await voice.speak_with_mouth(req.text, req.speed)
    # Compact ASCII JSON: [[start_ms, "vowel"], ...]
    x_mouth = json.dumps([[ms, v] for ms, v in mouth], separators=(",", ":"), ensure_ascii=True)
    return Response(content=wav, media_type="audio/wav", headers={"X-Mouth": x_mouth})


@app.get("/api/voice", response_model=VoiceResponse)
def voice_credit() -> VoiceResponse:
    return VoiceResponse(credit=VOICE_CREDIT)


def _mixamo_path(folder: Path, name: str) -> Path | None:
    """The resolved path of one clip, or None when the name is not a plain *.fbx
    file inside the folder (no .., no subdirectories, no symlink escape)."""
    if not name or "/" in name or "\\" in name or name.startswith(".") or ".." in name:
        return None
    path = (folder / f"{name}.fbx").resolve()
    # Resolve and check the result stays inside the folder (no symlink escape).
    if not str(path).startswith(str(folder.resolve()) + "/") or not path.is_file():
        return None
    if path.suffix != ".fbx":
        return None
    return path


@app.get("/mixamo/")
def mixamo_index() -> dict[str, list[str]]:
    """List the available Mixamo clip names (no extension), so the page only
    requests files that exist (a 404 would log a console error in the browser).
    A missing folder answers an empty list, not a 404."""
    folder = load_settings().mixamo_dir
    try:
        names = sorted(
            p.name[: -len(".fbx")] for p in folder.glob("*.fbx") if _mixamo_path(folder, p.name[: -len(".fbx")])
        )
    except OSError:
        names = []
    return {"clips": names}


@app.get("/mixamo/{name}.fbx")
def mixamo_clip(name: str) -> Response:
    """Serve one Mixamo FBX clip from the developer's local folder (never committed).

    Only plain *.fbx names from that folder: no subdirectories, no .., no other
    file types. A missing folder or file is a plain 404 (the page falls back to
    the CC0 clips silently).
    """
    path = _mixamo_path(load_settings().mixamo_dir, name)
    if path is None:
        raise HTTPException(status_code=404, detail="Not found")
    return Response(content=path.read_bytes(), media_type="application/octet-stream")


@app.post("/api/transcribe", response_model=TranscribeResponse)
async def transcribe(request: Request, rec: Recognizer = Depends(get_recognizer)) -> TranscribeResponse:
    body = await request.body()
    # Reject oversized uploads before parsing: 30 s of 16 kHz 16-bit mono plus the WAV header.
    if len(body) > MAX_SECONDS * SAMPLE_RATE * 2 + 1024:
        raise AudioError(TOO_LONG_MSG)
    audio = read_wav(body)
    if is_silent(audio):
        return TranscribeResponse(text="")  # the model would make up a word on silence
    audio = pad(audio)
    # Recognition blocks the event loop, so it runs in a worker thread; the LLM keeps the GPU, ASR stays on the CPU.
    text = await run_in_threadpool(rec.transcribe, audio)
    return TranscribeResponse(text=clean_transcript(text))


class WebFiles(StaticFiles):
    """The page's files, with "ask before using your saved copy" on each of them.

    Without this header a browser guesses how long a file stays good, and keeps
    running old code for hours after an update, even after a reload. Unchanged
    files still answer with a tiny 304, so big ones are not sent again.
    """

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


# Mounted last so it doesn't shadow the /api routes.
app.mount("/", WebFiles(directory=WEB_DIR, html=True), name="web")


def main() -> None:
    # 127.0.0.1 only: the app must never be reachable from other computers.
    uvicorn.run("tutor.app:app", host="127.0.0.1", port=8000)
