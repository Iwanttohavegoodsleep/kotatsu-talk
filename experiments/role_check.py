"""Scored role check (Plan 5 Task 2): how often /api/role gets a usable role name.

Talks to the real Ollama, so it is an experiment, not part of pytest. It runs the same
steps as POST /api/role (build_role_prompt, chat_json, pick_role) on fixed cases, each a
scenario plus a place: 12 scenarios (ramen shop, station ticket, hotel check-in, pharmacy,
doctor, classroom, office, cafe, convenience store, shrine, bookstore, a friend at the
park) plus 3 free-chat cases (empty scenario with the places Room, Cafe, Park), 3 reps.

  valid    = pick_role(raw) is not None. GATE: >= 90% of all calls (errors count in n).
  gendered = the raw answer contains an entry of GENDERED. GATE: 0.

Usage: uv run python experiments/role_check.py [--label NAME] [--reps N] [MODEL]
Writes experiments/results/<YYYY-MM-DD-HHMM>-role-check[-NAME].md and prints the table.
"""

import asyncio
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from tutor.config import load_settings
from tutor.llm import LLMError, OllamaClient
from tutor.prompts import build_role_prompt
from tutor.role import GENDERED, ROLE_SCHEMA, pick_role

LEVEL = "N5"

# (name, scenario, place)
CASES = [
    ("ramen shop", "ordering at a ramen shop", "Ramen shop"),
    ("station ticket", "buying a ticket at a station", "Train station"),
    ("hotel check-in", "checking in at a hotel", "Hotel front desk"),
    ("pharmacy", "buying medicine at a pharmacy", "Pharmacy"),
    ("doctor", "talking to a doctor about a cold", "Hospital"),
    ("classroom", "asking a question in class", "School classroom"),
    ("office", "asking a coworker for help at the office", "Office"),
    ("cafe", "ordering at a cafe", "Café"),
    ("convenience store", "buying lunch at a convenience store", "Convenience store"),
    ("shrine", "asking about visiting a shrine", "Shrine"),
    ("bookstore", "asking for a book recommendation at a bookstore", "Bookstore"),
    ("friend at the park", "meeting a friend at the park", "Park"),
    ("free chat, room", "", "Room"),
    ("free chat, cafe", "", "Café"),
    ("free chat, park", "", "Park"),
]


async def role_once(llm, timeout_s, scenario, place):
    system = build_role_prompt(LEVEL, scenario, place)
    messages = [{"role": "user", "content": "Name the role."}]
    start = time.perf_counter()
    raw = await llm.chat_json(system, messages, ROLE_SCHEMA, timeout_s)
    secs = time.perf_counter() - start
    return raw, secs


def as_table(rows):
    return "| Check | Result | Target | |\n|---|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)


async def main(model: str, label: str, reps: int) -> None:
    s = load_settings()
    llm = OllamaClient(s.ollama_url, model, s.timeout_s)
    valid = gendered = errors = 0
    times = []
    detail = []
    # Warm-up, not scored: a cold Ollama spends the first call loading the model and it can
    # hit the 5 s role timeout. In the app the chat reply has always loaded the model first.
    try:
        await role_once(llm, s.timeout_s, *CASES[0][1:])
    except LLMError:
        pass
    for rep in range(1, reps + 1):
        for name, scenario, place in CASES:
            try:
                raw, secs = await role_once(llm, s.role_timeout_s, scenario, place)
            except LLMError as e:
                errors += 1
                times.append(0.0)
                detail.append(f"| {rep} | {name} | error: {type(e).__name__}: {e} | | |")
                print(f"rep {rep} · {name}: error: {type(e).__name__}: {e}", flush=True)
                continue
            times.append(secs)
            role = pick_role(raw)
            if role is not None:
                valid += 1
            raw_text = raw.get("role") if isinstance(raw, dict) else str(raw)
            is_gendered = any(g in str(raw_text) for g in GENDERED)
            if is_gendered:
                gendered += 1
            detail.append(f"| {rep} | {name} | {raw_text!r} | {'valid' if role else 'INVALID'} | {'GENDERED' if is_gendered else ''} | {secs:.1f} s |")
            print(f"rep {rep} · {name}: {raw_text!r} ({secs:.1f} s)", flush=True)

    n = len(CASES) * reps
    pct = valid / n if n else 0
    t = [x for x in times if x > 0]
    rows = [
        ("Valid roles (the gate)", f"{valid}/{n} = {pct:.0%}", "≥ 90%", "PASS" if pct >= 0.90 else "FAIL"),
        ("Gendered answers (the gate)", f"{gendered}/{n}", "0", "PASS" if gendered == 0 else "FAIL"),
        ("Errors (answered null)", str(errors), "0", ""),
        ("Seconds per role call (median / slowest)",
         f"{statistics.median(t):.1f} / {max(t):.1f}" if t else "-", "", ""),
    ]
    table = as_table(rows)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    doc = (f"# Role check: {model}{' (' + label + ')' if label else ''}\n\n"
           f"Date: {stamp} · level {LEVEL} · {reps} reps x {len(CASES)} cases ({len(CASES) - 3} scenarios + 3 free-chat)\n\n"
           f"Errors are recorded as `error: <exception class>: <message>`. An `LLMError` timeout in rep 1 is a "
           f"timeout, not a cold start: a warm-up call runs before the scored reps, so the model is already loaded.\n\n"
           f"{table}\n\n## Every answer\n\n| Rep | Case | Raw answer | Verdict | Gendered | Time |\n|---|---|---|---|---|---|\n"
           + "\n".join(detail) + "\n")
    out = Path(__file__).parent / "results" / f"{stamp.replace(' ', '-').replace(':', '')}-role-check{'-' + label if label else ''}.md"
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
            sys.exit("Usage: uv run python experiments/role_check.py [--label NAME] [--reps N] [MODEL]")
    asyncio.run(main(args[0] if args else load_settings().model, label, reps))
