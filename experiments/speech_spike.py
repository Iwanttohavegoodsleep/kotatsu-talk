"""Throwaway spike: is speech on the CPU fast enough while the tutor LLM has the GPU?

Needs: VOICEVOX engine (CPU build) on 127.0.0.1:50021, Ollama with the tutor model.
Usage: uv run --with faster-whisper python experiments/speech_spike.py [LLM_MODEL]
       (WHISPER_DEVICE=cuda to run Whisper on the GPU)
Measures, per learner line: VOICEVOX synthesis, Whisper (CPU, int8) transcription,
and one full turn: Whisper -> LLM (GPU) -> VOICEVOX of the reply. Target: under ~3 s.
"""

import asyncio
import io
import os
import sys
import time
import wave

import httpx
import numpy as np
from faster_whisper import WhisperModel

from tutor.cleanup import strip_romaji_asides
from tutor.llm import OllamaClient
from tutor.prompts import OPENING_CUE, build_system_prompt

VOICEVOX = "http://127.0.0.1:50021"
LEARNER_SPEAKER = 2  # 四国めたん (normal); stands in for the learner's voice
TUTOR_SPEAKER = 3  # ずんだもん (normal)
LINES = [
    "雨が降っています",
    "頭が痛いです",
    "東京駅はどこですか",
    "ラーメンを一つください。水もほしいです。",
    "ともだちの家を行きました",  # learner mistake: does Whisper "fix" it to に?
]


def speak(client: httpx.Client, text: str, speaker: int, rate: int = 24000) -> tuple[bytes, float]:
    start = time.perf_counter()
    q = client.post(f"{VOICEVOX}/audio_query", params={"text": text, "speaker": speaker}).json()
    q["outputSamplingRate"] = rate
    wav = client.post(f"{VOICEVOX}/synthesis", params={"speaker": speaker}, json=q).content
    return wav, time.perf_counter() - start


def seconds_of(wav: bytes) -> float:
    with wave.open(io.BytesIO(wav)) as w:
        return w.getnframes() / w.getframerate()


def transcribe(model: WhisperModel, wav: bytes) -> tuple[str, float]:
    start = time.perf_counter()
    with wave.open(io.BytesIO(wav)) as w:  # 16 kHz mono 16-bit, as Whisper wants
        audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    segments, _ = model.transcribe(audio, language="ja", beam_size=1, vad_filter=False)
    text = "".join(s.text for s in segments).strip()
    return text, time.perf_counter() - start


async def main(llm_model: str) -> None:
    client = httpx.Client(timeout=60)
    t = time.perf_counter()
    dev = os.environ.get("WHISPER_DEVICE", "cpu")  # "cuda" needs the nvidia-cublas/cudnn wheels on LD_LIBRARY_PATH
    whisper = WhisperModel("large-v3-turbo", device=dev, compute_type="int8" if dev == "cpu" else "int8_float16", cpu_threads=6)
    print(f"Whisper loaded in {time.perf_counter() - t:.1f} s")
    speak(client, "こんにちは", TUTOR_SPEAKER)  # warm up VOICEVOX
    transcribe(whisper, speak(client, "こんにちは", LEARNER_SPEAKER, 16000)[0])  # warm up Whisper

    llm = OllamaClient("http://127.0.0.1:11434", llm_model, 120)
    system = build_system_prompt("N5", "")
    await llm.chat(system, [{"role": "user", "content": OPENING_CUE}])  # load the LLM onto the GPU

    print(f"\n| line | audio s | VOICEVOX s | Whisper s | heard | LLM s | reply TTS s | turn total s |")
    print("|---|---|---|---|---|---|---|---|")
    for line in LINES:
        wav, tts_s = speak(client, line, LEARNER_SPEAKER, 16000)
        heard, stt_s = transcribe(whisper, wav)
        t = time.perf_counter()
        reply = strip_romaji_asides(await llm.chat(system, [
            {"role": "user", "content": OPENING_CUE},
            {"role": "assistant", "content": "こんにちは！きょうは どうですか？"},
            {"role": "user", "content": heard},
        ]))
        llm_s = time.perf_counter() - t
        _, reply_tts_s = speak(client, reply, TUTOR_SPEAKER)
        total = stt_s + llm_s + reply_tts_s
        print(f"| {line} | {seconds_of(wav):.1f} | {tts_s:.2f} | {stt_s:.2f} | {heard} | "
              f"{llm_s:.2f} | {reply_tts_s:.2f} | **{total:.2f}** |")
        print(f"|  ↳ reply: {reply} |||||||")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "qwen3.5:9b"))
