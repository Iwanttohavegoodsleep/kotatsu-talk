from tutor.prompts import (
    LEVEL_GUIDES,
    OPENING_CUE,
    TRANSLATE_SYSTEM_PROMPT,
    build_system_prompt,
)


def test_level_guide_included():
    for level in ["N5", "N4", "N3", "N2", "N1"]:
        p = build_system_prompt(level, "ordering ramen")
        assert level in p and LEVEL_GUIDES[level] in p


def test_scenario_included_and_stripped():
    p = build_system_prompt("N5", "  ordering at a ramen shop \n")
    assert "ordering at a ramen shop" in p
    assert "  ordering" not in p


def test_empty_scenario_is_free_chat():
    assert build_system_prompt("N5", "   ") == build_system_prompt("N5", "")
    assert build_system_prompt("N5", "") != build_system_prompt("N5", "at the station")
    assert "free" in build_system_prompt("N5", "").lower()


def test_constants_nonempty():
    assert OPENING_CUE.strip() and TRANSLATE_SYSTEM_PROMPT.strip()
