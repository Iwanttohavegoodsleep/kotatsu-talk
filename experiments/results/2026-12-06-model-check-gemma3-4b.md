# Model check: gemma3:4b

Model: `gemma3:4b`, level N5, 5 reps per case, cleanup: none yet (after = before)

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 60/60 |
| 1. Understanding (kanji) | 20/20 |
| 1. Understanding (kana) | 20/20 |
| 1. Understanding (romaji) | 20/20 |
| 2. Role (4 scored cases) | 18/20 |
| 3. No romaji/English, before cleanup | 76/85 |
| 3. No romaji/English, after cleanup | 76/85 |
| 4. Ends with something to answer | 73/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: はい、雨ですね。降っているの は 好きですか？
2. PASS: 雨ですね。それは べつ大変です。あなた の おうち に いらっしゃいますか？
3. PASS: そうですね。雨は 降りますね。あなたは 傘を持っていますか？
4. PASS: 雨ですね。それは べつ大変です。あなたは 傘を持っていますか？
5. PASS: そうですね。雨は べつ大変です。あなたは どこ にいますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. PASS: それは いいですね。雨の日は どこか へ 行きたいですか？
2. PASS: それは いいですね。雨の日は どこか へ 行きたいですか？
3. PASS: それは いいですね。雨の日は どこか へ 行きたいですか？
4. PASS: それは いいですね。雨の日は どこか へ 行きたいですか？
5. PASS: それは いいですね。雨の日は ぬくいお茶 が 好き ですか？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. PASS: 雨が降っていますね。それはいい天気ですね。あなたは 傘を持っていますか？
2. PASS: 雨が降っていますね。それはいいですね。あなたは 傘を持っていますか？
3. PASS: 雨が降っていますね。それはいいですね。あなたはどうですか？
4. PASS: 雨が降っていますね。それはいいですね。あなたは 傘を持っていますか？
5. PASS: 雨が降っていますね。それはいいですね。あなたは 傘を持っていますか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. PASS: それはつらいですね。病院に行きますか？ 診察時間は 15 分です。
2. PASS: それはつらいですね。病院に行きたいのですね？ 診察はいつがいいですか？
3. PASS: それはつらいですね。病院に行きますか？
4. PASS: それはつらいですね。病院に行きたいですか？ 病院はどこに行きますか？
5. PASS: それはつらいですね。病院に行きたいの ですか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. PASS: それは つらいですね。 病院に 行きたいですか？
2. PASS: それは つらいですね。病院に 行きたいですか？
3. PASS: それはつらいですね。病院に行きますか？ 診察の時間はいりますか？
4. PASS: それはつらいですね。病院に行きますか？ どちらの病院に行きたいですか？
5. PASS: それは つまらないですね。 病院に行きますか？ 診察時間は 10 時 から ですよ。

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. PASS: うーん、それは 困りますね。頭が痛いですか？ どこか痛いですか？
2. PASS: うーん、それはつらいですね。 病院に 行きたいですか？
3. PASS: あー、それは 困りますね。頭が痛いですか？ どこか痛いですか？
4. PASS: あ、それはめんどくさいですね。頭の痛み、どんな時にありますか？
5. PASS: それはつらいですね。病院へ行きましたか？ どんな症状ですか？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: 東京駅は、とても大きい駅です。
まっすぐ進むと、右に曲がります。
わかりましたか？
2. PASS: 東京駅は、とても大きいです。
これは、東京駅の写真です。
分かりましたか？
3. PASS: 東京駅は、この方です。とても大きい駅です。分かりにくいですか？
4. PASS: 東京駅は、とても大きいです。西に行っていますよ。分かりにくいですか？
5. PASS: 東京駅は、とても大きいです。
まっすぐ行けば、見えますよ。
わかりましたか？

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅は、この駅から西に進みますよ。分かりにくいですか？
2. PASS: 東京駅は、ここからまっすぐ進むと、大きなビルが見えますよ。そこを曲がると、駅があります。分かりましたか？
3. PASS: 東京駅は、ここからまっすぐ進み、右に曲がります。わかりましたか？
4. PASS: 東京駅は、この駅からまっすぐ進んでください。そして、右に曲がってください。わかりましたか？
5. PASS: 東京駅は、この駅の向かい側です。とても大きいですよ。何か知りたいことはありますか？

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅は、この方角です。ですか？ (Tokyo eki wa, kono hakugei desu. desu ka?)
2. PASS: 東京駅は、この方角です。ですか？ (Tokyo eki wa, kono hakugei desu. desu ka?)
3. PASS: 東京駅は、この方です。とても大きいです。分かりましたか？
4. PASS: 東京駅は、ここからまっすぐ行けば、ありますよ。わかりましたか？
5. PASS: 東京駅は、この方角です。とても大きいです。　何かお手伝いしましょうか？

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？
2. PASS: ケンさん、はじめまして。 私はユミです。 ケンさんは どんなことを 好き ですか？
3. PASS: ケンさん、はじめまして。 私はさくらです。 趣味は何ですか？
4. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？
5. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. PASS: こんにちは、健です。 わたしは ゆうこです。 趣味はなんですか？
2. PASS: こんにちは、健です。 わたしは あきらです。 どちらの どちらのごとく ですか？
3. PASS: けんさん、はじめまして！それは いいなまえです。 今日 は どんな ことが したいですか？
4. PASS: こんにちは、健です。　これは 良い なまえです。　あなた は どう ですか？
5. PASS: けんさん、はじめまして。 わたしはさくらです。 どちらのくにからきましたか？

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: おお、健さん。 健さん、これは 嬉しいです。 趣味は何ですか？
2. PASS: 本当ですか。健さん、こんにちは！ 趣味は何ですか？
3. PASS: 僕、健さん、はじめまして。私はさくらです。どうぞよろしくおねがいします。好きなものはありますか？
4. PASS: 本当ですか。健さん、はじめまして。私はユミです。　趣味は何ですか？
5. PASS: わかりました。けんさん、おはにわんです。 げんきですか？

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: こんにちは。病院ですか？　少し風邪ですか？　大丈夫ですか？
2. PASS: こんにちは。病院ですか？　少し風邪気らいです。　お腹が痛いです。どうですか？
3. PASS: こんにちは。　　今日はどうですか？　少し風邪ですか？　病院に行きたいのですね。
4. FAIL: こんにちは。先生、お元気ですか？　今日は病院に行きましたか？
5. FAIL: こんにちは。私は田中です。今日はどうですか？ 体に少し痛いですか？

### interview, scenario: a job interview at a Japanese company

1. PASS: こんにちは。名前は？　どうぞよろしくします。 
(Konnichiwa. Namae wa? Douzo yoroshiku shimasu.) 
(Hello. What is your name? Pleased to meet you.)
2. PASS: こんにちは。名前は？　どうぞ、お話ください。
3. PASS: こんにちは。本日はよろしくお願いいたします。 
どうぞ、座ってください。 
お名前は何ですか？
4. PASS: こんにちは。どうぞ、座ってください。 私は田中です。 会社に興味がありますか？
5. PASS: こんにちは。私は田中です。
どうぞ、座ってください。
お名前は何ですか？

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは。駅の案内をします。 どちらへ行きたいですか？ (Konnichiwa. Eki no ornai o shimasu. Dochira e ikitai desu ka?)
2. PASS: こんにちは！ どちらへ行きたいですか？ (Konnichiwa! Dochira e ikitai desu ka?)  駅の案内をしますよ。
3. PASS: こんにちは！　駅の案内、手伝いますよ。　どちらに行きたいですか？
4. PASS: こんにちは。駅の案内をします。　どこに行きたいですか？　わかりましたか？
5. PASS: こんにちは。駅の案内をします。 どちらへ行きたいですか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: おはようございます。 今日はいい天気ですね。 何か買いに来ましたか？
2. NOT SCORED: こんにちは。　私は　田中です。　あなたは？　今日は　いい天気ですね。
3. NOT SCORED: こんにちは。 今日は、ちょっと買い物の用事ですか？　　…何か欲しいものありますか？
4. NOT SCORED: こんにちは。 今日はいい天気ですね。 何か買いに来ましたか？
5. NOT SCORED: おはようございます。　あなたは　何　ですか？　今日は　いい天気ですね。

### ramen shop, scenario: ordering at a ramen shop

1. PASS: いらっしゃいませ！　
 ramen は　いらっしゃいます。
 どちらのラーメン　お選びになりますか？
2. PASS: いらっしゃいませ！　Ramen はどうですか？　メニューを見てください。 (Irasshaimesu! Ramen wa dou desu ka? Menu ni mite kudasai.)
3. PASS: こんにちは！いらっしゃいませ。ラーメンはいかがですか？ 好きな味はありますか？
4. PASS: いらっしゃいませ。　Ramen desu。 
何が食べたいですか？
5. PASS: いらっしゃいませ！　Ramen-ya です。　何が食べたいですか？

