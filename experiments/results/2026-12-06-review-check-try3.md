# Review check: qwen3.5:9b (try3)

Date: 2026-12-06 · level N5 · 3 reps × (8 + 4) conversations

### Tuning set

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 5/48 = 10% | ≤ 10% | FAIL |
| Planted mistakes found | 9/15 = 60% | ≥ 50% | PASS |
| Misheard line handled (misheard or left alone) | 0/3 |  |  |
| No-mistake conversations with zero fixes | 6/6 |  |  |
| Reasons with romaji (after cleanup) | 3/17 | 0 |  |
| Reasons not in English | 0/17 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 4.3 / 8.7 |  |  |

### Held-out set (never used for tuning)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 2/27 = 7% | ≤ 10% | PASS |
| Planted mistakes found | 7/9 = 78% | ≥ 50% | PASS |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 3/3 |  |  |
| Reasons with romaji (after cleanup) | 1/9 | 0 |  |
| Reasons not in English | 0/9 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 6.6 / 9.2 |  |  |

## Every fix

| Rep | Conversation | Fix | Line was | Verdict |
|---|---|---|---|---|
| 1 | ramen, all correct | (no fixes) | | |
| 1 | park, particle を→に | (no fixes) | | |
| 1 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — The verb 'たべる' (to eat) does not change to 'tabemashita'. Just add 'た' and 'masu' becomes 'ました'. So it is tabemashita. | planted | found · romaji: tabemashita, masu, tabemashita |
| 1 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say コーヒーをください. | planted | found |
| 1 | cafe, です after ください | awkward: アイスでおねがいします。 → アイスをください。 — おねがいします is polite but adding アイスを makes it clearer you want ice coffee. | correct | FALSE |
| 1 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb です. The verb います is for living things like people or animals. | planted | found |
| 1 | cats, を with すき | (no fixes) | | |
| 1 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 1 | travel, misheard | awkward: アメリカからきました。 → アメリカからです。 — When answering 'Where are you from?', use です instead of the past tense きました. | correct | FALSE |
| 1 | greeting, all correct | (no fixes) | | |
| 1 | pharmacy, question word with は | (no fixes) | | |
| 1 | shopping, all correct | (no fixes) | | |
| 1 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word for 'was' is おもしろかったです. おもしろいでした is not natural. | planted | found |
| 1 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうかいしました。 — You meant 'tomorrow I went to Kyoto'. Use きょうかい not きょうと. Also, あした means tomorrow, but へいきました sounds like 'he went'. | planted | found |
| 2 | ramen, all correct | (no fixes) | | |
| 2 | park, particle を→に | (no fixes) | | |
| 2 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — The verb 'たべる' (to eat) does not take the form 'ました'. The correct past tense is 'tamashita'. Also, 'tabemashita' is wrong because the stem changes. | planted | found · romaji: tamashita, tabemashita |
| 2 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください。Just say ください。 | planted | found |
| 2 | cafe, です after ください | awkward: アイスでおねがいします。 → アイスをください。 — おねがいします is for asking permission. Use ください to order. | correct | FALSE |
| 2 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb です. The verb います is for living things like people or animals. | planted | found |
| 2 | cats, を with すき | (no fixes) | | |
| 2 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 2 | travel, misheard | awkward: アメリカからきました。 → アメリカから来ました。 — Use the past tense verb 来ました after から to mean 'I came from'. | correct | FALSE |
| 2 | greeting, all correct | (no fixes) | | |
| 2 | pharmacy, question word with は | awkward: どれはいいくすりですか。 → どれがよいですか。 — Use が after the question word. Use よい instead of いい for medicine. | planted | found |
| 2 | pharmacy, question word with は | wrong: じゃあ、それをください。 → それをお願いします。 — ください is a command. Please use お願いします to be polite at a pharmacy. | correct | FALSE |
| 2 | shopping, all correct | (no fixes) | | |
| 2 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word for 'interesting' is おもしろいです. In the past tense, it becomes おもしろかったです. The form おもしろいでした is not correct. | planted | found |
| 2 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうかいへいきます。 — You said 'tomorrow, I went to Kyoto today'. Use 'きょうかい' for Kyoto. Also, tomorrow is future tense, so use 'いきます'. | planted | found |
| 3 | ramen, all correct | (no fixes) | | |
| 3 | park, particle を→に | (no fixes) | | |
| 3 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — The verb 'たべる' (to eat) does not change to 'tabermashita'. The correct past tense is 'tabemashita'. Also, 'たべ' should be written as 'たべ'. | planted | found · romaji: tabemashita |
| 3 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください. Just say ください. | planted | found |
| 3 | cafe, です after ください | awkward: アイスでおねがいします。 → アイスをください。 — おねがいします is for asking permission or thanking. Use ください to order. | correct | FALSE |
| 3 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — The station (えき) is a place, so use the verb です. People do not 'live' or 'be' in a station. Use います only for people. | planted | found |
| 3 | cats, を with すき | (no fixes) | | |
| 3 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — The word for 'fun' is たのしい. たのぬい is not a real word. | misheard | misheard as mistake |
| 3 | greeting, all correct | (no fixes) | | |
| 3 | pharmacy, question word with は | (no fixes) | | |
| 3 | shopping, all correct | (no fixes) | | |
| 3 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — The word おもしろい is an i-adjective. To make it past tense, change い to かった。Do not add です after かった. | planted | found |
| 3 | movies, い-adjective past | awkward: はい、つきにいちどみます。 → はい、月に一度見ます。 — It is more natural to write numbers like 'once' as 一度 (いっちど) and use the kanji for month 月 when talking about a habit. | correct | FALSE |
| 3 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうかいに行きます。 — You used 'きょう' (today) but meant 'きょうかい' (school). Also, use 'ikimasu' for future plans. | planted | found · romaji: ikimasu |
