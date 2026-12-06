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


ROLE_SENTENCE = (
    "The situation describes what the learner is doing. You play the other person in it, "
    "the one the learner is talking to, and stay in that role the whole time. "
    "Never speak as the learner, and never give the learner a name they didn't give you."
)
EASY_WORDS = "Even when your character would talk in a harder way, use the easiest words that still fit the character."


def test_scenario_prompt_says_who_plays_whom():
    p = build_system_prompt("N5", "visiting a doctor")
    assert ROLE_SENTENCE in p
    assert "shop clerk" not in p


def test_free_chat_has_no_role_sentence():
    assert "You play the other person" not in build_system_prompt("N5", "")


def test_n5_and_n4_keep_easy_words_in_character():
    assert "Keep each sentence under about 10 words." in LEVEL_GUIDES["N5"]
    assert EASY_WORDS in LEVEL_GUIDES["N5"] and EASY_WORDS in LEVEL_GUIDES["N4"]
    assert EASY_WORDS not in LEVEL_GUIDES["N3"]


def test_rules_ask_for_a_question_and_no_brackets():
    p = build_system_prompt("N5", "")
    assert (
        "- Reply in Japanese, in 1 to 3 short sentences. Always end with a question or something "
        "the learner can easily answer. Never end the conversation yourself."
    ) in p
    assert (
        "- Never use romaji, never add readings or translations in brackets, and never use markdown, "
        "lists or emoji. Write plain text only, because your reply is spoken aloud."
    ) in p
