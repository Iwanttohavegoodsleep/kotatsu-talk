import re

from tutor.mood import MOOD_SCHEMA, MOODS, format_mood_input, pick_mood
from tutor.prompts import build_mood_prompt
from tutor.schemas import Message


def test_pick_mood_accepts_listed_mood():
    assert pick_mood({"mood": "angry"}) == "angry"
    for m in MOODS:
        assert pick_mood({"mood": m}) == m


def test_pick_mood_unknown_is_neutral():
    assert pick_mood({"mood": "furious"}) == "neutral"


def test_pick_mood_non_dict_is_neutral():
    assert pick_mood("x") == "neutral"


def test_pick_mood_missing_key_is_neutral():
    assert pick_mood({}) == "neutral"


def test_mood_schema_requires_mood_enum():
    assert MOOD_SCHEMA["required"] == ["mood"]
    assert MOOD_SCHEMA["properties"]["mood"]["enum"] == list(MOODS)


def test_format_mood_input_keeps_last_6_and_ends_with_reply():
    messages = [Message(role="user" if i % 2 else "assistant", content=f"m{i}") for i in range(10)]
    out = format_mood_input(messages, "ありがとう！")
    lines = out.splitlines()
    assert lines[-1] == "Tutor's new reply: ありがとう！"
    body = lines[:-1]
    assert len(body) == 6
    assert "m4" in body[0] and "m9" in body[-1]
    assert "m3" not in out
    assert body[0].startswith("Tutor: ") and body[1].startswith("Learner: ")


def test_mood_prompt_is_gender_neutral():
    gendered = {"she", "her", "hers", "herself", "he", "him", "his", "himself"}
    for scenario in ("ramen shop", ""):
        words = re.findall(r"[a-z]+", build_mood_prompt("N5", scenario).lower())
        assert not gendered & set(words)


def test_build_mood_prompt_names_moods_and_never_for_mistakes():
    p = build_mood_prompt("N5", "ramen shop")
    for m in MOODS:
        assert m in p
    assert "never" in p and "mistakes" in p
    assert "N5" in p and "ramen shop" in p


def test_mood_response_allows_exactly_moods():
    from typing import get_args

    from tutor.schemas import MoodResponse

    assert get_args(MoodResponse.model_fields["mood"].annotation) == MOODS
