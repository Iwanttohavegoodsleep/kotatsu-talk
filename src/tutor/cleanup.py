"""Cleans the model's reply before the learner sees or hears it."""

import re

_JAPANESE = re.compile(r"[぀-ヿ一-鿿]")  # hiragana, katakana, kanji
_LATIN = re.compile(r"[A-Za-z]")
# A bracket group, plus an optional " – English..." / " - English..." tail (no Japanese) to the end of the line.
_GROUP = re.compile(r"[(（]([^()（）\n]*)[)）]([ \t]*[–-] [^\n\u3040-\u30ff\u4e00-\u9fff]*$)?", re.M)
_REMOVED = "\x00"  # placeholder, so the space next to a removed group can be taken with it


def _drop_romaji_group(m: re.Match) -> str:
    inner = m.group(1)
    if _JAPANESE.search(inner) or not _LATIN.search(inner):
        return m.group(0)  # Japanese inside (or no letters): keep
    return _REMOVED


def strip_romaji_asides(text: str) -> str:
    """Remove romaji/English asides in brackets, e.g. "こんにちは。(Konnichiwa.)" → "こんにちは。"."""
    out = _GROUP.sub(_drop_romaji_group, text)
    # Each removed group takes one space after it, or else one space before it.
    out = re.sub(_REMOVED + " ", "", out)
    out = re.sub(" " + _REMOVED, "", out)
    out = out.replace(_REMOVED, "")
    return "\n".join(re.sub(r" {2,}", " ", line).strip() for line in out.split("\n"))
