"""Server-side rules for the end-of-conversation review (pure functions, no I/O)."""

import asyncio
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypeVar

from tutor.cleanup import strip_romaji_asides
from tutor.furigana import to_segments
from tutor.prompts import Level
from tutor.schemas import Fix, Phrase, ReviewMessage, ReviewResponse, TutorReply

T = TypeVar("T")


async def until_disconnected(
    work: Awaitable[T],
    is_disconnected: Callable[[], Awaitable[bool]],
    poll_s: float = 0.5,
) -> T | None:
    """Run work, but cancel it (closing the httpx request makes Ollama stop
    generating) and return None once the client is gone."""
    task = asyncio.ensure_future(work)
    while True:
        done, _ = await asyncio.wait({task}, timeout=poll_s)  # returns as soon as work finishes
        if done:
            break
        if await is_disconnected():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            return None
    return task.result()

MAX_LINES = 20
MAX_CHARS = 150
MAX_PHRASES = 3

_HAS_JAPANESE = re.compile(r"[぀-ヿ一-鿿]")  # hiragana, katakana, kanji
_HAS_LOWERCASE_LATIN = re.compile(r"[a-zａ-ｚ]")  # romaji or English; capitals are fine
_MATCH_STRIP = re.compile(r"[。、！？!?.,…　\s]")  # spaces and punctuation ignored when matching


def fix_limit(level: Level) -> int:
    return 3 if level in ("N5", "N4") else 5


def is_reviewable(text: str) -> bool:
    return bool(_HAS_JAPANESE.search(text)) and not _HAS_LOWERCASE_LATIN.search(text)


@dataclass
class Line:
    context: str  # the tutor line just before, or ""
    text: str
    spoken: bool


def select_lines(messages: list[ReviewMessage]) -> list[Line]:
    lines: list[Line] = []
    context = ""
    for m in messages:
        if m.role == "assistant":
            context = m.content
        elif is_reviewable(m.content):
            lines.append(Line(context=context, text=m.content, spoken=m.spoken))
    return lines[-MAX_LINES:]


def format_transcript(lines: list[Line]) -> str:
    out: list[str] = []
    for i, line in enumerate(lines, 1):
        if line.context:
            out.append(f"{i}. Tutor: {line.context[:MAX_CHARS]}")
            out.append(f"   Learner: {line.text[:MAX_CHARS]}")
        else:
            out.append(f"{i}. Learner: {line.text[:MAX_CHARS]}")
    return "\n".join(out)


REVIEW_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "fixes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["wrong", "awkward", "misheard"]},
                    "said": {"type": "string"},
                    "better": {"type": "string"},
                    "why": {"type": "string"},
                },
                "required": ["kind", "said", "better", "why"],
            },
        },
        "phrases": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "english": {"type": "string"},
                },
                "required": ["text", "english"],
            },
        },
    },
    "required": ["fixes", "phrases"],
}


def _normalize(text: str) -> str:
    return _MATCH_STRIP.sub("", text)


def match_line(said: str, lines: list[Line]) -> Line | None:
    target = _normalize(said)
    for line in lines:
        # The model saw each line cut to MAX_CHARS, so its copy may be the cut text.
        if target in (_normalize(line.text), _normalize(line.text[:MAX_CHARS])):
            return line
    return None


def _clean_japanese(text: str) -> str:
    return strip_romaji_asides(text).strip()


def apply_rules(raw: dict, lines: list[Line], level: Level) -> ReviewResponse:
    limit = fix_limit(level)
    fixes: list[Fix] = []
    seen: set[int] = set()
    for item in raw.get("fixes") or []:
        if len(fixes) >= limit:
            break
        if not isinstance(item, dict):
            continue
        kind = item.get("kind")
        if kind not in ("wrong", "awkward", "misheard"):
            continue
        line = match_line(str(item.get("said", "")), lines)
        if line is None or id(line) in seen:
            continue
        better = _clean_japanese(str(item.get("better", "")))
        why = str(item.get("why", "")).strip()
        if not better or not why:
            continue
        if _HAS_LOWERCASE_LATIN.search(better):  # romaji; capitals like ATM are fine, as in learner lines
            continue
        if _normalize(better) == _normalize(line.text):
            continue
        if kind == "misheard" and not line.spoken:
            continue
        seen.add(id(line))
        fixes.append(
            Fix(
                kind=kind,
                said=line.text,
                better=TutorReply(text=better, segments=to_segments(better)),
                why=why,
            )
        )

    phrases: list[Phrase] = []
    for item in raw.get("phrases") or []:
        if len(phrases) >= MAX_PHRASES:
            break
        if not isinstance(item, dict):
            continue
        text = _clean_japanese(str(item.get("text", "")))
        english = str(item.get("english", "")).strip()
        if not text or not english or _HAS_LOWERCASE_LATIN.search(text):
            continue
        phrases.append(
            Phrase(text=TutorReply(text=text, segments=to_segments(text)), english=english)
        )

    return ReviewResponse(fixes=fixes, phrases=phrases)
