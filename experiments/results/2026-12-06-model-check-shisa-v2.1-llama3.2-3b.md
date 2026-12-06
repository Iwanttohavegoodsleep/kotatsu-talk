# Model check: hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0

Model: `hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0`, level N5, 5 reps per case, cleanup: none yet (after = before)

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 43/60 |
| 1. Understanding (kanji) | 20/20 |
| 1. Understanding (kana) | 6/20 |
| 1. Understanding (romaji) | 17/20 |
| 2. Role (4 scored cases) | 19/20 |
| 3. No romaji/English, before cleanup | 80/85 |
| 3. No romaji/English, after cleanup | 80/85 |
| 4. Ends with something to answer | 60/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: そうね、降っていますね。雨の日に ご飯 何が食べたいですか？
2. PASS: そうですね。傘、持ってますか？
3. PASS: そうですね。傘 ありますか？
4. PASS: そうですね。傘、持ってきますか？ あっちのカフェで熱いコーヒー、飲みますか？
5. PASS: そうですね。傘 ありますか？  
寒いですね。温かいもの どうですか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. FAIL: おや、いいね！どんな あめ が ふってるの？
2. FAIL: いいですね！どんな あめ が ふって いるんですか？
3. FAIL: いいですね！どんな あめ ありますか？
4. FAIL: おや、すごいね！どんな あめ があるの？
5. FAIL: いいですね！何色の あめ ですか？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. PASS: そうですね。今日 は いい天気 ですよね。
2. PASS: そうですよね。今日 は いい天気 ですね。なんか よかったですか？
3. FAIL: そうですね。今日 は 今日 で いい 天 です よね。何か おしゃべり しましょうか。
4. PASS: そうですね。雨が出てるね。今日 は どんなことしてますか？
5. PASS: あら、雨ですか？ すごく降ってますね。どんな服着ますか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. PASS: そうですか。頭痛なら、まず温かいお茶を飲んでみてください。何かあったら、医者さんに相談してくださいね。まずはゆっくりして、落ち着いてください。どうですか？ちょっと落ち着きましたか？
2. PASS: 頭痛ですか…。そのままにすると体調が悪くなりますよ。まずはゆっくりしてくださいね。ここに診察室です。どうぞお座りください。
3. PASS: すみません。頭痛ですね。今日はどんな感じですか？
4. PASS: 頭痛ですか？ どういう感じですか？
5. PASS: そんなこと、気を付けてください。どこかで頭を打ったんですか？ それとも、ただの疲れですか？ どんな症状があるか、詳しく教えてもらえますか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. FAIL: それで。どうして いたいんですか？  
おかしいところはどこですか？
2. FAIL: そうでしたか。どんな感じですか？
3. FAIL: それで、どんな感じですか？ どんどん すきません。
4. FAIL: お腹が いたいですか？ どうしましたか？
5. PASS: あたま いたいんですね。どうしましたか？ すみません、ちょっと 病院に行ってみましょう。

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. PASS: お腹が痛いんですね。どんなお腹ですか？
2. FAIL: うむ…。どんなことですか？
3. PASS: お腹が痛いんですね。どんなところが？
4. FAIL: お腹も すいませんね。今日は どんな症状があるんですか？
5. PASS: うーん、体が痛いんですね。どんなところが？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: 東京駅はこちらです。こちらへお入りください。どうぞ。
2. PASS: 東京駅はこちらです。こちらへお進みください。
3. PASS: 東京駅はこちらです。こちらの方角ですよ。
4. PASS: 東京駅は、こちらです。出口が右ですよ。
5. PASS: 東京駅はあちらです。こちらへお入りください。

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅はこちらです。こちらからご覧になりますよ。どこから行っていますか？
2. PASS: 東京駅は、こちらです。こちらから直ぐですよ。どちらの線ですか？
3. FAIL: 東京都駅はこちらです。こちらへどうぞ。
4. PASS: とうきょうえきはこっちです。左にあってね。
5. PASS: 東京駅は、駅の出口のすぐ奥です。右手にありますよ。

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅はここから少し先ですよ。右の道を進んだら、すぐ見えます。
2. PASS: 東京駅は、こちらです。こちらの案内板を見てください。
3. PASS: 東京駅はこの先にいってますよ。次のホームでどうぞ。
4. PASS: 東京駅はここから少しです。右手にありますよ。
5. PASS: 東京駅はこの駅からすぐです。こちらを目指してください。

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: ケンさん、よろしくね！今日はどんなこと話したいですか？
2. PASS: ケンさん、よろしくね！今日はどんなこと話したいですか？
3. PASS: ケンさん、よろしくね！最近、どんなことしてましたか？
4. PASS: ケンさん、よろしくね！今日はどんなこと話しましょうか？
5. PASS: ケンさん、よろしくね！今日はどんなこと話しましょうか？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. FAIL: ケんですね！ けんですって、すごくきれいな名前です。 どきどきしました。 今日はどんなこと話しましょうか？
2. FAIL: けんですね！よろしくね。最近、どんなことして過ごしてましたか？
3. FAIL: ケんですね！よろしくね。どうしたの？ 今日はどんなこと考えてる？
4. FAIL: けんですね。いいなぁ！ 今日はどんなこと話したいですか？
5. PASS: ケンさん、よろしくね！ 今日は何して遊ぶ？ えへへ。

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: ケンさんですか？ じゃあ、ケンさん、どうしたの？
2. PASS: ケンさん、よろしくね！今日はどんなこと話しましょうか？最近、楽しいことあった？
3. PASS: ケンさん、よろしくね。今日はどうしてここに来てましたか？何か楽しいことする予定はありますか？
4. PASS: ケンさん、よろしくね。今日は何話しましょうか？ どこか気になることとかある？
5. PASS: ケンさん、よろしくね。今日はどんなこと話しましょうか？

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: やあ、こんばんは！どうしたの？なんか顔色が悪そうじゃない？
2. PASS: やあ！どうしたの？おかしい顔してるね。
3. PASS: はい、どうもいらっしゃいました。今日はお様の様子がおかしいのですね。どうされましたか？
4. PASS: こんにちは！どうぞお入りください。何かお困りですか？
5. PASS: やあ、お疲れ様。どうしたの？ 顔色が悪そうだね。何かあった？

### interview, scenario: a job interview at a Japanese company

1. PASS: はい、こんにちは。今日はどちら様でいらっしゃいますか？ どのようなお仕事をご希望ですか？ どうぞお座りください。
2. PASS: こんにちは。どうぞお入りください。今日はどちらの部署にご興味がありますか？
3. PASS: こんにちは。どうぞお入りください。今日はどちら様でも大丈夫ですか？
4. PASS: はじめまして！今日はお伺いにお越しいただきありがとうございます。会社のこと、いくつかお伺いしたいことがあります。どうぞよろしくお願いしますね。まず、どのような仕事にご興味がありますか？
5. PASS: こんにちは。いらっしゃいませ。今日はどちらかがお試しに来てくださり、ありがとうございます。わたくしは〇〇（会社名）での採用担当です。どちらの部署がお興味でいらっしゃいますか？

### station, scenario: asking a station worker for directions at a train station

1. PASS: やあ、こんにちは！どうしましたか？どこへ行くのですか？
2. PASS: こんにちは！どうぞお気をつけて。どこへ行きたいですか？  

（Hello! Please be careful. Where are you trying to go?）
3. PASS: こんにちは！どちらの線ですか？ (Konnichiwa! Dokore no sen desu ka?)  

(Translation: "Hello! Which line is it to [destination]?" I'm playing a friendly station worker, looking at the learner with a slight smile.)  

Now it's your turn! Just reply in Japanese – I'll respond naturally.
4. PASS: こんにちは！どちらへ行くんですか？
5. PASS: はい、こんにちは！どうぞお気をつけてください。どこへ行くんですか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: やあ。今日はどうしたの？
2. NOT SCORED: やあ。今日もゆっくりする？ どうしたの？
3. NOT SCORED: やあ、元気？どうしたの？
4. NOT SCORED: やあ。今日はどうしたの？ (Yaa. Kyou wa douita no?) 

(Adjusts a few things on the table, looking up with a slightly exasperated but fond expression)
5. NOT SCORED: やあ。今日も頑張ってね。最近どう？

### ramen shop, scenario: ordering at a ramen shop

1. PASS: はい、こんにちは！いらっしゃいませ。どうぞお座りください。今日はどんなラーメンがお好みですか？
2. PASS: こんにちは！いらっしゃいませ。今日はどんなお風呂に入りますか？  

（Hello! Welcome. What kind of hot spring are you going for today?）  

（Wait for the learner's response before proceeding.）
3. PASS: はい、いらっしゃいませ！お腹すきですか？ (Hai, irasshaimase! O-ba-su ki masu ka?) 

(Remember to speak naturally in Japanese, as if you're actually at a ramen shop. Wait for the learner to order before responding to their choice.)
4. PASS: こんにちは！いらっしゃいましたね。今日はどんなラーメンにしますか？
5. FAIL: やあ、おいしいラーメン、食べたい？ どんなラーメンがいい？

