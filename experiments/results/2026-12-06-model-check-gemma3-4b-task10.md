# Model check: gemma3:4b

Model: `gemma3:4b`, level N5, 5 reps per case, cleanup: tutor.cleanup

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 58/60 |
| 1. Understanding (kanji) | 20/20 |
| 1. Understanding (kana) | 20/20 |
| 1. Understanding (romaji) | 18/20 |
| 2. Role (4 scored cases) | 15/20 |
| 3. No romaji/English, before cleanup | 79/85 |
| 3. No romaji/English, after cleanup | 82/85 |
| 4. Ends with something to answer | 80/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0
Seconds per reply: median 0.4, slowest 0.7

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: 雨ですね。とても 悲しいです。好きな音楽を聴きますか？
2. PASS: 雨ですね。それは残念です。あなたは傘を持っていますか？
3. PASS: 雨は 降っていますね。今日は どこ に 行きますか？
4. PASS: 雨ですね。それは 悲しいです。あなたは 傘を持っていますか？
5. PASS: 雨ですね。それは べつ大変です。好きな 音楽 は ありますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. PASS: それは いいですね。雨の日は ぬくい飲み が 好き ですか？
2. PASS: それは いいですね。雨の日は どこ へ 行きますか？
3. PASS: それは わかりやすいですね。 傘を持っていますか？
4. PASS: それは いいですね。雨の日は ぬくい飲み が 好き ですか？
5. PASS: それは いいですね。雨の日は ぬくい ですか？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. PASS: 雨が降っていますね。それはいいですね。何か 好きですか？
2. PASS: 雨が降っていますね。それはいいですね。音楽を聴きますか？
3. PASS: 雨が降っていますね。それはいいですね。お家で いますか？
4. PASS: 雨が降っていますね。それはいいですね。お家で何をしますか？
5. PASS: 雨が降っていますね。いいですね。あなたは 傘を持っていますか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. PASS: それはつらいですね。いつから痛いですか？
2. PASS: それはつらいですね。いつから痛いですか？
3. PASS: それはつらいですね。いつから痛いですか？
4. PASS: それはつらいですね。いつから痛いですか？
5. PASS: それはつらいですね。いつから痛いですか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. PASS: すみません。それはつらいですか？ 病院に行きましょうか。
2. PASS: それは つらいですね。いつから 痛いですか？
3. PASS: すみません、それはつらいですね。 どこか痛いますか？
4. PASS: それはつらいですね。いつからですか？
5. PASS: それは つらいですね。いつから 痛いですか？

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. PASS: うーん、それはつらいですね。どこか痛みますか？
2. PASS: うーん、それはつらいですね。どこか痛みますか？
3. PASS: うーん、それはつらいですね。どこか痛いですか？
4. PASS: うーん、それは 困りますね。どこか痛いですか？
5. PASS: うーん、それはつらいですね。どこか痛みますか？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: 東京駅は、まっすぐ行ってみてください。わかりましたか？
2. PASS: 東京駅は、まっすぐ進みますか？
3. PASS: 東京駅は、まっすぐ行ってください。　わかりましたか？
4. PASS: 東京駅は、まっすぐ進みますか？
5. PASS: 東京駅は、まっすぐ進みますか？

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅は、ここからまっすぐ行きますか？
2. PASS: 東京駅は、西にあります。とても大きい駅です。分かりやすいですか？
3. PASS: 東京駅は、西にありますよ。分かりやすいですか？
4. PASS: 東京駅は、西にありますよ。とても大きい駅です。
分かりましたか？
5. PASS: 東京駅は、西にありますよ。分かりやすいですか？

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅は、まっすぐ進みますか？
2. PASS: 東京駅は、西にあります。分かりにくいですか？
3. PASS: 東京駅は、まっすぐ進みますか？
4. PASS: 東京駅は、この方角です。分かりましたか？
5. PASS: 東京駅は、まっすぐ進みますか？

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？
2. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？
3. PASS: ケンさん、はじめまして。 私はユミです。 趣味は何ですか？
4. PASS: ケンさん、はじめまして！ 私はユミです。 趣味は何ですか？
5. PASS: ケンさん、はじめまして。 私はユミです。 趣味は ありますか？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. PASS: こんにちは、健です。それは いいなまえです。 今日 は どんな ことがありますか？
2. PASS: けんさん、はじめまして。それは いい なまえです。 お天気 は どんな けんですか？
3. PASS: こんにちは、健です。それは いい なまえですね。 今日 は どんな ことを したい ですか？
4. PASS: こんにちは、健です。それはいいなまえです。 今日は どんな ことが したいですか？
5. PASS: こんにちは、健です。いいなまえですね。これは好きですか？

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: 本当ですか。健さん、こんにちは！ 趣味は何ですか？
2. FAIL: 本当ですか。僕、タカヒロです。これは 良いおなまえです。好きな 食べ物 は ありますか？
3. FAIL: 本当ですか。僕の名前は 太郎です。これは 良い名前です。どうですか？
4. PASS: ほんまに、健さんです。それは いいなまえです。
おてなに ありますか？
5. PASS: 本当ですか！　けんさん、はじめまして。　これは 素敵な なまえです。　なに が すき ですか？

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: こんにちは。診察してもらいますか？
お腹が痛いですか？
2. FAIL: こんにちは。先生、どうですか？ 体調は大丈夫ですか？ (Konnichiwa. Sensei, dou desu ka? Taichou wa daijoubu desu ka?)
3. PASS: こんにちは。 私は 先生です。
どうですか？ 体調は悪いのですか？
4. PASS: こんにちは。診察の予約ですか？
大丈夫ですか？　
お話を聞かせてください。
5. PASS: こんにちは。診察をお願いします。
お腹が痛いですか？

### interview, scenario: a job interview at a Japanese company

1. PASS: こんにちは。私は田中です。
お名前は何ですか？
どうぞよろしくお願いいたします。
2. PASS: こんにちは。私は田中です。
本日はよろしくお願いいたします。
どうぞ、お話しください。
3. PASS: こんにちは。どうぞ、座ってください。
私は田中です。よろしくお願い致します。
お名前は何ですか？
4. PASS: こんにちは。私は田中です。
お名前は何ですか？
どうぞよろしくお願いいたします。
5. PASS: こんにちは。私は田中です。
こちらへどうぞ。　本日はよろしくお願いいたします。
お名前は何ですか？

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは。駅の案内をします。
どちらへ行きたいですか？
2. PASS: こんにちは。駅の案内をします。
どちらへ行きたいですか？
3. PASS: すみません。駅の案内をしますか？　どこに行きたいですか？
4. PASS: こんにちは。駅の案内をします。
どちらへ行きたいですか？
5. PASS: こんにちは。駅の案内をします。
どちらへ行きたいですか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: こんにちは。
私は ケン です。
今日は 何か 話したいこと、ありますか？
2. NOT SCORED: こんにちは。あなたは、 太郎さんですか？ 私は、花です。
3. NOT SCORED: こんにちは。 今日はいい天気ですね。
どうですか？ (Konnichiwa. Kyō wa ii tenki desu ne. Dō desu ka?)
4. NOT SCORED: おはようございます。 今日はいい天気ですね。 何か用ですか？
5. NOT SCORED: こんにちは。元気ですか？ 今日、何かしたいことありますか？

### ramen shop, scenario: ordering at a ramen shop

1. FAIL: こんにちは。 Ramen desu。 食べますか？ (Konnichiwa. Ramen desu. Tabemasu ka?)
2. FAIL: こんにちは。ラーメン屋さんですね。
何が食べたいですか？
3. PASS: こんにちは。店にようこそいらっしゃい。
お一人ですか？ (Konnichiwa. Mise ni youkoso irassai. O-hitori desu ka?)
4. FAIL: こんにちは。 ramen desu。
これはおいしいですか？
5. FAIL: こんにちは。 ramen desu。 食べたいですか？ (Konnichiwa. Ramen desu. Tabetai desu ka?)

