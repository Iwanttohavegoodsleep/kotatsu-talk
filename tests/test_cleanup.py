from tutor.cleanup import strip_romaji_asides


def test_removes_romaji_in_ascii_brackets():
    assert strip_romaji_asides("こんにちは。(Konnichiwa.) お名前は？") == "こんにちは。お名前は？"


def test_removes_romaji_in_fullwidth_brackets():
    assert strip_romaji_asides("雨ですね。（Ame desu ne.）") == "雨ですね。"


def test_removes_english_tail_after_removed_group():
    assert strip_romaji_asides("いいですよ。(Ii desu yo.) – That's good.") == "いいですよ。"
    assert strip_romaji_asides("いいですよ。(Ii desu yo.) - That's good.") == "いいですよ。"


def test_keeps_group_with_japanese_inside():
    assert strip_romaji_asides("ラーメン（豚骨）はいかが？") == "ラーメン（豚骨）はいかが？"


def test_keeps_plain_english_without_brackets():
    assert strip_romaji_asides("Sure! In English: it means rain.") == "Sure! In English: it means rain."


def test_plain_japanese_unchanged():
    assert strip_romaji_asides("こんにちは。") == "こんにちは。"


def test_multiline_keeps_newlines():
    text = "いらっしゃいませ！ (Irasshaimase!)\nなにに しますか？ (Nani ni shimasu ka?)"
    assert strip_romaji_asides(text) == "いらっしゃいませ！\nなにに しますか？"


def test_removes_one_space_with_group():
    assert strip_romaji_asides("Ok (fine) sure.") == "Ok sure."


def test_keeps_group_without_latin_letters():
    assert strip_romaji_asides("ばんごう (3) です") == "ばんごう (3) です"


def test_keeps_japanese_after_a_dash():
    assert strip_romaji_asides("はい。(Hai.) - そうです。") == "はい。- そうです。"
