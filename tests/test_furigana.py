import pytest
from tutor.furigana import to_segments


def pairs(text):
    return [(s.text, s.reading) for s in to_segments(text)]


def test_okurigana_not_covered():
    assert pairs("食べる") == [("食", "た"), ("べる", None)]


def test_compound_reading():
    assert ("東京", "とうきょう") in pairs("東京に行きます")
    assert ("行", "い") in pairs("東京に行きます")


def test_kana_only_has_no_reading():
    assert pairs("ありがとう") == [("ありがとう", None)]


def test_prefix_kana_not_covered():
    assert pairs("お茶") == [("お", None), ("茶", "ちゃ")]


@pytest.mark.parametrize("text", [
    "東京に行きます。", "I like 寿司 a lot!", "三時に  会いましょう\nまたね 😊",
    "<script>alert(1)</script>", "", "ＡＢＣ　１２３",
])
def test_segments_rejoin_to_input(text):
    assert "".join(s.text for s in to_segments(text)) == text


def test_no_adjacent_plain_segments():
    segs = to_segments("これはペンです")
    assert len(segs) == 1 and segs[0].reading is None
