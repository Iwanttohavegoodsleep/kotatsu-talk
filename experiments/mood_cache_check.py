"""Does a mood-style call (different system prompt, JSON schema) between two tutor calls
slow the next tutor reply? Measured for the avatar design (approach B), 2026-12-07.
Needs Ollama with qwen3.5:9b. Prints the GPU memory, `ollama ps`, and per-round timings.

Usage: uv run python experiments/mood_cache_check.py
Results: experiments/results/2026-12-07-mood-call-timing.md
"""
import statistics
import subprocess
import time

import httpx

from tutor.prompts import OPENING_CUE, build_system_prompt

URL = "http://127.0.0.1:11434/api/chat"; MODEL = "qwen3.5:9b"
sys_p = build_system_prompt("N5", "ordering at a ramen shop")
msgs = [{"role": "user", "content": OPENING_CUE}]
pairs = [("いらっしゃいませ。なにになさいますか。", "ラーメンをください。"), ("はい。おのみものは？", "みずをください。"),
         ("かしこまりました。", "いくらですか。"), ("八百円です。", "カードでいいですか。"),
         ("はい、だいじょうぶです。", "ありがとうございます。"), ("ごゆっくりどうぞ。", "おいしいです。")] * 3
for a, u in pairs:
    msgs += [{"role": "assistant", "content": a}, {"role": "user", "content": u}]
def chat(system, m, fmt=None):
    body = {"model": MODEL, "messages": [{"role": "system", "content": system}] + m, "stream": False, "think": False,
            "options": {"num_ctx": 8192}}
    if fmt: body["format"] = fmt
    t = time.perf_counter(); r = httpx.post(URL, json=body, timeout=120).json()
    return time.perf_counter() - t, r.get("prompt_eval_count"), r.get("prompt_eval_duration", 0) / 1e9
mood_schema = {"type": "object", "properties": {"mood": {"enum": ["happy", "surprised", "sad", "relaxed", "neutral"]}}, "required": ["mood"]}
mood_sys = "You decide the face of an anime tutor character. Given the last lines of a Japanese lesson conversation and the tutor's new reply, answer the mood that fits the reply."
print("warm-up", chat(sys_p, msgs))
print("GPU:", subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"], capture_output=True, text=True, check=False).stdout.strip())
print(subprocess.run(["ollama", "ps"], capture_output=True, text=True, check=False).stdout)
base, after = [], []
for i in range(5):
    msgs2 = msgs + [{"role": "assistant", "content": "おいしいですね。"}, {"role": "user", "content": f"もういっぱい{i}ください。"}]
    s, n, pe = chat(sys_p, msgs2); base.append(s)
    print(f"tutor (cache warm): {s:.2f}s, prompt tokens {n}, prompt eval {pe:.2f}s")
    ms, mn, mpe = chat(mood_sys, [{"role": "user", "content": "\n".join(x["content"] for x in msgs2[-6:])}], mood_schema)
    print(f"  mood call: {ms:.2f}s, prompt tokens {mn}")
    msgs3 = msgs2 + [{"role": "assistant", "content": "はい、どうぞ。"}, {"role": "user", "content": "ありがとう。"}]
    s2, n2, pe2 = chat(sys_p, msgs3); after.append(s2)
    print(f"tutor right after mood: {s2:.2f}s, prompt tokens {n2}, prompt eval {pe2:.2f}s")
print(f"median tutor normal {statistics.median(base):.2f}s, after a mood call {statistics.median(after):.2f}s")
