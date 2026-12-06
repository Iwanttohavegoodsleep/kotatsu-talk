# Review check: qwen3.5:9b (honest-scoring)

Date: 2026-12-06 23:50 · level N5 · 3 reps × (8 + 4 + 4) conversations

### Tuning set

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/48 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 9/15 = 60% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/15 |  |  |
| Misheard line handled (misheard or left alone) | 0/3 |  |  |
| No-mistake conversations with zero fixes | 6/6 |  |  |
| Reasons with romaji (after cleanup) | 1/12 | 0 |  |
| Reasons not in English | 0/12 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 3.1 / 5.3 |  |  |

### Second set (looked at when choosing the beginner rule)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 1/27 = 4% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 3/9 = 33% | ≥ 50% | FAIL |
| Planted lines given a wrong fix | 3/9 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 3/3 |  |  |
| Reasons with romaji (after cleanup) | 1/7 | 0 |  |
| Reasons not in English | 0/7 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.0 / 7.6 |  |  |

### Held-out set (written after the rule; never used for a decision)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/21 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 5/9 = 56% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/9 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 3/3 |  |  |
| Reasons with romaji (after cleanup) | 0/5 | 0 |  |
| Reasons not in English | 0/5 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 2.3 / 6.8 |  |  |

## Every fix

| Rep | Conversation | Fix | Line was | Verdict |
|---|---|---|---|---|
| 1 | ramen, all correct | (no fixes) | | |
| 1 | park, particle を→に | (no fixes) | | |
| 1 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — The verb 'たべる' (to eat) should be in past tense 'たべました'. You added 'ました' to the dictionary form incorrectly. | planted | found |
| 1 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say コーヒーをください. | planted | found |
| 1 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb です. Use います only for people or animals. | planted | found |
| 1 | cats, を with すき | (no fixes) | | |
| 1 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real Japanese word. | misheard | misheard as mistake |
| 1 | greeting, all correct | (no fixes) | | |
| 1 | pharmacy, question word with は | wrong: じゃあ、それをください。 → じゃあ、それをお願いします。 — Please use お願いします when asking a shopkeeper. | correct | FALSE |
| 1 | shopping, all correct | (no fixes) | | |
| 1 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — Adjectives ending in i use かったです for past tense. Do not use です after them. | planted | found |
| 1 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうこへいこうます。 — You used past tense (しました) but the question is about tomorrow. Use future tense (いきます). Also, 'きょう' means today, not where you are going. | planted | WRONG FIX |
| 1 | library, place of action で | (no fixes) | | |
| 1 | bakery, all correct | (no fixes) | | |
| 1 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — The word for cold is さむく. You cannot use ない with it. Use the negative form く instead. | planted | found |
| 1 | family, counter for people | (no fixes) | | |
| 2 | ramen, all correct | (no fixes) | | |
| 2 | park, particle を→に | (no fixes) | | |
| 2 | dinner, conjugation | wrong: すしをたべるました。 → すしをたべました。 — The verb 'たべる' does not take 'ました'. Use 'たべました' directly. | planted | found |
| 2 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say コーヒーをください. | planted | found |
| 2 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb あります (aru). People do not live in stations. Use どこですか to ask for the location. | planted | found · romaji: aru |
| 2 | cats, を with すき | (no fixes) | | |
| 2 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The correct word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 2 | greeting, all correct | (no fixes) | | |
| 2 | pharmacy, question word with は | (no fixes) | | |
| 2 | shopping, all correct | (no fixes) | | |
| 2 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word おもしろい is an i-adjective. To make it past tense, change the last い to かった and add です. | planted | found |
| 2 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうこへいこうです。 — You used past tense (しました) but you are talking about tomorrow. Use future form: いきます. | planted | WRONG FIX |
| 2 | library, place of action で | (no fixes) | | |
| 2 | bakery, all correct | (no fixes) | | |
| 2 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — The word for cold is さむい. To make it negative, change い to くない. Saying じゃない is not correct here. | planted | found |
| 2 | family, counter for people | wrong: ごにんのかぞくです。でも、きょうだいはふたつです。 → ごにんのかぞくです。でも、きょうだいはふたりです。 — 「ふたつ」is for things. For people, use「ふたり」. | planted | found |
| 3 | ramen, all correct | (no fixes) | | |
| 3 | park, particle を→に | (no fixes) | | |
| 3 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — The verb 'たべる' becomes 'たべました'. You added an extra 'ま' and 'し'. | planted | found |
| 3 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say コーヒーをください. | planted | found |
| 3 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb です. People do not live in stations. Use います for people or animals. | planted | found |
| 3 | cats, を with すき | (no fixes) | | |
| 3 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 3 | greeting, all correct | (no fixes) | | |
| 3 | pharmacy, question word with は | (no fixes) | | |
| 3 | shopping, all correct | (no fixes) | | |
| 3 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word おもしろい is an i-adjective. To make it past tense, change い to かったです. | planted | found |
| 3 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうかいしました。 — You meant 'I went to Kyoto tomorrow' but used きょう (today) and へい (peace?). Use きょうかい and 行きました (went). Also, tomorrow is あした, so the tense should match. | planted | WRONG FIX · romaji: Kyoto |
| 3 | library, place of action で | (no fixes) | | |
| 3 | bakery, all correct | (no fixes) | | |
| 3 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — The word for cold is 寒い. To make it negative, add くない after the adjective. Do not use ない with adjectives. | planted | found |
| 3 | family, counter for people | wrong: ごにんのかぞくです。でも、きょうだいはふたつです。 → ごにんのかぞくです。でも、きょうだいはふたりです。 — 「ふたつ」is for things. For people, use「ふたり」. | planted | found |
