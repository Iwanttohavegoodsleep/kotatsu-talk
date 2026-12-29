# Review check: gemini-3.6-flash (with-praise)

Date: 2026-12-29 23:31 · level N5 · 2 reps × (8 + 4 + 4) conversations

### Tuning set

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/32 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 10/10 = 100% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/10 |  |  |
| Misheard line handled (misheard or left alone) | 2/2 |  |  |
| No-mistake conversations with zero fixes | 4/4 |  |  |
| Conversations with praise | 16/16 |  |  |
| Praise for a line with a mistake | 0/16 | 0 |  |
| Reasons with romaji (after cleanup) | 0/12 | 0 |  |
| Reasons not in English | 0/12 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.1 / 6.5 |  |  |

### Second set (looked at when choosing the beginner rule)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/18 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 6/6 = 100% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/6 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 2/2 |  |  |
| Conversations with praise | 8/8 |  |  |
| Praise for a line with a mistake | 0/8 | 0 |  |
| Reasons with romaji (after cleanup) | 1/6 | 0 |  |
| Reasons not in English | 0/6 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.1 / 6.1 |  |  |

### Held-out set (written after the rule; never used for a decision)

| Check | Result | Target | |
|---|---|---|---|
| False corrections (correct lines flagged) | 0/14 = 0% | ≤ 10% | PASS |
| Planted mistakes found (right fix) | 4/6 = 67% | ≥ 50% | PASS |
| Planted lines given a wrong fix | 0/6 |  |  |
| Misheard line handled (misheard or left alone) | 0/0 |  |  |
| No-mistake conversations with zero fixes | 2/2 |  |  |
| Conversations with praise | 8/8 |  |  |
| Praise for a line with a mistake | 0/8 | 0 |  |
| Reasons with romaji (after cleanup) | 0/4 | 0 |  |
| Reasons not in English | 0/4 | 0 |  |
| Reasons over 200 characters | 0 | 0 |  |
| Errors (no review) | 0 | 0 |  |
| Seconds per review (median / slowest) | 5.7 / 6.6 |  |  |

## Every fix

| Rep | Conversation | Fix | Line was | Verdict |
|---|---|---|---|---|
| 1 | ramen, all correct | PRAISE: ラーメンをひとつください。 — You used the counter ひとつ correctly to ask for one bowl of ramen. | correct | ok · romaji: ramen |
| 1 | ramen, all correct | PHRASES: おすすめはなんですか。 (What do you recommend?) / ギョーザもください。 (Please give me gyoza too.) / ごちそうさまでした。 (Thank you for the meal.) | | |
| 1 | ramen, all correct | (no fixes) | | |
| 1 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — Use the particle に instead of を to show the destination you are going to. | planted | found |
| 1 | park, particle を→に | PRAISE: たのしかったです。 — You correctly used the past tense form of the い-adjective たのしい. | correct | ok |
| 1 | park, particle を→に | PHRASES: またいきたいです。 (I want to go again.) / いいてんきでした。 (It was nice weather.) / せんせいはなにをしましたか。 (What did you do, teacher?) | | |
| 1 | dinner, conjugation | wrong: すしをたべるました。 → すしをたべました。 — To talk about the past politely, change たべる to たべました. | planted | found |
| 1 | dinner, conjugation | PRAISE: はい、とてもおいしかったです。 — You correctly used the past tense form of the い-adjective おいしい. | correct | ok |
| 1 | dinner, conjugation | PHRASES: まぐろをたべました。 (I ate tuna.) / すしがだいすきです。 (I love sushi.) / またたべたいです。 (I want to eat it again.) | | |
| 1 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not add です after ください. | planted | found |
| 1 | cafe, です after ください | PRAISE: はい、コーヒーがすきです。 — You used the particle が correctly with すきです. | correct | ok |
| 1 | cafe, です after ください | PHRASES: ホットでおねがいします。 (Hot, please.) / いくらですか。 (How much is it?) / カードで はらえますか。 (Can I pay by card?) | | |
| 1 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこにありますか。 — います is used for people and animals. For places like えき, use あります. | planted | found |
| 1 | station, います for a thing | PRAISE: ありがとうございます。 — You thanked the person politely and correctly with ありがとうございます. | correct | ok |
| 1 | station, います for a thing | PHRASES: きっぷうりばはどこですか。 (Where is the ticket office?) / トイレはどこですか。 (Where is the restroom?) / ここからとおいですか。 (Is it far from here?) | | |
| 1 | cats, を with すき | wrong: わたしはねこをすきです。 → わたしはねこがすきです。 — The word すき takes the particle が instead of を. | planted | found |
| 1 | cats, を with すき | PRAISE: まいにちねことあそびます。 — You used the particle と correctly to say with a cat. | correct | ok |
| 1 | cats, を with すき | PHRASES: ねこがいます。 (I have a cat.) / いぬもすきですか。 (Do you also like dogs?) / ねこのなまえはなんですか。 (What is the cat's name?) | | |
| 1 | travel, misheard | misheard: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — たのぬ is not a Japanese word. The word for fun is たのしい. | misheard | ok |
| 1 | travel, misheard | PRAISE: またきたいです。 — You used the 〜たい form correctly to say that you want to come again. | correct | ok · romaji: again |
| 1 | travel, misheard | PHRASES: たべものがおいしいです。 (The food is delicious.) / またいきます。 (I will go again.) / にほんごはむずかしいですか。 (Is Japanese difficult?) | | |
| 1 | greeting, all correct | PRAISE: としょかんでべんきょうします。 — You used the particle で correctly to show the place where you do an action. | correct | ok |
| 1 | greeting, all correct | PHRASES: にほんごをべんきょうします。 (I will study Japanese.) / きょうもがんばります。 (I will do my best today too.) / 〜さんはなにをしますか。 (What are you going to do?) | | |
| 1 | greeting, all correct | (no fixes) | | |
| 1 | pharmacy, question word with は | wrong: どれはいいくすりですか。 → どれがいいですか。 — Question words like どれ are followed by the particle が instead of は. | planted | found |
| 1 | pharmacy, question word with は | PRAISE: あたまがいたいです。 — You correctly used あたまがいたいです to clearly describe your symptom. | correct | ok |
| 1 | pharmacy, question word with は | PHRASES: かぜのくすりはありますか。 (Do you have cold medicine?) / 1日に何回飲みますか。 (How many times a day do I take this?) / いくらですか。 (How much is it?) | | |
| 1 | shopping, all correct | PRAISE: じゃあ、これをください。 — Using をください when deciding to buy an item is natural and correct. | correct | ok |
| 1 | shopping, all correct | PHRASES: しちゃくしてもいいですか。 (Can I try this on?) / ほかのいろはありますか。 (Do you have other colors?) / カードではらえますか。 (Can I pay by card?) | | |
| 1 | shopping, all correct | (no fixes) | | |
| 1 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — For い-adjectives in the past tense, change い to かったです instead of adding でした. | planted | found |
| 1 | movies, い-adjective past | PRAISE: はい、つきにいちどみます。 — You used the particle に correctly to express frequency with つきにいちど. | correct | ok |
| 1 | movies, い-adjective past | PHRASES: どんなえいがですか。 (What kind of movie is it?) / またみたいです。 (I want to watch it again.) / えいががすきです。 (I like movies.) | | |
| 1 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうとへいきます。 — あした means tomorrow, so use the present or future form いきます instead of the past tense いきました. | planted | found |
| 1 | plans, tense | PRAISE: かぞくといきます。 — You used the particle と correctly to show who you are going with. | correct | ok |
| 1 | plans, tense | PHRASES: おてらを見ます。 (I will see temples.) / しんかんせんでいきます。 (I will go by bullet train.) / 〜さんはどこへいきますか。 (Where are you going?) | | |
| 1 | library, place of action で | wrong: としょかんにべんきょうします。 → としょかんでべんきょうします。 — Use で instead of に to mark the place where an action happens. | planted | found |
| 1 | library, place of action で | PRAISE: いいえ、げつようびとすいようびです。 — You used と correctly to list the days of the week. | correct | ok |
| 1 | library, place of action で | PHRASES: としょかんはしずかです。 (The library is quiet.) / 家でもべんきょうします。 (I study at home too.) / よくとしょかんに行きますか。 (Do you often go to the library?) | | |
| 1 | bakery, all correct | PRAISE: このパンをふたつください。 — You used the particle を and the counter ふたつ correctly to ask for items. | correct | ok |
| 1 | bakery, all correct | PHRASES: おすすめはどれですか。 (Which one do you recommend?) / 袋はいりません。 (I do not need a bag.) / カードで払えますか。 (Can I pay by card?) | | |
| 1 | bakery, all correct | (no fixes) | | |
| 1 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — To make the negative form of an i-adjective like さむい, change the final い to くない. | planted | found |
| 1 | weather, い-adjective negative | PRAISE: はい、いいてんきです。 — You used the phrase いいてんきです naturally to agree about the nice weather. | correct | ok |
| 1 | weather, い-adjective negative | PHRASES: きょうはあたたかいです。 (It is warm today.) / さんぽにいきたいです。 (I want to go for a walk.) / そこはさむいですか。 (Is it cold where you are?) | | |
| 1 | family, counter for people | PRAISE: あには大学生です。 — You used the word あに and the particle は correctly to talk about your older brother. | correct | ok |
| 1 | family, counter for people | PHRASES: いもうとがいます。 (I have a younger sister.) / なんにんきょうだいですか。 (How many siblings do you have?) / あねもいます。 (I also have an older sister.) | | |
| 1 | family, counter for people | (no fixes) | | |
| 2 | ramen, all correct | PRAISE: ラーメンをひとつください。 — You used the counter ひとつ and particle を correctly to place your order. | correct | ok |
| 2 | ramen, all correct | PHRASES: しょうゆラーメンをください。 (Soy sauce ramen, please.) / カードはつかえますか。 (Can I use a credit card?) / ごちそうさまでした。 (Thank you for the meal.) | | |
| 2 | ramen, all correct | (no fixes) | | |
| 2 | park, particle を→に | wrong: こうえんをいきました。 → こうえんにいきました。 — Use the particle に or へ to show destination with movement verbs like いきます. | planted | found |
| 2 | park, particle を→に | PRAISE: たのしかったです。 — You correctly conjugated the i-adjective たのしい into its past tense form. | correct | ok |
| 2 | park, particle を→に | PHRASES: さんぽをしました。 (I took a walk.) / いいてんきでした。 (It was good weather.) / なにをしましたか。 (What did you do?) | | |
| 2 | dinner, conjugation | wrong: すしをたべるました。 → すしをたべました。 — To talk about the past, change たべる to たべました. Do not attach ました directly to the dictionary form. | planted | found |
| 2 | dinner, conjugation | PRAISE: はい、とてもおいしかったです。 — You correctly used the past tense form of the adjective おいしい with です. | correct | ok |
| 2 | dinner, conjugation | PHRASES: サーモンがすきです。 (I like salmon.) / どこでたべましたか。 (Where did you eat?) / またたべたいです。 (I want to eat it again.) | | |
| 2 | cafe, です after ください | wrong: コーヒーをくださいです。 → コーヒーをください。 — Do not add です after ください. | planted | found |
| 2 | cafe, です after ください | PRAISE: はい、コーヒーがすきです。 — You correctly used the particle が with すきです. | correct | ok |
| 2 | cafe, です after ください | PHRASES: お持ち帰りでお願いします。 (To go, please.) / おすすめは何ですか。 (What do you recommend?) / いくらですか。 (How much is it?) | | |
| 2 | station, います for a thing | wrong: えきはどこにいますか。 → えきはどこにありますか。 — います is used for living things like people or animals, but あります is used for places and objects like えき. | planted | found |
| 2 | station, います for a thing | PRAISE: ありがとうございます。 — You used a polite and natural phrase to thank the speaker correctly. | correct | ok |
| 2 | station, います for a thing | PHRASES: えきはどこですか。 (Where is the station?) / あるいていけますか。 (Can I get there on foot?) / みぎですか。 (Is it to the right?) | | |
| 2 | cats, を with すき | wrong: わたしはねこをすきです。 → わたしはねこがすきです。 — The word すき takes the particle が instead of を to mark what you like. | planted | found |
| 2 | cats, を with すき | PRAISE: まいにちねことあそびます。 — You correctly used the particle と to show who you play with. | correct | ok |
| 2 | cats, を with すき | PHRASES: いぬもすきです。 (I like dogs too.) / ねこをかっていますか。 (Do you have a cat?) / とてもたのしいです。 (It is very fun.) | | |
| 2 | travel, misheard | misheard: にほんはとてもたのぬいです。 → にほんはとてもたのしいです。 — たのぬい is not a Japanese word. The word for fun or enjoyable is たのしい. | misheard | ok |
| 2 | travel, misheard | PRAISE: アメリカからきました。 — You used から and きました correctly to express where you come from. | correct | ok |
| 2 | travel, misheard | PHRASES: どこがおすすめですか。 (Where do you recommend?) / にほんのたべものがすきです。 (I like Japanese food.) / にほんごはむずかしいです。 (Japanese is difficult.) | | |
| 2 | greeting, all correct | PRAISE: としょかんでべんきょうします。 — You used the particle で correctly to show where you are going to study. | correct | ok |
| 2 | greeting, all correct | PHRASES: にほんごをべんきょうします。 (I will study Japanese.) / 〜さんはなにをしますか。 (What are you going to do?) / またね。 (See you later.) | | |
| 2 | greeting, all correct | (no fixes) | | |
| 2 | pharmacy, question word with は | wrong: どれはいいくすりですか。 → どれがいいくすりですか。 — Question words like どれ cannot take the topic particle は. Use が after question words. | planted | found |
| 2 | pharmacy, question word with は | PRAISE: じゃあ、それをください。 — You used それをください perfectly to ask for the item recommended to you. | correct | ok |
| 2 | pharmacy, question word with は | PHRASES: いちにちになんかいのみますか。 (How many times a day do I take this?) / ねむくなりますか。 (Will this make me sleepy?) / いくらですか。 (How much is it?) | | |
| 2 | shopping, all correct | PRAISE: このシャツはいくらですか。 — You asked for the price of an item naturally using この and いくらですか. | correct | ok |
| 2 | shopping, all correct | PHRASES: しちゃくしてもいいですか。 (Can I try this on?) / ほかのいろはありますか。 (Do you have other colors?) / Sサイズはありますか。 (Do you have a small size?) | | |
| 2 | shopping, all correct | (no fixes) | | |
| 2 | movies, い-adjective past | wrong: とてもおもしろいでした。 → とてもおもしろかったです。 — For い-adjectives in the past tense, change い to かったです instead of adding でした. | planted | found |
| 2 | movies, い-adjective past | PRAISE: はい、つきにいちどみます。 — You used the particle に correctly to show frequency with つきにいちど. | correct | ok |
| 2 | movies, い-adjective past | PHRASES: どんなえいがですか。 (What kind of movie is it?) / ともだちとみました。 (I watched it with a friend.) / えいががすきです。 (I like movies.) | | |
| 2 | plans, tense | wrong: あした、きょうとへいきました。 → あした、きょうとへいきます。 — あした means tomorrow, so use the non-past verb form いきます instead of the past tense いきました. | planted | found · romaji: non |
| 2 | plans, tense | PRAISE: かぞくといきます。 — You correctly used the particle と to mean together with someone. | correct | ok · romaji: someone |
| 2 | plans, tense | PHRASES: しんかんせんでいきます。 (I will go by bullet train.) / カメラをともなっていきます。 (I will bring my camera.) / 〜さんはどこへいきますか。 (Where are you going?) | | |
| 2 | library, place of action で | wrong: としょかんにべんきょうします。 → としょかんでべんきょうします。 — Use で instead of に to mark the location where an action takes place. | planted | found |
| 2 | library, place of action で | PRAISE: いいえ、げつようびとすいようびです。 — You correctly used と to join days of the week. | correct | ok · romaji: join |
| 2 | library, place of action で | PHRASES: としょかんはしずかです。 (The library is quiet.) / うちでもべんきょうします。 (I study at home too.) / べんきょうはおもしろいです。 (Studying is fun.) | | |
| 2 | bakery, all correct | PRAISE: このパンをふたつください。 — You used the counter ふたつ and the object particle を correctly to order bread. | correct | ok |
| 2 | bakery, all correct | PHRASES: これもください。 (Please give me this too.) / カードでおねがいします。 (With a card, please.) / あたためてください。 (Please warm it up.) | | |
| 2 | bakery, all correct | (no fixes) | | |
| 2 | weather, い-adjective negative | wrong: いいえ、さむいじゃないです。 → いいえ、さむくないです。 — To make an i-adjective like さむい negative, change the final い to くない. | planted | found |
| 2 | weather, い-adjective negative | PRAISE: はい、いいてんきです。 — You used the adjective いい and the noun てんき correctly to make a natural response. | correct | ok |
| 2 | weather, い-adjective negative | PHRASES: あたたかいですね。 (It is warm, isn't it?) / きょうはなにをしますか。 (What will you do today?) / さんぽにいきます。 (I am going for a walk.) | | |
| 2 | family, counter for people | PRAISE: あには大学生です。 — You used the particle は and the word あに correctly to talk about your older brother. | correct | ok |
| 2 | family, counter for people | PHRASES: あにがふたりいます。 (I have two older brothers.) / ご家族はなんにんですか。 (How many people are in your family?) / いもうともいます。 (I also have a younger sister.) | | |
| 2 | family, counter for people | (no fixes) | | |
