import io
import math
import wave

import numpy as np
import pytest

from tutor.asr import MAX_SECONDS, PAD_SECONDS, SAMPLE_RATE, AudioError, ReazonRecognizer, SpeechModelMissing, pad, read_wav

FORMAT_MSG = "The recording isn't in the expected format (16 kHz mono WAV)."
TOO_LONG_MSG = "Recording too long (over 30 s). Keep each turn shorter."


def wav_bytes(seconds, rate=SAMPLE_RATE, channels=1, tone_hz=440.0):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        n = int(seconds * rate)
        frames = b"".join(
            int(12000 * math.sin(2 * math.pi * tone_hz * i / rate)).to_bytes(2, "little", signed=True)
            for i in range(n)
        )
        w.writeframes(frames)
    return buf.getvalue()


def test_read_wav_roundtrip():
    audio = read_wav(wav_bytes(0.5))
    assert audio.dtype == np.float32
    assert len(audio) == 8000
    assert np.all(np.abs(audio) <= 1.0)
    # A 440 Hz tone at 12000 amplitude peaks around 12000/32768.
    assert audio.max() > 0.3


def test_read_wav_rejects_wrong_rate_or_channels():
    with pytest.raises(AudioError, match=FORMAT_MSG.replace("(", r"\(").replace(")", r"\)")):
        read_wav(wav_bytes(0.5, rate=44100))
    with pytest.raises(AudioError, match=r"16 kHz mono WAV"):
        read_wav(wav_bytes(0.5, channels=2))
    with pytest.raises(AudioError, match=r"16 kHz mono WAV"):
        read_wav(b"not a wav")


def test_read_wav_rejects_over_30s():
    assert MAX_SECONDS == 30
    with pytest.raises(AudioError, match=r"Recording too long \(over 30 s\)\. Keep each turn shorter\."):
        read_wav(wav_bytes(31))


def test_pad_adds_point3s_each_side():
    assert PAD_SECONDS == 0.3
    audio = np.ones(SAMPLE_RATE, dtype=np.float32)
    padded = pad(audio)
    assert len(padded) == SAMPLE_RATE + 9600
    assert np.all(padded[:4800] == 0)
    assert np.all(padded[-4800:] == 0)
    assert np.all(padded[4800:-4800] == 1)


def test_missing_model_dir(tmp_path):
    with pytest.raises(
        SpeechModelMissing,
        match=r"The speech model isn't downloaded yet\. Run: uv run japanese-tutor-models",
    ):
        ReazonRecognizer(tmp_path)


def test_read_wav_rejects_empty_or_cut_off_data():
    # An empty upload or a cut-off header must give the plain format message, not a crash (500).
    for data in (b"", b"RIFF", wav_bytes(0.1)[:30]):
        with pytest.raises(AudioError) as e:
            read_wav(data)
        assert str(e.value) == FORMAT_MSG


def test_read_wav_rejects_odd_byte_data_chunk():
    # A cut-off data chunk with an odd number of bytes must give the plain format message, not a ValueError (500).
    with pytest.raises(AudioError) as e:
        read_wav(wav_bytes(1.0)[:1001])
    assert str(e.value) == FORMAT_MSG


def test_is_silent():
    from tutor.asr import is_silent

    assert is_silent(np.zeros(16000, dtype=np.float32))
    assert is_silent(np.full(16000, 0.001, dtype=np.float32))  # faint hiss
    assert not is_silent(read_wav(wav_bytes(0.5)))  # a 440 Hz tone at speech level


def test_clean_transcript_drops_lone_fillers():
    # On silence or noise the model makes up a filler ("え"); that is not a turn.
    from tutor.asr import clean_transcript

    for filler in ("え", "えー", "あ", "あー", "ん", "んー", " え。 ", "えっ"):
        assert clean_transcript(filler) == "", filler
    assert clean_transcript(" 雨が降っています ") == "雨が降っています"
    assert clean_transcript("ええ、そうです") == "ええ、そうです"
    assert clean_transcript("うん") == "うん"  # a real answer, kept
