# Cloud LLM option: use an API key instead of the local model

Date: 2026-12-08. Status: approved by the developer (decisions §3, rulings §8).
Changes: `2026-12-05-japanese-tutor-design.md` §4 (anti-goal "paid or cloud API"), §5 (constraint "open-source models only, running locally") and the "everything local" Hard rule in `AGENTS.md`.

## 1. Intent

Developer, 2026-12-08: the learner has two options for the tutor's brain: an open-source model running locally (done, Ollama), or their own API key for a cloud model. Local stays the default and keeps working with no key.

Why: not everyone has a GPU (the dev VPS has none), and a cloud model can be stronger at Japanese than a 9B local one.

## 2. The spec delta (what changes in the rules)

| Old rule | New rule |
|---|---|
| Everything must run locally; no paid or cloud API | **Default is fully local.** A cloud LLM is an opt-in the learner turns on themselves with their own key. |
| Nothing the learner says leaves the computer | **Voice never leaves the computer** (speech-to-text and text-to-speech stay local, always). In cloud mode the **text** of the conversation is sent to the provider the learner chose. Nothing is sent unless they turn it on. |
| Open-source models only | The tutor LLM may be a cloud model in opt-in cloud mode. ASR and TTS stay open-source and local. |

`AGENTS.md` Hard rules carry the same wording (changed in the PR that adds this spec).

## 3. Decisions (developer, 2026-12-08)

1. **API style:** OpenAI-style (`/v1/chat/completions`) only. It covers OpenAI, OpenRouter, Groq, Gemini's compatible endpoint and others. No Anthropic client for now.
2. **Key storage:** environment variable only. The key never goes through the page, is never written to disk by us, never logged.
3. **Switching:** a choice on the setup screen (Local / Cloud). Cloud is offered only when the server has a key AND a model configured (`cloud_available` is false if either is missing); otherwise it shows a short plain-English hint on how to set one.
4. **Privacy notice:** while cloud mode is on, the page shows a visible line: "Your conversation text is sent to <provider host>. Your voice stays on this computer."

## 4. Design

**Settings** (env, like today's `TUTOR_*`): `TUTOR_CLOUD_BASE_URL` (default `https://api.openai.com/v1`), `TUTOR_CLOUD_API_KEY` (no default; unset = cloud unavailable), `TUTOR_CLOUD_MODEL` (no default, required with a key).

**Client:** a new `OpenAIClient` in `src/tutor/llm.py` with the same two methods the server already uses, `chat()` and `chat_json()`, and the same `LLMError` with plain-English messages (bad key → "The API key was rejected. Check TUTOR_CLOUD_API_KEY."; rate limit; unreachable; timeout). Local code stays untouched.
- `chat_json` uses the API's JSON-schema response format, falling back to "reply with JSON only" plus parsing if the provider rejects it.
- Keep `<think>` stripping on output.

**Choosing a client per request:** `get_llm()` returns the Ollama or the OpenAI client from the `X-Tutor-Provider` header the page sends on every LLM call (`local` default, `cloud`; anything else is a 400). Cloud requested without a configured key → plain 4xx error saying how to set it. The key and URL are never sent to the page; `/api/health` only reports `cloud_available` and the provider host name for the notice.

**Page:** a Local/Cloud choice on the setup screen, the privacy line while cloud is on, and `provider` passed on every LLM call. Text is escaped as always.

**Timeouts:** the mood/role calls keep short timeouts and already fall back to neutral; cloud latency must not slow speech (spec ~3 s target is measured for local; cloud is best effort and the README says so).

## 5. Non-goals
- Storing keys in the UI or on disk. Several providers at once. Anthropic's own API. Cloud speech or TTS. Usage or cost tracking.

## 6. Anti-goals (failure even if it works)
- Cloud mode turns on without the learner choosing it.
- The key appears in the page, a response, a log or a test fixture.
- Voice audio leaves the computer in any mode.
- Local mode changes behaviour or gets slower.
- A cloud failure shows a stack trace instead of plain English.

## 7. Testing
- Unit tests with `httpx.MockTransport` only (no network, as always): chat, chat_json, each error (401, 429, 5xx, timeout, connect), schema fallback, key never in any error message.
- Server tests: `provider` routing, cloud without key, `/api/health` shape.
- Node tests for the setup-screen choice; `browser_check.py` gets checks for the switch, the notice, and the "no key" hint, plus the failure case.
- Real-key check: a manual, developer-run step (never in CI).

## 8. Rulings (developer, 2026-12-08)
- The first switch to Cloud in a session asks once: "OK to send your conversation text to <host>?" Cancel keeps Local. The visible notice stays while Cloud is on.
- *(Changed 2026-12-29 by `docs/decisions/0006-start-on-cloud-with-a-key.md`: with a key, the page starts on Cloud and doesn't ask.)* **The Local/Cloud choice is not remembered.** Unlike level, speed and theme, it is not saved in `localStorage`: every page load starts in Local, and the one-time confirm runs on the first switch to Cloud in that page load ("session" = one page load). This keeps Cloud from turning on by itself (anti-goal in §6).
- No Japanese quality score for cloud models (`model_check.py` is not extended).
