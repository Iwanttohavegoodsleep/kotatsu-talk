# Review check: qwen3.5:9b (grammar-only)

Date: 2026-12-06 · level N5 · 3 reps × (8 + 4) conversations

### Tuning set

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/48 = 0% | ≤ 10% | PASS |
| Planted mistakes found | 9/15 = 60% | ≥ 50% | PASS |
| Misheard line handled (misheard or left alone) | 0/3 |  |  |
| No-mistake conversations with zero fixes | 6/6 |  |  |
| Reasons with romaji (after cleanup) | 0/12 | 0 |  |
| Reasons not in English | 0/12 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 4.3 / 7.5 |  |  |

### Held-out set (never used for tuning)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 1/27 = 4% | ≤ 10% | PASS |
| Planted mistakes found | 6/9 = 67% | ≥ 50% | PASS |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 3/3 |  |  |
| Reasons with romaji (after cleanup) | 0/7 | 0 |  |
| Reasons not in English | 0/7 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 7.0 / 9.0 |  |  |

## Every fix

| Rep | Conversation | Fix | Line was | Verdict |
|---|---|---|---|---|
| 1 | ramen, all correct | (no fixes) | | |
| 1 | park, particle を→に | (no fixes) | | |
| 1 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — The verb is 食べる. The past tense is たべました. You added an extra ま. | planted | found |
| 1 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say コーヒーをください. | planted | found |
| 1 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb です. The verb います is for living things like people or animals. | planted | found |
| 1 | cats, を with すき | (no fixes) | | |
| 1 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 1 | greeting, all correct | (no fixes) | | |
| 1 | pharmacy, question word with は | (no fixes) | | |
| 1 | shopping, all correct | (no fixes) | | |
| 1 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word おもしろい is an i-adjective. To make it past tense, change い to かった and add です. | planted | found |
| 1 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうかいへいきます。 — You used きょう (today) but meant 公園 (park). Also, use いきます for future plans. | planted | found |
| 2 | ramen, all correct | (no fixes) | | |
| 2 | park, particle を→に | (no fixes) | | |
| 2 | dinner, conjugation | wrong: すしをたべるました。 → すしをたべました。 — The verb たべる means 'to eat'. It should be in the past tense たべました. The form たべるました is incorrect. | planted | found |
| 2 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say コーヒーをください. | planted | found |
| 2 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb あります. People do not live in stations. Use います for people or animals. | planted | found |
| 2 | cats, を with すき | (no fixes) | | |
| 2 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 2 | greeting, all correct | (no fixes) | | |
| 2 | pharmacy, question word with は | (no fixes) | | |
| 2 | shopping, all correct | (no fixes) | | |
| 2 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word おもしろい is an i-adjective. To make it past tense, change the 'い' to 'か' and add 'です'. So it becomes おもしろかったです。 | planted | found |
| 2 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうかいしました。 — You wrote 'きょう to' (with) but meant 'きょう かい' (holidays). Also, 'へいき' is not a word. Use 'きょうかい' for holidays. | planted | found |
| 3 | ramen, all correct | (no fixes) | | |
| 3 | park, particle を→に | (no fixes) | | |
| 3 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — The verb 'たべる' (to eat) should be in past tense 'たべました'. The form 'たべるました' is incorrect. | planted | found |
| 3 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say コーヒーをください. | planted | found |
| 3 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb です. The verb います is for living things like people or animals. | planted | found |
| 3 | cats, を with すき | (no fixes) | | |
| 3 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 3 | greeting, all correct | (no fixes) | | |
| 3 | pharmacy, question word with は | wrong: あたまがいたいです。 → あたまがいたいんです。 — The particle should be が. The sentence needs to sound natural. | correct | FALSE |
| 3 | shopping, all correct | (no fixes) | | |
| 3 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word おもしろい is an i-adjective. To make it past tense, change the ending い to かった and add です. | planted | found |
| 3 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうへんこうしました。 — You used 'きょう to' (and) but meant 'きょう へんこう' (changed). Also, you said 'あした' (tomorrow) but described yesterday's action. Use 'kinou' for yesterday. | planted | found |
