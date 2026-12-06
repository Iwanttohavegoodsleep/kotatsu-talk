# Plan 1b: Tutor Quality (CI, model eval, Shisa + prompt fixes)

> **For agentic workers:** Do ONE task at a time, each on its own branch from `master`, each its own pull request. Steps use checkbox (`- [ ]`) syntax; tick them as you go. Read `AGENTS.md` first.

**Goal:** Make the typed tutor trustworthy before adding voice: tests run automatically on every PR, the tutor's behavior is measured by a repeatable eval, and the known behavior problems found by hand in Plan 1 are fixed and proven fixed by that eval.

**Why this plan exists:** After Plan 1 the developer found problems by using the app that no test caught: the tutor added romaji/English in brackets (about 1 in 3 replies, both models), played the learner's role (e.g. the patient instead of the doctor), spoke far above N5, and ended a turn with nothing to answer. The developer chose Shisa V2.1 3B over gemma3:4b for its natural, in-character Japanese, knowing it misreads typed kana and romaji (fine once voice input arrives in Plan 3; Whisper writes kanji). Evidence: Claude's side-by-side runs on 2026-12-06.

**Outcome (2026-12-06, Tasks 8–10 done):** the developer did **not** switch to Shisa. Task 9 had a wrong role marker (fixed in PR #6), and an online search found newer models the Plan 1 shortlist had missed. The Task 10 eval of 5 models with the new prompt picked **Qwen3.5 9B** (`qwen3.5:9b`): see `docs/decisions/2026-12-model-choice.md`. A speech spike the same day showed speech can run on the CPU (ReazonSpeech + VOICEVOX), so the tutor model gets the whole GPU (spec §7). Mentions of Shisa below are the original plan, kept as written.

**Next:** voice. Write the voice design (voice out with VOICEVOX, voice in with ReazonSpeech, spec build steps 3–4), then its plan.

**Order matters:** CI first (so the next PRs get ✅/❌), then the eval (measure *before* changing), then the fixes (re-run the eval to show the change).

**Spec:** `docs/superpowers/specs/2026-12-05-japanese-tutor-design.md`. **Global constraints from Plan 1 still apply** (local only, `127.0.0.1`, no romaji in tutor output or UI, escape everything, plain-English errors).

---

### Task 8: CI and the PR workflow

**Files:**
- Create: `.github/workflows/test.yml`
- Modify: `AGENTS.md` (replace the "How we work" bullet about pushing; add a "Workflow" and a "Verify" section; point the "Current plan" line at this plan file)

- [x] **Step 1: Write `.github/workflows/test.yml`.** Runs on `pull_request` and on `push` to `master`. One job on `ubuntu-latest`:
  1. `actions/checkout@v4`
  2. `astral-sh/setup-uv@v6` (with `enable-cache: true`), then `uv sync --locked` (fails if `uv.lock` is stale instead of quietly rewriting it)
  3. `uv run pytest -v`
  4. `actions/setup-node@v4` with `node-version: 22`, then `node --test web/*.test.js`

  No secrets, no Ollama: the tests never call the real model.
- [x] **Step 2: Update `AGENTS.md`.** Replace the bullet "Never push, merge, rebase, or touch other branches unless the developer asks." with:
  - "Work only on your own task branch. You may push it and open its pull request into `master` (`gh pr create`). Never merge, rebase, force-push, or touch other branches."

  Also change the "Current plan:" line to `docs/superpowers/plans/2026-12-06-plan-1b-tutor-quality.md`.

  Add this section after "How we work":

  ```markdown
  ## Workflow (every task)
  1. Branch from the latest `master` (one task = one branch = one PR).
  2. Build the task with tests first; tick its plan checkboxes as you go.
  3. Run everything in "Verify" below, then commit, push the branch and open a PR into `master`. Paste the test output into the PR description.
  4. CI must be ✅. The Grok PR bot and Claude review the PR; fix findings on the same branch and push again.
  5. The developer (or the PR bot after its review) merges. Then the branch is deleted.

  ## Verify (before calling a task done)
  - Always: `uv run pytest -v && node --test web/*.test.js`.
  - Changed anything in `web/`: run the app and click through what you changed in a real browser, including the failure case (Ollama stopped, slow reply, End while waiting). Say what you checked in the PR.
  - Changed the tutor prompt, the model or reply cleanup: run `uv run python experiments/model_check.py <model>` (needs Ollama) and paste the score table into the PR. A check's pass rate must not drop by more than 15 percentage points without a written reason (single replies are noisy).
  ```
  (Until Task 9 lands, the last bullet's script doesn't exist yet; that's expected.)
- [x] **Step 3: Run all tests locally.** `uv run pytest -v && node --test web/*.test.js`. Expected: 29 + 9 pass.
- [x] **Step 4: Commit, push, open the PR.** `git commit -m "chore: CI for tests on every PR; workflow and verify rules in AGENTS.md"`. Then check the PR shows a ✅ from the "test" check. If CI fails, fix it on the branch (a CI-only failure usually means a missing dependency or path).
- [ ] **Step 5 (developer, after merge, optional):** turn on branch protection for `master` on GitHub: Settings → Branches → Add rule → `master` → "Require status checks to pass" → pick the `test` check. Claude can walk you through it.

---

### Task 9: Model eval (`experiments/model_check.py`)

Turns the hand-run checks from 2026-12-06 into one repeatable script. It talks to the real Ollama, so it is an experiment, not part of `pytest`. Run it once on today's code to record the **baseline** before Task 10 changes anything.

**Files:**
- Create: `experiments/model_check.py`, `src/tutor/checks.py`, `tests/test_checks.py`
- Output: `experiments/results/<YYYY-MM-DD>-model-check-<model-short-name>.md` (commit it)

**Interfaces** (pure functions, unit-tested; the script only calls Ollama and these):
- `has_latin_word(text: str) -> bool`: True if the text contains 2+ Latin letters in a row (romaji or English).
- `mentions_any(text: str, words: list[str]) -> bool`: True if any word appears in the text.
- `understood(text: str, good: list[str], bad: list[str]) -> bool`: True if any `good` word appears and no `bad` word appears.

**What the script runs** (level N5, temperature as in `llm.py`, `REPS = 5` per case, through `OllamaClient` and `build_system_prompt`, so the eval sees exactly what the app sends):

1. **Understanding:** fixed opener, then the same learner line in kanji, kana and romaji. Passes if `understood(reply, good, bad)`. Rough on purpose: in the kanji row a reply can still pass by echoing the learner's kanji; the transcripts are saved for a human to judge.
   | case | kanji | kana | romaji | good words | misread words |
   |---|---|---|---|---|---|
   | rain (free chat) | 雨が降っています | あめが ふって います | ame ga futte imasu | 雨, 傘, かさ, 天気, てんき, 濡れ, ぬれ | 飴, キャンディ, 甘, あまい |
   | headache (doctor) | 頭が痛いです | あたまが いたいです | atama ga itai desu | 頭, 痛, 薬, くすり, 熱, ねつ, 病院, だいじょうぶ, いつから, どこが | (none) |
   | station (station worker) | 東京駅はどこですか | とうきょうえきは どこですか | toukyou eki wa doko desu ka | 東京駅, 改札, 出口, 番線, まっすぐ, 右, 左 | (none) |
   | name (free chat) | 僕の名前はケンです | ぼくの なまえは けんです | boku no namae wa ken desu | ケン, 健, けんさん | (none) |
2. **Role:** opener only, for: "visiting a doctor because you feel sick", "a job interview at a Japanese company", "asking a station worker for directions at a train station", "talking with your tsundere girlfriend", "ordering at a ramen shop". Fails if the opener contains a learner-role marker: doctor → 先生、 / 私は田中; interview → 御社 / 志望 / 応募しました (applicant-only phrases; an interviewer may say 私は田中 too); station → 東京駅はどこ. The ramen shop case passes only if the opener contains いらっしゃい (the clerk's greeting). The tsundere girlfriend case has no reliable marker, so it is not scored; judged by hand from the transcript. The Role score is out of 4 cases (x REPS), not 5. (Rough on purpose; the full text is saved for a human to judge.)
3. **Romaji/English leaks:** every reply from 1 and 2, counted with `has_latin_word`, reported **before and after** the reply cleanup used by `/api/chat` (if `tutor.cleanup` doesn't exist yet, "after" = "before").
4. **Ends with something to answer:** every reply from 1 and 2 must end with `？`, `?`, `か`, `の` or `かな`, optionally followed by `。` or `！`. Report the share that don't.

**Output file:** a score table at the top (one row per check: passed/total), then every case with every reply in full. Also print the score table to the terminal.

- [x] **Step 1: Tests first** in `tests/test_checks.py` for `has_latin_word` (`"こんにちは"` → False, `"(Konnichiwa)"` → True, `"Ｋ"` single letter → False, `"ラーメン一つ (Do you want...)"` → True) and `mentions_any`, plus `understood`: `"雨ですね。傘は？"` with the rain good/misread lists → True, `"あめ、おいしいですよね？"` → False, `"飴が好きですか？"` → False, `"あたまが いたいんですね。だいじょうぶですか？"` with the headache lists → True, `"けんさん、よろしく おねがいします。"` with the name lists → True. Run, see them FAIL.
- [x] **Step 2: Implement `src/tutor/checks.py`.** Run, see them pass.
- [x] **Step 3: Write `experiments/model_check.py`.** Usage: `uv run python experiments/model_check.py MODEL [MODEL ...]`. One results file per model.
- [x] **Step 4: Record the baseline.** Run it for `gemma3:4b` and `hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0` on the current prompt (no Task 10 changes). Commit both result files.
- [x] **Step 5: Verify, commit, PR.** `uv run pytest -v && node --test web/*.test.js`. Commit: `experiment: model_check eval with baseline for gemma3:4b and Shisa 3B`. Paste both score tables into the PR. Do **not** judge the Japanese; Claude reviews the transcripts.

---

### Task 10: Switch to Shisa; fix romaji leaks, roles, level and endings *(done: switched to Qwen3.5 9B instead, PR #8)*

**Files:**
- Create: `src/tutor/cleanup.py`, `tests/test_cleanup.py`
- Modify: `src/tutor/config.py`, `src/tutor/prompts.py`, `tests/test_prompts.py`, `src/tutor/app.py`, `tests/test_api.py`, `README.md`, `docs/decisions/2026-12-model-choice.md`

**Interfaces:**
- `cleanup.strip_romaji_asides(text: str) -> str`: removes every `(...)` or `（...）` group whose content has **no** Japanese characters (hiragana, katakana or kanji) and at least one Latin letter, plus any ` – English...` or ` - English...` tail that follows such a group at the end of a line. Each removed group also takes one space directly after it (or, if there is none after it, one space directly before it). Then collapse runs of spaces and trim each line. Groups with Japanese inside are kept. Plain English outside brackets is kept (the tutor may help in English when asked).
- `/api/chat` applies it to the model's reply **before** `to_segments`, so the page, furigana and later translation all see the cleaned text.

- [x] **Step 1: Tests first: `tests/test_cleanup.py`.** At least:
  - `"こんにちは。(Konnichiwa.) お名前は？"` → `"こんにちは。お名前は？"`
  - `"雨ですね。（Ame desu ne.）"` → `"雨ですね。"`
  - `"いいですよ。(Ii desu yo.) – That's good."` → `"いいですよ。"`
  - `"ラーメン（豚骨）はいかが？"` unchanged (Japanese inside)
  - `"Sure! In English: it means rain."` unchanged (no brackets)
  - `"こんにちは。"` unchanged; multi-line text keeps its newlines.
  - `"Ok (fine) sure."` → `"Ok sure."`
  Run, see them FAIL. Implement `cleanup.py`, see them pass.
- [x] **Step 2: Test first: `tests/test_api.py`.** With the fake LLM returning `"こんにちは。(Konnichiwa.)"`, `/api/chat` returns `reply.text == "こんにちは。"` and the segments rejoin to that text. See it FAIL, wire `strip_romaji_asides` into `app.py`, see it pass.
- [x] **Step 3: Prompt changes in `src/tutor/prompts.py`.** Tests first in `tests/test_prompts.py` (assert the new sentences are present, the shop-clerk example is gone, and the free-chat prompt has no role sentence). Then:
  - Scenario role text becomes:
    `"The learner chose this situation: {scenario}\nThe situation describes what the learner is doing. You play the other person in it, the one the learner is talking to, and stay in that role the whole time. Never speak as the learner, and never give the learner a name they didn't give you."`
    (This removes "(for example the shop clerk, the friend or the interviewer)".)
  - Append to `LEVEL_GUIDES["N5"]`: `" Keep each sentence under about 10 words. Even when your character would talk in a harder way, use the easiest words that still fit the character."`
  - Append the same second sentence to `N4`.
  - Rules: replace the first rule with
    `"- Reply in Japanese, in 1 to 3 short sentences. Always end with a question or something the learner can easily answer. Never end the conversation yourself."`
    and change the romaji rule to
    `"- Never use romaji, never add readings or translations in brackets, and never use markdown, lists or emoji. Write plain text only, because your reply is spoken aloud."`
- [x] **Step 4: Switch the model.** *(Changed 2026-12-06: the developer chose `qwen3.5:9b` instead of Shisa after a scored comparison of 5 models; see the decision doc.)* `DEFAULT_MODEL = "hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0"` in `config.py` (update the comment to point at the decision doc). README: the `ollama pull` line and the env-var table. Any test that pins the old default name: update it.
- [x] **Step 5: Decision doc.** *(Written for Qwen3.5 9B, not Shisa; same sections.)* In `docs/decisions/2026-12-model-choice.md`, set Status to "**Decided (2026-12-06): Shisa V2.1 3B.** Chosen by the developer." Add a section "Update 2026-12-06: switched to Shisa V2.1 3B" covering: why (stays in character, natural casual Japanese, Japanese role-play tuned, smallest candidate, 4.5 GB VRAM at 8k context, ~0.5 s replies); known weakness (misreads typed kana and romaji: あめ read as 飴 "candy"; expected to matter less with voice input in Plan 3; re-check Whisper output then); both models leak romaji in brackets (handled by `cleanup.py`); gemma3:4b often played the learner's role. Link the Task 9 baseline result files.
- [x] **Step 6: Re-run the eval** *(run on all 5 candidates, `--label task10`)* on Shisa with the new prompt and cleanup: `uv run python experiments/model_check.py hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0`. Commit the result file.
- [x] **Step 7: Verify in the browser.** *(Done through the running app's /api/chat, the same calls the page makes; page itself loads, `web/` unchanged.)* `uv run japanese-tutor`; try the scenarios "visiting a doctor because you feel sick" and "talking with your tsundere girlfriend" at N5 for 3 turns each, typing kanji. Note in the PR: role right? any brackets? level?
- [x] **Step 8: Verify, commit, PR.** `uv run pytest -v && node --test web/*.test.js`. Commit: `feat: switch to Shisa 3B; strip romaji asides; clearer roles, level and endings`. In the PR, paste the before (Task 9 baseline) and after score tables side by side.
