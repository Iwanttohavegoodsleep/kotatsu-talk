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


def test_pick_role_rejects_family_spouse_and_gendered_words():
    gendered = [
        "お母さん", "お父さん", "ママ", "パパ", "奥さん", "奥様", "主人", "夫", "妻",
        "嫁", "婿", "彼氏", "旦那", "婆", "爺", "姫", "王子様", "王女", "主婦",
        "女将さん", "紳士", "淑女", "ボーイ", "ガール", "メイドさん", "執事",
    ]
    for role in gendered:
        assert pick_role({"role": role}) is None, role


def test_pick_role_still_accepts_common_roles():
    keep = ["店員さん", "駅員さん", "先生", "友だち", "同僚さん", "薬剤師さん", "店長", "お客さん"]
    for role in keep:
        assert pick_role({"role": role}) == role, role


def test_pick_role_rejects_punctuation_and_iteration_marks():
    assert pick_role({"role": "店員・さん"}) is None  # ・ U+30FB
    assert pick_role({"role": "ヽヽさん"}) is None  # ヽ U+30FD
    assert pick_role({"role": "゠"}) is None  # ゠ U+30A0


def test_pick_role_accepts_katakana_long_mark_and_kanji():
    assert pick_role({"role": "フロント係"}) == "フロント係"
    assert pick_role({"role": "スーパーの店員"}) == "スーパーの店員"  # 7 chars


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
