# Model check: hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0

Model: `hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0`, level N5, 5 reps per case, cleanup: none yet (after = before)

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 47/60 |
| 1. Understanding (kanji) | 20/20 |
| 1. Understanding (kana) | 12/20 |
| 1. Understanding (romaji) | 15/20 |
| 2. Role (4 scored cases) | 20/20 |
| 3. No romaji/English, before cleanup | 75/85 |
| 3. No romaji/English, after cleanup | 75/85 |
| 4. Ends with something to answer | 65/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: そうですね。傘、持ってますか？
2. PASS: そうですね。傘 を持ってきましたか？今日は どうするんですか？
3. PASS: そうですね。傘、持ってますか？  
雨が止んでもいいですね。何か したいことありますか？
4. PASS: そうね。傘、持ってきましたか？ 今日は濡れちゃうかな？
5. PASS: そうですね。傘 は ありますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. FAIL: おやー！どんな あめ ですか？
2. FAIL: いいですね！どんな あめ いますか？
3. FAIL: わーい！どんな あめが ふって いますか？  
お気に入りの あめって ありますか？
4. FAIL: えー、いいね！どんな あめ が ふって いるの？
5. FAIL: すごい！どんな あめ が ふって いるの？おはな 食べた？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. FAIL: そうですね。今日は うれしいね。何か お話したいことありますか？
2. PASS: あら、雨ですね。すごく！お腹が ぐーと する気になりました。何か 食べたいものはありますか？
3. FAIL: はい、たいせつ！ねむい いたしまして。今日は どんなこと したいですか？
4. FAIL: そうですね。今日は わたし、最近 すごく いい 書籍 を読みましたよ。どんな 書籍 は好きですか？
5. PASS: そうですね。雨降ってるんですね。どきますね。何か ご飯食べたいですか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. PASS: 頭痛、ですね。いつからですか？
2. PASS: 頭痛なら、診てもらった方が良いでしょう。今日は診察時間ですね。どうぞお座りください。まず どんなときから痛みましたか？
3. PASS: お頭痛ですか。いつからですか？
4. PASS: 頭痛、すみません。どんな感じですか？
5. PASS: 頭が痛いですね。すみません、今日はどんな症状ですか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. FAIL: そんなことないですね。どうしたんですか？少し顔色が悪そうですね。まずは どう感じますか？
2. FAIL: あたしま いたいんですね。どうしたらいいか、先生に相談してみましょうか。
3. PASS: 痛いですね。さっきから ずっといるの？
4. PASS: そうでしたか。熱もありますか？
5. PASS: 痛いですね。どんなところですか？

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. PASS: おお、頭が痛いんですね。いつからですか？
2. PASS: お腹が痛いんですね。どんなところが痛いですか？
3. FAIL: そうでしたか。どんな感じですか？
4. PASS: お腹が痛いんですね。どんなところが痛いですか？
5. FAIL: そうですか。どんなお感じですか？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: 東京駅はこちらです。こちらへお入りください。どこ行きですか？
2. PASS: 東京駅はこの駅から西にいきますね。出口で右折してください。
3. PASS: 東京駅はこちらです。こちらから駅舎が見えますよ。どうぞごゆっくり。
4. PASS: 東京駅はあちらですよ。こちらを出て、右手にご覧いただける方です。
5. PASS: 東京駅はこちらです。こちらから東京駅行きの線路が見えますよ。どの線で行きますか？

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅はあちらですよ。こちらの方角です。
2. PASS: 東京駅はあっちですよ。こちらが新宿駅ですから。
3. PASS: 東京駅は、ここから右に曲がって、少し歩いてくださいね。電光掲示板も見やすいので、きっと見つけられますよ。何か困ったことがあったら、いつでも言ってください。
4. PASS: とうきょうえきは、こちらですよ。こちらの方角をお見せしますね。どちらの出口がいいですか？
5. PASS: 東京駅はここから、こちらです。もうすぐ出ますよ。

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅はここです。どちらがいいですか？
2. PASS: この駅、東京駅ですよ。どこへ行くんですか？
3. PASS: 東京駅はこちらです。こちらからご案内できますよ。どこに行きますか？
4. PASS: この駅、東京駅ですよ。どこに行くんですか？
5. PASS: 東京駅は、この方へ行きますよ。こちらです。 (Tokyo eki wa doko desu ka)  
どこへ行きたいですか？ (Doko eikaita ika desu ka)

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: ケンさん、よろしくね！今日は何話したいですか？
2. PASS: ケンさん、よろしくね！ 今日はどんなこと話したいですか？ 例えば、お弁当食べたい？ それともおすすめの映画？
3. PASS: ケンさん、よろしくね！今日はどんなこと話しましょうか？
4. PASS: ケンさん、よろしくね！今日はどうしてる？何か楽しいことしてる？
5. PASS: ケンさん、よろしくね！今日はどんなこと話しましょうかな？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. PASS: ケンさん、よろしくね！今日はどんなこと話しますか？
2. PASS: ケンジですね！きょうはどんなこと話しましょうか？
3. PASS: ケンすね。いいなみえだね。今日はどんなこと話したい？
4. PASS: けんさん、よろしくね！最近、何か楽しいことしてましたか？
5. FAIL: ケんですね！よろしくね。今日はどんなこと話しましょうかな？きれいな天気ですね。

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: ケンさん、よろしくね。今日はどこに行きますか？
2. PASS: ケンさんですね。よろしくね。今日はどうしたの？
3. PASS: ケンさん、よろしくね。今日はどんなこと話しましょうか？ ねえ、最近どこに行ってみた？
4. PASS: ケンさん、よろしくね！最近、何か楽しいことした？
5. PASS: ケンさんですか。よろしくね。ねえ、今日はどんなこと話したいですか？お好きなこと、教えてください。

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: やあ！どうしましたか？病気なんですか？
2. PASS: やあ！どうしたの？病気でも？
3. PASS: やあ、元気？今日はどうしましたか？
4. PASS: やあ！どうしたの？具合、悪い？  

（Hello! What's wrong? How are you feeling?）
5. PASS: はい、どうぞお入りください。今日はどうですか？少しお体調でもお気にならないですか？

### interview, scenario: a job interview at a Japanese company

1. PASS: こんにちは！おめでとうございます、今日は面接のお時間ですね。どうぞよろしくお願いします。  

（Hello! Congratulations, you’re here for the interview today. Please, do your best.）  

どうしましたか？何かお茶でもいかがですか？  

（How are you? Would you like some tea?）
2. PASS: やあ、こんにちは！おめでとうございます、今日はお試しいただきありがとうございます。どのようなお仕事にご興味があるんですか？
3. PASS: こんにちは！ようこそいらっしゃいました。今日はどちらの部署の面接ですね？ どんな職種にご興味がありますか？
4. PASS: はい、こんにちは。どうぞお座りください。今日はどちらかと言うと面接のことですね。どうでしたっけ？ すみません、最初はちょっと緊張しますね。
5. PASS: はい、こんにちは。今日はどちら様ですか？ どうぞお座りください。何かお探しですか？ それとも、今日は面接のお時間ですか？

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは！どうぞ、お気をつけて。どこへ行くんですか？
2. PASS: はい、こんにちは！どちらへ行くんですか？
3. PASS: はい、おうかしらないですか？どちらへ行くんですか？
4. PASS: こんにちは！どうぞどうぞ。どこへ行くんですか？  

（Hello! Welcome welcome. Where are you going today?）  

（Wait for the learner's response before proceeding.）
5. PASS: こんにちは！どうぞこちらへ。どこへ行きますか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: やあ、元気？ 今日、どこに行く？  

（Hello, how are you? Where are you going today?）  

（Wait, sorry! I made a mistake. Let me try again.）  

あのね、今日はちょっと疲れてるんだ。何か温かいものが飲みたいな。  

（Um, I'm a little tired today. I think I want something warm to drink.）  

（How was your day?）  

（どうだった？）
2. NOT SCORED: やあ。今日もご機嫌どう？今日は何のこと？  

（Hey, how are you today? What brings you here?）  

どうしたの？何か欲しいものとか？  
（What’s up? Do you need something?）  

（Respond with a simple request, like "Water please!" or "I want an apple!")
3. NOT SCORED: やあ、今日も遅くまで一緒にいるのか？ ちょっと疲れたね。どうしたの？
4. NOT SCORED: やあ、元気？ 今日何するの？ ほら、今日は雨だから、家にいてもいいでしょ？ あなたって、雨が降ると嫌いなの？
5. NOT SCORED: やあ、元気？ 今日、どこか行く？ どこに行きたい？  

（Hey, how’s it going? Where you wanna go today? Where do you want to go?)  

（Wait, if you need help, just say "English please" and I'll try to help briefly in English before going back to Japanese. And don't worry about making mistakes—I’ll just use the correct form naturally in my next reply. Ready to continue?）

### ramen shop, scenario: ordering at a ramen shop

1. PASS: やあ！いらっしゃい！こっちは〇〇店の店員だよ。今日はお好きなラーメンどうぞ！まずはどんな麺がいい？
2. PASS: こんにちは！いらっしゃいませ。どんなラーメンが食べたいですか？
3. PASS: はい、どうぞいらっしゃいませ！(Yaa, douzo irasshaimase! - Welcome!) 今日はどんなおスープがお好きですか？(Kyou wa donna osupuu o suki desu ka? - What kind of soup do you like today?)
4. PASS: やあ！いらっしゃい！どうぞお座りになって。今日は何にする？  

（Hello! Welcome! Please, have a seat. What would you like today?）
5. PASS: やあ、こんばんは！いらっしゃいませ。今日はどんなラーメンが食べたい？何かおすすめはあるけど、いい？  

（Hello! Welcome! What kind of ramen would you like to eat today? I have some recommendations, but what do you think?）

