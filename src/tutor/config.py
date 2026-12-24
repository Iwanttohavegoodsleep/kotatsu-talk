"""Settings, read from environment variables so they can change without editing code."""

import os
from dataclasses import dataclass
from pathlib import Path

from tutor.asr import MODEL_FOLDER

# Chosen in Plan 1b Task 10 from scored candidates: see docs/decisions/2026-12-model-choice.md
DEFAULT_MODEL = "qwen3.5:9b"

# Chosen in Plan 2 Task 1 from the official terms: see docs/decisions/2026-12-voice-choice.md
# 四国めたん (ノーマル) = speaker 2; credit required by her voice terms.
DEFAULT_VOICE = 2
VOICE_CREDIT = "VOICEVOX:四国めたん"


@dataclass(frozen=True)
class Settings:
    ollama_url: str
    model: str
    timeout_s: float
    review_timeout_s: float
    mood_timeout_s: float
    role_timeout_s: float
    voicevox_url: str
    voice_speaker: int
    voice_timeout_s: float
    asr_model_dir: Path
    cloud_base_url: str
    cloud_api_key: str
    cloud_model: str
    voicevox_dir: Path
    mixamo_dir: Path


def load_settings() -> Settings:
    return Settings(
        ollama_url=os.environ.get("TUTOR_OLLAMA_URL", "http://127.0.0.1:11434"),
        model=os.environ.get("TUTOR_MODEL", DEFAULT_MODEL),
        # The first reply also waits for Ollama to load the model: usually ~20 s, but over 60 s seen.
        # Giving up early makes Ollama drop the half-loaded model, so a retry starts from zero.
        timeout_s=float(os.environ.get("TUTOR_LLM_TIMEOUT", "180")),
        review_timeout_s=float(os.environ.get("TUTOR_REVIEW_TIMEOUT", "120")),
        mood_timeout_s=float(os.environ.get("TUTOR_MOOD_TIMEOUT", "5")),
        role_timeout_s=float(os.environ.get("TUTOR_ROLE_TIMEOUT", "5")),
        voicevox_url=os.environ.get("TUTOR_VOICEVOX_URL", "http://127.0.0.1:50021"),
        voice_speaker=int(os.environ.get("TUTOR_VOICE", str(DEFAULT_VOICE))),
        voice_timeout_s=float(os.environ.get("TUTOR_VOICE_TIMEOUT", "30")),
        asr_model_dir=Path(
            os.environ.get(
                "TUTOR_ASR_MODEL_DIR",
                str(Path.home() / ".cache" / "japanese-tutor" / MODEL_FOLDER),
            )
        ),
        # Opt-in cloud LLM (Plan 7): unset key/model = cloud unavailable, local stays the default.
        # The key lives only in this env var; it never goes to the page, logs or tests.
        cloud_base_url=os.environ.get("TUTOR_CLOUD_BASE_URL", "https://api.openai.com/v1"),
        cloud_api_key=os.environ.get("TUTOR_CLOUD_API_KEY", ""),
        cloud_model=os.environ.get("TUTOR_CLOUD_MODEL", ""),
        voicevox_dir=Path(os.environ.get("TUTOR_VOICEVOX_DIR", str(Path.home() / "opt" / "voicevox_engine"))),
        # Optional Mixamo clips (FBX, the developer's own downloads; never committed).
        # Missing folder = the CC0 clips in web/motions/ are used instead.
        mixamo_dir=Path(
            os.environ.get("TUTOR_MIXAMO_DIR", str(Path.home() / ".local" / "share" / "japanese-tutor" / "mixamo"))
        ),
    )
