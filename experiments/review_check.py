"""Scored review check (Plan 3 Task 3): how often the end-of-conversation review is right.

Talks to the real Ollama, so it is an experiment, not part of pytest. It runs the same
steps as POST /api/review (select_lines, format_transcript, build_review_prompt,
chat_json, apply_rules) on fixed made-up N5 conversations whose learner lines are tagged:
  correct   a fine line: any wrong/awkward fix on it is a FALSE CORRECTION
  planted   a line with a known mistake: a fix on it counts as found
  misheard  a spoken line with a recognition slip: labelled misheard, or left alone, is fine
Targets (design §6): false corrections <= 10% of correct lines; planted found >= 50%.
The tuning set was used to tune the prompt; the held-out set was not, so it shows how the
review does on conversations it wasn't tuned on.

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
from tutor.review import REVIEW_SCHEMA, apply_rules, romaji_to_kana, fix_limit, format_transcript, select_lines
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

# Never used while tuning the prompt: they show how the review does on conversations it wasn't tuned on.
HELD_OUT = [
    ("pharmacy, question word with は", "asking about medicine at a pharmacy", [
        (T, "いらっしゃいませ。どうしましたか。"), (C, "あたまがいたいです。"),
        (T, "このくすりと、このくすりがあります。"), (P, "どれはいいくすりですか。"),
        (T, "こちらがいいですよ。"), (C, "じゃあ、それをください。")]),
    ("shopping, all correct", "shopping for clothes", [
        (T, "いらっしゃいませ。"), (C, "このシャツはいくらですか。"),
        (T, "三千円です。"), (C, "ちょっとたかいですね。"),
        (T, "こちらは二千円です。"), (C, "じゃあ、これをください。")]),
    ("movies, い-adjective past", "", [
        (T, "しゅうまつはなにをしましたか。"), (C, "えいがをみました。"),
        (T, "どうでしたか。"), (P, "とてもおもしろいでした。"),
        (T, "よくえいがをみますか。"), (C, "はい、つきにいちどみます。")]),
    ("plans, tense", "", [
        (T, "あしたはなにをしますか。"), (P, "あした、きょうとへいきました。"),
        (T, "いいですね。だれといきますか。"), (C, "かぞくといきます。"),
        (T, "たのしんでください。"), (C, "ありがとうございます。")]),
]

# English words that are also spelled like romaji; not counted as romaji in reasons.
ENGLISH_LOOKALIKES = {"fun", "use", "are", "one", "come", "some", "made", "more", "here", "take", "make",
                      "name", "time", "same", "home", "fine", "sure", "game", "see", "nine", "note", "tone",
                      "done", "gone", "none", "hope", "rose", "wake", "safe", "bone", "case", "base", "page",
                      "rate", "to", "no", "so", "go", "do", "be", "me", "we", "he", "a", "i", "o", "on", "in",
                      "an", "it", "at", "up", "us", "him", "her", "his", "mine", "tame", "kind", "awkward"}

ENGLISH_WORD = re.compile(r"[A-Za-z]{3,}")


ROMAJI_ENDING = re.compile(r"(masu|mashita|masen|desu|deshita|shii|kute|katta|tte|nai)$", re.I)


def romaji_words(why: str, japanese: str) -> list[str]:
    """Latin words in a reason that are romaji: spelled like romaji, and either naming a piece of
    the fix's own Japanese or ending like a Japanese verb or adjective. ("you" and "tense" are
    spelled like romaji too, so spelling alone isn't enough.)"""
    pool = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in japanese)
    out = []
    for w in re.findall(r"[A-Za-z]+", why):
        kana = romaji_to_kana(w)
        if not kana or w.lower() in ENGLISH_LOOKALIKES:
            continue
        if (len(w) >= 2 and kana in pool) or (len(w) >= 4 and ROMAJI_ENDING.search(w)):
            out.append(w)
    return out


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


def new_stats():
    return {"n": {C: 0, P: 0, M: 0}, "false": 0, "found": 0, "mis_ok": 0, "clean_ok": 0, "clean_runs": 0,
            "romaji": 0, "not_en": 0, "long": 0, "errors": 0, "fixes": 0, "times": []}


def table_rows(st):
    n = st["n"]
    fc = st["false"] / n[C] if n[C] else 0
    pf = st["found"] / n[P] if n[P] else 0
    t = st["times"]
    return [
        ("False corrections (correct lines flagged)", f"{st['false']}/{n[C]} = {fc:.0%}", "≤ 10%", "PASS" if fc <= 0.10 else "FAIL"),
        ("Planted mistakes found", f"{st['found']}/{n[P]} = {pf:.0%}", "≥ 50%", "PASS" if pf >= 0.50 else "FAIL"),
        ("Misheard line handled (misheard or left alone)", f"{st['mis_ok']}/{n[M]}", "", ""),
        ("No-mistake conversations with zero fixes", f"{st['clean_ok']}/{st['clean_runs']}", "", ""),
        ("Reasons with romaji (after cleanup)", f"{st['romaji']}/{st['fixes']}", "0", ""),
        ("Reasons not in English", f"{st['not_en']}/{st['fixes']}", "0", ""),
        ("Reasons over 200 characters", str(st["long"]), "0", ""),
        ("Errors (no review)", str(st["errors"]), "0", ""),
        ("Seconds per review (median / slowest)", f"{statistics.median(t):.1f} / {max(t):.1f}" if t else "-", "", ""),
    ]


def as_table(rows):
    return "| Check | Result | Target | |\n|---|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)


async def main(model: str, label: str, reps: int) -> None:
    s = load_settings()
    llm = OllamaClient(s.ollama_url, model, s.timeout_s)
    sets = [("Tuning set", CASES), ("Held-out set (never used for tuning)", HELD_OUT)]
    tags = {text: who for _, cases in sets for _, _, lines in cases for who, text in lines if who != T}
    stats = {title: new_stats() for title, _ in sets}
    detail = []
    for rep in range(1, reps + 1):
        for title, cases in sets:
            st = stats[title]
            for name, scenario, lines in cases:
                for who, _ in lines:
                    if who != T:
                        st["n"][who] += 1
                try:
                    out, secs = await review_once(llm, s.review_timeout_s, scenario, lines)
                except LLMError as e:
                    st["errors"] += 1
                    detail.append(f"| {rep} | {name} | ERROR: {e} | | |")
                    continue
                st["times"].append(secs)
                flagged = {f.said: f for f in out.fixes}
                for who, text in lines:
                    f = flagged.get(text)
                    if who == C and f and f.kind != "misheard":
                        st["false"] += 1
                    if who == P and f:
                        st["found"] += 1
                    if who == M and (f is None or f.kind == "misheard"):
                        st["mis_ok"] += 1
                if all(who in (T, C) for who, _ in lines):
                    st["clean_runs"] += 1
                    st["clean_ok"] += not out.fixes
                for f in out.fixes:
                    st["fixes"] += 1
                    rw = romaji_words(f.why, f.said + f.better.text + f.why)
                    st["romaji"] += bool(rw)
                    st["not_en"] += not ENGLISH_WORD.search(f.why)
                    st["long"] += len(f.why) > 200
                    tag = tags.get(f.said, "?")
                    verdict = {C: "FALSE" if f.kind != "misheard" else "ok", P: "found",
                               M: "ok" if f.kind == "misheard" else "misheard as mistake"}.get(tag, "?")
                    detail.append(f"| {rep} | {name} | {f.kind}: {f.said} → {f.better.text} — {f.why} | {tag} | {verdict}{' · romaji: ' + ', '.join(rw) if rw else ''} |")
                if not out.fixes:
                    detail.append(f"| {rep} | {name} | (no fixes) | | |")
                print(f"rep {rep} · {name}: {len(out.fixes)} fixes, {secs:.1f} s", flush=True)

    tables = "\n\n".join(f"### {title}\n\n{as_table(table_rows(st))}" for title, st in stats.items())
    doc = (f"# Review check: {model}{' (' + label + ')' if label else ''}\n\n"
           f"Date: {date.today()} · level {LEVEL} · {reps} reps × ({len(CASES)} + {len(HELD_OUT)}) conversations\n\n{tables}\n\n"
           "## Every fix\n\n| Rep | Conversation | Fix | Line was | Verdict |\n|---|---|---|---|---|\n" + "\n".join(detail) + "\n")
    out = Path(__file__).parent / "results" / f"{date.today()}-review-check{'-' + label if label else ''}.md"
    out.write_text(doc, encoding="utf-8")
    print("\n" + tables + f"\n\nWritten to {out}")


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
