# The app checks its services and starts them on request

## Why

The developer (and any new user) had to start VOICEVOX by hand, guess why Cloud was grey, and run curl commands to see what works. Rule from the developer (2026-12-16): the app handles everything; the user never checks services by hand. `uv run japanese-tutor` should be the only command; everything else is a button in the page. The app must not assume the user wants a service running: it only starts one when asked (developer, 2026-12-16).

## Scope

- In scope:
  - **On start**, the server only *checks* VOICEVOX and Ollama; it starts nothing by itself.
  - **Start buttons**: when VOICEVOX isn't answering but is installed (`TUTOR_VOICEVOX_DIR`, default `~/opt/voicevox_engine`, file `run`), the setup screen shows "Voice engine is off" with a **Start voice** button. Same for Ollama (`ollama` command exists): **Start local model**. The button calls `POST /api/services/<voice|local_llm>/start`; the server launches it bound to 127.0.0.1 (VOICEVOX on CPU) and stops it when the app exits. A service that was already running is left alone (never stopped by us).
  - **`GET /api/services`** (new; `/api/health` stays exactly as it is, a test pins it) reports each part: `voice` (`ok` / `off` / `starting` / `not_installed` / `failed`), `local_llm` (`ok` / `off` / `starting` / `no_model` / `not_installed` / `failed`). Cloud stays in `/api/health`. It never includes paths, URLs with secrets, or keys.
  - **Setup screen status**: one short line per part with a dot (ok / starting / problem), rechecked every few seconds until all are ok. A problem line says in plain English what the app couldn't do and the one thing to do (e.g. "Voice engine isn't installed. Download it once: see README → VOICEVOX."). No commands to type for things the app can do itself.
  - If the local model isn't usable but Cloud is set up, the Local line says so and suggests Cloud. It does not switch by itself (Cloud is always the learner's choice).
- Out of scope: downloading/installing VOICEVOX or Ollama, pulling the model from the page, entering a cloud key in the page (hard rule; would need a decision record).

## Non-goals

- No auto-switch to Cloud. No auto-start, ever. No restart loop: a failed start reports `failed` and the button offers one retry per press.
- No GPU use for VOICEVOX (hardware budget).

## Scenarios

### Scenario: VOICEVOX installed but not running
- Given nothing answers on the VOICEVOX URL and `<TUTOR_VOICEVOX_DIR>/run` exists,
- When the app starts,
- Then nothing is started: `/api/services` says `voice: off` and the setup screen shows **Start voice**.
- When the user presses **Start voice**,
- Then the server launches `run --host 127.0.0.1 --port <port from TUTOR_VOICEVOX_URL>`, `/api/services` says `starting` until the engine answers, then `ok`, and the button disappears.

### Scenario: VOICEVOX already running
- Given VOICEVOX already answers,
- When the app starts and later exits,
- Then it starts nothing and stops nothing; `/api/services` says `voice: ok`.

### Scenario: app exits
- Given the app started VOICEVOX (or Ollama) itself,
- When the app stops (Ctrl+C),
- Then that child process is stopped too.

### Scenario: VOICEVOX not installed
- Given nothing answers and `run` doesn't exist,
- Then `/api/services` says `voice: not_installed` and the setup screen says what to do once, in plain English; chat still works as text.

### Scenario: start fails
- Given the start command exits or never answers within 60 s,
- Then `/api/services` says `failed` and the page says the voice engine couldn't start (and where the log is: a file under `~/.cache/japanese-tutor/`).

### Scenario: Ollama running but the model is missing
- Given Ollama answers but `TUTOR_MODEL` isn't in its model list,
- Then `/api/services` says `local_llm: no_model` and the page says "The tutor model isn't downloaded yet" with the one command; if Cloud is set up, it also suggests Cloud.

### Scenario: everything fine
- Given all parts answer,
- Then the setup screen shows all dots ok and no problem lines.

### Scenario: safety
- Every child process binds to 127.0.0.1 only; health and page never show keys or full cloud URLs; tests never start real processes or call the network (fake process starter + `httpx.MockTransport`).
