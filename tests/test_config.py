from tutor.config import load_settings


def test_reply_timeout_outlasts_a_slow_model_load(monkeypatch):
    # Loading the local model can take over 60 s. If the app gives up first, Ollama throws
    # the half-loaded model away and the next try starts from zero.
    monkeypatch.delenv("TUTOR_LLM_TIMEOUT", raising=False)
    assert load_settings().timeout_s == 180
