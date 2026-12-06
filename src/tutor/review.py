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
BEGINNER_LEVELS = ("N5", "N4")

_HAS_JAPANESE = re.compile(r"[぀-ヿ一-鿿]")  # hiragana, katakana, kanji
_HAS_LOWERCASE_LATIN = re.compile(r"[a-zａ-ｚ]")  # romaji or English; capitals are fine
_MATCH_STRIP = re.compile(r"[。、！？!?.,…　\s]")  # spaces and punctuation ignored when matching


def fix_limit(level: Level) -> int:
    return 3 if level in BEGINNER_LEVELS else 5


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


# --- romaji in "why" -------------------------------------------------------
# The reason is English, so it can't be filtered like Japanese text. Instead, a Latin
# word that spells (in romaji) a piece of the fix's own Japanese is turned into that kana,
# and a bracketed romaji reading after a word is removed.

_KANA = {
    "a": "あ", "i": "い", "u": "う", "e": "え", "o": "お",
    "ka": "か", "ki": "き", "ku": "く", "ke": "け", "ko": "こ",
    "ga": "が", "gi": "ぎ", "gu": "ぐ", "ge": "げ", "go": "ご",
    "sa": "さ", "shi": "し", "si": "し", "su": "す", "se": "せ", "so": "そ",
    "za": "ざ", "ji": "じ", "zi": "じ", "zu": "ず", "ze": "ぜ", "zo": "ぞ",
    "ta": "た", "chi": "ち", "ti": "ち", "tsu": "つ", "tu": "つ", "te": "て", "to": "と",
    "da": "だ", "de": "で", "do": "ど",
    "na": "な", "ni": "に", "nu": "ぬ", "ne": "ね", "no": "の",
    "ha": "は", "hi": "ひ", "fu": "ふ", "hu": "ふ", "he": "へ", "ho": "ほ",
    "ba": "ば", "bi": "び", "bu": "ぶ", "be": "べ", "bo": "ぼ",
    "pa": "ぱ", "pi": "ぴ", "pu": "ぷ", "pe": "ぺ", "po": "ぽ",
    "ma": "ま", "mi": "み", "mu": "む", "me": "め", "mo": "も",
    "ya": "や", "yu": "ゆ", "yo": "よ",
    "ra": "ら", "ri": "り", "ru": "る", "re": "れ", "ro": "ろ",
    "wa": "わ", "wo": "を",
    "sha": "しゃ", "shu": "しゅ", "sho": "しょ", "cha": "ちゃ", "chu": "ちゅ", "cho": "ちょ",
    "ja": "じゃ", "ju": "じゅ", "jo": "じょ",
}
for _c, _k in [("k", "き"), ("g", "ぎ"), ("n", "に"), ("h", "ひ"), ("b", "び"), ("p", "ぴ"), ("m", "み"), ("r", "り")]:
    _KANA[_c + "ya"], _KANA[_c + "yu"], _KANA[_c + "yo"] = _k + "ゃ", _k + "ゅ", _k + "ょ"

# Common English words that happen to spell romaji; left alone unless quoted.
_ENGLISH = {"are", "use", "one", "come", "some", "made", "more", "here", "take", "make", "name",
            "time", "same", "home", "fine", "sure", "game", "see", "nine", "note", "tone", "done",
            "gone", "none", "hope", "rose", "wake", "safe", "bone", "case", "base", "page", "rate"}

_LATIN_WORD = re.compile(r"(\(\s*)?(['\"‘“]?)\b([A-Za-z]+)\b(['\"’”]?)(\s*\))?")


def romaji_to_kana(word: str) -> str | None:
    """Hiragana for a romaji word, or None if it isn't spelled like romaji."""
    w, out, i = word.lower(), "", 0
    while i < len(w):
        if i + 1 < len(w) and w[i] == w[i + 1] and w[i] not in "aiueon":
            out, i = out + "っ", i + 1  # double consonant: small tsu
            continue
        for size in (3, 2, 1):
            if w[i:i + size] in _KANA:
                out, i = out + _KANA[w[i:i + size]], i + size
                break
        else:
            if w[i] == "n":
                out, i = out + "ん", i + 1
            else:
                return None
    return out


def _hiragana(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def _clean_why(why: str, japanese: str) -> str:
    pool = _hiragana(japanese)

    def swap(m: re.Match) -> str:
        bracket, q1, word, q2, close = m.groups()
        quoted = bool(q1 and q2)
        kana = romaji_to_kana(word)
        if not kana:
            return m.group(0)
        before = why[:m.start()].rstrip()
        if bracket and close and len(word) >= 4 and before and _HAS_JAPANESE.match(before[-1]):
            return ""  # "来ました (kimasu)": a romaji reading in brackets right after Japanese
        if kana not in pool:
            return m.group(0)
        if not quoted and (len(word) < 3 or word.lower() in _ENGLISH):
            return m.group(0)
        if bracket and close:
            return ""  # a romaji reading in brackets after the word: drop it
        return f"{bracket or ''}{q1}{kana}{q2}{close or ''}"

    cleaned = _LATIN_WORD.sub(swap, why)
    return re.sub(r"\s+([.,!?])", r"\1", re.sub(r"  +", " ", cleaned)).strip()


def _reading(text: str) -> str:
    """The text with kanji replaced by their furigana, so romaji can match it."""
    return "".join(seg.reading or seg.text for seg in to_segments(text))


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
        if kind == "awkward" and level in BEGINNER_LEVELS:
            continue  # beginners get grammar fixes only (scored check: "awkward" was mostly false)
        seen.add(id(line))
        fixes.append(
            Fix(
                kind=kind,
                said=line.text,
                better=TutorReply(text=better, segments=to_segments(better)),
                why=_clean_why(why, line.text + better + _reading(better)),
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
