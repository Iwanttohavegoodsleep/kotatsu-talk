"""Speech-to-text on the CPU with ReazonSpeech via sherpa-onnx.

The tutor LLM keeps the GPU; this never touches it (sherpa-onnx runs on the CPU).
Audio lives in memory for one request only: it is never written to disk or logged.
"""

import io
import wave
from pathlib import Path
from typing import Protocol

import numpy as np

SAMPLE_RATE = 16000
PAD_SECONDS = 0.3
MAX_SECONDS = 30

FORMAT_MSG = "The recording isn't in the expected format (16 kHz mono WAV)."
TOO_LONG_MSG = "Recording too long (over 30 s). Keep each turn shorter."
MODEL_MISSING_MSG = "The speech model isn't downloaded yet. Run: uv run japanese-tutor-models"

MODEL_FOLDER = "sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01"
MODEL_FILES = (
    "encoder-epoch-99-avg-1.int8.onnx",
    "decoder-epoch-99-avg-1.int8.onnx",
    "joiner-epoch-99-avg-1.int8.onnx",
    "tokens.txt",
)


class AudioError(Exception):
    """Bad audio from the learner. str(error) is a plain message safe to show (→ 422)."""


class SpeechModelMissing(Exception):
    """The speech model isn't downloaded. str(error) is a plain message safe to show (→ 503)."""


def read_wav(data: bytes) -> np.ndarray:
    """Decode 16 kHz mono 16-bit PCM WAV to float32 samples in [-1, 1]."""
    try:
        with wave.open(io.BytesIO(data), "rb") as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getframerate() != SAMPLE_RATE:
                raise AudioError(FORMAT_MSG)
            n = w.getnframes()
            if n / SAMPLE_RATE > MAX_SECONDS:
                raise AudioError(TOO_LONG_MSG)
            raw = w.readframes(n)
    except (wave.Error, EOFError) as e:  # EOFError: empty or cut-off upload
        raise AudioError(FORMAT_MSG) from e
    try:
        return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    except ValueError as e:  # data chunk cut off at an odd byte
        raise AudioError(FORMAT_MSG) from e


SILENCE_RMS = 0.003  # about -50 dBFS: below this the recording has no speech in it
# What the model makes up on silence or noise. A lone one of these is not a turn.
FILLERS = {"え", "えー", "えっ", "あ", "あー", "あっ", "ん", "んー"}


def is_silent(audio: np.ndarray) -> bool:
    """True when the recording is too quiet to hold speech, so it isn't sent to the model."""
    return audio.size == 0 or float(np.sqrt(np.mean(np.square(audio)))) < SILENCE_RMS


def clean_transcript(text: str) -> str:
    """Strip spaces; a lone filler sound ("え") counts as nothing heard."""
    text = text.strip()
    return "" if text.strip("。、！？!?.,… 　") in FILLERS else text


def pad(audio: np.ndarray) -> np.ndarray:
    # ReazonSpeech drops the start of an utterance without silence around it.
    silence = np.zeros(int(SAMPLE_RATE * PAD_SECONDS), dtype=np.float32)
    return np.concatenate([silence, audio, silence])


class Recognizer(Protocol):
    def transcribe(self, audio: np.ndarray) -> str:
        """Audio is already padded, 16 kHz float32. Returns the recognized text."""
        ...


class ReazonRecognizer:
    def __init__(self, model_dir: Path) -> None:
        missing = [f for f in MODEL_FILES if not (model_dir / f).is_file()]
        if missing:
            raise SpeechModelMissing(MODEL_MISSING_MSG)
        import sherpa_onnx  # loaded only when a real recognizer is built, never in tests

        self._rec = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(model_dir / "encoder-epoch-99-avg-1.int8.onnx"),
            decoder=str(model_dir / "decoder-epoch-99-avg-1.int8.onnx"),
            joiner=str(model_dir / "joiner-epoch-99-avg-1.int8.onnx"),
            tokens=str(model_dir / "tokens.txt"),
            num_threads=6,  # CPU; the GPU belongs to the tutor LLM
        )

    def transcribe(self, audio: np.ndarray) -> str:
        stream = self._rec.create_stream()
        stream.accept_waveform(SAMPLE_RATE, audio)
        self._rec.decode_stream(stream)
        return stream.result.text
