# Plan 3: Review after the conversation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Do ONE task at a time, each on its own branch from the latest `master`, each its own pull request (AGENTS.md "Workflow"). Steps use checkbox (`- [ ]`) syntax; tick them as you go. Read `AGENTS.md` first.

**Goal:** When the learner presses End, the tutor reviews their own Japanese lines. It shows the top few fixes, labelled wrong, awkward or misheard?. The learner tries each one first, then sees the better version (▶) and a short reason. Then 3 useful phrases and "Try this scenario again".

**Architecture:** One new endpoint, `POST /api/review`. The page sends the conversation, with a `spoken` flag on each learner line. The server picks the reviewable lines and makes one structured Ollama call (JSON schema via `format`), then enforces the design's rules in code: limits, no invented lines, no romaji, no "misheard" on typed lines. The page gets a review view that reuses the recorder, `/api/transcribe`, `/api/speak` and `renderRuby`. A scored experiment (`experiments/review_check.py`) gates shipping on false corrections.

**Tech Stack:** Python 3.12, FastAPI, httpx, pydantic; Ollama `qwen3.5:9b` (`"think": false`); plain JS ES modules with `node --test`; Playwright browser check.

**Spec:** `docs/superpowers/specs/2026-12-06-review-design.md` (parent: `docs/superpowers/specs/2026-12-05-japanese-tutor-design.md`, goal 9).

## Global Constraints

- Everything local; same model and GPU budget as the conversation. `num_ctx` stays **8192**.
- No romaji in the review. UI text English; reasons English; Japanese rendered with furigana (`TutorReply` segments + `renderRuby`).
- Learner text and model English go into the page with `textContent` only; Japanese only via `renderRuby`.
- Errors are plain English and say what to do. Review timeout text: **"The review took too long. Try this scenario again, or start a new conversation."**
- **Reviewable line** = a learner line with kana or kanji (`[぀-ヿ一-鿿]`) and **no lowercase Latin letters** (`[a-zａ-ｚ]`; capitals like Tシャツ, ATM are fine). Only the **last 20** reviewable lines are reviewed, each with the tutor line just before it.
- **Fix limits:** at most **3** at N5–N4, **5** at N3–N1. **Phrases:** at most **3**.
- **Kinds:** `"wrong" | "awkward" | "misheard"`. "misheard" is only allowed on `spoken` lines and has no try step.
- ▶ uses the chosen speech speed (`#speed`).
- No grading of the learner's try, no scores, no retry of a failed review.
- Tests never call real Ollama, VOICEVOX or the recognizer.
- Run `uv run pytest -v && node --test web/*.test.js` before every commit. Page changes: `uv run python experiments/browser_check.py`, with new checks added (AGENTS.md).

## Review Focus

1. **The model's `said` differs from the learner's line only in spaces or punctuation** (「ラーメンを ください。」 vs 「ラーメンをください」). The fix must be kept, with `said` shown as the learner's original line. → `match_line` test (Task 1).
2. **The model returns two fixes for the same line, or more than the limit.** Keep the first per line and stop at the limit. → `apply_rules` tests (Task 1).
3. **A learner line containing HTML** (`<img src=x onerror=alert(1)>すし`). Shown as text, never as an element. → browser check (Task 4).
4. **The review answer arrives after the learner pressed Try again / New conversation, or Skip.** Dropped, nothing shown. → browser check (Task 4).
5. **The model returns empty or whitespace `better`/`why`, or a phrase with Latin letters.** That item is dropped, not shown blank or with romaji. → `apply_rules` tests (Task 1).

---

### Task 1: Review rules and prompt (server, pure)

**Files:**
- Create: `src/tutor/review.py`, `tests/test_review.py`
- Modify: `src/tutor/prompts.py`, `src/tutor/schemas.py`

**Interfaces:**
- Produces:
  - `schemas.ReviewMessage(Message)`: adds `spoken: bool = False`.
  - `schemas.ReviewRequest`: `level: Level`, `scenario: str` (max 500), `messages: list[ReviewMessage]` (max 400).
  - `schemas.Fix`: `kind: Literal["wrong","awkward","misheard"]`, `said: str`, `better: TutorReply`, `why: str`.
  - `schemas.Phrase`: `text: TutorReply`, `english: str`.
  - `schemas.ReviewResponse`: `fixes: list[Fix]`, `phrases: list[Phrase]`.
  - `review.MAX_LINES = 20`; `review.fix_limit(level: Level) -> int` (3 for N5/N4, else 5).
  - `review.is_reviewable(text: str) -> bool`.
  - `review.Line` (dataclass): `context: str` (tutor line before, or `""`), `text: str`, `spoken: bool`.
  - `review.select_lines(messages: list[ReviewMessage]) -> list[Line]`: the last `MAX_LINES` reviewable user lines.
  - `review.MAX_CHARS = 150`; `review.format_transcript(lines: list[Line]) -> str`: numbered lines, e.g. `1. Tutor: …\n   Learner: …`, each line cut to `MAX_CHARS`.
  - `review.REVIEW_SCHEMA: dict`: JSON schema for the raw model answer `{"fixes":[{"kind","said","better","why"}], "phrases":[{"text","english"}]}` (all strings, `kind` enum).
  - `review.match_line(said: str, lines: list[Line]) -> Line | None`: compares with spaces and punctuation (`。、！？!?.,… 　`) removed.
  - `review.apply_rules(raw: dict, lines: list[Line], level: Level) -> ReviewResponse`.
  - `prompts.build_review_prompt(level: Level, scenario: str, max_fixes: int) -> str`.

- [x] **Step 1: Tests first in `tests/test_review.py`:**
  - `fix_limit("N5") == 3`, `fix_limit("N4") == 3`, `fix_limit("N3") == 5`, `fix_limit("N1") == 5`.
  - `is_reviewable("すしがすきです") is True`; `is_reviewable("Tシャツをください") is True`; `is_reviewable("sushi ga suki")`, `is_reviewable("I like すし")`, `is_reviewable("ｏｋです")` and `is_reviewable("OK")` are all `False`.
  - `format_transcript` cuts a 400-character line to 150 characters.
  - `select_lines`: from 25 user lines (each after an assistant line), it returns the last 20, in order, each with the assistant line before it as `context` and `spoken` copied; romaji and English user lines are skipped.
  - `match_line("ラーメンをください", [Line("", "ラーメンを ください。", True)])` returns that line; `match_line("みずをください", same)` returns `None`.
  - `apply_rules` (lines `L1` spoken 「ラーメンを一つください です」 and `L2` typed 「わたしはみずがほしいです」), level N5:
    - a valid wrong fix on L1 → kept, `said` = L1's text, `better.segments` filled (`to_segments`);
    - a fix whose `said` matches no line → dropped;
    - `better` equal to `said` after normalizing → dropped;
    - "misheard" on typed L2 → dropped; "misheard" on spoken L1 → kept;
    - two fixes on L1 → only the first kept;
    - 5 valid fixes on 5 different lines at N5 → 3 kept; at N3 → 5 kept;
    - `better` with a Latin word (after `strip_romaji_asides`), `better` or `why` empty or whitespace → dropped;
    - 4 phrases → first 3 kept; a phrase whose `text` has Latin letters, or empty `english` → dropped.
  - `build_review_prompt("N5", "ramen shop", 3)` contains `"3"`, `"N5"`, `"ramen shop"` and the words `"misheard"`, `"awkward"`, `"wrong"`; with `scenario=""` it says free conversation.

  Run: `uv run pytest tests/test_review.py -v`. Expected: FAIL (module missing).
- [x] **Step 2: Implement** the schemas, `review.py` and `build_review_prompt`. The prompt (English instructions) must say:
  - review only the numbered learner lines;
  - list **only clear problems**, and leave a line out when unsure (a simple line can be correct);
  - at most `max_fixes`, most useful first;
  - `said` is copied exactly from the learner line;
  - `better` is natural Japanese at the level, with no romaji;
  - `why` is one or two short plain-English sentences for a learner at that level;
  - "misheard" is for a line that looks like a speech-recognition slip (a nonsense word close to a real one);
  - 3 short useful phrases for the scenario (everyday phrases if free conversation), each with English.

  Run: `uv run pytest tests/test_review.py -v`. Expected: PASS.
- [x] **Step 3: Verify and commit.** `uv run pytest -v && node --test web/*.test.js` green. Commit `feat: review rules and prompt`.

### Task 2: `POST /api/review` with a structured Ollama call

**Files:**
- Modify: `src/tutor/llm.py`, `src/tutor/config.py`, `src/tutor/app.py`, `tests/test_llm.py`, `tests/test_api.py`, `README.md` (env table)

**Interfaces:**
- Consumes: Task 1's schemas, `select_lines`, `format_transcript`, `REVIEW_SCHEMA`, `apply_rules`, `fix_limit`, `build_review_prompt`.
- Produces:
  - `OllamaClient.chat_json(system: str, messages: list[dict[str, str]], schema: dict, timeout_s: float) -> dict`: same body as `chat`, plus `"format": schema` and `"temperature": 0.2`. It parses `message.content` as JSON. Unreadable JSON raises `LLMError("The review couldn't be read. Try this scenario again, or start a new conversation.")`. A timeout raises `LLMError` with the Global Constraints timeout text. Connection and 404 errors behave like `chat`.
  - `Settings.review_timeout_s: float` (env `TUTOR_REVIEW_TIMEOUT`, default `120`).
  - `review.until_disconnected(work: Awaitable[T], is_disconnected: Callable[[], Awaitable[bool]], poll_s: float = 0.5) -> T | None`: runs `work`, checks `is_disconnected` every `poll_s`, and when it turns true, cancels `work` (closing the httpx request makes Ollama stop generating) and returns `None`.
  - `POST /api/review` (`ReviewRequest` → `ReviewResponse`): if `select_lines` is empty, it returns `{"fixes": [], "phrases": []}` without calling the model. Otherwise one `chat_json` call, run through `until_disconnected(…, request.is_disconnected)` (a disconnected client gets no response): system = `build_review_prompt(level, scenario, fix_limit(level))`, one user message = `format_transcript(lines)`. Then `apply_rules`.

- [x] **Step 1: Tests first:**
  - `tests/test_llm.py`: `chat_json` sends `format` = the given schema and `think: false`, and returns the parsed dict. Content `"not json"` → `LLMError` with the "couldn't be read" text. A timeout → the timeout text.
  - `tests/test_api.py` (fake Ollama via `dependency_overrides` / `MockTransport`):
    - `test_review_returns_rules_applied`: a fake raw answer with 1 valid fix, 1 invented `said` and 2 phrases → 200 with 1 fix (segments present) and 2 phrases;
    - `test_review_no_reviewable_lines_skips_model`: only romaji/English user lines → `{"fixes": [], "phrases": []}`, and the fake was never called;
    - `test_review_sends_only_last_20_lines`: 25 reviewable lines → the user message sent has lines 6–25 only;
    - `test_review_ollama_down_is_503`: plain message (same handler as chat);
    - `tests/test_review.py::test_until_disconnected_cancels_work`: a `work` that waits on a never-set event, and `is_disconnected` true on its 2nd check (`poll_s=0.01`) → returns `None` and `work` was cancelled. Plus `test_until_disconnected_returns_result` when the work finishes first.
    - `test_chat_unchanged_by_review_messages`: the existing `/api/chat` is unchanged (its messages sent to Ollama have only `role` and `content`).

  Run: `uv run pytest -v`. Expected: the new tests FAIL.
- [x] **Step 2: Implement** `chat_json`, the setting, the endpoint, and a README env row for `TUTOR_REVIEW_TIMEOUT`. Run `uv run pytest -v`. Expected: PASS.
- [x] **Step 3: Real smoke check** (needs Ollama). With the app running, `curl -s -X POST 127.0.0.1:8000/api/review -H 'Content-Type: application/json' -d '{"level":"N5","scenario":"ラーメン屋","messages":[{"role":"assistant","content":"いらっしゃいませ。ごちゅうもんは？"},{"role":"user","content":"ラーメンを一つください です","spoken":true}]}'` returns JSON with at most 3 fixes. Paste the output and the time into the PR.
  Then the **leave-early check**: start the same request with ~20 lines and kill curl after 1 s (`timeout 1 curl …`), then immediately time a normal `/api/chat` opening request. It must take about as long as a normal opening line, not wait for the abandoned review. Also check with `ollama ps` that nothing is still generating. Paste both times.
- [x] **Step 4: Verify and commit.** Full suite green. Commit `feat: /api/review with a structured Ollama call`.

### Task 3: Scored review test (gate)

**Files:**
- Create: `experiments/review_check.py`, `experiments/results/<date>-review-check[-label].md`
- Modify: `.gitignore` (allow `experiments/results/*-review-check*.md`), `src/tutor/prompts.py` (tuning only)

**Interfaces:**
- Consumes: the running logic from Tasks 1–2, called in-process: `select_lines`, `format_transcript`, `build_review_prompt`, `OllamaClient.chat_json`, `apply_rules`. It talks to the real Ollama, like `experiments/model_check.py`.
- Produces: `uv run python experiments/review_check.py [--label NAME] [--reps N] [MODEL]` (default model from settings, `--reps 3`). It writes the results file and prints the score table.

- [x] **Step 1: Write the cases** in the script: **8 short N5 conversations** (3–6 learner lines each, with tutor lines in between). Each learner line is tagged `correct`, `planted` or `misheard`.
  - Planted mistakes, at least one each: wrong particle (を/に, は/が), conjugation (たべるました), です after ください, wrong word.
  - At least 12 `correct` lines, including simple ones (はい、そうです。, すしがすきです。).
  - One `misheard` line marked `spoken`, with a nonsense word close to a real one.
  - One conversation with no mistakes.
- [x] **Step 2: Score**, per run and summed over `--reps`:
  - **false corrections** = correct lines given a wrong/awkward fix, as a fraction of correct lines;
  - **planted found** = planted lines with a *right* fix (each planted line has a pattern the fix must match); a fix that teaches something else counts as a wrong fix, not as found;
  - **misheard handled** = the misheard line labelled misheard, or not flagged at all;
  - **no-mistake conversation** = zero fixes;
  - also: romaji in any Japanese field, `why` over 200 characters, and seconds per review (median and slowest).
  - sets: tuning set (used to tune the prompt), second set (looked at when choosing the beginner rule, so not independent), held-out set (written after that rule, never used for a decision).
  - romaji in `why` is cleaned into kana by `apply_rules` (spec §5); the check counts what is left with a broader detector than the cleanup uses.
- [x] **Step 3: Run** `uv run python experiments/review_check.py --label baseline`. Targets (spec §6): **false corrections ≤ 10%**, **planted found ≥ 50%**.
- [x] **Step 4: If a target is missed,** tune only `build_review_prompt` wording (keep `--label` per try) and re-run. If the targets are still missed after 3 tries, **stop**: commit the results and report the numbers to the developer in the PR. Approach B is not built without the developer's go-ahead.
- [x] **Step 5: Commit** the script, `.gitignore` and results. Paste the final table into the PR. Commit `experiment: scored review check`.

> **Outcome:** targets missed within noise after 3 tries; the developer chose "grammar only for N5–N4" (`apply_rules` drops `awkward` there). Final (honest scoring, found = right fix): tuning 0% / 60%, second set 4% / 33%, new held-out set 0% / 56%. Task 4: an N5–N4 review never shows an Awkward fix.

### Task 4: Review view in the page

**Files:**
- Create: `web/review-logic.js`, `web/review-logic.test.js`
- Modify: `web/chat-state.js`, `web/chat-state.test.js`, `web/app.js`, `web/index.html`, `web/style.css`, `experiments/browser_check.py`, `AGENTS.md` ("Current plan" line, only if a next plan exists; otherwise leave it and say so in the PR)

**Interfaces:**
- Consumes: `POST /api/review` (Task 2), `/api/transcribe`, `/api/speak`, `renderRuby`, `createRecorder`, `isTalkKey`/`talkKeyInput`/`holdResult`, `isStale`/`currentConversation`.
- Produces:
  - `chat-state.commitTurn(state, userText, replyText, spoken = false)`: user entries become `{role: "user", content, spoken}`.
  - `review-logic.isReviewable(text) -> boolean` (same rule as the server).
  - `review-logic.hasReviewable(history) -> boolean`.
  - `review-logic.reviewRequest(history, level, scenario) -> {level, scenario, messages}`: messages carry `spoken` on user lines.
  - Page ids: `#review-view`, `#review-status` (waiting/error text), `#skip-review-btn`, `#review-body`, `#again-btn`, `#new-btn`. Per fix: `.fix` with `.fix-kind`, `.fix-said`, `.review-talk-btn`, `.show-btn`, `.fix-heard`, `.fix-better`, `.play-btn`, `.fix-why`, `.next-btn`. Phrases: `.phrase` with `.play-btn`.

- [x] **Step 1: Tests first** (`node --test`):
  - `isReviewable` matches the Task 1 cases.
  - `hasReviewable` is false for `[]` and for romaji-only history.
  - `reviewRequest` keeps the order and the `spoken` flags.
  - `commitTurn(state, "すし", "はい", true)` stores `spoken: true`; without the 4th argument, `false`.

  Run; FAIL. Implement `review-logic.js` and the `chat-state.js` change; PASS.
- [x] **Step 2: Page.**
  - **End:** take a copy of the history before `endConversation`. If `hasReviewable`, show `#review-view` with "Reviewing your conversation…", `#skip-review-btn` and the end buttons, and POST `reviewRequest(...)`. Otherwise show setup, as today. Spoken turns commit with `spoken = true`.
  - **Result:** a Wrong/Awkward fix shows its kind, "You said" (`textContent`), "Hold to talk" (button + space bar, via the same talk rules) and "Show me".
    - A try goes to `/api/transcribe` only. It's never sent to the tutor; the heard text shows in `.fix-heard`. Empty → "I didn't catch that. Hold the button and try again."
    - Then reveal `.fix-better` (`renderRuby`), ▶ and `.fix-why`, and `.next-btn` moves to the next fix.
    - A Misheard fix shows "I may have misheard this. Did you mean …?" with ▶ and Next, and no try step.
    - With 0 fixes: "Nothing to fix this time."
    - Then the phrases (▶ each, English via `textContent`).
  - **Buttons:** `#again-btn` starts a fresh conversation with the same level and scenario. `#new-btn` shows setup. Skip goes straight to the end buttons.
  - **Leaving the review aborts the `/api/review` fetch (AbortController) and stops audio and any recording.** A late review answer is dropped (a review id compared like `isStale`).
  - **Errors:** the server's plain `detail`, or "Could not reach the server. Is it running?", in `#review-status`, with the end buttons.
- [x] **Step 3: Browser checks** in `experiments/browser_check.py`, with `/api/review` faked in the page (`page.route`):
  - End with Japanese lines shows the review; End with only romaji goes to setup.
  - Try → `.fix-heard`, `.fix-better`, `.fix-why` shown, and the try was not sent to `/api/chat`.
  - Show me skips the try. Misheard has no `.review-talk-btn`. 0 fixes → "Nothing to fix this time.". Phrase ▶ plays.
  - Again → a new conversation, same scenario. New → setup.
  - Skip while waiting → end buttons, and a late answer is not shown.
  - Review 503 → its `detail` shown.
  - An HTML-looking learner line is shown as text (Review Focus 3). Leaving after Again/New drops a late answer (Review Focus 4).
  - No mic left on.

  Plus **one real (unfaked) review** after the 10 spoken turns: it returns within the timeout and shows at most 3 fixes.
  And **one real leave-early**: start a real review, press Try this scenario again after 1 s; the new opening line is spoken within 10 s, and the page aborted the review request.

  Run `uv run python experiments/browser_check.py`: all PASS, exit 0.
- [x] **Step 4: Wrap up.** Tick this plan's boxes. Update AGENTS.md "Current plan" only if a next plan exists. Full suite + browser check green; paste the browser check output into the PR. Commit `feat: review after the conversation`.
