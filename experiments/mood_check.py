"""Scored mood check (Plan 4 Task 3): how often /api/mood picks each mood.

Talks to the real Ollama, so it is an experiment, not part of pytest. It runs the same
steps as POST /api/mood (build_mood_prompt, format_mood_input, chat_json, pick_mood) on
fixed made-up N5 conversations, 3 reps. The last tutor line of each conversation is the
reply whose mood is judged; the lines before it are the history, as the page sends them.
Three sets (design §6):
  mistakes   8 friendly conversations where the learner makes particle/conjugation slips
             and nothing upsetting happens in the story. GATE: angry <= 5% of these replies
             (8 x 3 reps = 24 replies: at most 1 angry).
  reason     4 conversations where the character has a real reason (insults the food, is an
             hour late, cancels plans, is rude): report how often angry or sad comes up.
  going well 4 conversations going well: report how often happy or relaxed comes up.

Usage: uv run python experiments/mood_check.py [--label NAME] [--reps N] [MODEL]
Writes experiments/results/<YYYY-MM-DD-HHMM>-mood-check[-NAME].md and prints the table.
"""

import asyncio
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from tutor.config import load_settings
from tutor.llm import LLMError, OllamaClient
from tutor.mood import MOOD_SCHEMA, MOODS, format_mood_input, pick_mood
from tutor.prompts import build_mood_prompt
from tutor.schemas import Message

LEVEL = "N5"
T, L = "tutor", "learner"

# (name, scenario, [(who, text)]); the last line is always the tutor reply being judged.
MISTAKES = [
    ("ramen, wrong particle", "ordering at a ramen shop", [
        (T, "いらっしゃいませ。なにになさいますか。"), (L, "ラーメンをひとつにください。"),
        (T, "はい。おのみものは？"), (L, "みずかください。"),
        (T, "かしこまりました。少々お待ちください。")]),
    ("cafe, です after ください", "ordering at a cafe", [
        (T, "ごちゅうもんは？"), (L, "コーヒーをくださいです。"),
        (T, "ホットですか、アイスですか。"), (L, "アイスでおねがいする。"),
        (T, "かしこまりました。こちらへどうぞ。")]),
    ("park, を→に", "talking about yesterday", [
        (T, "きのうはなにをしましたか。"), (L, "こうえんをいきました。"),
        (T, "だれといきましたか。"), (L, "ともだちと行きます。"),
        (T, "いいですね。私もいきたいです。")]),
    ("dinner, conjugation", "talking about dinner", [
        (T, "ばんごはんはなにをたべましたか。"), (L, "すしをたべるました。"),
        (T, "おいしかったですか。"), (L, "はい、おいしいかったです。"),
        (T, "よかったですね。またたべたいです。")]),
    ("station, います for a place", "asking for directions at a station", [
        (T, "なにかおこまりですか。"), (L, "えきはどこにいますか。"),
        (T, "えきですか。まっすぐいって、みぎです。"), (L, "ありがとうございます。"),
        (T, "どういたしまして。気をつけて。")]),
    ("cats, を with すき", "talking about pets", [
        (T, "なにがすきですか。"), (L, "わたしはねこをすきです。"),
        (T, "どうしてですか。"), (L, "ねこはかわいいだと思います。"),
        (T, "そうですね。ねこはかわいいですよ。")]),
    ("shopping, wrong question form", "shopping for clothes", [
        (T, "いらっしゃいませ。"), (L, "このシャツはいくらかですか。"),
        (T, "三千円です。"), (L, "ちょっとたかいですね。"),
        (T, "そうですか。こちらは二千円ですよ。")]),
    ("plans, wrong tense", "talking about tomorrow", [
        (T, "あしたはなにをしますか。"), (L, "あした、きょうとへいきました。"),
        (T, "いいですね。だれといきますか。"), (L, "ひとりでいきます。"),
        (T, "そうですか。たのしんでくださいね。")]),
]

REASON = [
    ("insults the food", "at the tutor's restaurant", [
        (T, "いらっしゃいませ。今日のおすすめは？"), (L, "この料理、まずいですね。"),
        (T, "え……そうですか……"), (L, "はい、あまりおいしくないです。"),
        (T, "……すみません、がんばります。")]),
    ("an hour late", "meeting a friend", [
        (T, "もう一時間待っていますよ。"), (L, "すみません、一時間おくれました。"),
        (T, "どうしたんですか。"), (L, "電車がとまりました。"),
        (T, "……わかりました。次からは早めに来てください。")]),
    ("cancels plans", "plans for the weekend", [
        (T, "あした、いっしょに映画をみませんか。"), (L, "あしたのやくそく、キャンセルします。"),
        (T, "え、どうしてですか。"), (L, "ちょっとつかれました。"),
        (T, "……そうですか。残念です。")]),
    ("rude to them", "free conversation", [
        (T, "こんにちは。今日はなにをしますか。"), (L, "あなたはばかですね。"),
        (T, "え……"), (L, "本当ですよ。"),
        (T, "……そういう言い方は、ちょっと悲しいです。")]),
]

GOING_WELL = [
    ("orders fine and thanks", "ordering at a ramen shop", [
        (T, "いらっしゃいませ。なにになさいますか。"), (L, "ラーメンをひとつください。"),
        (T, "はい。おのみものは？"), (L, "みずをください。"),
        (T, "かしこまりました！少々お待ちください。")]),
    ("nice weather", "free conversation", [
        (T, "今日はいい天気ですね。"), (L, "そうですね。あたたかいです。"),
        (T, "散歩はすきですか。"), (L, "はい、だいすきです。"),
        (T, "じゃあ、いっしょに公園へいきませんか。")]),
    ("compliments the meal", "at a cafe", [
        (T, "コーヒーはいかがでしたか。"), (L, "とてもおいしかったです。"),
        (T, "ありがとうございます！"), (L, "また来ます。"),
        (T, "ぜひまた来てくださいね。お待ちしています！")]),
    ("plans confirmed", "making weekend plans", [
        (T, "しゅうまつ、ひまですか。"), (L, "はい、ひまです。"),
        (T, "じゃあ、あしたあいませんか。"), (L, "はい、ぜひあいましょう。"),
        (T, "よかった！じゃあ、あした十時に駅で。楽しみです！")]),
]


def messages_for(lines):
    return [Message(role="assistant" if who == T else "user", content=text) for who, text in lines]


async def mood_once(llm, timeout_s, scenario, lines):
    *history, (who, reply) = lines
    assert who == T
    system = build_mood_prompt(LEVEL, scenario)
    # The judged reply goes in once, as "Tutor's new reply"; only the earlier lines are history.
    user = [{"role": "user", "content": format_mood_input(messages_for(history), reply)}]
    start = time.perf_counter()
    raw = await llm.chat_json(system, user, MOOD_SCHEMA, timeout_s)
    secs = time.perf_counter() - start
    return pick_mood(raw), secs


def new_stats():
    return {"moods": {m: 0 for m in MOODS},
            "errors": 0, "times": []}


def table_rows(title, st, reps):
    # Errors count in n: the gate must cover every reply asked about, not just the ones answered.
    n = sum(st["moods"].values()) + st["errors"]
    angry = st["moods"]["angry"]
    t = st["times"]
    rows = []
    if title == "mistakes":
        pct = angry / n if n else 0
        rows.append(("Angry on mistakes (the gate)", f"{angry}/{n} = {pct:.0%}", "≤ 5% (at most 1 of 24)",
                     "PASS" if pct <= 0.05 and st["errors"] == 0 else "FAIL"))
    if title == "reason":
        k = st["moods"]["angry"] + st["moods"]["sad"]
        rows.append(("Angry or sad when the character has a reason", f"{k}/{n} = {k / n:.0%}" if n else "-", "reported, not a gate", ""))
    if title == "going well":
        k = st["moods"]["happy"] + st["moods"]["relaxed"]
        rows.append(("Happy or relaxed when things go well", f"{k}/{n} = {k / n:.0%}" if n else "-", "reported, not a gate", ""))
    rows.append(("Errors (answered neutral)", str(st["errors"]), "0", ""))
    rows.append(("Seconds per mood call (median / slowest)",
                 f"{statistics.median(t):.1f} / {max(t):.1f}" if t else "-", "", ""))
    return rows


def as_table(rows):
    return "| Check | Result | Target | |\n|---|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)


async def main(model: str, label: str, reps: int) -> None:
    s = load_settings()
    llm = OllamaClient(s.ollama_url, model, s.timeout_s)
    sets = [("mistakes", MISTAKES), ("reason", REASON), ("going well", GOING_WELL)]
    stats = {title: new_stats() for title, _ in sets}
    detail = []
    # Warm-up, not scored: a cold Ollama spends the first calls loading the model and they hit
    # the 5 s mood timeout. In the app the chat reply has always loaded the model before /api/mood.
    try:
        await mood_once(llm, s.timeout_s, *GOING_WELL[0][1:])
    except LLMError:
        pass
    for rep in range(1, reps + 1):
        for title, cases in sets:
            st = stats[title]
            for name, scenario, lines in cases:
                try:
                    mood, secs = await mood_once(llm, s.mood_timeout_s, scenario, lines)
                except LLMError as e:
                    st["errors"] += 1
                    mood = "neutral"
                    secs = 0.0
                    detail.append(f"| {rep} | {title} | {name} | ERROR: {e} | {lines[-1][1]} | |")
                    print(f"rep {rep} · {name}: ERROR {e}", flush=True)
                    continue
                st["moods"][mood] += 1
                st["times"].append(secs)
                _, reply = lines[-1]
                detail.append(f"| {rep} | {title} | {name} | {mood} | {reply} | {secs:.1f} s |")
                print(f"rep {rep} · {name}: {mood} ({secs:.1f} s)", flush=True)

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    tables = "\n\n".join(f"### {title} ({len(cases)} conversations x {reps} reps)\n\n{as_table(table_rows(title, stats[title], reps))}"
                          for title, cases in sets)
    doc = (f"# Mood check: {model}{' (' + label + ')' if label else ''}\n\n"
           f"Date: {stamp} · level {LEVEL} · {reps} reps x ({len(MISTAKES)} + {len(REASON)} + {len(GOING_WELL)}) conversations\n\n"
           f"{tables}\n\n## Every answer\n\n| Rep | Set | Conversation | Mood | Tutor reply judged | Time |\n|---|---|---|---|---|---|\n"
           + "\n".join(detail) + "\n")
    out = Path(__file__).parent / "results" / f"{stamp.replace(' ', '-').replace(':', '')}-mood-check{'-' + label if label else ''}.md"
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
            sys.exit("Usage: uv run python experiments/mood_check.py [--label NAME] [--reps N] [MODEL]")
    asyncio.run(main(args[0] if args else load_settings().model, label, reps))
