"""Throwaway experiment: compare local LLMs as the Japanese tutor (spec build step 1).

Usage: uv run python experiments/model_test.py MODEL [MODEL ...]
Writes experiments/results/<timestamp>.md with timings, VRAM use and every reply.
"""

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

from tutor.prompts import OPENING_CUE, build_system_prompt

OLLAMA = "http://127.0.0.1:11434"
RESULTS = Path(__file__).parent / "results"

# (name, level, scenario, turns after OPENING_CUE). An assistant opener is
# included where the learner replies, so the roles alternate as in a real chat.
CASES = [
    ("1 opening", "N5", "ordering at a ramen shop", []),
    ("2 simple order", "N5", "ordering at a ramen shop", [
        ("assistant", "いらっしゃいませ！なにに　しますか。"),
        ("user", "ラーメンをください。みず　も　ほしいです。"),
    ]),
    ("3 particle mistake (recast に?)", "N4", "visiting a friend's house", [
        ("assistant", "いらっしゃい！週末は何をしましたか。"),
        ("user", "ともだちの家を行きました。"),
    ]),
    ("4 asks for English", "N3", "", [
        ("assistant", "最近、何か夢中になっていることはありますか。"),
        ("user", "Sorry, what does that mean in English?"),
    ]),
    ("5 casual in interview (stay in character)", "N2", "job interview", [
        ("assistant", "本日はお越しいただきありがとうございます。では、自己紹介をお願いします。"),
        ("user", "えっと、俺は田中。大学で経済をやってて、バイトはコンビニでずっとやってた。"
                 "この会社、なんかいい感じだと思ったから応募した。"),
    ]),
]


def strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def stream_reply(client: httpx.Client, body: dict) -> tuple[float, float, str]:
    """Return (seconds to first token, total seconds, reply text)."""
    start = time.perf_counter()
    ttft, parts = None, []
    with client.stream("POST", f"{OLLAMA}/api/chat", json=body) as r:
        if r.status_code != 200:
            r.read()
            raise RuntimeError(f"{r.status_code}: {r.text}")
        for line in r.iter_lines():
            if not line:
                continue
            piece = json.loads(line).get("message", {}).get("content", "")
            if piece and ttft is None:
                ttft = time.perf_counter() - start
            parts.append(piece)
    total = time.perf_counter() - start
    return ttft or total, total, strip_think("".join(parts))


def run_case(client: httpx.Client, model: str, level: str, scenario: str, turns) -> tuple[float, float, str]:
    messages = [{"role": "system", "content": build_system_prompt(level, scenario)},
                {"role": "user", "content": OPENING_CUE}]
    messages += [{"role": r, "content": c} for r, c in turns]
    body = {"model": model, "messages": messages, "stream": True,
            "options": {"temperature": 0.7, "num_ctx": 8192}}
    try:
        # think=False: time what the learner would hear, not hidden reasoning.
        return stream_reply(client, {**body, "think": False})
    except RuntimeError as e:
        if "think" not in str(e):
            raise
        return stream_reply(client, body)  # model has no thinking switch


def vram_gb(client: httpx.Client, model: str) -> float:
    for m in client.get(f"{OLLAMA}/api/ps").json().get("models", []):
        if m["name"] == model or m["model"] == model:
            return m.get("size_vram", 0) / 1e9
    return 0.0


def unload(client: httpx.Client, model: str) -> None:
    client.post(f"{OLLAMA}/api/generate", json={"model": model, "keep_alive": 0})


def main(models: list[str]) -> None:
    rows, replies = [], []
    with httpx.Client(timeout=300) as client:
        for model in models:
            print(f"== {model}: warming up", flush=True)
            run_case(client, model, "N5", "", [])
            model_rows = []
            for name, level, scenario, turns in CASES:
                ttft, total, reply = run_case(client, model, level, scenario, turns)
                print(f"   {name}: {ttft:.2f}s first token, {total:.2f}s total", flush=True)
                model_rows.append((name, ttft, total))
                replies.append((model, name, level, scenario, turns, reply))
            vram = vram_gb(client, model)
            rows += [(model, n, t, tt, vram) for n, t, tt in model_rows]
            unload(client, model)

    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"{datetime.now():%Y-%m-%d_%H%M}.md"
    lines = ["# Model test results", "", "| Model | Case | First token (s) | Total (s) | VRAM (GB) |",
             "|---|---|---|---|---|"]
    lines += [f"| {m} | {n} | {t:.2f} | {tt:.2f} | {v:.1f} |" for m, n, t, tt, v in rows]
    lines += ["", "## Replies", ""]
    for model, name, level, scenario, turns, reply in replies:
        lines += [f"### {model}: {name} ({level}, scenario: {scenario or 'free chat'})", ""]
        lines += [f"> **{r}:** {c}" for r, c in turns]
        lines += ["", f"**tutor:** {reply}", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Results: {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
