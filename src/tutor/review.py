"""Server-side rules for the end-of-conversation review (pure functions, no I/O)."""

import asyncio
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypeVar

from tutor.cleanup import strip_romaji_asides
from tutor.furigana import to_segments
from tutor.prompts import Level
from tutor.schemas import Fix, Phrase, Praise, ReviewMessage, ReviewResponse, TutorReply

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
_BLANK = re.compile(r"[〜～○〇]")  # a gap for the learner to fill in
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
        # After the fixes, so the model already knows which lines have a mistake.
        "praise": {
            "type": "object",
            "properties": {"said": {"type": "string"}, "why": {"type": "string"}},
            "required": ["said", "why"],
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
    "required": ["fixes", "praise", "phrases"],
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
# The reason is English, so it can't be filtered like Japanese text. Instead:
# - a quoted romaji phrase ('masu', 'koohii o kudasai') becomes kana;
# - an unquoted romaji word becomes kana when it spells a piece of the fix's own Japanese
#   or ends like a verb (masu, mashita, desu...);
# - a bracketed romaji reading after a word is removed.
# Kana taken from the fix keeps the fix's spelling (katakana, ー).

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
_VOWEL_OF = {k[-1]: "あいうえお"["aiueo".index(r[-1])] for r, k in _KANA.items()}  # か→あ, ゃ→あ: for ー
_PARTICLES = {"o": "を", "wa": "は", "e": "へ"}  # particles, when quoted: 'wa' → は

# English words that are also spelled like romaji: never treated as romaji. Shared with
# experiments/review_check.py, which counts romaji left in reasons.
ENGLISH_LOOKALIKES = frozenset({
    "change", "kanji",
    "fun", "use", "are", "one", "some", "made", "more", "here", "take", "make", "name", "time",
    "same", "home", "sure", "game", "see", "nine", "note", "tone", "done", "gone", "none", "hope",
    "rose", "wake", "bone", "base", "page", "rate", "to", "no", "so", "go", "do", "be", "me", "he",
    "a", "i", "o", "on", "in", "an", "mine", "tame", "tense", "japanese", "noun", "mean", "seen",
    "ten", "men", "hen", "den", "pen", "sun", "run", "gun", "nun", "bun", "tune", "zone", "hike",
    "bike", "mike", "pine", "tire", "hire", "sire", "mere", "ate", "date", "gate", "hate", "kate",
    "mate", "dose", "nose", "pose", "hose", "rode", "mode", "node", "bode", "robe", "tube", "mute",
    "rude", "nude", "puma", "sauna", "mango", "banana", "tomato", "potato", "piano", "menu", "data",
    "idea", "area", "agenda", "panda", "soda", "tuna", "zero", "hero", "too", "you", "into", "onto",
    "nature", "future", "minute", "inside", "beside", "rope", "dope", "nope", "pope",
})

_LATIN_WORD = re.compile(r"(\(\s*)?(['\"‘“]?)\b([A-Za-z]+)\b(['\"’”]?)(\s*\))?")
_QUOTED_LATIN = re.compile(r"(['\"‘“])([A-Za-z]+(?: [A-Za-z]+)*)(['\"’”])")
_GRAMMAR_ENDING = re.compile(r"(masu|mashita|masen|mashou|desu|deshita|kudasai)$", re.IGNORECASE)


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


def hiragana(text: str) -> str:
    """Katakana turned into hiragana; everything else kept."""
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def _spelled(text: str) -> str:
    """Hiragana with ー written as its vowel (コーヒー → こおひい), as romaji spells it.
    One character in, one out, so positions match the original text."""
    out = ""
    for c in hiragana(text):
        out += _VOWEL_OF.get(out[-1:], "ー") if c == "ー" else c
    return out


def _from_fix(kana: str, japanese: str) -> str | None:
    """The fix's own spelling of these kana (e.g. katakana), or None if the fix doesn't contain them."""
    at = _spelled(japanese).find(kana)
    return japanese[at:at + len(kana)] if at >= 0 else None


def _quoted_phrase(m: re.Match, japanese: str) -> str:
    """A quoted romaji phrase becomes kana only when it is sure: it spells part of the fix, or
    it is a lone particle ('wa' → は) or a grammar ending ('masu' → ます). Anything else is left
    as it is: guessed kana can be wrong Japanese ('Kyoto' → きょと, 'no one' → のおね)."""
    q1, phrase, q2 = m.groups()
    words = phrase.split()
    kanas = [_PARTICLES.get(w.lower()) or romaji_to_kana(w) for w in words]
    if any(k is None for k in kanas):
        return m.group(0)
    kana = "".join(kanas)
    if in_fix := _from_fix(kana, japanese):
        return f"{q1}{in_fix}{q2}"
    if len(words) == 1 and (words[0].lower() in _PARTICLES or _GRAMMAR_ENDING.fullmatch(words[0])):
        return f"{q1}{kana}{q2}"
    return m.group(0)


def _clean_why(why: str, japanese: str) -> str:
    why = _QUOTED_LATIN.sub(lambda m: _quoted_phrase(m, japanese), why)

    def swap(m: re.Match) -> str:
        bracket, q1, word, q2, close = m.groups()
        kana = romaji_to_kana(word)
        if not kana or word.lower() in ENGLISH_LOOKALIKES:
            return m.group(0)
        before = why[:m.start()].rstrip()
        if bracket and close and len(word) >= 3 and before and _HAS_JAPANESE.match(before[-1]):
            return ""  # "来ました (kimasu)": a romaji reading in brackets right after Japanese
        in_fix = _from_fix(kana, japanese)
        if len(word) < 3 or not (in_fix or _GRAMMAR_ENDING.search(word)):
            return m.group(0)
        if bracket and close:
            return ""  # a romaji reading in brackets after the word: drop it
        return f"{bracket or ''}{q1}{in_fix or kana}{q2}{close or ''}"

    cleaned = _LATIN_WORD.sub(swap, why)
    return re.sub(r"\s+([.,!?])", r"\1", re.sub(r"  +", " ", cleaned)).strip()


def _reading(text: str) -> str:
    """The text with kanji replaced by their furigana, so romaji can match it."""
    return "".join(seg.reading or seg.text for seg in to_segments(text))


def _clean_japanese(text: str) -> str:
    return strip_romaji_asides(text).strip()


def _pick_praise(raw: dict, lines: list[Line]) -> Praise | None:
    """One of the learner's own lines with a reason, or None. A line the model also gave a fix
    is never praised, not even when the learner doesn't see that fix."""
    item = raw.get("praise")
    if not isinstance(item, dict):
        return None
    said, why = item.get("said"), item.get("why")
    if not isinstance(said, str) or not isinstance(why, str) or not why.strip():
        return None
    line = match_line(said, lines)
    if line is None:
        return None
    for fix in raw.get("fixes") or []:
        if isinstance(fix, dict) and match_line(str(fix.get("said", "")), lines) is line:
            return None
    why = _clean_why(why.strip(), line.text + _reading(line.text))
    return Praise(said=line.text, why=why) if why else None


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
        if _BLANK.search(text):
            continue  # "〜さんは…": the play button would read a blank
        if match_line(text, lines):
            continue  # the learner already said this
        phrases.append(
            Phrase(text=TutorReply(text=text, segments=to_segments(text)), english=english)
        )

    return ReviewResponse(fixes=fixes, praise=_pick_praise(raw, lines), phrases=phrases)
