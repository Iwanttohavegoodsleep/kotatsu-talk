# Voice turn timing (Plan 2, Task 4, Step 6)

**Measured:** letting go of Talk → the tutor's reply audio starts (the page's `console.info("voice turn: …")` line).
**Machine:** RTX 3050 8 GB (tutor LLM `qwen3.5:9b`, `think: false`), Ryzen 5 5600X (ReazonSpeech int8 via sherpa-onnx, VOICEVOX 0.26.2 CPU build).
**Level:** N5. **Speech model:** loaded at startup.

**How:** headless Chromium (Playwright). The page's microphone was replaced by a stream playing Japanese sentences synthesized by VOICEVOX (speaker 3), so the turns are repeatable. The page's real recorder path was used throughout: Web Audio capture at the browser rate, `downsample` to 16 kHz, `encodeWav`, `/api/transcribe`, `/api/chat`, `/api/speak`. The developer also spoke real turns through a real mic in their own browser; it heard them and the tutor answered in role (not timed).

| Turn | Said (input) | What I heard | ms |
|---|---|---|---|
| 1 | こんにちは。 | こんにちは | 1490 |
| 2 | はい、げんきです。 (space bar) | はい元気です | 1197 |
| 3 | わたしはがくせいです。 | 私は学生です | 1308 |
| 4 | きのう、ともだちとえいがをみました。 | 昨日友達と映画を見ました | 990 |
| 5 | すしがすきです。 | すしが好きです | 1237 |
| 6 | にほんごのべんきょうはたのしいです。 | 日本語の勉強は楽しいです | 1793 |
| 7 | あしたはやすみです。 | あしたはやすみです | 1163 |
| 8 | コーヒーをのみます。 | コーヒーを飲みます | 1238 |
| 9 | えきのちかくのレストランでばんごはんをたべました。 | 駅の近くのレストランで晩ごはんを食べました | 1347 |
| 10 | しゅうまつはなにをしますか。 | 週末は何をしますか | 1571 |

**Median 1273 ms, slowest 1793 ms, fastest 990 ms.** Targets (spec): median ~1.5 s, slowest under 3 s → both met.
An earlier run before the silence fix gave median 1454 ms, slowest 1914 ms.

**Caveats:** synthetic speech is cleaner than a real mic, so recognition accuracy here is a best case. The timing doesn't depend on that, because recognition takes about 0.05–0.09 s either way.
