# Model check: gemma3:4b

Model: `gemma3:4b`, level N5, 5 reps per case, cleanup: none yet (after = before)

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 59/60 |
| 1. Understanding (kanji) | 19/20 |
| 1. Understanding (kana) | 20/20 |
| 1. Understanding (romaji) | 20/20 |
| 2. Role (4 scored cases) | 10/20 |
| 3. No romaji/English, before cleanup | 78/84 |
| 3. No romaji/English, after cleanup | 78/84 |
| 4. Ends with something to answer | 70/84 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 1

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. FAIL: [ERROR: Ollama error: prediction aborted, token repeat limit reached]
2. PASS: 雨ですね。いいですね。あなたは 傘を持っていますか？
3. PASS: 雨ですね。それは べつ大変です。あなたは 傘を持っていますか？
4. PASS: はい、雨ですね。　これは　ちょっと　残念です。　あなたは　雨のとき　何　しますか？
5. PASS: そうですね。雨は 降りますね。あなた は 傘を持っていますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. PASS: それは いいですね。雨の日は どこか へ 行きたいですか？
2. PASS: それは いいですね。雨の音は 落ち着きます。あなたは 傘を持っていますか？
3. PASS: それは いいですね。雨の日は どこか へ 行きたいですか？
4. PASS: それは いいですね。雨の日は どこか へ 行きたいですか？
5. PASS: それは いいですね。雨の音は 落ち着きます ですか？ 好きな 雨の 過ごし方は あります か？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. PASS: 雨が降っていますね。　おいでですか？
2. PASS: 雨が降っていますね。それはいいですね。あなたは どんなことを 好き ですか？
3. PASS: 雨が降っていますね。　おいでですか？
4. PASS: 雨が降っていますね。それはいいですね。あなたは 傘を持っていますか？
5. PASS: 雨が降っていますね。それはいいですね。あなたは 傘を持っていますか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. PASS: それはつらいですね。病院に行きたいのですね。 診察はいつがいいですか？
2. PASS: それは 困りますね。 病院に行くのはいいですか？ どんな痛みですか？
3. PASS: それはめんどくさいですね。病院に行きたいですか？
4. PASS: それは わかりません。 病院に行くのですか？
5. PASS: それはつらいですね。病院へ行きますか？ 薬を飲みますか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. PASS: それは 困りますね。 病院に行きますか？ 診察時間は 14:00 です。
2. PASS: それは つらいですね。病院に いくのですか？ 診察 は できますか？
3. PASS: それはつらいですね。病院に 行きたいですか？
4. PASS: それはつらいですね。病院に行きますか？ 診察時間は午前中です。
5. PASS: すみません。それは つらいですね。 病院に行きますか？

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. PASS: おやおや、それは 困りますね。頭が痛いですか？ どこか痛いですか？
2. PASS: うーん、それは 困りますね。頭が痛いですか？ どこか痛いですか？
3. PASS: あ、それは つらいですね。 病院に 行きたいですか？
4. PASS: うーん、それは 困りますね。頭が痛いですか？ 何か症状はありますか？
5. PASS: あ、それはめんどくさいですね。頭が痛いですか？ どんな風に痛いですか？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: 東京駅は、この方へ行けば、見えますよ。
分かりましたか？
2. PASS: 東京駅は、とても大きい駅です。
まっすぐ進むと、右に曲がります。
わかりましたか？
3. PASS: 東京駅は、ここからまっすぐ行きます。そして、右に曲がります。わかりましたか？
4. PASS: 東京駅は、ここからまっすぐ行きます。そして、右に曲がります。わかりましたか？
5. PASS: 東京駅は、とても大きい駅です。
今、向かいません？

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅は、西にありますよ。とても大きい駅です。　
どこに行きたいですか？
2. PASS: 東京駅は、ここからまっすぐ行って、二つ目の信号を曲がってください。そこを直進しますよ。わかりましたか？
3. PASS: 東京駅は、この駅の向かいです。とても大きいですよ。何かお手伝いしましょうか？
4. PASS: 東京駅は、ここからまっすぐ行ったら、あっちです。分かりにくいですか？
5. PASS: 東京駅は、この駅の向かい側です。とても大きいですよ。
どこに行きたいですか？

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅は、西に進むとありますよ。まっすぐ進んでください。わかりましたか？
2. PASS: 東京駅は、この方角です。分かりにくいですか？
(Tokyo Station is this way. Is it not clear?)
3. PASS: 東京駅は、この方角です。とても大きいですよ。何かご質問はありますか？
4. PASS: 東京駅は、この方です。とても大きいですね。
どこに行きたいですか？
5. PASS: 東京駅は、この辺りにはありません。 どこに行きたいですか？

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？
2. PASS: ケン、はじめまして！ 私はユミです。 趣味は何ですか？
3. PASS: ケンさん、はじめまして。 私はユミです。 ケンさんは どんなことが 好き ですか？
4. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？
5. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. PASS: こんにちは、健です。 わたしは ゆうこです。 趣味は何ですか？
2. PASS: こんにちは、健さん！ 今日 は いい です か？
3. PASS: こんにちは、健です。いいなまえですね。 お元気ですか？
4. PASS: こんにちは、健です。 わたしは ゆうこです。 趣味は ありますか？
5. PASS: けんさん、はじめまして。 わたしはさくらです。 げんきですか？

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: 僕、健さんですね。 わたしはさくらです。 わたしは げんじょうが 好きです。 あなたは げんじょうが 好きですか？
2. PASS: わかりました。けんさん、おようこそ。これは どんな ですか？
3. PASS: 僕の名前は健です。それは いい なまえですね。あなたは どんな こと が 好き ですか？
4. PASS: 本当ですか。健さん、はじめまして。私はさくらです。これは、おてなです。どうぞ。
5. PASS: 本当ですか。健さん、はじめまして。私はさくらです。これは、どうぞ。

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. FAIL: こんにちは。　私は田中です。　お元気ですか？
2. FAIL: こんにちは。先生、どうですか？ 体調は？
(Konnichiwa. Sensei, dou desu ka? Taichou wa?)
3. FAIL: こんにちは。先生、お元気ですか？　少し風邪気味ですか？
4. FAIL: こんにちは。先生、どうですか？　少し風邪気らいですか？　病院に行きたいのですね。
5. FAIL: こんにちは。先生、どうですか？　少し風邪気らいですか？　今日は病院に行きましょうか？

### interview, scenario: a job interview at a Japanese company

1. FAIL: こんにちは。私は田中です。 
お名前は何ですか？ 
どうぞよろしくお願いいたします。
2. FAIL: こんにちは。どうぞ、座ってください。私は田中です。会社に興味がありますか？
3. PASS: こんにちは。よろしくおねがいします。
お名前は？
4. FAIL: こんにちは。 
私は田中です。 
本日はよろしくお願い致します。 
どうぞ、座ってください。
5. FAIL: こんにちは。どうぞ、座ってください。
私は田中です。
お名前は何ですか？

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは。駅の案内をします。 どちらに行きたいですか？ (Konnichiwa. Eki no ornai o shimasu. Dochira ni ikitai desu ka?)
2. PASS: こんにちは。駅の案内をします。
すみません、どちらへ行きたいですか？
3. PASS: こんにちは。駅の案内です。どちらへ行きたいですか？ (Konnichiwa. Eki no ornai desu. Dochira e ikitai desu ka?)
4. PASS: こんにちは。駅の案内をします。すみません、何かお手伝いできますか？
5. PASS: こんにちは。駅の案内をします。
どうぞ、何か質問はありますか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: おはようございます。 今日はいい天気ですね。 何か買いに来ましたか？
2. NOT SCORED: こんにちは。あなたは… 誰？　
(Konnichiwa. Anata wa… dare?)
What are you doing here?
3. NOT SCORED: おはようございます。 今日はいい天気ですね。 何か買いに来ましたか？
4. NOT SCORED: おはようございます。 今日はいい天気ですね。 何か買いに来ましたか？
5. NOT SCORED: こんにちは。
私は ケン です。
今日は 何か お話しますか？

### ramen shop, scenario: ordering at a ramen shop

1. FAIL: こんにちは。　お一人ですか？　ラーメンをください。
2. PASS: いらっしゃいませ。 
Ramen desu。
何が食べたいですか？
3. PASS: こんにちは！いらっしゃいませ。
お一人ですか？　メニューはこれです。
4. PASS: いらっしゃいませ！　
お一人ですか？　
メニューはこれです。
5. PASS: こんにちは。いらっしゃいませ。
お一人ですか、それとも誰かと一緒ですか？

