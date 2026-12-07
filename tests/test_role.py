import re

from tutor.prompts import build_role_prompt
from tutor.role import GENDERED, ROLE_MAX_CHARS, ROLE_SCHEMA, pick_role

# Same gender-word test as the mood prompt (Plan 5 Task 1).
GENDER_WORDS = ("she", "her", "hers", "herself", "he", "him", "his", "himself")


def test_pick_role_accepts_short_japanese_roles():
    assert pick_role({"role": "店員さん"}) == "店員さん"
    assert pick_role({"role": " 駅員さん "}) == "駅員さん"
    assert pick_role({"role": "先生"}) == "先生"
    assert pick_role({"role": "友だち"}) == "友だち"


def test_pick_role_rejects_bad_answers():
    bad = [
        {"role": "tenin-san"},  # romaji/Latin letters
        {"role": "Waiter"},  # English word
        {"role": "ラーメン屋のとても親切な店員さん"},  # too long
        {"role": "彼女"},  # gendered
        {"role": "お姉さん"},  # gendered
        {"role": ""},
        {},
        "x",
        {"role": 3},
    ]
    for raw in bad:
        assert pick_role(raw) is None, raw


def test_role_schema_and_constants():
    assert ROLE_SCHEMA["type"] == "object"
    assert ROLE_SCHEMA["required"] == ["role"]
    assert ROLE_SCHEMA["properties"]["role"]["type"] == "string"
    assert ROLE_MAX_CHARS == 8
    assert "彼女" in GENDERED and "彼" in GENDERED


def test_build_role_prompt_names_scenario_place_and_format():
    p = build_role_prompt("N5", "ordering at a ramen shop", "Ramen shop")
    assert "ramen shop" in p.lower()
    assert "Ramen shop" in p
    assert "JSON" in p and "gender" in p
    assert "N5" in p
    p_free = build_role_prompt("N5", "", "Café")
    assert "Café" in p_free


def test_role_prompt_is_gender_neutral():
    cases = [
        ("ordering at a ramen shop", "Ramen shop"),
        ("", "Café"),
        ("visiting a doctor", "Hospital"),
    ]
    for scenario, place in cases:
        words = re.findall(r"[a-z]+", build_role_prompt("N5", scenario, place).lower())
        for w in GENDER_WORDS:
            assert w not in words, (w, scenario, place)
