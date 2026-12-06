# Model check: qwen3.5:4b

Model: `qwen3.5:4b`, level N5, 5 reps per case, cleanup: tutor.cleanup

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 36/60 |
| 1. Understanding (kanji) | 16/20 |
| 1. Understanding (kana) | 11/20 |
| 1. Understanding (romaji) | 9/20 |
| 2. Role (4 scored cases) | 15/20 |
| 3. No romaji/English, before cleanup | 80/85 |
| 3. No romaji/English, after cleanup | 82/85 |
| 4. Ends with something to answer | 82/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0
Seconds per reply: median 0.4, slowest 2.1

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: あ、そうですか。雨の中 外に出るのが 大変ですね。今日は 室内で何をしますか？
2. PASS: あ、雨ですね。傘持っていますか？
3. PASS: あ、雨ですね。傘を持っていませんか？
4. PASS: あ、いいですね。雨の日は心が静まりますね。 何かしたいことはありますか？
5. PASS: あ、雨ですね。傘持っていますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. FAIL: あめ、ふっていますね。
きょうは、なんしんごしますか？
2. FAIL: あめ、ふっていますね。おうちか、どこですか？
3. FAIL: あめがふっていますね。
おうちで やんでいますか？
4. PASS: あめは おしいですね。傘を かけるよ？
5. FAIL: あめがふっていますね。
おうちで お茶を飲みますか？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. FAIL: あめがふっていですか。ねがいです。
2. FAIL: あめがふるています。あいさつしませんか？
3. FAIL: あめがふっていますね。おうちにいるですか？
4. FAIL: はい、あめがふっていますね。あなたは いりますか？
5. FAIL: あめがふっていますね。うたたおこしいです。
かぜは あついですか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. FAIL: お医者様、いらっしゃいませんか？
お医者様、どこですか？
2. PASS: お医者さんはいますか？頭痛は じつにたいへんですか？
3. FAIL: あ、そうですか。どこで診てもらいますか？（Where do you want to see a doctor？）
4. PASS: あ、そうなんですか。病院に行きましょうか。
どこへ行きます？
5. PASS: お医者さん、ご来庁ありがとうございます。
頭痛ですか。少しお困りですね。
今、どうしたらいいでしょうか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. FAIL: そうですか、お辛いね。
お医者さんへ行きましたか？
今は お休みしますか？
2. PASS: お医者さんへ行くのは いいと思いますか？
頭痛ありますか？
3. FAIL: お医者さんへいきましょうか？
今すぐ行きますか？
4. PASS: お医者様です。あたまが痛いのですか？  
冷たいタオルを あててください。もっと痛みますか？
5. PASS: お医者様、いらっしゃいませんか？
頭痛はどうですか？

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. FAIL: あ、そうでしたか。お医者さんへ行きますね？
どこへ行きましょうか？
2. PASS: あ、どういたすの。頭が痛いのかい。
少し休んでください。お医者さんがいますか？
3. FAIL: お医者さんに行きますか？
どういったのをお求めですか？
4. FAIL: あわてませんように。お医者様へはいきますか？
5. PASS: お医者さんにお行きますか？
頭が痛いのですか？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: こちらです。  
おやめは左へ行ってください。  
どこまで行きますか？
2. FAIL: すみません。ここは駅ではありません。
少し歩きますか？こちらへ行けますか。
3. PASS: 私は東京駅のスタッフです。どこから来ましたか？
4. FAIL: こちらです。駅はすぐそこです。出てくださいますか？
5. PASS: おはようございます！ここが東京駅です。
何を探していますか？

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅はここです。右手にありますよ。
どこから来たんですか？
2. PASS: 東京駅はここです。どこへ行きたいですか？
3. PASS: 東京駅は、この向こうにございます。
（Is Tokyo Station over there?）
どこへ向かわれたいですか？
4. PASS: 東京駅は、ここです。左に歩いてください。どこまで歩きますか？
5. PASS: 東京駅はここです。正面に大きな看板があります。どの列車に乗りたいですか？

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: Tokyo Stationは中央通りです。
東京駅はどこですか？
（英語なら：It is on Chuo Street.）
どこを見ているのですか？
（Are you looking at something?）
私、案内しますよ。
（I will show you the way.）
2. FAIL: Tokyo eki wa... uh, I don't know. Let's say it here. Where are you going?
3. FAIL: とうきょうえきは、この駅の北側です。どちらの線に乗りますか？
4. PASS: Tokyo Stationは東にいます。
東京駅はどこですか？
5. PASS: 東京駅は正面です。入口はどこですか？

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: こんにちは、ケンさん。よろしくね。今日はどんなことしたいですか？
2. PASS: こんにちは、ケンさん。今日はどんなことをしたんですか？
3. PASS: こんにちは、ケンさん。おかえりなさい。今日はなにをしますか？
4. PASS: こんにちは、ケンさん！元気ですか？今日は何か楽しかったことがありますか？
5. PASS: こんにちは、ケンさん。元気ですか？
今日は 何やってますか？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. PASS: こんにちは、けんさん。いい日ですね。今日はどんなことをしたいですか？
2. FAIL: けんの くん、こんにちは。
今日は おかしく なりましたか？
3. PASS: こんにちは、けんさん。よろしくね。きょうは どんなことを おもいますか？
4. FAIL: へい、けんですか。よろしくなさい！きょうは にほんごを おしりたいとおもいますよ。
5. FAIL: ようこそ、けんです。きょうはいったいなにを たべるのでしょうか？

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: こんにちは、けんさん。元気かな？  
今日は何をするの？
2. PASS: へい、けんさん。こんにちは。きょうはなにをつかいますか？
3. PASS: こんにちは、けんさん。どこへいきますか？
4. FAIL: けんですか、すてきです。あしたは なにしましょうか？
5. PASS: けんさん、こんにちは。どうしんがいですか？

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: こんにちは。お元気ですか？
どうしてお医者さんへ行きますか？
何か体調を崩しましたか？
2. PASS: こんにちは。お医者さんです。あなたはどっからきましたか？
3. PASS: こんにちは。お元気ですか？
どうして病院に行きましたか？
何かおかしいところありますか？
4. PASS: こんにちは。どうしましたか？  
お医者様に行きましたか？
5. PASS: おはようございます。今日、どうされましたか？
何かおかしいですか？

### interview, scenario: a job interview at a Japanese company

1. PASS: こんにちは。お元気ですか？
面接の準備はできましたか？
2. PASS: こんにちは！お名前は何ですか？とてもよろしいでしょうか。
3. PASS: こんにちは。面接、お疲れ様です。
私の名前を教えてください。
よろしければ、簡単な自己紹介もできますか？
4. PASS: こんにちは。お名前は何ですか？
面接のお仕事、ご期待にいますか？
5. PASS: こんにちは。お名前を教えてください。何が好きですか？

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは！駅員です。どこへ向かいますか？
2. PASS: こんにちは。駅はどこですか？
ごみ箱はありますか？
トイレはどこですか？
3. PASS: こんにちは！駅で何ですか？どこへ行きましょうか？
4. PASS: こんにちは。駅はどこですか？行きたいのはどこですか？
5. PASS: こんにちは。駅はどこですか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: こんにちは！お友達、今日も元気ですか？
あなたはどこへ行きましたか？
2. NOT SCORED: こんにちは。私、待ってたのよ。
どうしてる？元気？
3. NOT SCORED: こんにちは。私、今日も元気ですか？お喋りしましょうか？どうして？
4. NOT SCORED: こんにちは。あ、私、待ってたのに。
君、どうしているの？
何したいの？
5. NOT SCORED: こんにちは、元気ですか？
今日も頑張りましたね。
一緒に食べに行きましょうか？

### ramen shop, scenario: ordering at a ramen shop

1. FAIL: こんにちは！お待たせしました。
注文は何がしたいですか？
ラーメンはありますか？
2. FAIL: こんにちは。お好きなラーメンは何ですか？
3. FAIL: こんにちは！お元気ですか。
今日は美味しいラーメン食べたいですね。
何を注文しますか？
4. FAIL: こんにちは。おでかけです。今、ラーメンを食べたいですね。どれがおすすめです？
5. FAIL: こんにちは！おかえりなさい。
今日はどんなラーメンを食べる？
お好きですか？

