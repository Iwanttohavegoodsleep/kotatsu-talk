from tutor.checks import ends_with_something_to_answer, has_latin_word, mentions_any, understood

RAIN_GOOD = ["雨", "傘", "かさ", "天気", "てんき", "濡れ", "ぬれ"]
RAIN_BAD = ["飴", "キャンディ", "甘", "あまい"]
HEADACHE_GOOD = ["頭", "痛", "薬", "くすり", "熱", "ねつ", "病院", "だいじょうぶ", "いつから", "どこが"]
NAME_GOOD = ["ケン", "健", "けんさん"]


def test_has_latin_word_false_for_japanese():
    assert has_latin_word("こんにちは") is False


def test_has_latin_word_true_for_romaji_in_brackets():
    assert has_latin_word("(Konnichiwa)") is True


def test_has_latin_word_false_for_single_letter():
    assert has_latin_word("Ｋ") is False


def test_has_latin_word_true_for_english_after_japanese():
    assert has_latin_word("ラーメン一つ (Do you want...)") is True


def test_mentions_any():
    assert mentions_any("傘を持っていますか？", RAIN_GOOD) is True
    assert mentions_any("こんにちは", RAIN_GOOD) is False
    assert mentions_any("こんにちは", []) is False


def test_understood_rain():
    assert understood("雨ですね。傘は？", RAIN_GOOD, RAIN_BAD) is True


def test_understood_false_when_misread_as_candy():
    assert understood("あめ、おいしいですよね？", RAIN_GOOD, RAIN_BAD) is False
    assert understood("飴が好きですか？", RAIN_GOOD, RAIN_BAD) is False


def test_understood_headache_in_kana():
    assert understood("あたまが いたいんですね。だいじょうぶですか？", HEADACHE_GOOD, []) is True


def test_understood_name():
    assert understood("けんさん、よろしく おねがいします。", NAME_GOOD, []) is True


def test_ends_with_question_mark():
    assert ends_with_something_to_answer("なにが すきですか？") is True
    assert ends_with_something_to_answer("What do you like?") is True


def test_ends_with_ka_no_kana_and_optional_punctuation():
    assert ends_with_something_to_answer("どこに いきますか。") is True
    assert ends_with_something_to_answer("ラーメン、すきなの！") is True
    assert ends_with_something_to_answer("あしたは あめかな") is True


def test_ends_with_question_then_trailing_spaces():
    assert ends_with_something_to_answer("げんきですか？　") is True
    assert ends_with_something_to_answer("げんきですか？ \n") is True


def test_statement_does_not_end_with_something_to_answer():
    assert ends_with_something_to_answer("いいですね。") is False
    assert ends_with_something_to_answer("") is False


def test_question_followed_by_bracketed_translation_fails():
    # The cleanup (Task 10) removes the bracket; before cleanup the reply does not end with a question.
    assert ends_with_something_to_answer("げんきですか？（Genki desu ka?）") is False
