"""Settings, read from environment variables so they can change without editing code."""

import os
from dataclasses import dataclass

# Chosen in Plan 1b Task 10 from scored candidates: see docs/decisions/2026-12-model-choice.md
DEFAULT_MODEL = "qwen3.5:9b"


@dataclass(frozen=True)
class Settings:
    ollama_url: str
    model: str
    timeout_s: float


def load_settings() -> Settings:
    return Settings(
        ollama_url=os.environ.get("TUTOR_OLLAMA_URL", "http://127.0.0.1:11434"),
        model=os.environ.get("TUTOR_MODEL", DEFAULT_MODEL),
        timeout_s=float(os.environ.get("TUTOR_LLM_TIMEOUT", "60")),
    )
