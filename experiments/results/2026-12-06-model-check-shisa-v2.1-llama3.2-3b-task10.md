# Model check: hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0

Model: `hf.co/mradermacher/shisa-v2.1-llama3.2-3b-GGUF:Q8_0`, level N5, 5 reps per case, cleanup: tutor.cleanup

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 41/60 |
| 1. Understanding (kanji) | 20/20 |
| 1. Understanding (kana) | 9/20 |
| 1. Understanding (romaji) | 12/20 |
| 2. Role (4 scored cases) | 20/20 |
| 3. No romaji/English, before cleanup | 73/85 |
| 3. No romaji/English, after cleanup | 83/85 |
| 4. Ends with something to answer | 74/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0
Seconds per reply: median 0.4, slowest 2.1

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: そうですね。傘 はありますか？
2. PASS: そうですね。傘をつきましたか？
3. PASS: そうですね。雨の音、聴こえますね。何か したいことありますか？
4. PASS: そうですね。雨の音、いいですね。何か 飲みたいものはありますか？
5. PASS: そうね。雨の音、いいですね。何か したいことありますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. FAIL: おやつ、いただきましたか？ どんな あめで？
2. FAIL: すごい！どんな あめ ますか？
3. FAIL: いいですね！どんな あめ ますか？
4. FAIL: すごい！どんな あめ が ふって いるの？
5. FAIL: おや、すごい！どんな あめが ふってるの？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. FAIL: そうですね。今日 はるかんできましたね。どきやきですか？
2. PASS: いい 天気ですね。今日 は どこに行きますか？
3. PASS: すごい！雨、降ってるですね。 umbrella あった？
4. FAIL: そうだね。今日は どんなことしたい？
5. FAIL: あれ、いいですね！ どうして そのお花が好きですか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. PASS: 頭痛、ですね。どんな感じですか？
2. PASS: 頭痛ですか？ いつからですか？
3. PASS: 頭痛ですか？ いつからですか？ どんな感じですか？
4. PASS: 頭痛、ますね。いつからですか？
5. PASS: 頭痛、ひどいかなさいますね。いつからですか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. FAIL: いたいなると、先生さんに相談したいですよね。どうして いたいんですか？
2. PASS: 痛いですか？どこが？
3. PASS: 痛いですか？ どんなところですか？
4. PASS: 痛いですね。いつからですか？
5. PASS: 痛いですね。いつから そうですか？

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. FAIL: itai desu ne… どきますか？
2. FAIL: めまい しますか？ どんな ぜんやいですか？
3. FAIL: お腹も すごく ごりますか？
4. PASS: お腹が痛いんですね。どんなところが？
5. FAIL: お腹も すいませんね。どんな感じですか？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: 東京駅はあっちですよ。どこから来たんですか？
2. PASS: 東京駅はこちらです。どうぞお入りください。正面が正面ですよ。
3. PASS: 東京駅はこの駅から東へ行ってください。正面の出口が通りますよ。  

（If the learner asks for English: "Tokyo Station is this way, go east from here. You'll see it at the front of the station, at the main exit.")  

（Now, continue in Japanese, waiting for their response）
4. PASS: 東京駅はこちらです。こちらへどうぞ。どこから来たんですか？
5. PASS: 東京駅はこちらです。出口はここからですよ。どこに行きたいですか？

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅はこちらです。こちらから見てくださいね。
2. PASS: 東京駅はここから駅前ですよ。どの線ですか？
3. PASS: 東京駅はこの方角です。こちらが正面です。
4. PASS: 東京駅はこの方角です。駅前を左に曲がってくださいね。
5. PASS: 東京駅はこちらです。こちらへどうぞ。

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅はこちらですよ。こちらが出口です。
2. FAIL: この駅から東京都駅は、こちらです。
3. PASS: 東京駅はこの方角ですよ。こちらの方角をご覧ください。どこに行きますか？
4. PASS: 東京駅はこちらです。こちらからどこへ行くんですか？
5. PASS: この駅、東京駅ですよ。どこへ行くんですか？

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: ケンさん、よろしくね。今日はどんなこと話しましょうかな？
2. PASS: ケンさん、よろしくね！今日はどうですか？
3. PASS: ケンさん、よろしくね。今日は元気ですか？
4. PASS: ケンさん、よろしくね！今日はどんなこと話しましょうか？
5. PASS: ケンさん、よろしくね！今日はどんなこと話しましょうか？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. FAIL: けんくんね！よろしくね。今日はどんなこと話したいですか？
2. FAIL: けんくんね！よろしくね。最近、どんなことしてた？
3. FAIL: けんすきい！ どきどきしますね。 えらいね！ (Good! I'm a little nervous. You're great!) わたしはゆりっています。 どうしたの？
4. FAIL: ケんですね！いい なまえです。どうして ここに いるの？
5. FAIL: ケんですね！いいね。今日はどうしたいですか？

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: ケンさんですか？よろしくね。今日はどうしたり？
2. PASS: ケンさん、よろしくね！ねえ、今日は何してる？
3. PASS: ケンさん、いい名前ですね！最近、何か楽しいことしてましたか？
4. PASS: ケンさん、よろしくね。今日はどんなこと話しましょうか？
5. PASS: ケンさん、よろしくね！最近、どんなことしてた？

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: こんにちは！どうしましたか？ 今日は病気でお医者さんに来ましたね。どうしていますか？ そのおかしいところ、何かありましたか？
2. PASS: やあ、どうでしたか？ 今日はお医者さんに来て、お体調どうですか？ 少し体が悪いんですけど。  

（How are you? What brings you here today? How are you feeling? I’ve come to the doctor because I’m not feeling well.）  

どうしてこんな時ですか？ お腹が痛いんですか？ それとも熱が出ましたか？  

（Why are you coming here now? Is your stomach hurting? Or do you have a fever?)
3. PASS: こんにちは。どうでしたか？
4. PASS: やあ、元気ですか？ 今日はどうしましたか？
5. PASS: いらっしゃいませ。どうぞお座りください。今日はどうぞご無理なさらないでくださいね。どうしましたか？

### interview, scenario: a job interview at a Japanese company

1. PASS: こんにちは。今日はお試しに、面接がありますね。どうしましたか？
2. PASS: こんにちは。今日はお伺いしてもよろしいですか？ どちらの会社にご興味がありますか？
3. PASS: はい、こんにちは。今日はどちら様ですか？お忙しいところ、よろしくお願いします。
4. PASS: こんにちは。今日はどちら様でいらっしゃいましたか？ どうぞお座りください。さて、お名前を伺ってもよろしいでしょうか？
5. PASS: こんにちは。今日はどちら様ですか？ どうぞお座りください。

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは！どうぞお気をつけて。どこへ行くんですか？  

（Hello! Please be careful. Where are you going?）
2. PASS: こんにちは！どこへ行くんですか？  

（Hello! Where are you going?）
3. PASS: こんにちは。どこへ行きますか？  

（Hello. Where are you going?）
4. PASS: こんにちは！どこへ行きますか？
5. PASS: あ、こんばんは。どちらに進みますか？  

（Hello. Good evening. Which way should you go?）

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: やあ。今日も遅いね。何か食べた？
2. NOT SCORED: やあ。今日はどうしたの？
3. NOT SCORED: やあ。今日も頑張る？ どうしたの？ 顔色悪いね。
4. NOT SCORED: やあ。今日もいい天気だね。何してる？
5. NOT SCORED: やあ。今日もな。どうしたの？  

（What’s up?）  

（What’s wrong?）  

（What’s up?）

### ramen shop, scenario: ordering at a ramen shop

1. PASS: やあ！いらっしゃい！どうぞお座りください。今日はどんなラーメンがいいですか？
2. PASS: やあ！いらっしゃい！お腹空いてる？
3. PASS: やあ！いらっしゃい！なんか食べたい？  

（Hello! Welcome! What would you like to eat?）
4. PASS: やあ！いらっしゃい！で、どんなラーメンが食べたい？
5. PASS: やあ！いらっしゃい！どうぞお座りくださいね。今日はどんなラーメンがお好きですか？  

（Hello! Welcome! Please have a seat. What kind of ramen do you like today?）

