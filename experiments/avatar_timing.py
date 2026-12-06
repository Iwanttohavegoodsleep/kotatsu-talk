"""Avatar GPU cost (Plan 4 Task 1): does drawing a VRM in the browser slow the tutor's replies?

For "no avatar" and then each avatar, it opens experiments/avatar_spike.html in a hidden
Chromium that draws on the real GPU (the same ANGLE/OpenGL path desktop Chrome uses on
Linux), records GPU memory (nvidia-smi) and Qwen's CPU/GPU split (ollama ps), and times 10
/api/chat replies on a 20-turn conversation while the avatar is drawn.

Needs: the app on 127.0.0.1:8000, Ollama with the tutor model, and the test avatars listed in
experiments/avatars.json (fetch them once: uv run python experiments/fetch_test_avatars.py).
Usage: uv run python experiments/avatar_timing.py [--w 600 --h 400 --fps 30] [--cold] [--label NAME]
                                                  [--avatar PATH.vrm ...]
--avatar measures your own .vrm files instead of the list (repeat it for several).
Writes experiments/results/<YYYY-MM-DD-HHMM>-avatar-gpu[-NAME].md
"""

import argparse
import json
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

from tutor.config import load_settings

ROOT = Path(__file__).resolve().parent.parent
APP = "http://127.0.0.1:8000"
SPIKE = "http://127.0.0.1:8002/experiments/avatar_spike.html"
GPU_ARGS = ["--ignore-gpu-blocklist", "--enable-gpu", "--use-angle=gl-egl"]


def listed_avatars() -> list[tuple[str, Path]]:
    """(name, local file) for every avatar in experiments/avatars.json."""
    entries = json.loads((ROOT / "experiments" / "avatars.json").read_text(encoding="utf-8"))
    return [(e["name"], ROOT / Path(e["file"]).expanduser()) for e in entries]

TURNS = [("ラーメンをください。", "はい。おのみものは？"), ("みずをください。", "かしこまりました。"),
         ("いくらですか。", "八百円です。"), ("カードでいいですか。", "はい、だいじょうぶです。"),
         ("ありがとうございます。", "ごゆっくりどうぞ。")] * 2


def gpu_used_mib() -> int:
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, check=True).stdout
    return int(out.strip().splitlines()[0])


def qwen_split() -> str:
    out = subprocess.run(["ollama", "ps"], capture_output=True, text=True, check=False).stdout
    m = re.search(r"\d+%(?:/\d+%)? (?:CPU/GPU|GPU|CPU)", out)
    return m.group(0) if m else "not loaded"


def unload() -> None:
    subprocess.run(["ollama", "stop", load_settings().model], capture_output=True, check=False)
    for _ in range(30):
        if qwen_split() == "not loaded":
            return
        time.sleep(1)


def serve_file(f: Path):
    """A Playwright route handler that answers with the local file f."""
    return lambda route: route.fulfill(path=str(f))


def time_replies(n: int = 10) -> list[float]:
    msgs: list[dict] = []
    for learner, tutor in TURNS:
        msgs += [{"role": "assistant", "content": tutor}, {"role": "user", "content": learner}]
    out = []
    with httpx.Client(timeout=120) as c:
        for i in range(n):
            body = {"level": "N5", "scenario": "ordering at a ramen shop",
                    "messages": msgs + [{"role": "assistant", "content": "はい。"}, {"role": "user", "content": f"もう一つ{i}ください。"}]}
            t = time.perf_counter()
            c.post(f"{APP}/api/chat", json=body).raise_for_status()
            out.append(time.perf_counter() - t)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=600)
    ap.add_argument("--h", type=int, default=400)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--label", default="")
    ap.add_argument("--avatar", action="append", default=[], metavar="PATH",
                    help="a .vrm file to measure instead of the avatars.json list (repeatable)")
    ap.add_argument("--cold", action="store_true",
                    help="unload Qwen before each row and load it while the avatar is on screen (real use after idle)")
    a = ap.parse_args()
    avatars = [(Path(p).name, Path(p).expanduser().resolve()) for p in a.avatar] or listed_avatars()
    missing = [str(f) for _, f in avatars if not f.is_file()]
    if missing:
        sys.exit("Avatar file not found: " + ", ".join(missing)
                 + "\nFetch the test avatars with: uv run python experiments/fetch_test_avatars.py")
    server = subprocess.Popen([sys.executable, "-m", "http.server", "8002", "--bind", "127.0.0.1"], cwd=ROOT,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rows = []
    try:
        if a.cold:
            unload()
        time_replies(1)  # load Qwen and warm it
        base_mem, base_split = gpu_used_mib(), qwen_split()
        base_t = time_replies()
        rows.append(("no avatar", "-", base_mem, base_split, base_t, "-"))
        print(f"no avatar: {base_mem} MiB, {base_split}, median {statistics.median(base_t):.2f} s", flush=True)
        with sync_playwright() as p:
            for name, path in avatars:
                b = p.chromium.launch(channel="chromium", args=GPU_ARGS)
                pg = b.new_page(viewport={"width": a.w + 40, "height": a.h + 80})
                # The page asks for /avatar-file.vrm; hand it the local file, wherever it lives.
                pg.route("**/avatar-file.vrm", serve_file(path))
                pg.goto(f"{SPIKE}?avatar=/avatar-file.vrm&w={a.w}&h={a.h}&fps={a.fps}")
                pg.wait_for_function("window.__info && window.__info.ready", timeout=60000)
                pg.wait_for_timeout(3000)
                if a.cold:
                    unload()
                    pg.wait_for_timeout(1000)
                    time_replies(1)  # Qwen loads now, with the avatar already using GPU memory
                f0 = pg.evaluate("window.__info.frames")
                mem, split = gpu_used_mib(), qwen_split()
                t = time_replies()
                fps = (pg.evaluate("window.__info.frames") - f0) / sum(t)
                renderer = pg.evaluate("window.__info.renderer")
                b.close()
                rows.append((name, renderer, mem, split, t, f"{fps:.0f}"))
                print(f"{name}: {mem} MiB, {split}, median {statistics.median(t):.2f} s, {fps:.0f} fps, {renderer}", flush=True)
    finally:
        server.terminate()

    base_med = statistics.median(base_t)
    lines = [f"# Avatar GPU cost{' (' + a.label + ')' if a.label else ''}", "",
             f"Date: {datetime.now():%Y-%m-%d %H:%M} · {'COLD: Qwen loaded while the avatar is on screen' if a.cold else 'Qwen loaded before the avatar'} · canvas {a.w}×{a.h} @ {a.fps} fps · 10 /api/chat replies on a 20-turn conversation per row",
             "Browser: hidden Chromium drawing on the real GPU (ANGLE OpenGL, as desktop Chrome on Linux).", "",
             "| Avatar | GPU memory | Qwen CPU/GPU | Reply median | Reply slowest | vs no avatar | Avatar fps | WebGL renderer |",
             "|---|---|---|---|---|---|---|---|"]
    for name, renderer, mem, split, t, fps in rows:
        med = statistics.median(t)
        lines.append(f"| {name} | {mem} MiB | {split} | {med:.2f} s | {max(t):.2f} s | {(med / base_med - 1) * 100:+.0f}% | {fps} | {renderer} |")
    out = ROOT / "experiments" / "results" / f"{datetime.now():%Y-%m-%d-%H%M}-avatar-gpu{'-' + a.label if a.label else ''}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) + f"\n\nWritten to {out}")


if __name__ == "__main__":
    main()
