# Review after the conversation (design)

Date: 2026-12-06
Status: approved by the developer 2026-12-06.
Parent spec: `docs/superpowers/specs/2026-12-05-japanese-tutor-design.md` (build step 5 "Review"; goal 9)

## 1. Intent and why

When the learner presses **End conversation**, the tutor goes back over **the learner's own lines** in that conversation. It picks out the few that were **wrong** or **awkward**. For each one, the learner first **tries to say it better themselves** and then sees the better version and a short reason. Afterwards the learner can **try the same scenario again**.

**Why:** speaking practice only turns into learning if mistakes get noticed and fixed. During the conversation the tutor already corrects gently by saying the right form back (a "recast"). The review adds what research says recasts lack. The developer asked to "do what the studies say, the simplest effective way". The design follows these findings (sources in §9):

1. Making the learner repair the error themselves (a "prompt") worked better than only being shown the answer (Lyster & Saito 2010 meta-analysis).
2. Feedback during or after a task: no clear winner. So the review is **added to** the in-conversation recasts, not instead of them.
3. Few corrections at a time are recommended for lower-level learners (focused feedback).
4. Repeating the task after feedback improves accuracy, more than repetition alone.
5. Corrections stick long-term with spaced review days later. That needs memory across sessions, which is v4 (spec §3), not this design.
6. AI correctors overcorrect, flagging things that were fine. One tool built for this was right only about 64% of the time when it flagged errors from Japanese learners. So **trust comes first**.

**Who uses it first:** the developer, a complete beginner (N5) who copies what they hear (voice design §1). Hearing the better version spoken matters as much as reading it.

## 2. Goals, non-goals, anti-goals

**Goals**
1. **End → review.** Pressing End shows a review screen instead of going straight back to setup, if the learner said at least one **reviewable line**. Otherwise, End goes straight back to setup, as today.
   - A reviewable line is a learner line that has kana or kanji and **no lowercase Latin letters** (half- or full-width, `[a-zａ-ｚ]`). Lowercase letters mean romaji or English. Capitals stay allowed, so 「Tシャツをください」 and 「ATMはどこですか」 are reviewed.
   - Lines in English or romaji, and lines mixing them with Japanese, are not reviewed. They can't be shown without romaji, and they're not Japanese practice.
2. **A few top fixes.** At most **3 fixes at N5–N4** and **5 at N3–N1**. Each one is labelled:
   - **Wrong:** a grammar, particle, conjugation or word-choice mistake.
   - **Awkward:** understandable, but not what a Japanese speaker would say here.
   - **Misheard?:** the line looks odd most likely because speech-to-text misheard it. It's shown as "I may have misheard this", not as the learner's mistake.
3. **One fix at a time, try first.** Each fix shows the learner's line ("You said"). The learner **holds Talk and says it better**, or presses "Show me" to skip trying. Then the page reveals:
   - what was heard on their try,
   - the **better version** (with furigana, and a ▶ button to hear it spoken at the chosen speech speed, which is Slow by default at N5–N4),
   - **why**, in one or two plain English sentences.

   "Next" moves on. The app **does not grade** the try: the learner compares the two themselves.

   The "Misheard?" kind skips the try step, because there's nothing to practise. It just shows "Did you mean …?" with the version it guesses.
4. **Nothing to fix?** Then the review says so plainly ("Nothing to fix this time.").
5. **Useful phrases.** At the end, **3 short phrases** for this scenario, each with English and a ▶ button. For free chat (no scenario), 3 everyday phrases at the level.
6. **Two buttons at the end:** **Try this scenario again** (same scenario and level, a fresh conversation) and **New conversation** (back to setup).
7. **Waiting is visible.** While the review is being made, the page shows "Reviewing your conversation…" with a **Skip review** button.

**Non-goals**
- Grading the learner's try, or scores of any kind (spec anti-goal: no false-confidence grades).
- Pronunciation feedback (pitch, long vowels): v3.
- Saving mistakes across sessions or reviewing them days later: v4.
- Reviewing the tutor's lines, or English or romaji the learner typed or said.
- Retrying a failed review. The learner can always try the scenario again.
- A second "double-check" pass on each fix (approach B, §4). Added only if the scored test says it's needed (§6).

**Anti-goals (a failure even if it works)**
- **The review calls a correct line wrong.** That teaches bad Japanese, which is worse than no review. When unsure, the review leaves the line out.
- A speech-to-text mishearing is presented as the learner's mistake.
- A wall of corrections, or a lecture. Reasons are short.
- The review breaks the app. If it fails or takes too long, the learner gets a plain message and can still start a new conversation.
- Romaji anywhere in the review.

## 3. Constraints

- Everything local; the same model as the conversation (`qwen3.5:9b` through Ollama, `"think": false`). The LLM keeps the GPU; speech stays on the CPU (AGENTS.md hardware budget).
- No romaji in the review. UI text in English; reasons in English; Japanese with furigana (reuse `furigana.py` / `renderRuby`).
- Model output and learner text only go into the page escaped (`renderRuby` for Japanese, `textContent` for everything else).
- Errors are plain English and say what to do.
- Tests never call real Ollama, VOICEVOX or the recognizer.
- **What the review can see:** only the text of the conversation, meaning "What I heard" for spoken turns and the typed text for typed turns. Not the audio.
  - The speech spike showed ReazonSpeech **keeps** grammar mistakes (e.g. を for に), so those can be reviewed.
  - Pronunciation is invisible to the review, and some odd lines will really be mishearings. Hence the "Misheard?" kind.
- The page already holds the whole conversation until End (`chat-state.js` history). The server stays stateless: the page sends the conversation with the review request, as it does for `/api/chat`.
- **Context size stays at `num_ctx` 8192** (raising it costs GPU memory; AGENTS.md hardware budget). The review covers **at most the last 20 reviewable learner lines**, each with the tutor line just before it for context. A beginner's conversation is usually far shorter. Each line in the transcript sent to the model is **cut to 150 characters**, so 20 lines plus context stay well inside 8192 tokens.

## 4. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A ✅ chosen** | **One review request at End.** The model reads the whole conversation once and returns the top fixes and useful phrases as structured data. The page walks the learner through them and doesn't grade the try. | Simplest and fast: one wait of a few seconds at End. Weak spot: the model "correcting" correct lines. That's guarded by a scored test before shipping (§6). |
| B | A, plus a second "is the original really wrong?" pass per fix, dropping fixes that fail | Fewer false corrections (the research's overcorrection fix), but slower and more to build. **Kept in reserve:** added only if A's scored test misses the target. |
| C | A, plus the model grades each try ("✓ that works") | Accepts right-but-different answers, but adds a request per try and another place to wrongly mark the learner wrong. The research supports making the learner try, not grading the try. |

The developer picked **A** ("the simplest but effective way").

## 5. How it works

### 5.1 Flow
```
[End conversation]
  ├─ learner said no Japanese lines → setup screen (as today)
  └─ otherwise → review screen: "Reviewing your conversation…"  [Skip review]
        POST /api/review {level, scenario, messages}
        ├─ error / skip → plain message + [Try this scenario again] [New conversation]
        └─ fixes (0–5) + phrases (3)
              for each fix:  You said … → [Hold to talk] or [Show me] → What I heard on the try
                                         → Better (furigana, ▶) + Why → [Next]
              (Misheard?: "I may have misheard this. Did you mean …?" ▶ → [Next])
              then: Useful phrases (▶ each) → [Try this scenario again] [New conversation]
```

Rough look (builder decides the styling):
```
Review: ordering at a ramen shop                    fix 1 of 3

✗ Wrong   You said:   ラーメンを一つください です
          [ Hold to talk ]   [ Show me ]

  — after the try —
          I heard:    ラーメンを一つください
          Better:     ラーメンを一つください  ▶
          Why:        ください is already polite; です doesn't go after it.
                                                        [ Next ]
```

### 5.2 Server
- New `POST /api/review`. The request has the same fields as `/api/chat` (level, scenario, messages). Each learner message also carries **`spoken: true|false`**, so the server knows which lines came through speech-to-text. The page records this per turn; `chat-state.js` history gains the flag. It returns:
  ```
  {
    "fixes": [ { "kind": "wrong" | "awkward" | "misheard",
                 "said":   "<the learner's line, exactly as in the conversation>",
                 "better": TutorText,      // Japanese with furigana segments
                 "why":    "<plain English, 1–2 sentences>" } ],
    "phrases": [ { "text": TutorText, "english": "<English>" } ]
  }
  ```
  `TutorText` means the same furigana segments the chat reply uses, so the page renders it with the existing `renderRuby`.
- **Structured output:** Ollama's `format` (a JSON schema) makes the model return exactly this shape, and the server validates it.
- **The server enforces the rules, not just the prompt:**
  - at most 3 or 5 fixes, depending on the level;
  - each `said` must match one of the learner's lines (the server drops invented ones);
  - fixes whose `better` equals `said` are dropped;
  - a "misheard" fix on a **typed** line is dropped (a typo isn't a mishearing);
  - only reviewable lines (§2 goal 1) are sent to the model, at most the last 20;
  - no Latin letters in Japanese fields, reusing the existing romaji cleanup and checks.
  - romaji in the English `why` is turned into kana (added in Task 3, when the scored check found romaji in reasons): a quoted romaji phrase becomes kana only when it spells part of the fix ('koohii o kudasai' → 'コーヒーをください'), is a lone particle ('wa' → 'は') or a grammar ending ('masu' → 'ます'); other quoted words are never guessed into kana, since a guess can be wrong Japanese ('Kyoto' → きょと); an unquoted romaji word becomes kana when it spells part of the fix or ends like a verb (masu, desu…); a romaji reading in brackets after Japanese is removed. Kana taken from the fix keep its spelling (コーヒー, not こおひい). Common English words that happen to spell romaji ("use", "fun") are left alone.
- **Prompt:** a new review prompt in `prompts.py`:
  - review only the learner's Japanese lines;
  - list only clear problems, and leave a line out when unsure;
  - a line can be correct even if it's simple;
  - prefer the most useful fixes;
  - reasons are short, plain English for a learner at that level;
  - use "misheard" when the line looks like a recognition slip (e.g. a nonsense word close to a real one).
- **Timeout:** the review may take longer than a chat reply. It uses its own timeout setting, with a plain error ("The review took too long. Try this scenario again, or start a new conversation."). There's no retry of the review itself (non-goal).
- **Leaving stops the work, not just the display.** When the learner leaves the review (Skip, Try this scenario again, New conversation), the page aborts its `/api/review` request. The server notices the client is gone and cancels its Ollama call. Otherwise an abandoned review would keep the GPU busy for up to the timeout and stall the next conversation's opening line.

### 5.3 Page
- A review view next to the setup and chat views. End switches to it, sends the request and shows the waiting state.
- "Hold to talk" in the review reuses the recorder, `/api/transcribe` and the talk rules (space bar, mis-click, mic errors) from Plan 2. The try is **not** sent to the tutor; it's only shown as "I heard".
- ▶ buttons reuse `/api/speak` with the chosen speech speed.
- "Try this scenario again" starts a fresh conversation with the same level and scenario, which are still in the setup controls. "New conversation" shows the setup screen.
- Leaving the review (Skip or either end button) aborts the review request and stops any audio or recording. A review answer that arrives after the learner has left is dropped (reuse the `isStale` pattern).

## 6. How we know it works

**Scored test (before shipping, like `experiments/model_check.py`):** `experiments/review_check.py` runs the real model on a fixed set of short made-up N5 conversations. The set covers:
- learner lines with **planted mistakes** (particle, conjugation, です after ください, wrong word),
- **correct** lines, including simple-but-correct ones,
- a line with a **likely mishearing**,
- a conversation with **no mistakes**.

If the targets below are missed after prompt tuning, the plan **stops and reports the numbers to the developer**. Approach B is not built without their go-ahead.

It reports:
- **False corrections:** correct lines flagged wrong or awkward. **Target: at most 1 in 10 correct lines.**
- **Result (2026-12-06, developer's decision):** after 3 prompt tries the target was missed within noise (10–15%). Most false corrections were "awkward" and nearly all real catches were "wrong", so **at N5–N4 only "wrong" and "misheard" fixes are shown**; N3–N1 keep "awkward". With that rule, scored honestly (found = a *right* fix; `experiments/results/2026-12-06-2350-review-check-honest-scoring.md`): tuning set 0% false / 60% found; second set (looked at when choosing the rule) 4% / 33% (the model misreads きょうと as きょう in every rep); held-out set written after the rule 0% / 56%, no wrong fixes.
- **Planted mistakes found** (target: at least half; missing some is acceptable, inventing is not).
- Shape problems, romaji, reasons too long, and time per review.

The results file is committed, like the model-check results.

**Unit tests:** server rules (limits by level, invented `said` dropped, `better == said` dropped, romaji cleaned, bad JSON → plain error, Ollama down → plain error), using a fake Ollama.

**Browser check:** `experiments/browser_check.py` gets review checks, with `/api/review` faked in the page:
- End shows the review;
- try → "I heard" + better + why;
- "Show me" skips the try;
- Misheard? has no try step;
- nothing to fix;
- phrases ▶;
- both end buttons;
- Skip review while waiting;
- review error → plain message;
- an old review never shows after leaving;
- no mic left on.

The developer only judges whether the reasons are clear and the review feels useful.

## 7. Decided by the developer
- Follow the research, the simplest effective way: a few top fixes, try first then see the answer, then try the scenario again.
- Approach A.

## 8. Calls made in this design (not decided by the developer; correct any)
- Limits of 3 fixes at N5–N4 and 5 at N3–N1.
- Three kinds (wrong / awkward / misheard?), with misheard shown without blame and without a try step.
- "Show me" lets the learner skip trying.
- ▶ to hear the better version and each phrase.
- 3 useful phrases; everyday phrases in free chat.
- No review when the learner said no Japanese lines.
- The false-correction target of 1 in 10, and "at least half" for planted mistakes.
- Typed and spoken lines are reviewed the same way, except that only spoken lines can be "Misheard?".
- English, romaji and mixed lines are not reviewed.
- At most the last 20 reviewable lines are reviewed; `num_ctx` stays 8192.
- No retry of a failed review.
- Capitals are allowed in reviewable lines (Tシャツ, ATM); lowercase Latin means not reviewed.
- Transcript lines are cut to 150 characters.
- Leaving the review cancels the model call on the server.
- ▶ uses the chosen speech speed.
- If the scored test misses its targets, the plan stops and reports; approach B only with the developer's go-ahead.

## 9. Sources (research summary given to the developer, 2026-12-06)
- Lyster & Saito 2010, oral corrective feedback meta-analysis (SSLA): https://www.cambridge.org/core/product/4999EE1C8379B2BF026B148EAF373CA1
- Timing of corrective feedback (Language Teaching): https://www.cambridge.org/core/journals/language-teaching/article/timing-of-corrective-feedback-in-second-language-learning/0E8856852D0183E9DD91EDB4C249E245
- Immediate vs delayed feedback, systematic review (Frontiers 2023): https://www.frontiersin.org/articles/10.3389/fpsyg.2023.1026174
- Focused vs unfocused feedback (Cambridge Handbook): https://cambridge.org/core/books/cambridge-handbook-of-corrective-feedback-in-second-language-learning-and-teaching/focused-versus-unfocused-corrective-feedback/9EF2F30F7D7CD42E9FFB8542598BEE77
- Task repetition with delayed feedback (UCL): https://discovery.ucl.ac.uk/10128571/1/LTR2021.pdf
- Spaced practice in L2 learning (Kim & Webb 2022 / Western Ontario thesis): https://ir.lib.uwo.ca/etd/8600/
- Grammar-correction accuracy for Japanese learners (LREC-COLING 2024): https://aclanthology.org/2024.lrec-main.146.pdf
- Overcorrection by AI correctors (arXiv 2402.15930): https://arxiv.org/pdf/2402.15930

## 10. Left to the builder
- Exact prompt wording and the scored test's conversations (within §6).
- Layout and styling of the review view.
- The review timeout value.
- How the server matches `said` to the learner's lines (exact match vs ignoring spaces and punctuation).
- Whether `spoken` is a new field on `Message` or a review-only message type.
- Splitting the work into plan tasks.
