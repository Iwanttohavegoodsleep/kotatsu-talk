"""Splits Japanese text into segments, each with optional furigana."""

import re

import fugashi
from pydantic import BaseModel

_tagger = fugashi.Tagger()
_KANJI = re.compile(r"[一-鿿々]")


class Segment(BaseModel):
    text: str
    reading: str | None = None  # hiragana; None when the text needs no furigana


def _hira(char: str) -> str:
    return chr(ord(char) - 0x60) if "ァ" <= char <= "ヶ" else char


def _is_kana(char: str) -> bool:
    return "ぁ" <= char <= "ゖ" or "ァ" <= char <= "ヶ"


def to_segments(text: str) -> list[Segment]:
    out: list[Segment] = []
    cursor = 0
    for word in _tagger(text):
        s = word.surface
        start = text.find(s, cursor)
        if start < 0:  # token is not a slice of the text; the gap is filled below
            continue
        if start > cursor:
            out.append(Segment(text=text[cursor:start]))
        cursor = start + len(s)

        kana = word.feature.kana
        if not s or not _KANJI.search(s) or not kana or kana == "*":
            out.append(Segment(text=s))
            continue

        r = "".join(_hira(c) for c in kana)
        pre = 0
        while pre < len(s) and pre < len(r) and _is_kana(s[pre]) and _hira(s[pre]) == r[pre]:
            pre += 1
        suf = 0
        while suf < len(s) - pre and suf < len(r) - pre and _is_kana(s[-1 - suf]) and _hira(s[-1 - suf]) == r[-1 - suf]:
            suf += 1

        if pre:
            out.append(Segment(text=s[:pre]))
        core = s[pre:len(s) - suf]
        reading = r[pre:len(r) - suf]
        if core:
            out.append(Segment(text=core, reading=reading or None))
        if suf:
            out.append(Segment(text=s[len(s) - suf:]))

    if cursor < len(text):
        out.append(Segment(text=text[cursor:]))

    merged: list[Segment] = []
    for seg in out:
        if seg.reading is None and merged and merged[-1].reading is None:
            merged[-1] = Segment(text=merged[-1].text + seg.text)
        else:
            merged.append(seg)
    return merged
