# Review check: qwen3.5:9b (baseline)

Date: 2026-12-06 · level N5 · 3 reps × 8 conversations

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 14/48 = 29% | ≤ 10% | FAIL |
| Planted mistakes found | 12/15 = 80% | ≥ 50% | PASS |
| Misheard line handled (misheard or left alone) | 0/3 |  |  |
| No-mistake conversations with zero fixes | 3/6 |  |  |
| Reasons with romaji | 2 | 0 |  |
| Reasons not in English | 6 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 7.0 / 10.2 |  |  |

## Every fix

| Rep | Conversation | Fix | Line was | Verdict |
|---|---|---|---|---|
| 1 | ramen, all correct | (no fixes) | | |
| 1 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — You used を but you need に for going to a place. Use に after the place name. | planted | found |
| 1 | park, particle を→に | awkward: たのしかったです。 → たのしかったですか。 — This sounds like an answer, but it is missing か. Add か to make it a question or use it as a statement without か if you are describing your feeling. | correct | FALSE |
| 1 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — Use たべました for past tense. Do not add ました after the verb. | planted | found |
| 1 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not use です after ください。Just say ください。 | planted | found |
| 1 | cafe, です after ください | awkward: アイスでおねがいします。 → アイスをください。 — おねがいします is polite but ください is more natural for ordering. | correct | FALSE |
| 1 | cafe, です after ください | wrong: はい、コーヒーがすきです。 → はい、コーヒーが好きです。 — Use 好き (suki) not すき (suki). | correct | FALSE |
| 1 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — 駅 (eki) is a place, so use です (desu). The verb います (imasu) is for living things like people or animals. | planted | found |
| 1 | cats, を with すき | (no fixes) | | |
| 1 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — 「たのしい」means fun. 「たのぬい」is not a word. | misheard | misheard as mistake |
| 1 | travel, misheard | awkward: アメリカからきました。 → アメリカからです。 — 「います」is for people/animals. Use plain form or just「です」for places. | correct | FALSE |
| 1 | greeting, all correct | wrong: としょかんでべんきょうします。 → としょかんではべんきょうします。 — 「で」は場所の動作に使います。「では」は場所の説明に使います。 | correct | FALSE |
| 1 | greeting, all correct | awkward: はい、げんきです。 → はい、おげんきです。 — 丁寧な会話なら「おげんき」を使います。 | correct | FALSE |
| 2 | ramen, all correct | (no fixes) | | |
| 2 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — You need は after こうえん. Use に for where you go. | planted | found |
| 2 | park, particle を→に | awkward: ともだちといきました。 → ともだちと行きました。 — いきました is okay, but 行きました with kanji is common. You can also say 友達と公園に行きました。 | correct | FALSE |
| 2 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — 「たべる」is plain form. Use 「食べました」for past polite. Also, remove the extra「る」. | planted | found |
| 2 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Please do not use です after ください。Just say コーヒーをください。 | planted | found |
| 2 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — 駅 (eki) is a place, so use です (desu). People do not live in stations. Use います (imasu) for people or animals. | planted | found |
| 2 | cats, を with すき | (no fixes) | | |
| 2 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — 「たのしい」は「楽しい」です。「たのぬい」は間違いです。 | misheard | misheard as mistake |
| 2 | greeting, all correct | awkward: としょかんでべんきょうします。 → としょかんをべんきょうします。 — 「で」means 'at' or 'with', but here you study 'in' the library. Use を for the place of action. | correct | FALSE |
| 3 | ramen, all correct | (no fixes) | | |
| 3 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — Place names like 公園 usually take に, not を. Use に for where you go. | planted | found |
| 3 | park, particle を→に | awkward: たのしかったです。 → たのしかったですか。 — The tutor asked a question, so add か to make it a question too. | correct | FALSE |
| 3 | dinner, conjugation | wrong: すしをたべるました。 → すしを食べました。 — 「たべる」is plain form. Use 「食べました」for past polite. Also, remove the extra 「る」. | planted | found |
| 3 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Please do not use です after ください。Just say コーヒーをください。 | planted | found |
| 3 | cafe, です after ください | awkward: アイスでおねがいします。 → アイスをください。 — おねがいします is polite but ください is more natural for ordering. You can also say アイスクリームをください。 | correct | FALSE |
| 3 | cafe, です after ください | wrong: はい、コーヒーがすきです。 → はい、コーヒーが好きです。 — Use 好き (suki) for 'like'. すき (suki) is a different word. | correct | FALSE |
| 3 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこですか。 — 駅 (eki) は場所なので、いますかは使えません。ですを使います。 | planted | found |
| 3 | station, います for a thing | awkward: ありがとうございます。 → ありがとう。 — 短く言うと自然です。 | correct | FALSE |
| 3 | cats, を with すき | (no fixes) | | |
| 3 | travel, misheard | wrong: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — 「たのしい」は楽しいという意味です。「たのぬい」は間違いです。 | misheard | misheard as mistake |
| 3 | travel, misheard | awkward: アメリカからきました。 → アメリカからです。 — 「どこから来ましたか」に答えるなら、「〜からです」が自然です。 | correct | FALSE |
| 3 | greeting, all correct | awkward: としょかんでべんきょうします。 → としょかんをよみます。 — 「勉強します」is okay, but 「図書館で」means 'at the library'. Often people say 「本をよみます」(read books) for studying. It is simpler. | correct | FALSE |
