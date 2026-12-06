from tutor.checks import has_latin_word, mentions_any, understood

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
