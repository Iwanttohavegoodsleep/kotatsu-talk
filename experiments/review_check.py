"""Scored review check (Plan 3 Task 3): how often the end-of-conversation review is right.

Talks to the real Ollama, so it is an experiment, not part of pytest. It runs the same
steps as POST /api/review (select_lines, format_transcript, build_review_prompt,
chat_json, apply_rules) on fixed made-up N5 conversations whose learner lines are tagged:
  correct   a fine line: any wrong/awkward fix on it is a FALSE CORRECTION
  planted   a line with a known mistake: a fix on it counts as found
  misheard  a spoken line with a recognition slip: labelled misheard, or left alone, is fine
Targets (design §6): false corrections <= 10% of correct lines; planted found >= 50%.

Usage: uv run python experiments/review_check.py [--label NAME] [--reps N] [MODEL]
Writes experiments/results/<YYYY-MM-DD>-review-check[-NAME].md and prints the table.
"""

import asyncio
import re
import statistics
import sys
import time
from datetime import date
from pathlib import Path

from tutor.config import load_settings
from tutor.llm import LLMError, OllamaClient
from tutor.prompts import build_review_prompt
from tutor.review import REVIEW_SCHEMA, apply_rules, fix_limit, format_transcript, select_lines
from tutor.schemas import ReviewMessage

LEVEL = "N5"
T, C, P, M = "tutor", "correct", "planted", "misheard"

# (name, scenario, [(who, text)]); learner lines are all spoken.
CASES = [
    ("ramen, all correct", "ordering at a ramen shop", [
        (T, "いらっしゃいませ。なにになさいますか。"), (C, "ラーメンをひとつください。"),
        (T, "はい。おのみものは？"), (C, "みずをください。"),
        (T, "かしこまりました。"), (C, "いくらですか。")]),
    ("park, particle を→に", "", [
        (T, "きのうはなにをしましたか。"), (P, "こうえんをいきました。"),
        (T, "そうですか。だれといきましたか。"), (C, "ともだちといきました。"),
        (T, "いいですね。"), (C, "たのしかったです。")]),
    ("dinner, conjugation", "", [
        (T, "ばんごはんはなにをたべましたか。"), (P, "すしをたべるました。"),
        (T, "おいしかったですか。"), (C, "はい、とてもおいしかったです。")]),
    ("cafe, です after ください", "ordering at a cafe", [
        (T, "ごちゅうもんは？"), (P, "コーヒーをくださいです。"),
        (T, "ホットですか、アイスですか。"), (C, "アイスでおねがいします。"),
        (T, "コーヒーはすきですか。"), (C, "はい、コーヒーがすきです。")]),
    ("station, います for a thing", "asking for directions at a station", [
        (T, "なにかおこまりですか。"), (P, "えきはどこにいますか。"),
        (T, "あそこです。"), (C, "ありがとうございます。")]),
    ("cats, を with すき", "", [
        (T, "なにがすきですか。"), (P, "わたしはねこをすきです。"),
        (T, "どうしてですか。"), (C, "ねこはかわいいです。"),
        (T, "いいですね。"), (C, "まいにちねことあそびます。")]),
    ("travel, misheard", "", [
        (T, "どこからきましたか。"), (C, "アメリカからきました。"),
        (T, "にほんはどうですか。"), (M, "にほんはとてもたのぬいです。"),
        (T, "よかったです。"), (C, "またきたいです。")]),
    ("greeting, all correct", "", [
        (T, "こんにちは。おげんきですか。"), (C, "はい、げんきです。"),
        (T, "きょうはなにをしますか。"), (C, "としょかんでべんきょうします。"),
        (T, "がんばってください。"), (C, "ありがとうございます。")]),
]

ROMAJI_IN_WHY = re.compile(r"\b(wa|ga|wo|ni|de|desu|masu|kudasai|arimasu|imasu)\b", re.I)
ENGLISH_WORD = re.compile(r"[A-Za-z]{3,}")


def messages_for(lines):
    return [ReviewMessage(role="assistant" if who == T else "user", content=text, spoken=True)
            for who, text in lines]


async def review_once(llm, timeout_s, scenario, lines):
    msgs = messages_for(lines)
    sel = select_lines(msgs)
    system = build_review_prompt(LEVEL, scenario, fix_limit(LEVEL))
    start = time.perf_counter()
    raw = await llm.chat_json(system, [{"role": "user", "content": format_transcript(sel)}], REVIEW_SCHEMA, timeout_s)
    secs = time.perf_counter() - start
    return apply_rules(raw, sel, LEVEL), secs


async def main(model: str, label: str, reps: int) -> None:
    s = load_settings()
    llm = OllamaClient(s.ollama_url, model, s.timeout_s)
    tags = {text: who for _, _, lines in CASES for who, text in lines if who != T}
    n = {C: 0, P: 0, M: 0}
    false_corr = planted_found = misheard_ok = clean_ok = clean_runs = 0
    romaji_why = not_english_why = long_why = errors = 0
    times, detail = [], []
    for rep in range(1, reps + 1):
        for name, scenario, lines in CASES:
            for who, _ in lines:
                if who != T:
                    n[who] += 1
            try:
                out, secs = await review_once(llm, s.review_timeout_s, scenario, lines)
            except LLMError as e:
                errors += 1
                detail.append(f"| {rep} | {name} | ERROR: {e} |")
                continue
            times.append(secs)
            flagged = {f.said: f for f in out.fixes}
            for who, text in lines:
                f = flagged.get(text)
                if who == C and f and f.kind != "misheard":
                    false_corr += 1
                if who == P and f:
                    planted_found += 1
                if who == M and (f is None or f.kind == "misheard"):
                    misheard_ok += 1
            if all(who in (T, C) for who, _ in lines):
                clean_runs += 1
                clean_ok += not out.fixes
            for f in out.fixes:
                romaji_why += bool(ROMAJI_IN_WHY.search(f.why))
                not_english_why += not ENGLISH_WORD.search(f.why)
                long_why += len(f.why) > 200
                tag = tags.get(f.said, "?")
                verdict = {C: "FALSE" if f.kind != "misheard" else "ok", P: "found", M: "ok" if f.kind == "misheard" else "misheard as mistake"}.get(tag, "?")
                detail.append(f"| {rep} | {name} | {f.kind}: {f.said} → {f.better.text} — {f.why} | {tag} | {verdict} |")
            if not out.fixes:
                detail.append(f"| {rep} | {name} | (no fixes) | | |")
            print(f"rep {rep} · {name}: {len(out.fixes)} fixes, {secs:.1f} s", flush=True)

    fc = false_corr / n[C] if n[C] else 0
    pf = planted_found / n[P] if n[P] else 0
    rows = [
        ("False corrections (correct lines flagged)", f"{false_corr}/{n[C]} = {fc:.0%}", "≤ 10%", "PASS" if fc <= 0.10 else "FAIL"),
        ("Planted mistakes found", f"{planted_found}/{n[P]} = {pf:.0%}", "≥ 50%", "PASS" if pf >= 0.50 else "FAIL"),
        ("Misheard line handled (misheard or left alone)", f"{misheard_ok}/{n[M]}", "", ""),
        ("No-mistake conversations with zero fixes", f"{clean_ok}/{clean_runs}", "", ""),
        ("Reasons with romaji", str(romaji_why), "0", ""),
        ("Reasons not in English", str(not_english_why), "0", ""),
        ("Reasons over 200 characters", str(long_why), "0", ""),
        ("Errors (no review)", str(errors), "0", ""),
        ("Seconds per review (median / slowest)", f"{statistics.median(times):.1f} / {max(times):.1f}" if times else "-", "", ""),
    ]
    table = "| Check | Result | Target | |\n|---|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)
    doc = (f"# Review check: {model}{' (' + label + ')' if label else ''}\n\n"
           f"Date: {date.today()} · level {LEVEL} · {reps} reps × {len(CASES)} conversations\n\n{table}\n\n"
           "## Every fix\n\n| Rep | Conversation | Fix | Line was | Verdict |\n|---|---|---|---|---|\n" + "\n".join(detail) + "\n")
    out = Path(__file__).parent / "results" / f"{date.today()}-review-check{'-' + label if label else ''}.md"
    out.write_text(doc, encoding="utf-8")
    print("\n" + table + f"\n\nWritten to {out}")


if __name__ == "__main__":
    args = sys.argv[1:]
    label, reps = "", 3
    while args[:1] and args[0].startswith("--"):
        if args[0] == "--label" and len(args) >= 2:
            label, args = args[1], args[2:]
        elif args[0] == "--reps" and len(args) >= 2:
            reps, args = int(args[1]), args[2:]
        else:
            sys.exit("Usage: uv run python experiments/review_check.py [--label NAME] [--reps N] [MODEL]")
    asyncio.run(main(args[0] if args else load_settings().model, label, reps))
