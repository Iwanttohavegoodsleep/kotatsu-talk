"""The web server: JSON API under /api, and the web page from web/."""

from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from tutor.cleanup import strip_romaji_asides
from tutor.config import VOICE_CREDIT, load_settings
from tutor.furigana import to_segments
from tutor.llm import LLMError, OllamaClient
from tutor.prompts import OPENING_CUE, TRANSLATE_SYSTEM_PROMPT, build_system_prompt
from tutor.schemas import (
    ChatRequest,
    ChatResponse,
    SpeakRequest,
    TranslateRequest,
    TranslateResponse,
    TutorReply,
    VoiceResponse,
)
from tutor.voice import VoiceError, VoicevoxClient

WEB_DIR = Path(__file__).resolve().parents[2] / "web"

app = FastAPI(title="Japanese Tutor")

_client: OllamaClient | None = None
_voice: VoicevoxClient | None = None


def get_llm() -> OllamaClient:
    # One client for the app's lifetime; tests replace this with a fake via dependency_overrides.
    global _client
    if _client is None:
        s = load_settings()
        _client = OllamaClient(s.ollama_url, s.model, s.timeout_s)
    return _client


def get_voice() -> VoicevoxClient:
    # One client for the app's lifetime; tests replace this with a fake via dependency_overrides.
    global _voice
    if _voice is None:
        s = load_settings()
        _voice = VoicevoxClient(s.voicevox_url, s.voice_speaker, s.voice_timeout_s)
    return _voice


@app.exception_handler(LLMError)
async def llm_error_handler(_req, exc: LLMError) -> JSONResponse:
    # str(LLMError) is already a plain English message saying what to do.
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(VoiceError)
async def voice_error_handler(_req, exc: VoiceError) -> JSONResponse:
    # str(VoiceError) is already a plain English message saying what to do.
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, llm: OllamaClient = Depends(get_llm)) -> ChatResponse:
    system = build_system_prompt(req.level, req.scenario)
    # The opening cue always starts the list; only the last 40 messages are sent.
    messages = [{"role": "user", "content": OPENING_CUE}]
    messages += [m.model_dump() for m in req.messages[-40:]]
    # Cleaned before furigana, so the page, furigana and later translation all see the same text.
    text = strip_romaji_asides(await llm.chat(system, messages))
    return ChatResponse(reply=TutorReply(text=text, segments=to_segments(text)))


@app.post("/api/translate", response_model=TranslateResponse)
async def translate(req: TranslateRequest, llm: OllamaClient = Depends(get_llm)) -> TranslateResponse:
    english = await llm.chat(TRANSLATE_SYSTEM_PROMPT, [{"role": "user", "content": req.text}])
    return TranslateResponse(english=english)


@app.post("/api/speak")
async def speak(req: SpeakRequest, voice: VoicevoxClient = Depends(get_voice)) -> Response:
    wav = await voice.speak(req.text, req.speed)
    return Response(content=wav, media_type="audio/wav")


@app.get("/api/voice", response_model=VoiceResponse)
def voice_credit() -> VoiceResponse:
    return VoiceResponse(credit=VOICE_CREDIT)


# Mounted last so it doesn't shadow the /api routes.
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")


def main() -> None:
    # 127.0.0.1 only: the app must never be reachable from other computers.
    uvicorn.run("tutor.app:app", host="127.0.0.1", port=8000)
