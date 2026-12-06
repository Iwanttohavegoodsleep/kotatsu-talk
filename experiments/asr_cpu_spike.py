"""Throwaway spike: time CPU speech recognizers (ReazonSpeech, SenseVoice) on VOICEVOX audio.

Models from https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models:
  sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01, sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09
Usage: SHERPA_MODELS=<dir with both> uv run --no-project --with sherpa-onnx --with httpx --with numpy \
         python experiments/asr_cpu_spike.py PAD_SECONDS
ReazonSpeech drops the start of an utterance without ~0.3 s of silence around it (PAD_SECONDS).
"""
import os
import io, sys, time, wave
import httpx, numpy as np, sherpa_onnx

D = os.environ["SHERPA_MODELS"]
LINES = ["雨が降っています", "頭が痛いです", "東京駅はどこですか",
         "ラーメンを一つください。水もほしいです。", "ともだちの家を行きました",
         "きのう、がっこうで ともだちと あそびました。", "わたしは すしが すきじゃないです。"]

def speak(c, text, speaker):
    q = c.post("http://127.0.0.1:50021/audio_query", params={"text": text, "speaker": speaker}).json()
    q["outputSamplingRate"] = 16000
    wav = c.post("http://127.0.0.1:50021/synthesis", params={"speaker": speaker}, json=q).content
    with wave.open(io.BytesIO(wav)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768

sv = sherpa_onnx.OfflineRecognizer.from_sense_voice(
    model=f"{D}/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/model.int8.onnx",
    tokens=f"{D}/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09/tokens.txt",
    language="ja", use_itn=True, num_threads=6)
R = f"{D}/sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01"
rz = sherpa_onnx.OfflineRecognizer.from_transducer(
    encoder=f"{R}/encoder-epoch-99-avg-1.int8.onnx", decoder=f"{R}/decoder-epoch-99-avg-1.int8.onnx",
    joiner=f"{R}/joiner-epoch-99-avg-1.int8.onnx", tokens=f"{R}/tokens.txt", num_threads=6)

def run(rec, audio):
    pad = np.zeros(int(16000 * PAD), dtype=np.float32); audio = np.concatenate([pad, audio, pad])
    t = time.perf_counter(); s = rec.create_stream(); s.accept_waveform(16000, audio)
    rec.decode_stream(s); return s.result.text, time.perf_counter() - t

PAD = float(sys.argv[1])
c = httpx.Client(timeout=60)
run(sv, speak(c, "こんにちは", 2)); run(rz, speak(c, "こんにちは", 2))  # warm up
print("| said | voice | SenseVoice s | SenseVoice heard | ReazonSpeech s | ReazonSpeech heard |\n|---|---|---|---|---|---|")
for speaker in (2, 13):  # 四国めたん, 青山龍星 (a male voice)
    for line in LINES:
        a = speak(c, line, speaker)
        (t1, s1), (t2, s2) = run(sv, a), run(rz, a)
        print(f"| {line} | {speaker} | {s1:.2f} | {t1} | {s2:.2f} | {t2} |")
