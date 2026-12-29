"""Scored review check (Plan 3 Task 3): how often the end-of-conversation review is right.

Talks to the real Ollama (or, with --cloud, to the cloud model from the TUTOR_CLOUD_* variables), so it is an experiment, not part of pytest. It runs the same
steps as POST /api/review (select_lines, format_transcript, build_review_prompt,
chat_json, apply_rules) on fixed made-up N5 conversations whose learner lines are tagged:
  correct   a fine line: any wrong/awkward fix on it is a FALSE CORRECTION
  planted   a line with a known mistake: found only if the fix is right (EXPECTED says what
            a right fix must say); a fix that teaches something else is a WRONG FIX
  misheard  a spoken line with a recognition slip: labelled misheard, or left alone, is fine
Targets (design §6): false corrections <= 10% of correct lines; planted found >= 50%.
Three sets: the tuning set was used to tune the prompt; the second set was looked at when
choosing the beginner rule (N5-N4 get grammar fixes only), so it isn't independent; the
held-out set was written after that rule was fixed and never used for any decision.

Praise is counted too: praise for a planted or misheard line is wrong. Phrases are listed to read.

Usage: uv run python experiments/review_check.py [--cloud] [--label NAME] [--reps N] [MODEL]
Writes experiments/results/<YYYY-MM-DD-HHMM>-review-check[-NAME].md and prints the table.
"""

import asyncio
import re
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from tutor.config import load_settings
from tutor.llm import LLMError, OllamaClient, OpenAIClient
from tutor.prompts import build_review_prompt
from tutor.review import (
    ENGLISH_LOOKALIKES,
    REVIEW_SCHEMA,
    apply_rules,
    fix_limit,
    format_transcript,
    hiragana,
    romaji_to_kana,
    select_lines,
)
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

# Looked at when choosing the beginner rule, so not independent (it was called "held-out" before that).
SECOND = [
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

# Written after the beginner rule was fixed; never used for any decision.
HELD_OUT = [
    ("library, place of action で", "", [
        (T, "どこでべんきょうしますか。"), (P, "としょかんにべんきょうします。"),
        (T, "まいにちですか。"), (C, "いいえ、げつようびとすいようびです。"),
        (T, "えらいですね。"), (C, "ありがとうございます。")]),
    ("bakery, all correct", "buying bread at a bakery", [
        (T, "いらっしゃいませ。"), (C, "このパンをふたつください。"),
        (T, "ふくろはいりますか。"), (C, "はい、おねがいします。"),
        (T, "四百円です。"), (C, "はい、どうぞ。")]),
    ("weather, い-adjective negative", "", [
        (T, "きょうはさむいですか。"), (P, "いいえ、さむいじゃないです。"),
        (T, "あたたかいですね。"), (C, "はい、いいてんきです。")]),
    ("family, counter for people", "", [
        (T, "なんにんかぞくですか。"), (P, "ごにんのかぞくです。でも、きょうだいはふたつです。"),
        (T, "そうですか。"), (C, "あには大学生です。")]),
]

# What a right fix of each planted line must say (checked on the reading of `better`, kana only).
EXPECTED = {
    "こうえんをいきました。": r"こうえん[にへ]いきました",
    "すしをたべるました。": r"たべました",
    "コーヒーをくださいです。": r"(ください|おねがいします)(?!です)",
    "えきはどこにいますか。": r"どこ(ですか|にありますか)",
    "わたしはねこをすきです。": r"ねこがすき",
    "どれはいいくすりですか。": r"どれが",
    "とてもおもしろいでした。": r"おもしろかった",
    "あした、きょうとへいきました。": r"きょうと[へに]いきます",
    "としょかんにべんきょうします。": r"としょかんでべんきょうします",
    "いいえ、さむいじゃないです。": r"さむくない",
    "ごにんのかぞくです。でも、きょうだいはふたつです。": r"ふたり",
}

ENGLISH_WORD = re.compile(r"[A-Za-z]{3,}")


def right_fix(fix) -> bool:
    reading = hiragana("".join(seg.reading or seg.text for seg in fix.better.segments))
    return bool(re.search(EXPECTED[fix.said], reading))


def romaji_words(why: str) -> list[str]:
    """Latin words in a reason that could be romaji: 3+ letters, spelled like romaji, not a common
    English word. Deliberately broader than the cleanup in review.py, so it catches what the
    cleanup misses (a few false alarms are fine; they show in the table)."""
    return [w for w in re.findall(r"[A-Za-z]+", why)
            if len(w) >= 3 and romaji_to_kana(w) and w.lower() not in ENGLISH_LOOKALIKES]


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
    return {"n": {C: 0, P: 0, M: 0}, "false": 0, "found": 0, "wrong_fix": 0, "mis_ok": 0, "clean_ok": 0, "clean_runs": 0,
            "praised": 0, "praise_bad": 0, "romaji": 0, "not_en": 0, "long": 0, "errors": 0, "fixes": 0, "times": []}


def table_rows(st):
    n = st["n"]
    fc = st["false"] / n[C] if n[C] else 0
    pf = st["found"] / n[P] if n[P] else 0
    t = st["times"]
    return [
        ("False corrections (correct lines flagged)", f"{st['false']}/{n[C]} = {fc:.0%}", "≤ 10%", "PASS" if fc <= 0.10 else "FAIL"),
        ("Planted mistakes found (right fix)", f"{st['found']}/{n[P]} = {pf:.0%}", "≥ 50%", "PASS" if pf >= 0.50 else "FAIL"),
        ("Planted lines given a wrong fix", f"{st['wrong_fix']}/{n[P]}", "", ""),
        ("Misheard line handled (misheard or left alone)", f"{st['mis_ok']}/{n[M]}", "", ""),
        ("No-mistake conversations with zero fixes", f"{st['clean_ok']}/{st['clean_runs']}", "", ""),
        ("Conversations with praise", f"{st['praised']}/{len(t)}", "", ""),
        ("Praise for a line with a mistake", f"{st['praise_bad']}/{st['praised']}", "0", ""),
        ("Reasons with romaji (after cleanup)", f"{st['romaji']}/{st['fixes']}", "0", ""),
        ("Reasons not in English", f"{st['not_en']}/{st['fixes']}", "0", ""),
        ("Reasons over 200 characters", str(st["long"]), "0", ""),
        ("Errors (no review)", str(st["errors"]), "0", ""),
        ("Seconds per review (median / slowest)", f"{statistics.median(t):.1f} / {max(t):.1f}" if t else "-", "", ""),
    ]


def as_table(rows):
    return "| Check | Result | Target | |\n|---|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)


async def main(model: str, label: str, reps: int, cloud: bool) -> None:
    s = load_settings()
    if cloud:
        llm = OpenAIClient(s.cloud_base_url, s.cloud_api_key, model, s.timeout_s)
    else:
        llm = OllamaClient(s.ollama_url, model, s.timeout_s)
    sets = [("Tuning set", CASES), ("Second set (looked at when choosing the beginner rule)", SECOND),
            ("Held-out set (written after the rule; never used for a decision)", HELD_OUT)]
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
                        st["found" if right_fix(f) else "wrong_fix"] += 1
                    if who == M and (f is None or f.kind == "misheard"):
                        st["mis_ok"] += 1
                if all(who in (T, C) for who, _ in lines):
                    st["clean_runs"] += 1
                    st["clean_ok"] += not out.fixes
                for f in out.fixes:
                    st["fixes"] += 1
                    rw = romaji_words(f.why)
                    st["romaji"] += bool(rw)
                    st["not_en"] += not ENGLISH_WORD.search(f.why)
                    st["long"] += len(f.why) > 200
                    tag = tags.get(f.said, "?")
                    verdict = {C: "FALSE" if f.kind != "misheard" else "ok",
                               P: ("found" if right_fix(f) else "WRONG FIX") if tag == P else "",
                               M: "ok" if f.kind == "misheard" else "misheard as mistake"}.get(tag, "?")
                    detail.append(f"| {rep} | {name} | {f.kind}: {f.said} → {f.better.text} — {f.why} | {tag} | {verdict}{' · romaji: ' + ', '.join(rw) if rw else ''} |")
                praise = getattr(out, "praise", None)
                if praise:
                    tag = tags.get(praise.said, "?")
                    st["praised"] += 1
                    st["praise_bad"] += tag != C
                    rw = romaji_words(praise.why)
                    detail.append(f"| {rep} | {name} | PRAISE: {praise.said} — {praise.why} | {tag} | {'ok' if tag == C else 'BAD PRAISE'}{' · romaji: ' + ', '.join(rw) if rw else ''} |")
                detail.append(f"| {rep} | {name} | PHRASES: {' / '.join(p.text.text + ' (' + p.english + ')' for p in out.phrases)} | | |")
                if not out.fixes:
                    detail.append(f"| {rep} | {name} | (no fixes) | | |")
                print(f"rep {rep} · {name}: {len(out.fixes)} fixes, {secs:.1f} s", flush=True)

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    tables = "\n\n".join(f"### {title}\n\n{as_table(table_rows(st))}" for title, st in stats.items())
    doc = (f"# Review check: {model}{' (' + label + ')' if label else ''}\n\n"
           f"Date: {stamp} · level {LEVEL} · {reps} reps × ({len(CASES)} + {len(SECOND)} + {len(HELD_OUT)}) conversations\n\n{tables}\n\n"
           "## Every fix\n\n| Rep | Conversation | Fix | Line was | Verdict |\n|---|---|---|---|---|\n" + "\n".join(detail) + "\n")
    out = Path(__file__).parent / "results" / f"{stamp.replace(' ', '-').replace(':', '')}-review-check{'-' + label if label else ''}.md"
    out.write_text(doc, encoding="utf-8")
    print("\n" + tables + f"\n\nWritten to {out}")


if __name__ == "__main__":
    args = sys.argv[1:]
    label, reps, cloud = "", 3, False
    while args[:1] and args[0].startswith("--"):
        if args[0] == "--label" and len(args) >= 2:
            label, args = args[1], args[2:]
        elif args[0] == "--cloud":
            cloud, args = True, args[1:]
        elif args[0] == "--reps" and len(args) >= 2:
            reps, args = int(args[1]), args[2:]
        else:
            sys.exit("Usage: uv run python experiments/review_check.py [--cloud] [--label NAME] [--reps N] [MODEL]")
    settings = load_settings()
    if cloud and not (settings.cloud_api_key and settings.cloud_model):
        sys.exit("--cloud needs TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL")
    asyncio.run(main(args[0] if args else (settings.cloud_model if cloud else settings.model), label, reps, cloud))
