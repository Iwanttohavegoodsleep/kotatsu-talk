"""Tests for the review rules and prompt (Plan 3, Task 1) and the disconnect watch (Task 2)."""

import asyncio

from tutor.furigana import to_segments
from tutor.prompts import build_review_prompt
from tutor.review import (
    MAX_CHARS,
    MAX_LINES,
    REVIEW_SCHEMA,
    Line,
    apply_rules,
    fix_limit,
    format_transcript,
    is_reviewable,
    match_line,
    select_lines,
    until_disconnected,
)
from tutor.schemas import ReviewMessage


def test_fix_limit_by_level():
    assert fix_limit("N5") == 3
    assert fix_limit("N4") == 3
    assert fix_limit("N3") == 5
    assert fix_limit("N2") == 5
    assert fix_limit("N1") == 5


def test_is_reviewable_japanese_lines():
    assert is_reviewable("すしがすきです") is True
    assert is_reviewable("Tシャツをください") is True


def test_is_reviewable_rejects_romaji_and_english():
    assert is_reviewable("sushi ga suki") is False
    assert is_reviewable("I like すし") is False
    assert is_reviewable("ｏｋです") is False
    assert is_reviewable("OK") is False


def test_format_transcript_cuts_long_lines():
    out = format_transcript([Line("", "あ" * 400, True)])
    assert "あ" * MAX_CHARS in out
    assert "あ" * (MAX_CHARS + 1) not in out


def test_format_transcript_numbers_lines_with_context():
    out = format_transcript([Line("こんにちは。", "すしがすきです", False)])
    assert "1. Tutor: こんにちは。" in out
    assert "Learner: すしがすきです" in out


def test_select_lines_returns_last_20_in_order_with_context():
    messages = []
    for i in range(25):
        messages.append(ReviewMessage(role="assistant", content=f"てチューター{i}"))
        messages.append(ReviewMessage(role="user", content=f"ライン{i}", spoken=(i % 2 == 0)))
    lines = select_lines(messages)
    assert len(lines) == MAX_LINES == 20
    assert lines[0].text == "ライン5"
    assert lines[-1].text == "ライン24"
    assert lines[0].context == "てチューター5"
    assert lines[-1].context == "てチューター24"
    assert lines[0].spoken is False
    assert lines[-1].spoken is True


def test_select_lines_skips_romaji_and_english_lines():
    messages = [
        ReviewMessage(role="assistant", content="はい。"),
        ReviewMessage(role="user", content="sushi ga suki"),
        ReviewMessage(role="user", content="OK"),
        ReviewMessage(role="user", content="すしがすきです", spoken=True),
    ]
    lines = select_lines(messages)
    assert [l.text for l in lines] == ["すしがすきです"]
    assert lines[0].spoken is True


def test_match_line_ignores_spaces_and_punctuation():
    line = Line("", "ラーメンを ください。", True)
    assert match_line("ラーメンをください", [line]) is line
    assert match_line("みずをください", [line]) is None


L1 = Line("いらっしゃいませ。", "ラーメンを一つください です", True)
L2 = Line("そうですか。", "わたしはみずがほしいです", False)
LINES = [L1, L2]


def _fix(kind, said, better, why="That is more natural."):
    return {"kind": kind, "said": said, "better": better, "why": why}


def _raw(fixes, phrases=None):
    return {"fixes": fixes, "phrases": phrases or []}


def test_apply_rules_keeps_valid_fix():
    raw = _raw([_fix("wrong", "ラーメンを一つください です", "ラーメンを一つください")])
    resp = apply_rules(raw, LINES, "N5")
    assert len(resp.fixes) == 1
    f = resp.fixes[0]
    assert f.kind == "wrong"
    assert f.said == L1.text
    assert f.better.text == "ラーメンを一つください"
    assert f.better.segments == to_segments("ラーメンを一つください")


def test_apply_rules_drops_invented_said():
    raw = _raw([_fix("wrong", "きつねうどんください", "ラーメンをください")])
    assert apply_rules(raw, LINES, "N5").fixes == []


def test_apply_rules_drops_better_equal_to_said():
    raw = _raw([_fix("wrong", "ラーメンを一つください です", "ラーメンを一つくださいです")])
    assert apply_rules(raw, LINES, "N5").fixes == []


def test_apply_rules_misheard_only_on_spoken_lines():
    typed = _raw([_fix("misheard", L2.text, "わたしはみずがほしいですか")])
    assert apply_rules(typed, LINES, "N5").fixes == []
    spoken = _raw([_fix("misheard", L1.text, "ラーメンを一つください")])
    resp = apply_rules(spoken, LINES, "N5")
    assert len(resp.fixes) == 1
    assert resp.fixes[0].kind == "misheard"


def test_apply_rules_keeps_only_first_fix_per_line():
    raw = _raw([
        _fix("wrong", L1.text, "ラーメンを一つください"),
        _fix("wrong", "ラーメンを 一つください。", "ラーメンを一杯ください"),
    ])
    resp = apply_rules(raw, LINES, "N5")
    assert len(resp.fixes) == 1
    assert resp.fixes[0].better.text == "ラーメンを一つください"


def _five_lines():
    return [Line(f"t{i}", f"ライン{i}です", True) for i in range(5)]


def _five_fixes(lines):
    return [_fix("wrong", l.text, l.text.replace("です", "だ")) for l in lines]


def test_apply_rules_respects_fix_limit():
    lines = _five_lines()
    assert len(apply_rules(_raw(_five_fixes(lines)), lines, "N5").fixes) == 3
    assert len(apply_rules(_raw(_five_fixes(lines)), lines, "N3").fixes) == 5


def test_apply_rules_drops_romaji_empty_better_and_empty_why():
    romaji = _raw([_fix("wrong", L1.text, "please ramen をください")])
    assert apply_rules(romaji, LINES, "N5").fixes == []
    empty_better = _raw([_fix("wrong", L1.text, "   ")])
    assert apply_rules(empty_better, LINES, "N5").fixes == []
    empty_why = _raw([_fix("wrong", L1.text, "ラーメンを一つください", "  ")])
    assert apply_rules(empty_why, LINES, "N5").fixes == []


def test_apply_rules_phrases_limit_and_checks():
    phrases = [
        {"text": "いらっしゃいませ", "english": "Welcome"},
        {"text": "ごちゅうもんは？", "english": "What will you have?"},
        {"text": "おかいけいおねがいします", "english": "The bill, please"},
        {"text": "おいしいですね", "english": "It is delicious"},
    ]
    resp = apply_rules(_raw([], phrases), LINES, "N5")
    assert [p.text.text for p in resp.phrases] == [
        "いらっしゃいませ", "ごちゅうもんは？", "おかいけいおねがいします",
    ]
    bad = _raw([], [
        {"text": "sushi をください", "english": "Sushi please"},
        {"text": " thanks ", "english": ""},
        {"text": " " , "english": "empty"},
    ])
    assert apply_rules(bad, LINES, "N5").phrases == []


def _praise(said, why="You used the polite form."):
    return {"said": said, "why": why}


def test_praise_shows_the_learners_own_line():
    raw = {**_raw([]), "praise": _praise("わたしは みずがほしいです。", "ほしい (hoshii) is right for things you want.")}
    praise = apply_rules(raw, LINES, "N5").praise
    assert praise.said == L2.text  # the line itself, not the model's copy
    assert praise.why == "ほしい is right for things you want."  # same romaji cleanup as in fixes


def test_praise_is_dropped_for_a_line_the_learner_never_said():
    for said in ("きつねうどんください", L1.context, ""):
        assert apply_rules({**_raw([]), "praise": _praise(said)}, LINES, "N5").praise is None


def test_praise_is_dropped_when_the_line_has_a_fix_even_a_hidden_one():
    shown = {**_raw([_fix("wrong", L1.text, "ラーメンを一つください")]), "praise": _praise(L1.text)}
    assert apply_rules(shown, LINES, "N5").praise is None
    # beginners never see "awkward" fixes, but the line is still not one to praise
    hidden = {**_raw([_fix("awkward", L1.text, "ラーメンを一つください")]), "praise": _praise(L1.text)}
    out = apply_rules(hidden, LINES, "N5")
    assert out.fixes == [] and out.praise is None
    # a fix beyond the limit counts too
    lines = _five_lines()
    late = {**_raw(_five_fixes(lines)), "praise": _praise(lines[4].text)}
    assert apply_rules(late, lines, "N5").praise is None
    # a fix on another line does not matter
    other = {**_raw([_fix("wrong", L1.text, "ラーメンを一つください")]), "praise": _praise(L2.text)}
    assert apply_rules(other, LINES, "N5").praise.said == L2.text


def test_a_bad_or_missing_praise_never_breaks_the_review():
    fixes = [_fix("wrong", L1.text, "ラーメンを一つください")]
    for bad in (None, "great", 3, [], {}, {"said": None, "why": None}, _praise(L2.text, "  "),
                {"said": L2.text}, {"said": L2.text, "why": None}, {"said": ["x"], "why": 1}):
        out = apply_rules({**_raw(fixes), "praise": bad}, LINES, "N5")
        assert out.praise is None and len(out.fixes) == 1, bad
    assert apply_rules(_raw(fixes), LINES, "N5").praise is None


def test_phrases_the_learner_already_said_are_dropped():
    phrases = [{"text": "わたしはみずがほしいです。", "english": "I want water."}, {"text": "おかいけいをおねがいします。", "english": "The bill, please."}]
    assert [p.english for p in apply_rules(_raw([], phrases), LINES, "N5").phrases] == ["The bill, please."]


def test_phrases_with_a_blank_are_dropped():
    # The play button speaks the phrase, so it must be complete.
    phrases = [{"text": t, "english": "x"} for t in ("〜さんはなにをしますか。", "～はどこですか。", "○○をください。", "トイレはどこですか。")]
    assert [p.text.text for p in apply_rules(_raw([], phrases), LINES, "N5").phrases] == ["トイレはどこですか。"]


def test_review_prompt_asks_for_praise_and_phrases_from_this_conversation():
    for scenario in ("ramen shop", ""):
        p = build_review_prompt("N5", scenario, 3)
        assert '"praise"' in p
        assert "could have used" in p and "in this conversation" in p


def test_review_schema_shape():
    props = REVIEW_SCHEMA["properties"]
    assert list(props) == ["fixes", "praise", "phrases"]  # praise after fixes: the mistakes are known by then
    assert set(props["praise"]["properties"]) == {"said", "why"}
    fix_props = props["fixes"]["items"]["properties"]
    assert set(fix_props) == {"kind", "said", "better", "why"}
    assert fix_props["kind"]["enum"] == ["wrong", "awkward", "misheard"]
    assert set(props["phrases"]["items"]["properties"]) == {"text", "english"}


def test_build_review_prompt_contents():
    p = build_review_prompt("N5", "ramen shop", 3)
    for needle in ["3", "N5", "ramen shop", "misheard", "awkward", "wrong"]:
        assert needle in p


def test_build_review_prompt_free_conversation():
    p = build_review_prompt("N5", "", 3)
    assert "free conversation" in p.lower()


def test_apply_rules_survives_odd_model_output():
    # Structured output should prevent these, but a null list or a non-object item must not crash.
    lines = [Line("", "ラーメンを一つください です", True)]
    assert apply_rules({"fixes": None, "phrases": None}, lines, "N5").fixes == []
    assert apply_rules({}, lines, "N5").phrases == []
    out = apply_rules({"fixes": ["oops", 3, None], "phrases": ["x"]}, lines, "N5")
    assert out.fixes == [] and out.phrases == []


def test_build_review_prompt_bans_romaji_in_reasons():
    p = build_review_prompt("N5", "", 3)
    assert "kana" in p and "romaji" in p.split('"why"')[1]


def test_fix_on_a_long_line_matches_the_cut_text_the_model_saw():
    long_line = "きのうはともだちといっしょにえきのちかくのレストランでばんごはんをたべました" * 5
    lines = [Line("", long_line, True)]
    shown = long_line[:MAX_CHARS]  # what format_transcript shows the model
    out = apply_rules(_raw([_fix("wrong", shown, "きのう、ともだちとばんごはんをたべました。")]), lines, "N5")
    assert len(out.fixes) == 1 and out.fixes[0].said == long_line


def test_capitals_allowed_in_better_and_phrases_like_in_learner_lines():
    lines = [Line("", "ATMはどこありますか", False)]
    out = apply_rules(_raw([_fix("wrong", "ATMはどこありますか", "ATMはどこにありますか")],
                           [{"text": "Tシャツをください", "english": "A T-shirt, please"}]), lines, "N5")
    assert len(out.fixes) == 1 and len(out.phrases) == 1
    # lowercase Latin (romaji) in better is still dropped
    assert apply_rules(_raw([_fix("wrong", "ATMはどこありますか", "ATM wa doko ni arimasu ka")]), lines, "N5").fixes == []


def test_review_prompt_sentences_end_properly():
    assert "level N5. When it names" in build_review_prompt("N5", "", 3)


async def test_until_disconnected_cancels_work():
    cancelled = False

    async def work():
        nonlocal cancelled
        try:
            await asyncio.Event().wait()  # never set: work would hang forever
        except asyncio.CancelledError:
            cancelled = True
            raise

    checks = 0

    async def is_disconnected():
        nonlocal checks
        checks += 1
        return checks >= 2  # true on the 2nd check

    out = await until_disconnected(work(), is_disconnected, poll_s=0.01)
    assert out is None
    assert cancelled


async def test_until_disconnected_returns_result_when_work_finishes_first():
    async def work():
        await asyncio.sleep(0.01)
        return 42

    async def is_disconnected():
        return False

    assert await until_disconnected(work(), is_disconnected, poll_s=0.01) == 42


async def test_until_disconnected_returns_as_soon_as_work_finishes():
    import time

    async def quick():
        return "done"

    async def never():
        return False

    t = time.perf_counter()
    assert await until_disconnected(quick(), never, poll_s=5) == "done"
    assert time.perf_counter() - t < 0.5  # doesn't wait for the next poll


def test_romaji_to_kana():
    from tutor.review import romaji_to_kana
    assert romaji_to_kana("tabemashita") == "たべました"
    assert romaji_to_kana("tanoshii") == "たのしい"
    assert romaji_to_kana("kitte") == "きって"
    assert romaji_to_kana("konnichiwa") == "こんにちわ"
    assert romaji_to_kana("chotto") == "ちょっと"
    assert romaji_to_kana("live") is None  # not romaji-shaped


def test_why_romaji_becomes_kana_when_it_names_a_word_in_the_fix():
    lines = [Line("", "すしをたべるました。", True)]
    why = "The verb 'taberu' becomes 'tabemashita' in the past. Do not add 'mashita' to たべる."
    out = apply_rules(_raw([_fix("wrong", "すしをたべるました。", "すしをたべました。", why)]), lines, "N5")
    assert out.fixes[0].why == "The verb 'たべる' becomes 'たべました' in the past. Do not add 'ました' to たべる."


def test_why_bracketed_romaji_reading_is_removed_and_english_is_kept():
    lines = [Line("", "にほんはとてもたのぬいです。", True)]
    why = "The word for 'fun' is たのしい (tanoshii). Use 'desu' at the end."
    out = apply_rules(_raw([_fix("wrong", "にほんはとてもたのぬいです。", "にほんはとてもたのしいです。", why)]), lines, "N5")
    assert out.fixes[0].why == "The word for 'fun' is たのしい. Use 'です' at the end."


def test_why_english_that_looks_like_romaji_is_kept():
    lines = [Line("", "えきはどこにいますか。", True)]
    why = "Use です for places; います is for people and animals. Take time to name the place."
    out = apply_rules(_raw([_fix("wrong", "えきはどこにいますか。", "えきはどこですか。", why)]), lines, "N5")
    assert out.fixes[0].why == why


def test_why_romaji_matches_katakana_in_the_fix():
    lines = [Line("", "コーヒーをくださいです。", True)]
    why = "Say 'koohii o kudasai' without です."
    out = apply_rules(_raw([_fix("wrong", "コーヒーをくださいです。", "コーヒーをください。", why)]), lines, "N5")
    assert out.fixes[0].why == "Say 'コーヒーをください' without です."


def test_why_quoted_grammar_ending_and_particles_become_kana_even_if_not_in_the_fix():
    lines = [Line("", "すしをたべるました。", True)]
    why = "Just add 'た' and 'masu' becomes 'ました'. Not 'fun'. Not 'wa' or 'o'."
    out = apply_rules(_raw([_fix("wrong", "すしをたべるました。", "すしをたべました。", why)]), lines, "N5")
    assert out.fixes[0].why == "Just add 'た' and 'ます' becomes 'ました'. Not 'fun'. Not 'は' or 'を'."


def test_why_quoted_words_not_in_the_fix_are_never_guessed_into_kana():
    # Guessed kana can be wrong Japanese ('Kyoto' → きょと, 'no one' → のおね); romaji left is milder.
    lines = [Line("", "あした、きょうとへいきました。", True)]
    why = "Don't say 'no one'. Use 'see you' only when leaving. Use 'kinou' for yesterday. You go to 'Kyoto'."
    out = apply_rules(_raw([_fix("wrong", "あした、きょうとへいきました。", "あした、きょうとへいきます。", why)]), lines, "N5")
    assert out.fixes[0].why == why


def test_why_unquoted_grammar_ending_becomes_kana():
    lines = [Line("", "すしをたべるました。", True)]
    why = "Add masu to the stem, then change masu to mashita for the past."
    out = apply_rules(_raw([_fix("wrong", "すしをたべるました。", "すしをたべました。", why)]), lines, "N5")
    assert out.fixes[0].why == "Add ます to the stem, then change ます to ました for the past."


def test_why_bracketed_romaji_after_japanese_is_dropped_even_if_not_in_the_fix():
    lines = [Line("", "アメリカからきました。", True)]
    out = apply_rules(_raw([_fix("wrong", "アメリカからきました。", "アメリカから来ました。", "Use 来ました (kimasu) here. たのしい (fun) is fine.")]), lines, "N5")
    assert out.fixes[0].why == "Use 来ました here. たのしい (fun) is fine."


def test_why_short_bracketed_romaji_after_japanese_is_dropped():
    lines = [Line("", "えきはどこにいますか。", True)]
    why = "A station is a place, so use あります (aru). たのしい (fun) is fine."
    out = apply_rules(_raw([_fix("wrong", "えきはどこにいますか。", "えきはどこですか。", why)]), lines, "N5")
    assert out.fixes[0].why == "A station is a place, so use あります. たのしい (fun) is fine."


def test_why_romaji_matches_the_reading_of_kanji_in_better():
    lines = [Line("", "すしをたべるました。", True)]
    why = "The past tense is 'tabemashita'."
    out = apply_rules(_raw([_fix("wrong", "すしをたべるました。", "すしを食べました。", why)]), lines, "N5")
    assert out.fixes[0].why == "The past tense is 'たべました'."


def test_beginners_get_grammar_fixes_only():
    # Developer's decision 2026-12-06 after the scored check: "awkward" caused most false corrections.
    lines = [Line("", "アイスでおねがいします。", True), Line("", "すしをたべるました。", True)]
    raw = _raw([_fix("awkward", "アイスでおねがいします。", "アイスをください。"),
                _fix("wrong", "すしをたべるました。", "すしをたべました。")])
    for level in ("N5", "N4"):
        assert [f.kind for f in apply_rules(raw, lines, level).fixes] == ["wrong"]
    for level in ("N3", "N2", "N1"):
        assert [f.kind for f in apply_rules(raw, lines, level).fixes] == ["awkward", "wrong"]
