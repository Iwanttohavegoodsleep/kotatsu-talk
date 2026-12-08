# Plan 7: Cloud LLM option (API key)

Spec (approved): `docs/specs/2026-12-08-cloud-llm-design.md`. Local Ollama stays the default and untouched.
Routing choice: the page sends the header `X-Tutor-Provider: local|cloud` on every LLM call (one fetch wrapper in `app.js`, not 5 body changes). `get_llm(request)` reads it.
Verify for every task: `uv run pytest -v && node --test web/*.test.js` (+ `browser_check.py` when `web/` changes).

## Task 1: Settings + OpenAIClient (backend only)
Tests first (`httpx.MockTransport`): `chat` and `chat_json` happy path; 401 → "key rejected, check TUTOR_CLOUD_API_KEY"; 429; 5xx; timeout; connect error; JSON-schema format rejected → falls back to "JSON only" + parse; `<think>` stripped; the key never appears in any LLMError message.
- [x] `config.py`: `cloud_base_url` (`TUTOR_CLOUD_BASE_URL`, default `https://api.openai.com/v1`), `cloud_api_key`, `cloud_model` (all env)
- [x] `llm.py`: `OpenAIClient(base_url, api_key, model, timeout_s, transport=None)` with `chat()` / `chat_json()`, same `LLMError` style
- Files: `src/tutor/config.py`, `src/tutor/llm.py`, `tests/test_llm.py`. Scope: S. Depends on: none.

## Task 2: Server routing + health
Tests first: no header = Ollama (today's behaviour, existing tests stay green); `cloud` + key set = OpenAI client; `cloud` without key/model → plain 4xx "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart."; unknown value → 400; `/api/health` adds `cloud_available` (bool, true only when key AND model are set) and `cloud_host` (host name only); key and full URL never in any response.
- [x] `app.py`: `get_llm(request)` picks the client; cache one per provider; keep the `LLMError` handler; the 5 endpoints' `Depends(get_llm)` type becomes a shared protocol/union
- Files: `src/tutor/app.py`, `tests/test_app.py` (or `test_api.py`). Scope: S. Depends on: Task 1.

## Task 3: Setup screen, notice, confirm
Tests first (node): a small pure module (e.g. `web/provider.js`) decides provider state: Cloud disabled with a hint when `cloud_available` is false; first switch to Cloud needs a confirm once per page load; a reload starts Local (nothing saved); cancel keeps Local; header value; notice text names the host and says voice stays local.
- [ ] `index.html` / `app.js` / `style.css`: Local/Cloud choice, notice line while Cloud is on, one-time confirm per page load (escape all text); the choice is NOT saved in localStorage, every load starts Local, fetch wrapper adds the header
- [ ] `browser_check.py`: switch works (header seen on a faked `/api/chat`), notice shows, "no key" hint, confirm cancel keeps Local, and the failure case (cloud 4xx shows the plain message)
- Files: `web/provider.js` + test, `web/app.js`, `web/index.html`, `web/style.css`, `experiments/browser_check.py`. Scope: M. Depends on: Task 2.

## Task 4: Docs + real-key check
- [ ] README: how to turn Cloud on (3 env vars, example for one provider), what is sent, that speed is best effort
- [ ] Developer runs one real conversation with a real key (manual, never CI); note any provider quirks in Notes
- Files: `README.md`. Scope: XS. Depends on: Task 3.

## Checkpoint: after Task 2
- [ ] All tests pass; local mode unchanged; review with the developer before the UI work
