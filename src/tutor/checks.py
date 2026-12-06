"""Small text checks used by the model eval (experiments/model_check.py)."""

import re

# Two or more Latin letters in a row (normal or full-width): romaji or English.
_LATIN_WORD = re.compile(r"[A-Za-zＡ-Ｚａ-ｚ]{2,}")


def has_latin_word(text: str) -> bool:
    return _LATIN_WORD.search(text) is not None


def mentions_any(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def understood(text: str, good: list[str], bad: list[str]) -> bool:
    return mentions_any(text, good) and not mentions_any(text, bad)


# Ends with ？ ? か の or かな, optionally then 。 ！ or !, then only whitespace.
_ENDS_WITH_QUESTION = re.compile(r"(？|\?|か|の|かな)[。！!]?\s*$")


def ends_with_something_to_answer(text: str) -> bool:
    return _ENDS_WITH_QUESTION.search(text) is not None
