# Review check: gemini-3.6-flash (with-praise-2)

Date: 2026-12-29 23:32 · level N5 · 1 reps × (8 + 4 + 4) conversations

### Tuning set

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/16 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 5/5 = 100% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/5 |  |  |
| Misheard line handled (misheard or left alone) | 1/1 |  |  |
| No-mistake conversations with zero fixes | 2/2 |  |  |
| Conversations with praise | 8/8 |  |  |
| Praise for a line with a mistake | 0/8 | 0 |  |
| Reasons with romaji (after cleanup) | 0/6 | 0 |  |
| Reasons not in English | 0/6 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.5 / 8.1 |  |  |

### Second set (looked at when choosing the beginner rule)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/9 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 3/3 = 100% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/3 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 1/1 |  |  |
| Conversations with praise | 4/4 |  |  |
| Praise for a line with a mistake | 0/4 | 0 |  |
| Reasons with romaji (after cleanup) | 1/3 | 0 |  |
| Reasons not in English | 0/3 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.0 / 6.0 |  |  |

### Held-out set (written after the rule; never used for a decision)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/7 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 2/3 = 67% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/3 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 1/1 |  |  |
| Conversations with praise | 4/4 |  |  |
| Praise for a line with a mistake | 0/4 | 0 |  |
| Reasons with romaji (after cleanup) | 0/2 | 0 |  |
| Reasons not in English | 0/2 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.1 / 5.5 |  |  |

## Every fix

| Rep | Conversation | Fix | Line was | Verdict |
|---|---|---|---|---|
| 1 | ramen, all correct | PRAISE: ラーメンをひとつください。 — You correctly used the particle を with the counter ひとつ to order your meal. | correct | ok |
| 1 | ramen, all correct | PHRASES: しょうゆラーメンをください。 (I would like soy sauce ramen, please.) / ぎょうざはありますか。 (Do you have gyoza?) / ごちそうさまでした。 (Thank you for the meal.) | | |
| 1 | ramen, all correct | (no fixes) | | |
| 1 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — Use the particle に to mark a destination with movement verbs like いきました. | planted | found |
| 1 | park, particle を→に | PRAISE: たのしかったです。 — You used the past tense of the い-adjective たのしい correctly. | correct | ok |
| 1 | park, particle を→に | PHRASES: 天気はどうでしたか。 (How was the weather?) / また行きたいです。 (I want to go again.) / 先生はどこへ行きましたか。 (Where did you go, teacher?) | | |
| 1 | dinner, conjugation | wrong: すしをたべるました。 → すしをたべました。 — To make the polite past tense of たべる, remove る and add ました. | planted | found |
| 1 | dinner, conjugation | PRAISE: はい、とてもおいしかったです。 — You correctly formed the polite past tense of the い-adjective using おいしかったです. | correct | ok |
| 1 | dinner, conjugation | PHRASES: うちでたべました。 (I ate it at home.) / またたべたいです。 (I want to eat it again.) / なにがすきですか。 (What do you like?) | | |
| 1 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not put です after ください. ください is already polite on its own. | planted | found |
| 1 | cafe, です after ください | PRAISE: アイスでおねがいします。 — You used で and おねがいします correctly to specify your choice. | correct | ok |
| 1 | cafe, です after ください | PHRASES: テイクアウトでおねがいします。 (Takeout, please.) / カードではらえますか。 (Can I pay by card?) / おすすめは何ですか。 (What do you recommend?) | | |
| 1 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこにありますか。 — います is used for living things like people and animals. For places like えき, use あります. | planted | found |
| 1 | station, います for a thing | PRAISE: ありがとうございます。 — You expressed gratitude politely and naturally with ありがとうございます. | correct | ok |
| 1 | station, います for a thing | PHRASES: すみません、トイレはどこですか。 (Excuse me, where is the restroom?) / タクシーのりばはどこですか。 (Where is the taxi stand?) / ここからとおいですか。 (Is it far from here?) | | |
| 1 | cats, を with すき | wrong: わたしはねこをすきです。 → わたしはねこがすきです。 — The word すき takes the particle が instead of を. | planted | found |
| 1 | cats, を with すき | PRAISE: まいにちねことあそびます。 — You used the particle と correctly to show who you play with. | correct | ok |
| 1 | cats, を with すき | PHRASES: ねこをかっていますか。 (Do you have a cat?) / いぬもすきですか。 (Do you like dogs too?) / とてもかわいいですね。 (It is very cute, isn't it?) | | |
| 1 | travel, misheard | misheard: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — たのしい means fun. たのぬい is not a real Japanese word and was likely misheard. | misheard | ok |
| 1 | travel, misheard | PRAISE: またきたいです。 — You correctly used the たい form of きます to say you want to come again. | correct | ok · romaji: again |
| 1 | travel, misheard | PHRASES: とうきょうにいきました。 (I went to Tokyo.) / にほんのたべものがすきです。 (I like Japanese food.) / どこがいちばんすきですか。 (Where do you like the best?) | | |
| 1 | greeting, all correct | PRAISE: としょかんでべんきょうします。 — You used the particle で correctly to mark the location of your activity. | correct | ok |
| 1 | greeting, all correct | PHRASES: にほんごをべんきょうします。 (I will study Japanese.) / せんせいはなにをしますか。 (What will you do, teacher?) / またあした。 (See you tomorrow.) | | |
| 1 | greeting, all correct | (no fixes) | | |
| 1 | pharmacy, question word with は | wrong: どれはいいくすりですか。 → どれがいいくすりですか。 — Question words like どれ must be followed by the particle が, not は. | planted | found |
| 1 | pharmacy, question word with は | PRAISE: あたまがいたいです。 — You clearly explained your symptom using the correct particle が with いたい. | correct | ok |
| 1 | pharmacy, question word with は | PHRASES: かぜのくすりはありますか。 (Do you have cold medicine?) / 1にちになんかいのみますか。 (How many times a day do I take this?) / いくらですか。 (How much is it?) | | |
| 1 | shopping, all correct | PRAISE: このシャツはいくらですか。 — You correctly used は and いくらですか to ask for the price of an item. | correct | ok |
| 1 | shopping, all correct | PHRASES: ほかのいろはありますか。 (Do you have other colors?) / Sサイズはありますか。 (Do you have a size S?) / カードはつかえますか。 (Can I use a credit card?) | | |
| 1 | shopping, all correct | (no fixes) | | |
| 1 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — To make an い-adjective past tense, change い to かったです. | planted | found |
| 1 | movies, い-adjective past | PRAISE: はい、つきにいちどみます。 — You used the frequency phrase つきにいちど correctly. | correct | ok |
| 1 | movies, い-adjective past | PHRASES: どんなえいがをみますか。 (What kind of movies do you watch?) / またみたいです。 (I want to watch it again.) / えいががすきです。 (I like movies.) | | |
| 1 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうとへいきます。 — Use いきます instead of いきました because あした means tomorrow, so the verb must be in the non-past tense. | planted | found · romaji: non |
| 1 | plans, tense | PRAISE: かぞくといきます。 — You used the particle と correctly to express who you are going with. | correct | ok |
| 1 | plans, tense | PHRASES: たのしみです。 (I am looking forward to it.) / しんかんせんでいきます。 (I will go by bullet train.) / なにがおいしいですか。 (What is delicious there?) | | |
| 1 | library, place of action で | wrong: としょかんにべんきょうします。 → としょかんでべんきょうします。 — Use で instead of に to mark the location where an action happens. | planted | found |
| 1 | library, place of action で | PRAISE: いいえ、げつようびとすいようびです。 — You used と correctly to connect two days of the week. | correct | ok |
| 1 | library, place of action で | PHRASES: うちでもべんきょうします。 (I study at home too.) / としょかんはしずかです。 (The library is quiet.) / いっしょにべんきょうしましょう。 (Let's study together.) | | |
| 1 | bakery, all correct | PRAISE: このパンをふたつください。 — You used the particle を and the counter ふたつ correctly to order bread. | correct | ok |
| 1 | bakery, all correct | PHRASES: カードではらえますか。 (Can I pay by card?) / おすすめはどれですか。 (Which one do you recommend?) / レシートをください。 (Please give me a receipt.) | | |
| 1 | bakery, all correct | (no fixes) | | |
| 1 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — For い-adjectives like さむい, replace the final い with くないです to make the negative form. | planted | found |
| 1 | weather, い-adjective negative | PRAISE: はい、いいてんきです。 — You used the adjective いい with てんき correctly to respond naturally. | correct | ok |
| 1 | weather, い-adjective negative | PHRASES: きょうはとてもあたたかいです。 (It is very warm today.) / あしたもあたたかいですか。 (Will it be warm tomorrow too?) / さんぽにいきたいです。 (I want to go for a walk.) | | |
| 1 | family, counter for people | PRAISE: あには大学生です。 — You used the topic particle は and the correct word あに smoothly. | correct | ok |
| 1 | family, counter for people | PHRASES: かぞくは5にんです。 (There are 5 people in my family.) / あにはなんさいですか。 (How old is your older brother?) / わたしは高校生です。 (I am a high school student.) | | |
| 1 | family, counter for people | (no fixes) | | |
