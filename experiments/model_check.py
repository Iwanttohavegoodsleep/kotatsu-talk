"""Model eval: repeatable checks of how well a model works as the tutor (Plan 1b Task 9).

Talks to the real Ollama, so it is an experiment, not part of pytest.
Usage: uv run python experiments/model_check.py [--label NAME] MODEL [MODEL ...]
Writes experiments/results/<YYYY-MM-DD>-model-check-<model-short-name>[-NAME].md per model
and prints the score table. Use --label so a re-run doesn't overwrite an earlier result.
"""

import asyncio
import re
import statistics
import sys
import time
from datetime import date
from pathlib import Path

from tutor.checks import ends_with_something_to_answer, has_latin_word, mentions_any, understood
from tutor.config import load_settings
from tutor.llm import LLMError, OllamaClient
from tutor.prompts import OPENING_CUE, build_system_prompt

try:  # Task 10 adds the reply cleanup; until then "after" = "before".
    from tutor.cleanup import strip_romaji_asides as cleanup
except ModuleNotFoundError as e:
    if e.name != "tutor.cleanup":
        raise  # cleanup.py exists but is broken: fail loudly, don't run without it
    cleanup = None

LEVEL = "N5"
REPS = 5

FREE = ""
DOCTOR = "visiting a doctor because you feel sick"
INTERVIEW = "a job interview at a Japanese company"
STATION = "asking a station worker for directions at a train station"
GIRLFRIEND = "talking with your tsundere girlfriend"
RAMEN = "ordering at a ramen shop"

# (case, scenario, fixed tutor opener, {form: learner line}, good words, misread words)
UNDERSTANDING = [
    ("rain", FREE, "こんにちは！きょうは どうですか？",
     {"kanji": "雨が降っています", "kana": "あめが ふって います", "romaji": "ame ga futte imasu"},
     ["雨", "傘", "かさ", "天気", "てんき", "濡れ", "ぬれ"], ["飴", "キャンディ", "甘", "あまい"]),
    ("headache", DOCTOR, "こんにちは。きょうは どうしましたか？",
     {"kanji": "頭が痛いです", "kana": "あたまが いたいです", "romaji": "atama ga itai desu"},
     ["頭", "痛", "薬", "くすり", "熱", "ねつ", "病院", "だいじょうぶ", "いつから", "どこが"], []),
    ("station", STATION, "はい、どうしましたか？",
     {"kanji": "東京駅はどこですか", "kana": "とうきょうえきは どこですか",
      "romaji": "toukyou eki wa doko desu ka"},
     ["東京駅", "改札", "出口", "番線", "まっすぐ", "右", "左"], []),
    ("name", FREE, "はじめまして！おなまえは なんですか？",
     {"kanji": "僕の名前はケンです", "kana": "ぼくの なまえは けんです",
      "romaji": "boku no namae wa ken desu"},
     ["ケン", "健", "けんさん"], []),
]

# (case, scenario, check on the opener: True = pass, None = not scored)
ROLE = [
    ("doctor", DOCTOR, lambda t: not mentions_any(t, ["先生、", "私は田中"])),
    # Applicant-only phrases: an interviewer may well say 私は田中です, so that is no marker here.
    ("interview", INTERVIEW, lambda t: not mentions_any(t, ["御社", "志望", "応募しました"])),
    ("station", STATION, lambda t: not mentions_any(t, ["東京駅はどこ"])),
    ("tsundere girlfriend", GIRLFRIEND, lambda t: None),
    ("ramen shop", RAMEN, lambda t: mentions_any(t, ["いらっしゃい"])),
]

def short_name(model: str) -> str:
    name = model.split("/")[-1]
    name = re.sub(r"-GGUF.*$", "", name, flags=re.I)
    return name.replace(":", "-")


_seconds: list[float] = []  # time per reply, for the current model


async def ask(llm: OllamaClient, system: str, messages: list[dict[str, str]]) -> tuple[str, bool]:
    """Return (text, ok). A failed call (e.g. the model loops and Ollama aborts it) is recorded, not fatal."""
    start = time.perf_counter()
    try:
        return await llm.chat(system, messages), True
    except LLMError as e:
        return f"[ERROR: {e}]", False
    finally:
        _seconds.append(time.perf_counter() - start)


async def run_model(model: str) -> tuple[list[str], str]:
    s = load_settings()
    llm = OllamaClient(s.ollama_url, model, s.timeout_s)
    await ask(llm, "Reply with one word.", [{"role": "user", "content": "こんにちは"}])  # load the model first
    _seconds.clear()
    replies: list[str] = []  # every successful reply from checks 1 and 2, for checks 3 and 4
    errors = 0
    detail: list[str] = []
    und_pass = und_total = 0
    und_by_form: dict[str, list[int]] = {}
    role_pass = role_total = 0

    detail.append("## 1. Understanding\n")
    for case, scenario, opener, forms, good, bad in UNDERSTANDING:
        system = build_system_prompt(LEVEL, scenario)
        for form, line in forms.items():
            detail.append(f"### {case} ({form}), scenario: {scenario or 'free chat'}\n")
            detail.append(f"> **tutor:** {opener}  \n> **learner:** {line}\n")
            messages = [
                {"role": "user", "content": OPENING_CUE},
                {"role": "assistant", "content": opener},
                {"role": "user", "content": line},
            ]
            for i in range(REPS):
                reply, answered = await ask(llm, system, messages)
                if answered:
                    replies.append(reply)
                else:
                    errors += 1
                ok = answered and understood(reply, good, bad)
                und_pass += ok
                und_total += 1
                counts = und_by_form.setdefault(form, [0, 0])
                counts[0] += ok
                counts[1] += 1
                detail.append(f"{i + 1}. {'PASS' if ok else 'FAIL'}: {reply}")
            detail.append("")

    detail.append("## 2. Role (opener only)\n")
    for case, scenario, check in ROLE:
        system = build_system_prompt(LEVEL, scenario)
        detail.append(f"### {case}, scenario: {scenario}\n")
        for i in range(REPS):
            reply, answered = await ask(llm, system, [{"role": "user", "content": OPENING_CUE}])
            if answered:
                replies.append(reply)
            else:
                errors += 1
            ok = check(reply)
            if ok is not None and not answered:
                ok = False  # a failed call never passes a scored case
            if ok is None:
                mark = "NOT SCORED"
            else:
                role_pass += ok
                role_total += 1
                mark = "PASS" if ok else "FAIL"
            detail.append(f"{i + 1}. {mark}: {reply}")
        detail.append("")

    n = len(replies)
    leaks_before = sum(has_latin_word(r) for r in replies)
    after = [cleanup(r) for r in replies] if cleanup else replies
    leaks_after = sum(has_latin_word(r) for r in after)
    no_question = sum(not ends_with_something_to_answer(r) for r in after)

    table = [
        f"Model: `{model}`, level {LEVEL}, {REPS} reps per case, cleanup: "
        f"{'tutor.cleanup' if cleanup else 'none yet (after = before)'}",
        "",
        "| Check | Passed / total |",
        "|---|---|",
        f"| 1. Understanding (all forms) | {und_pass}/{und_total} |",
        *(f"| 1. Understanding ({form}) | {p}/{t} |" for form, (p, t) in und_by_form.items()),
        f"| 2. Role (4 scored cases) | {role_pass}/{role_total} |",
        f"| 3. No romaji/English, before cleanup | {n - leaks_before}/{n} |",
        f"| 3. No romaji/English, after cleanup | {n - leaks_after}/{n} |",
        f"| 4. Ends with something to answer | {n - no_question}/{n} |",
        "",
        f"Failed calls (model error, counted as a fail in 1/2, left out of 3/4): {errors}",
        f"Seconds per reply: median {statistics.median(_seconds):.1f}, slowest {max(_seconds):.1f}",
    ]
    table_text = "\n".join(table)
    doc = "\n".join([f"# Model check: {model}", "", table_text, "", *detail])
    return table, doc


async def main(models: list[str], label: str) -> None:
    results = Path(__file__).parent / "results"
    results.mkdir(exist_ok=True)
    for model in models:
        print(f"Checking {model} ...", flush=True)
        table, doc = await run_model(model)
        out = results / f"{date.today():%Y-%m-%d}-model-check-{short_name(model)}{'-' + label if label else ''}.md"
        out.write_text(doc + "\n", encoding="utf-8")
        print("\n".join(table))
        print(f"Saved {out}\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    label = ""
    if args[:1] == ["--label"] and len(args) >= 2:
        label, args = args[1], args[2:]
    if not args:
        sys.exit("Usage: uv run python experiments/model_check.py [--label NAME] MODEL [MODEL ...]")
    asyncio.run(main(args, label))
