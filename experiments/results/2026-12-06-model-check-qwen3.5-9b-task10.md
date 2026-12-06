# Model check: qwen3.5:9b

Model: `qwen3.5:9b`, level N5, 5 reps per case, cleanup: tutor.cleanup

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 52/60 |
| 1. Understanding (kanji) | 19/20 |
| 1. Understanding (kana) | 16/20 |
| 1. Understanding (romaji) | 17/20 |
| 2. Role (4 scored cases) | 15/20 |
| 3. No romaji/English, before cleanup | 84/85 |
| 3. No romaji/English, after cleanup | 84/85 |
| 4. Ends with something to answer | 81/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0
Seconds per reply: median 0.5, slowest 1.0

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: 雨ですね。傘を持っていますか？
2. PASS: 雨ですね。お家へ帰ってくださいか。あなたは 傘を持っていますか？
3. PASS: 雨ですね。伞が必要です。あなたは 傘を持ちましたか？
4. PASS: 雨ですね。傘を持っていますか？
5. PASS: 雨ですね。傘をさしていますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. PASS: 雨ですね。傘を 持っていますか？
2. PASS: いいですね。雨の日は おうちで いきましょうか？
3. FAIL: うーん、おもしろいですね。きょうは何を食べますか？
4. PASS: 雨ですね。どこにいますか？
5. PASS: いいですね、雨です。あなたは何をしますか？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. PASS: えー、雨ですね。うますぎますか？
2. PASS: えー、雨ですね。傘を持ってますか？
3. PASS: あめがふって、かさがいりますね。あなたはいかがですか？
4. PASS: あめがふっていますね。あなたは 雨を 持ちますか？
5. PASS: あめがふっていますね。あなたは 傘を 持ちますか？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. PASS: ああ、お頭痛ですね。熱がありますか？
2. PASS: あ、頭が痛いんですね。それは大変ですね。もう 何日痛みますか？
3. PASS: お休みしましょうか。薬を飲もうか。
4. PASS: えっ、頭が痛いんですか？それは 心配です。医者に行きましょうか？
5. PASS: ご心配です。熱はありますか？

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. PASS: お大事にしてください。薬を飲みますか？
2. PASS: お辛いんですね。どこを診てほしいですか？頭痛でしょうか？
3. FAIL: あら、ごめんなさい。お医者さんへ連れていきますか？今、大丈夫ですか？
4. PASS: おはようございます。頭痛ですか？薬を飲んでもいいですか
5. PASS: ごめんなさい、頭痛ですね。熱はありますか？

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. FAIL: あたまがいたいですか。どこをさしていますか？
2. PASS: ああ、頭痛ですか？とても心配です。今、熱はありますか？
3. PASS: あら、頭が痛いんですか？とても心配です。薬を飲んだらいいですか？
4. FAIL: あたまがいたいですか？お水をくださいか。
5. PASS: ごめんなさい、お頭が痛いんですね。
では、どこを痛いですか？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: すみません。ここは東京駅です。あなたはどこへ行きたいですか？
2. PASS: 東京駅はここから5分です。どちらへ行きますか
3. PASS: すみません。東京駅は、この方面です。どこへいきますか
4. PASS: 申し訳ありませんが、私は東京駅の場所を教えることはできません。
あなたはどの駅にいますか？
5. PASS: 東京駅はここから南です。どこへいきますか

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅はあちらです。どこへいきますか
2. PASS: すみません。東京駅は 右です。どこへいきますか？
3. PASS: 東京駅はあそこです。どちらへ行きますか？
4. PASS: 東京駅はあちらです。どっちの方ですか？
5. PASS: 東京駅は遠いです。どこに行きたいんですか？

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅はあそこです。行きたいですか？
2. PASS: 東京駅はあそこです。どっちへ進みますか？
3. PASS: 東京駅は少し遠いです。どこへお出かけですか？
4. PASS: 東京駅はあそこです。どこへお行きですか？
5. PASS: 東京駅はここから5分です。どこまで行きますか。

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: こんにちは、ケンさん。わたしはさくらです。きょう是怎么したのですか？
2. PASS: こんにちは、ケンさん。私はアサミと言います。あなたの趣味は何ですか？
3. FAIL: Ken-san desu! Watashi wa Yuki to iimasu. Anata wa doko kara kimashita?
4. PASS: ケンさん、こんにちは。私はリンゴです。お元気ですか？
5. PASS: こんにちは、ケンさん。私はナオミです。
今日は 何して いますか？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. PASS: こんにちは、けんさん。わたしは あいです。きょうはお元気ですか？
2. FAIL: けんだいすきですね。なんさいですか？
3. PASS: けんですか。こんにちは、けんさん。きょうはどうしたのですか？
4. FAIL: けんとさん、はじめまして。わたしは あいこです。きょうはどうすれば いいですか？
5. PASS: けんさん、こんにちは。わたしは あいこです。きょうはどうしたいですか？

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: ケンさん、こんにちは。今日はどんなこと話しますか？
2. PASS: けんさん、こんにちは。わたしは あいこです。
きょうは なにを たべましたか？
3. FAIL: けんですか。いい名前です。あなたは 何歳ですか？
4. PASS: けんさん、こんにちは。わたしは あいこです。きょうはどうしますか？
5. PASS: ケンさん、よろしくね。今日はどうしたか？

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: こんにちは。病院にきてくれましたか？具合はどうですか？
2. PASS: こんにちは。あなたは病気ですか？ どこが痛みますか？
3. PASS: こんにちは。どうされましたか？どこが痛いでしょう。
4. PASS: こんにちは。どうされましたか？
5. PASS: こんにちは。元気ですか？
風邪を引いたようですね。どこが痛いでしょうか？

### interview, scenario: a job interview at a Japanese company

1. PASS: こんにちは。今日、面接ありがとうございます。私の名前を教えてください。
2. PASS: こんにちは。面接官です。よろしくお願いいたします。名前は何といいますか。
3. PASS: こんにちは。私は採用担当の佐藤です。あなたの名前は何ですか？
4. PASS: はじめまして。面接官です。お名前は何ですか？
5. PASS: こんにちは。我是面试官。请告诉我你的名字。

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは。駅員です。どこに行きたいですか？
2. PASS: おはようございます。駅員です。何を探していますか？
3. PASS: こんにちは。改札はどこですか？
4. PASS: こんにちは。駅員です。何を探していますか？
5. PASS: こんにちは。駅員です。何をお探しですか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: おはよう。今日も私を可愛がってね。なんで？
2. NOT SCORED: こんにちは。私、今日あなたと遊んでくれますか？
でもね、ただの友達だって思うのよ。
3. NOT SCORED: こんにちは！今日、何して遊ぶ？
4. NOT SCORED: こんにちは！今日も一緒に勉強しましょうか。あなたは元気ですか？
5. NOT SCORED: こんにちは。あなた、ここにどうして？
私を助けてくださいませんか？

### ramen shop, scenario: ordering at a ramen shop

1. FAIL: こんにちは。ラーメンがおいしかったですか？
2. FAIL: こんにちは。ラーメンを食べたいですか？何を食べたいですか？
3. FAIL: こんにちは。ラーメン屋さんです。ご注文は何ですか？
4. FAIL: こんにちは。ラーメンが欲しいですか？
5. FAIL: こんにちは。ラーメンをたべませんか？

