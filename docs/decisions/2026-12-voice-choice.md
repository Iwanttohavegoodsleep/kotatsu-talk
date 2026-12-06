# Decision: default VOICEVOX voice

Date: 2026-12-06
Status: **Decided (2026-12-06): 四国めたん (Shikoku Metan), speaker ID 2 (ノーマル style).** Credit text: `VOICEVOX:四国めたん`

## What was searched (2026-12-06)

- Official VOICEVOX software terms: https://voicevox.hiroshiba.jp/term/ — usable for commercial and non-commercial purposes; audio created with it must follow each voice library's (character's) own terms; a credit showing VOICEVOX was used is required.
- Official character pages: https://voicevox.hiroshiba.jp/product/shikoku_metan/ , https://voicevox.hiroshiba.jp/product/aoyama_ryusei/ , https://voicevox.hiroshiba.jp/product/zundamon/
- Official character voice terms (東北ずん子・ずんだもんプロジェクト, covering 四国めたん): https://zunko.jp/con_ongen_kiyaku.html
- VOICEVOX wiki character pages (青山龍星): https://wikiwiki.jp/voicevox/青山龍星
- Secondary guides cross-checking credit format and per-character conditions (tsukurulog.com, aiteller.jp).

## Candidates

| Character | Speaker ID | Terms for a free, public, open-source app with a credit line |
|---|---|---|
| 青山龍星 (Aoyama Ryuusei) | 13 | **Needs prior confirmation (事前確認)** for use by companies/sole proprietors or sponsor-related projects (VOICEVOX wiki, his terms page). Risky as a default for a public app. |
| ずんだもん (Zundamon) | 3 | Allowed commercial + non-commercial with credit `VOICEVOX:ずんだもん` (zunko.jp terms). Voice is high-pitched and characterful — less ideal for a beginner copying pronunciation. |
| **四国めたん (Shikoku Metan)** | **2** | Allowed commercial + non-commercial with credit `VOICEVOX:四国めたん` (zunko.jp terms, no prior confirmation). Official site describes her voice as 「はっきりした芯のある声」 — a clear, firm voice. |

## Chosen: 四国めたん, speaker 2 (ノーマル)

Why:
- **Terms:** her official voice terms allow free use in commercial and non-commercial works, including apps, as long as the credit `VOICEVOX:四国めたん` is shown where a user would find it (app intro screen / footer + README Credits). No prior confirmation needed — unlike 青山龍星.
- **Voice:** clear and firm ("はっきりした芯のある声"), good for a complete beginner who copies what they hear. Calmer than ずんだもん.
- The speech spike used 青山龍星 for its listen-and-repeat prompts, but its terms make it a poor default; 四国めたん is the safe, clear choice. `TUTOR_VOICE` can switch to any other speaker ID later.

## Credit and engine notes

- Credit shown in the app footer and README "Credits": `VOICEVOX:四国めたん`
- VOICEVOX ENGINE itself is LGPL-3.0 (dual-licensed); we do not ship it — the learner downloads the CPU build and runs it locally at `http://127.0.0.1:50021`; we only call its HTTP API.
