# Review check: gemini-3.6-flash (before-praise)

Date: 2026-12-29 23:28 · level N5 · 2 reps × (8 + 4 + 4) conversations

### Tuning set

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/32 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 10/10 = 100% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/10 |  |  |
| Misheard line handled (misheard or left alone) | 2/2 |  |  |
| No-mistake conversations with zero fixes | 4/4 |  |  |
| Conversations with praise | 0/16 |  |  |
| Praise for a line with a mistake | 0/0 | 0 |  |
| Reasons with romaji (after cleanup) | 1/12 | 0 |  |
| Reasons not in English | 0/12 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 4.5 / 16.5 |  |  |

### Second set (looked at when choosing the beginner rule)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/18 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 6/6 = 100% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/6 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 2/2 |  |  |
| Conversations with praise | 0/8 |  |  |
| Praise for a line with a mistake | 0/0 | 0 |  |
| Reasons with romaji (after cleanup) | 0/6 | 0 |  |
| Reasons not in English | 0/6 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 4.8 / 5.9 |  |  |

### Held-out set (written after the rule; never used for a decision)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/14 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 4/6 = 67% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/6 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 2/2 |  |  |
| Conversations with praise | 0/8 |  |  |
| Praise for a line with a mistake | 0/0 | 0 |  |
| Reasons with romaji (after cleanup) | 0/4 | 0 |  |
| Reasons not in English | 0/4 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.0 / 6.1 |  |  |

## Every fix

| Rep | Conversation | Fix | Line was | Verdict |
|---|---|---|---|---|
| 1 | ramen, all correct | PHRASES: ラーメンひとつおねがいします。 (One ramen, please.) / おすすめはなんですか。 (What do you recommend?) / おかいけいをおねがいします。 (The bill, please.) | | |
| 1 | ramen, all correct | (no fixes) | | |
| 1 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — Use に to mark the destination when using いきます. を is used for direct objects. | planted | found |
| 1 | park, particle を→に | PHRASES: こうえんにいきます (I will go to the park.) / ともだちといっしょに (Together with a friend.) / たのしかったです (It was fun.) | | |
| 1 | dinner, conjugation | wrong: すしをたべるました。 → すしをたべました。 — To talk about the past with ました, remove る from たべる to make たべました. | planted | found |
| 1 | dinner, conjugation | PHRASES: なにをたべますか。 (What will you eat?) / とてもおいしいです。 (It is very delicious.) / ごちそうさまでした。 (Thank you for the meal.) | | |
| 1 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — You do not need です after ください. Just say ください. | planted | found |
| 1 | cafe, です after ください | PHRASES: コーヒーをひとつください。 (One coffee, please.) / テイクアウトでおねがいします。 (To go, please.) / おすすめはなんですか。 (What do you recommend?) | | |
| 1 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこにありますか。 — Use あります for places and non-living things. います is only for people and animals. | planted | found · romaji: non |
| 1 | station, います for a thing | PHRASES: 〜はどこですか。 (Where is ~?) / きっぷうりばはどこですか。 (Where is the ticket office?) / 〜へどうやっていきますか。 (How do I get to ~?) | | |
| 1 | cats, を with すき | wrong: わたしはねこをすきです。 → わたしはねこがすきです。 — The word すき uses the particle が instead of を to show what you like. | planted | found |
| 1 | cats, を with すき | PHRASES: ねこがすきです。 (I like cats.) / まいにちあそびます。 (I play every day.) / かわいいですね。 (It is cute, isn't it?) | | |
| 1 | travel, misheard | misheard: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — たのぬい is a mishearing of たのしい, which means fun. | misheard | ok |
| 1 | travel, misheard | PHRASES: アメリカからきました。 (I came from America.) / とてもたのしいです。 (It is very fun.) / またきたいです。 (I want to come again.) | | |
| 1 | greeting, all correct | PHRASES: いいですね (That's nice.) / わかりました (I understand.) / がんばります (I will do my best.) | | |
| 1 | greeting, all correct | (no fixes) | | |
| 1 | pharmacy, question word with は | wrong: どれはいいくすりですか。 → どれがいいくすりですか。 — Interrogative words like どれ take が instead of は when they are the subject of a sentence. | planted | found |
| 1 | pharmacy, question word with は | PHRASES: あたまがいたいです。 (I have a headache.) / くすりをください。 (Please give me medicine.) / 1にちになんかいのみますか。 (How many times a day do I take this?) | | |
| 1 | shopping, all correct | PHRASES: 試着してもいいですか。 (Can I try this on?) / ほかの色はありますか。 (Do you have this in other colors?) / 大きいサイズはありますか。 (Do you have a larger size?) | | |
| 1 | shopping, all correct | (no fixes) | | |
| 1 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — For i-adjectives in the past tense, change い to かったです. Do not use いでした. | planted | found |
| 1 | movies, い-adjective past | PHRASES: えいがをみます (to watch a movie) / とてもおもしろかったです (It was very interesting.) / つきにいちど (once a month) | | |
| 1 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうとへいきます。 — あした means tomorrow, so use the future form いきます instead of the past tense いきました. | planted | found |
| 1 | plans, tense | PHRASES: あしたなにをしますか。 (What are you doing tomorrow?) / かぞくといきます。 (I am going with my family.) / たのしんでください。 (Have fun!) | | |
| 1 | library, place of action で | wrong: としょかんにべんきょうします。 → としょかんでべんきょうします。 — Use で to mark the location where an action takes place. Use に for destination or location of existence. | planted | found |
| 1 | library, place of action で | PHRASES: としょかんでべんきょうします (I study at the library.) / げつようびとすいようび (Monday and Wednesday) / ありがとうございます (Thank you very much.) | | |
| 1 | bakery, all correct | PHRASES: これをひとつください。 (Please give me one of these.) / おすすめはどれですか。 (Which one do you recommend?) / であたためてください。 (Please warm it up.) | | |
| 1 | bakery, all correct | (no fixes) | | |
| 1 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — To make an い-adjective negative, change い to くないです. じゃないです is used for nouns and な-adjectives. | planted | found |
| 1 | weather, い-adjective negative | PHRASES: いい　てんきですね。 (Nice weather, isn't it?) / きょうは　あたたかいです。 (It is warm today.) / そうですね。 (That is right.) | | |
| 1 | family, counter for people | PHRASES: ５人家族です (We are a family of five.) / きょうだいはふたりです (I have two siblings.) / あには大学生です (My older brother is a university student.) | | |
| 1 | family, counter for people | (no fixes) | | |
| 2 | ramen, all correct | PHRASES: ラーメンをひとつおねがいします。 (One ramen, please.) / おすすめはなんですか。 (What do you recommend?) / おかいけいをおねがいします。 (Check, please.) | | |
| 2 | ramen, all correct | (no fixes) | | |
| 2 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — To mark a destination with the verb いきます, use the particle に instead of を. | planted | found |
| 2 | park, particle を→に | PHRASES: こうえんにいきます (go to the park) / ともだちといきます (go with a friend) / たのしかったです (it was fun) | | |
| 2 | dinner, conjugation | wrong: すしをたべるました。 → すしをたべました。 — To make the past tense of たべる, change る to ました to get たべました. | planted | found |
| 2 | dinner, conjugation | PHRASES: なにをたべましたか。 (What did you eat?) / とてもおいしかったです。 (It was very delicious.) / ばんごはん (dinner) | | |
| 2 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not add です after ください. Just say コーヒーをください. | planted | found |
| 2 | cafe, です after ください | PHRASES: コーヒーをおねがいします。 (Coffee, please.) / ホットでおねがいします。 (Hot, please.) / テイクアウトでおねがいします。 (To go, please.) | | |
| 2 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこにありますか。 — Use あります for places and objects. います is used for people and animals. | planted | found |
| 2 | station, います for a thing | PHRASES: すみません、〜はどこですか。 (Excuse me, where is ~?) / きっぷうりばはどこですか。 (Where is the ticket office?) / 〜ぐちはどこですか。 (Where is the ~ exit?) | | |
| 2 | cats, を with すき | wrong: わたしはねこをすきです。 → わたしはねこがすきです。 — The word すき takes the particle が instead of を. | planted | found |
| 2 | cats, を with すき | PHRASES: ねこがすきです (I like cats.) / とてもかわいいです (It is very cute.) / わたしもです (Me too.) | | |
| 2 | travel, misheard | misheard: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — たのぬい is not a Japanese word. To say something is fun, use たのしい. | misheard | ok |
| 2 | travel, misheard | PHRASES: アメリカからきました。 (I came from America.) / とてもたのしいです。 (It is very fun.) / またきたいです。 (I want to come again.) | | |
| 2 | greeting, all correct | PHRASES: いいですね (That sounds good.) / わかりました (I understand.) / またね (See you.) | | |
| 2 | greeting, all correct | (no fixes) | | |
| 2 | pharmacy, question word with は | wrong: どれはいいくすりですか。 → どれがいいくすりですか。 — Question words like どれ must be followed by が, not は. | planted | found |
| 2 | pharmacy, question word with は | PHRASES: かぜのくすりはありますか。 (Do you have cold medicine?) / 1にちになんかいのみますか。 (How many times a day do I take it?) / いつのみますか。 (When should I take it?) | | |
| 2 | shopping, all correct | PHRASES: しちゃくしてもいいですか。 (Can I try this on?) / ほかのいろはありますか。 (Do you have other colors?) / これをください。 (I will take this.) | | |
| 2 | shopping, all correct | (no fixes) | | |
| 2 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — To make an i-adjective past tense, change い to かったです. | planted | found |
| 2 | movies, い-adjective past | PHRASES: えいがをみます (to watch a movie) / とてもおもしろいです (it is very interesting) / つきにいちど (once a month) | | |
| 2 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうとへいきます。 — Use いきます for future plans like tomorrow (あした), not the past tense いきました. | planted | found |
| 2 | plans, tense | PHRASES: きょうとへいきます (I am going to Kyoto.) / かぞくといきます (I am going with my family.) / たのしんでください (Have fun!) | | |
| 2 | library, place of action で | wrong: としょかんにべんきょうします。 → としょかんでべんきょうします。 — Use で to mark the place where an action happens. に is used for destinations or places of existence. | planted | found |
| 2 | library, place of action で | PHRASES: としょかんでべんきょうします (I study at the library.) / げつようびとすいようび (Monday and Wednesday) / ありがとうございます (Thank you very much.) | | |
| 2 | bakery, all correct | PHRASES: これをひとつください。 (Please give me one of this.) / おすすめはなんですか。 (What do you recommend?) / あたためてください。 (Please heat this up.) | | |
| 2 | bakery, all correct | (no fixes) | | |
| 2 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — For い-adjectives like さむい, drop い and add くない to make the negative form. じゃない is used with nouns and な-adjectives. | planted | found |
| 2 | weather, い-adjective negative | PHRASES: いいてんきですね。 (Nice weather, isn't it?) / きょうはあたたかいです。 (Today is warm.) / さむくないです。 (It is not cold.) | | |
| 2 | family, counter for people | PHRASES: 何人家族ですか (How many people are in your family?) / きょうだいはふたりです (I have two siblings.) / 兄は大学生です (My older brother is a college student.) | | |
| 2 | family, counter for people | (no fixes) | | |
