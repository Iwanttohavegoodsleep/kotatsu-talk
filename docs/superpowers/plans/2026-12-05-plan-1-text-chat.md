# Plan 1: Model Test + Text Chat Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local web page where the learner picks a JLPT level, types a scenario, and holds a *typed* conversation with an in-character Japanese tutor running on Ollama, with furigana on the tutor's replies and a per-reply "show English" toggle. This covers spec build-order steps 1 (model test) and 2 (text chat).

**Architecture:** A Python FastAPI server on `127.0.0.1` serves a plain-JS page (no build step) and three JSON endpoints. The server is stateless: the browser keeps the conversation history and sends it with each request, since v1 saves no history. The server builds the tutor's system prompt, calls Ollama's HTTP API, and splits each reply into furigana segments with fugashi + unidic-lite.

**Tech Stack:** Python 3.12 (pinned with `uv`), FastAPI, uvicorn, httpx, pydantic v2, fugashi + unidic-lite, pytest + pytest-asyncio; plain HTML/CSS/ES-module JS; Node 22's built-in `node --test` for the one pure JS module.

**Spec:** `docs/superpowers/specs/2026-12-05-japanese-tutor-design.md`

**Later plans (written when we get there, one per build step):** Plan 2 voice out (VOICEVOX), Plan 3 voice in (Whisper + hold-to-talk), Plan 4 review screen, Plan 5 avatar + lip sync, Plan 6 setup script.

## Global Constraints

- Everything runs locally. No paid or cloud APIs. Nothing the learner says leaves the computer. The server binds to `127.0.0.1` only, never `0.0.0.0`.
- Open-source models only, via Ollama at `http://127.0.0.1:11434` by default.
- Linux only.
- Python is pinned to 3.12 with `uv python pin 3.12`, because ML libraries in later plans (Whisper/ctranslate2) may not support 3.14 yet. All commands run through `uv run`.
- App interface text (buttons, labels, errors) is in English. Tutor replies are in Japanese at the chosen level.
- Levels are exactly `N5`, `N4`, `N3`, `N2`, `N1`.
- No romaji anywhere in tutor output or the UI.
- Only settings are remembered between sessions (here: the level, in `localStorage`). No conversation history is saved.
- Never put model output or user text into the page as HTML without escaping it.
- **Teaching:** the developer is learning to code with AI. After each task, append a short lesson about what the task taught to `~/coding-with-ai-lessons.md` (format: rule, how/prompt, "at a job" equivalent) and update its roadmap table.

## Review Focus

1. **Ollama not running, or the model not pulled.** The learner expects a plain English message saying what to run, not a stack trace or a blank page. Pinned in Task 4 (`test_connect_error_message`, `test_missing_model_message`) and Task 6 (`test_chat_llm_error_returns_503`).
2. **A reasoning model emits a `<think>…</think>` block.** The learner should never see it. Pinned in Task 4 (`test_strips_think_block`).
3. **A reply containing `<`, `&`, quotes or a `<script>` tag.** It must show as text, not run as HTML. Pinned in Task 7 (`escapes html in text and reading`).
4. **A reply mixing Japanese with English, spaces, digits, newlines or emoji** (for example, when the learner asks for English). Furigana must not drop or reorder any character. Pinned in Task 5 (`test_segments_rejoin_to_input`).
5. **A long conversation, or a huge pasted scenario.** The request must not fail or overflow the model's context. The server caps the scenario at 500 characters and sends only the last 40 messages. Pinned in Task 6 (`test_scenario_too_long_rejected`, `test_history_trimmed_to_last_40`).

---

### Task 1: Project skeleton with health check

**Files:**
- Create: `pyproject.toml`, `.python-version` (via `uv python pin`), `.gitignore`
- Create: `src/tutor/__init__.py`, `src/tutor/app.py`
- Create: `web/index.html` (placeholder: `<h1>Japanese Tutor</h1>`)
- Test: `tests/test_app.py`

**Interfaces:**
- Produces: `tutor.app.app` (FastAPI instance); `tutor.app.main()` runs uvicorn on `127.0.0.1:8000`; console script `japanese-tutor = "tutor.app:main"`; `GET /api/health` → `{"status": "ok"}`; `web/` served at `/` (`StaticFiles(directory=..., html=True)`, mounted **after** the API routes).

- [x] **Step 1: Create the project**

```bash
uv init --package --name tutor --python 3.12 .   # if it creates src/tutor already, keep it
uv python pin 3.12
uv add fastapi "uvicorn[standard]" httpx pydantic
uv add --dev pytest pytest-asyncio
```
In `pyproject.toml` set `[tool.pytest.ini_options] asyncio_mode = "auto"`, `testpaths = ["tests"]`, and the console script above. `.gitignore`: `.venv/`, `__pycache__/`, `.pytest_cache/`, `experiments/results/`.

- [x] **Step 2: Write the failing tests** in `tests/test_app.py`

```python
from fastapi.testclient import TestClient
from tutor.app import app

client = TestClient(app)

def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_index_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "Japanese Tutor" in r.text
```

- [x] **Step 3: Run and see them fail.** Run: `uv run pytest tests/test_app.py -v`. Expected: FAIL (import error or 404).

- [x] **Step 4: Implement `app`, `GET /api/health`, the static mount and `main()` in `src/tutor/app.py`.** Find the `web/` directory relative to the repo root: `Path(__file__).resolve().parents[2] / "web"`.

- [x] **Step 5: Run the tests.** `uv run pytest -v`. Expected: 2 passed. Also run `uv run japanese-tutor` and open http://127.0.0.1:8000. You should see the heading. Stop the server.

- [x] **Step 6: Commit.** `git add -A && git commit -m "chore: project skeleton with health check"`

---

### Task 2: Tutor prompt builder

**Files:**
- Create: `src/tutor/prompts.py`
- Test: `tests/test_prompts.py`

**Interfaces:**
- Produces:
  - `Level = Literal["N5", "N4", "N3", "N2", "N1"]`
  - `LEVEL_GUIDES: dict[str, str]`: one English sentence per level describing the vocabulary/grammar to use (N5: hiragana-heavy, very short sentences, です/ます, basic vocab; … N1: natural native speech).
  - `build_system_prompt(level: Level, scenario: str) -> str`
  - `OPENING_CUE: str`: the user message that always starts the LLM's message list (Task 6), so the tutor opens the conversation and chat templates that require a user message first still work.
  - `TRANSLATE_SYSTEM_PROMPT: str`: "Translate the user's Japanese text into natural English. Output only the translation."

The system prompt must tell the model to:
- play the character the scenario implies, and stay in character; with an empty scenario, be a friendly conversation partner (free chat);
- speak Japanese at `LEVEL_GUIDES[level]`;
- keep each reply short (1–3 sentences) and end with something the learner can respond to;
- switch to English when the learner asks or is clearly stuck, then return to Japanese;
- correct mistakes only by naturally repeating the correct form (recasting), never by explaining grammar mid-conversation;
- never use romaji, markdown or emoji (plain text, because it is spoken aloud in Plan 2).

- [x] **Step 1: Write the failing tests**

```python
from tutor.prompts import build_system_prompt, LEVEL_GUIDES, OPENING_CUE, TRANSLATE_SYSTEM_PROMPT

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
```

- [x] **Step 2: Run them and see them fail.** `uv run pytest tests/test_prompts.py -v`. Expected: FAIL (ImportError).
- [x] **Step 3: Implement `src/tutor/prompts.py`** to the interface above.
- [x] **Step 4: Run them and see them pass.** `uv run pytest -v`. Expected: all pass.
- [x] **Step 5: Commit.** `git add src/tutor/prompts.py tests/test_prompts.py && git commit -m "feat: tutor system prompt builder"`

---

### Task 3: Model test (throwaway experiment, spec build step 1)

This experiment is meant to be thrown away, so it has no unit tests. It is finished when a human has read the results and chosen the model.

**Files:**
- Create: `experiments/model_test.py`
- Create: `docs/decisions/2026-12-model-choice.md`
- Output (git-ignored): `experiments/results/<timestamp>.md`

**Interfaces:**
- Consumes: `build_system_prompt`, `OPENING_CUE` from Task 2.
- Produces: the chosen Standard-tier model name, recorded in the decision doc. Task 4 uses it as `DEFAULT_MODEL`.

- [x] **Step 1: Pull the candidates** (each must leave about 2 GB of the 8 GB VRAM free for Whisper in Plan 3):

```bash
ollama pull qwen3:8b && ollama pull gemma3:4b && ollama pull qwen2.5:7b
```
If newer Japanese-capable models of 4–8B exist on ollama.com by the time this runs, a third candidate may be swapped in. Note the swap in the decision doc.

- [x] **Step 2: Write `experiments/model_test.py`**: `uv run python experiments/model_test.py MODEL [MODEL ...]`. For each model and each case, POST to `/api/chat` with `stream: true`. Record time to first token and total time. Then GET `/api/ps` and record that model's `size_vram`. Write one Markdown file with a table (model, case, TTFT s, total s, VRAM GB) followed by every reply in full. Strip `<think>…</think>` before printing. Cases (system prompt from `build_system_prompt`; messages = `OPENING_CUE` + the turns shown):
  1. N5, "ordering at a ramen shop": opening only
  2. N5, same: learner says `ラーメンをください。みず　も　ほしいです。`
  3. N4, "visiting a friend's house": learner makes a particle mistake: `ともだちの家を行きました。`, so we can see whether it recasts (に) without lecturing
  4. N3, free chat: learner says `Sorry, what does that mean in English?`
  5. N2, "job interview": learner gives a long answer in casual form, to check that it stays in character

  Run each model once to warm it up before timing.

- [x] **Step 3: Run it.** `uv run python experiments/model_test.py qwen3:8b gemma3:4b qwen2.5:7b`. Expected: a results file path is printed, and the table has 15 rows.

- [x] **Step 4: HUMAN DECISION.** Show the developer the table and the replies. Ask them to judge: natural Japanese? right level? stays in character? recasts instead of lecturing? speed? Do **not** pick for them. Write their choice and reasons into `docs/decisions/2026-12-model-choice.md` (models tested, numbers, chosen model, why).

- [x] **Step 5: Commit.** `git add experiments/model_test.py docs/decisions/ && git commit -m "experiment: compare local LLMs for tutoring; choose Standard model"`

---

### Task 4: Settings and Ollama client

**Files:**
- Create: `src/tutor/config.py`, `src/tutor/llm.py`
- Test: `tests/test_llm.py`

**Interfaces:**
- Produces:
  - `config.Settings` (frozen dataclass): `ollama_url: str`, `model: str`, `timeout_s: float`
  - `config.load_settings() -> Settings` reads env vars `TUTOR_OLLAMA_URL` (default `http://127.0.0.1:11434`), `TUTOR_MODEL` (default `DEFAULT_MODEL` = the Task 3 choice), `TUTOR_LLM_TIMEOUT` (default `60`)
  - `llm.LLMError(Exception)`: its `str()` is a message safe to show the learner
  - `llm.OllamaClient(base_url: str, model: str, timeout_s: float, transport: httpx.AsyncBaseTransport | None = None)`
  - `async OllamaClient.chat(system: str, messages: list[dict[str, str]]) -> str` sends `POST {base_url}/api/chat` with `{"model", "messages": [{"role":"system","content":system}, *messages], "stream": false, "options": {"temperature": 0.7, "num_ctx": 8192}}` and returns `message.content` with any `<think>…</think>` block removed and outer whitespace stripped.

- [x] **Step 1: Write the failing tests.** Use `httpx.MockTransport` and no real Ollama:

```python
import httpx, pytest, json
from tutor.llm import OllamaClient, LLMError

def client_with(handler):
    return OllamaClient("http://ollama", "m:1", 5, transport=httpx.MockTransport(handler))

async def test_sends_system_and_messages():
    seen = {}
    def h(req):
        seen.update(json.loads(req.content))
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "こんにちは"}})
    out = await client_with(h).chat("SYS", [{"role": "user", "content": "hi"}])
    assert out == "こんにちは"
    assert seen["model"] == "m:1" and seen["stream"] is False
    assert seen["messages"][0] == {"role": "system", "content": "SYS"}
    assert seen["messages"][1] == {"role": "user", "content": "hi"}

async def test_strips_think_block():
    h = lambda req: httpx.Response(200, json={"message": {"content": "<think>\nhmm\n</think>\n\nはい。"}})
    assert await client_with(h).chat("S", []) == "はい。"

async def test_connect_error_message():
    def h(req): raise httpx.ConnectError("refused")
    with pytest.raises(LLMError, match="ollama serve"):
        await client_with(h).chat("S", [])

async def test_missing_model_message():
    h = lambda req: httpx.Response(404, json={"error": "model 'm:1' not found"})
    with pytest.raises(LLMError, match="ollama pull m:1"):
        await client_with(h).chat("S", [])

async def test_timeout_message():
    def h(req): raise httpx.ReadTimeout("slow")
    with pytest.raises(LLMError, match="took too long"):
        await client_with(h).chat("S", [])
```

- [x] **Step 2: Run them and see them fail.** `uv run pytest tests/test_llm.py -v`. Expected: FAIL (ImportError).
- [x] **Step 3: Implement `config.py` and `llm.py`.** Error messages: connect error → `"Can't reach Ollama at {url}. Start it with: ollama serve"`; 404 → `"Model '{model}' isn't installed. Run: ollama pull {model}"`; timeout → `"The tutor took too long to answer (over {t:.0f}s)."`; any other non-200 → `"Ollama error: {body.error or status}"`. Remove think blocks with `re.sub(r"<think>.*?</think>", "", text, flags=re.S)`.
- [x] **Step 4: Run them and see them pass.** `uv run pytest -v`. Expected: all pass.
- [x] **Step 5: Commit.** `git add src/tutor/config.py src/tutor/llm.py tests/test_llm.py && git commit -m "feat: Ollama client with learner-friendly errors"`

---

### Task 5: Furigana segments

**Files:**
- Create: `src/tutor/furigana.py`
- Test: `tests/test_furigana.py`

**Interfaces:**
- Produces:
  - `Segment` (pydantic `BaseModel`): `text: str`, `reading: str | None` (hiragana; `None` when no furigana is needed)
  - `to_segments(text: str) -> list[Segment]`. Joining every `segment.text` must give back `text` exactly. Adjacent segments with no reading are merged into one.

- [x] **Step 1: Add the dependencies.** `uv add fugashi unidic-lite`

- [x] **Step 2: Write the failing tests**

```python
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
```

- [x] **Step 3: Run them and see them fail.** `uv run pytest tests/test_furigana.py -v`. Expected: FAIL (ImportError).

- [x] **Step 4: Implement `to_segments`.** Use one module-level `fugashi.Tagger()`. For each token, first emit `word.white_space` as a plain segment, so spaces are never lost. If the surface has no kanji (`[一-鿿々]`), or `word.feature.kana` is empty or `*`, emit it plain. Otherwise convert the kana to hiragana (katakana code point − 0x60) and strip okurigana:

```python
# s = surface, r = hiragana reading
pre = 0
while pre < len(s) and pre < len(r) and is_kana(s[pre]) and hira(s[pre]) == r[pre]: pre += 1
suf = 0
while suf < len(s)-pre and suf < len(r)-pre and is_kana(s[-1-suf]) and hira(s[-1-suf]) == r[-1-suf]: suf += 1
# emit s[:pre] plain, s[pre:len(s)-suf] with reading r[pre:len(r)-suf], s[len(s)-suf:] plain (skip empties)
```
After the loop, append anything left over in `text` that the tokens didn't cover, as a plain segment (this guards the rejoin rule). Finally, merge adjacent plain segments.

- [x] **Step 5: Run them and see them pass.** `uv run pytest -v`. Expected: all pass. If `test_segments_rejoin_to_input` fails on the newline or full-width-space case, the tokenizer is putting that character in neither the surface nor `white_space`. Fix it by walking along `text` with a cursor and emitting any gap before each token's surface as plain, instead of trusting `white_space`.

- [x] **Step 6: Commit.** `git add pyproject.toml uv.lock src/tutor/furigana.py tests/test_furigana.py && git commit -m "feat: furigana segments with okurigana stripping"`

---

### Task 6: Chat and translate API

**Files:**
- Create: `src/tutor/schemas.py`
- Modify: `src/tutor/app.py`
- Test: `tests/test_api.py`

**Interfaces:**
- Consumes: `build_system_prompt`, `OPENING_CUE`, `TRANSLATE_SYSTEM_PROMPT`, `Level` (Task 2); `load_settings`, `OllamaClient`, `LLMError` (Task 4); `to_segments`, `Segment` (Task 5).
- Produces (the frontend in Task 7 relies on these exactly):
  - `POST /api/chat`. Request `ChatRequest{level: Level, scenario: str (max_length 500, default ""), messages: list[Message] (max_length 400)}`, where `Message{role: Literal["user","assistant"], content: str (strip whitespace, min_length 1, max_length 2000)}`. Response `ChatResponse{reply: TutorReply{text: str, segments: list[Segment]}}`.
  - `POST /api/translate`. Request `{text: str (min 1, max 4000)}`. Response `{english: str}`.
  - On `LLMError`: status 503, body `{"detail": str(err)}`.
  - `app.get_llm()`: a FastAPI dependency that returns a cached `OllamaClient` built from `load_settings()`. Tests override it.
- LLM call for chat: `chat(build_system_prompt(level, scenario), [{"role":"user","content":OPENING_CUE}, *last_40_messages])`. For translate: `chat(TRANSLATE_SYSTEM_PROMPT, [{"role":"user","content":text}])`.

- [x] **Step 1: Write the failing tests** using `app.dependency_overrides[get_llm] = lambda: fake`:

```python
from fastapi.testclient import TestClient
from tutor.app import app, get_llm
from tutor.llm import LLMError
from tutor.prompts import OPENING_CUE

class FakeLLM:
    def __init__(self, reply="いらっしゃいませ！", error=None):
        self.reply, self.error, self.calls = reply, error, []
    async def chat(self, system, messages):
        self.calls.append((system, messages))
        if self.error: raise self.error
        return self.reply

def make(fake):
    app.dependency_overrides[get_llm] = lambda: fake
    return TestClient(app)

def test_chat_opening():
    fake = FakeLLM()
    r = make(fake).post("/api/chat", json={"level": "N5", "scenario": "ramen", "messages": []})
    assert r.status_code == 200
    assert r.json()["reply"]["text"] == "いらっしゃいませ！"
    assert isinstance(r.json()["reply"]["segments"], list)
    system, msgs = fake.calls[0]
    assert "ramen" in system and "N5" in system
    assert msgs == [{"role": "user", "content": OPENING_CUE}]

def test_history_trimmed_to_last_40():
    fake = FakeLLM()
    hist = [{"role": "user" if i % 2 else "assistant", "content": f"m{i}"} for i in range(50)]
    make(fake).post("/api/chat", json={"level": "N4", "scenario": "", "messages": hist})
    sent = fake.calls[0][1]
    assert sent[0]["content"] == OPENING_CUE and len(sent) == 41 and sent[-1]["content"] == "m49"

def test_bad_level_rejected():
    assert make(FakeLLM()).post("/api/chat", json={"level": "N6", "messages": []}).status_code == 422

def test_scenario_too_long_rejected():
    r = make(FakeLLM()).post("/api/chat", json={"level": "N5", "scenario": "x" * 501, "messages": []})
    assert r.status_code == 422

def test_blank_message_rejected():
    r = make(FakeLLM()).post("/api/chat", json={"level": "N5", "messages": [{"role": "user", "content": "   "}]})
    assert r.status_code == 422

def test_chat_llm_error_returns_503():
    r = make(FakeLLM(error=LLMError("Start it with: ollama serve"))).post(
        "/api/chat", json={"level": "N5", "messages": []})
    assert r.status_code == 503 and "ollama serve" in r.json()["detail"]

def test_translate():
    fake = FakeLLM(reply="Welcome!")
    r = make(fake).post("/api/translate", json={"text": "いらっしゃいませ！"})
    assert r.json() == {"english": "Welcome!"}
```
Add an autouse fixture that clears `app.dependency_overrides` after each test.

- [x] **Step 2: Run them and see them fail.** `uv run pytest tests/test_api.py -v`. Expected: FAIL (404 / ImportError).
- [x] **Step 3: Implement `schemas.py` and the two routes, `get_llm` and an `LLMError` → 503 exception handler in `app.py`.** The routes must be registered before the static mount.
- [x] **Step 4: Run them and see them pass.** `uv run pytest -v`. Expected: all pass.
- [x] **Step 5: Try it against the real Ollama.** Run `uv run japanese-tutor`, then in another terminal: `curl -s localhost:8000/api/chat -H 'content-type: application/json' -d '{"level":"N5","scenario":"ordering ramen","messages":[]}'`. Expected: JSON with an in-character Japanese greeting and its segments. Stop Ollama (`systemctl stop ollama` or quit it) and repeat. Expected: 503 with the "ollama serve" message. Restart Ollama.
- [x] **Step 6: Commit.** `git add src/tutor tests/test_api.py && git commit -m "feat: chat and translate endpoints"`

---

### Task 7: Chat page

**Files:**
- Create: `web/ruby.js`, `web/ruby.test.js`, `web/app.js`, `web/style.css`
- Modify: `web/index.html` (replaces the placeholder; keep the text "Japanese Tutor" so `test_index_served` still passes)
- Modify: `README.md` (create it if missing)

**Interfaces:**
- Consumes: `POST /api/chat`, `POST /api/translate` and their shapes from Task 6.
- Produces: `ruby.js` exports `escapeHtml(s: string): string` and `renderRuby(segments: {text: string, reading: string|null}[]): string`. A segment with a reading becomes `<ruby>TEXT<rt>READING</rt></ruby>`. A segment without one becomes its escaped text. Newlines become `<br>`.

Page behavior (layout and styling are up to the implementer, but keep it simple and readable):
- **Setup view:** level `<select>` N5–N1 (default N5, remembered in `localStorage["tutor.level"]`), a scenario `<textarea maxlength="500">` with the placeholder "e.g. ordering at a ramen shop (leave empty for free chat)", and a **Start** button. Start switches to the chat view and requests the tutor's opening line (`messages: []`).
- **Chat view:** a message list, a text input with a **Send** button (Enter also sends; empty or whitespace-only input is ignored), and an **End conversation** button. For now, End returns to the setup view and clears the history; the review screen comes in Plan 4.
- Learner turns appear under the label "What I heard". (In this plan they are typed. Plan 3 fills them from speech.)
- Each tutor turn is rendered with `renderRuby(reply.segments)` and has a **Show English** button. The first click calls `/api/translate` and shows the result under the reply (rendered with `textContent`). Later clicks toggle it.
- While waiting for a reply: disable Send and show a "…" tutor bubble. On a non-200 response, show `detail` as an error line in the chat and keep the history unchanged, so the learner can retry.
- History lives in a JS array of `{role, content}`. It is sent in full with each request; the server trims it.

- [x] **Step 1: Write the failing test** `web/ruby.test.js`:

```js
import { test } from "node:test";
import assert from "node:assert/strict";
import { renderRuby, escapeHtml } from "./ruby.js";

test("ruby for readings, plain text otherwise", () => {
  assert.equal(renderRuby([{ text: "食", reading: "た" }, { text: "べる", reading: null }]),
               "<ruby>食<rt>た</rt></ruby>べる");
});
test("escapes html in text and reading", () => {
  assert.equal(renderRuby([{ text: "<script>&\"'", reading: null }]),
               "&lt;script&gt;&amp;&quot;&#39;");
  assert.equal(renderRuby([{ text: "<b>", reading: "<i>" }]),
               "<ruby>&lt;b&gt;<rt>&lt;i&gt;</rt></ruby>");
});
test("newlines become <br>", () => {
  assert.equal(renderRuby([{ text: "あ\nい", reading: null }]), "あ<br>い");
});
test("escapeHtml", () => assert.equal(escapeHtml("a<b"), "a&lt;b"));
```

- [x] **Step 2: Run it and see it fail.** `node --test web/*.test.js`. Expected: FAIL (cannot find module).
- [x] **Step 3: Implement `web/ruby.js`.** Escape first, then replace `\n` with `<br>`.
- [x] **Step 4: Run it and see it pass.** `node --test web/*.test.js`. Expected: 4 passing.
- [x] **Step 5: Build `index.html`, `app.js` and `style.css`** to the behavior above. `index.html` loads `app.js` with `<script type="module">`. Every learner text and error goes in with `textContent`. Tutor text goes in only through `renderRuby`.
- [x] **Step 6: Check it by hand in the browser** (`uv run japanese-tutor`, open http://127.0.0.1:8000):
  1. Choose N4, scenario "visiting a friend's house", click Start. The tutor greets you in character with furigana over the kanji.
  2. Type `ともだちの家を行きました`. The reply recasts naturally (に) with no grammar lecture.
  3. Type `What does that mean?`. The tutor answers in English.
  4. Click Show English on a reply. The translation appears. Click it again and the translation hides.
  5. Click End conversation, then reload. The level is still N4.
  6. Stop Ollama and send a message. A readable error appears and the page still works after Ollama is restarted.
  7. Ask the tutor to reply with `<b>hi</b>`. It shows as literal text, not bold.
- [x] **Step 7: Write `README.md`.** One paragraph on what the app is; requirements (Linux, Ollama, uv, Node 22 for tests only); `ollama pull <DEFAULT_MODEL>`; `uv sync`; `uv run japanese-tutor`; running tests (`uv run pytest`, `node --test web/*.test.js`); the env vars from Task 4. Add a "Credits" heading with a note that VOICEVOX voice and avatar credits will be listed there (Plans 2 and 5).
- [x] **Step 8: Run all tests.** `uv run pytest -v && node --test web/*.test.js`. Expected: all pass.
- [x] **Step 9: Commit.** `git add web README.md && git commit -m "feat: text chat page with furigana and English toggle"`
