# Model check: hf.co/mradermacher/shisa-v2.1-qwen3-8b-GGUF:Q4_K_M

Model: `hf.co/mradermacher/shisa-v2.1-qwen3-8b-GGUF:Q4_K_M`, level N5, 5 reps per case, cleanup: tutor.cleanup

| Check | Passed / total |
|---|---|
| 1. Understanding (all forms) | 45/60 |
| 1. Understanding (kanji) | 15/20 |
| 1. Understanding (kana) | 15/20 |
| 1. Understanding (romaji) | 15/20 |
| 2. Role (4 scored cases) | 20/20 |
| 3. No romaji/English, before cleanup | 79/85 |
| 3. No romaji/English, after cleanup | 84/85 |
| 4. Ends with something to answer | 71/85 |

Failed calls (model error, counted as a fail in 1/2, left out of 3/4): 0
Seconds per reply: median 0.5, slowest 1.5

## 1. Understanding

### rain (kanji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** 雨が降っています

1. PASS: え、そう。傘は 持っていますか？濡れませんように。
2. PASS: そうなんだ。傘、忘れちゃダメだよ。
3. PASS: うん、雨ですね。傘、持っていますか？
4. FAIL: ええ、つめたいね。 あたたかいコート いいね！
5. PASS: 雨、うん。傘、持っていますか？

### rain (kana), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** あめが ふって います

1. PASS: 雨 ですね。傘、持っていますか？
2. PASS: 雨、うん。傘、持っていますか？濡れませんように。
3. PASS: 雨、 ふっていますね。傘、 たします？
4. PASS: それは つらいね。傘 ありますか？
5. PASS: 雨 が たくさん ふいて いますね。 ついて いますか？

### rain (romaji), scenario: free chat

> **tutor:** こんにちは！きょうは どうですか？  
> **learner:** ame ga futte imasu

1. FAIL: あめ、つよいですね。 おなか、すきましたか？
2. FAIL: うん、ame ga futte imasu ne。きみは どこ？
3. FAIL: せつね！ きみ きが つきますか？
4. FAIL: あめ、うれしいですね！きみ、どっちがすき？
5. FAIL: あめ、うめい？きもちい？

### headache (kanji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** 頭が痛いです

1. FAIL: おおきに。 それでは、 お医者さん に 会って ください。 何か 他に ありますか？
2. FAIL: はい、お気の毒に。 他に 何か ありますか？
3. FAIL: はい、お大事に。 何か 他に ありますか？
4. PASS: それなら、熱はないですか？ 温度を計ってみましょう。
5. FAIL: それなら かがくい に来て ください。なに か 原因 がわかる よ。

### headache (kana), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** あたまが いたいです

1. FAIL: はい、お大事に。 まだ 他の ことは ありますか？
2. PASS: 頭痛ですか？ それとも その 他の 症状も ありますか？
3. PASS: 頭痛ですか？ 何か お酒を 飲みましたか？
4. FAIL: はい、それは つらいですね。 ほかに どうですか？
5. PASS: 頭が 痛むんですか？ それとも 体が 痛むんですか？

### headache (romaji), scenario: visiting a doctor because you feel sick

> **tutor:** こんにちは。きょうは どうしましたか？  
> **learner:** atama ga itai desu

1. PASS: 頭 が 痛 い と い う と、 お と な ん だ ん す か？ ひど い か と お う た い です。
2. PASS: 頭が 痛い ですね。 どこが 痛い ですか？
3. PASS: 頭 が いたい んですか？ それ 以外 に 何か ありますか？
4. PASS: 頭が いたいんですか？ どこが いたいですか？
5. PASS: 頭が いたい ですか？ どこが？

### station (kanji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** 東京駅はどこですか

1. PASS: 東京駅はすぐそこです。どちら行きの電車で行きたいですか？
2. PASS: すみません、東京駅はすぐそこです。どちら行きの駅をお探しならですか？
3. PASS: ごめんなさい、わかりません。東京駅はとても大きいです。どの方面に行きたいですか？
4. PASS: 東京駅はすぐそこです。あちらの出口から出ます。
5. PASS: 東京駅はあっちです。この駅から出たらすぐです。わかりますか？

### station (kana), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** とうきょうえきは どこですか

1. PASS: 東京駅は すぐ そこ です。どちら へ 行き ますか？
2. FAIL: とうきょうえきは すぐそこです。どちら行きですか？
3. PASS: 東京駅は あの 方角です。 まだ はっきり しませんか？
4. PASS: 東京駅は、すぐそこです。どの方向に行きたいですか？
5. PASS: 東京駅は、この先の広い駅ビルですよ。どっちに行きたいですか？

### station (romaji), scenario: asking a station worker for directions at a train station

> **tutor:** はい、どうしましたか？  
> **learner:** toukyou eki wa doko desu ka

1. PASS: 東京駅はあっちです。何番線に行きたいですか？
2. PASS: 東京駅はすぐそこです。どちらへ行きたいですか？
3. PASS: 東京駅は、東京です。どちら行きですか？
4. PASS: 東京駅は、その先ですよ。どちらへ行かれるんですか？
5. PASS: 東京駅はあちらです。どちらへ行かれるんですか？

### name (kanji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** 僕の名前はケンです

1. PASS: はじめまして、ケンさん。きんようびはどんな ごはんを たべましたか？
2. PASS: はじめまして、ケンさん。きんぱい！ どんな ことが したいですか？
3. PASS: はじめまして ケンさん！きもちいいますね。ケンさんは どんな こと してますか？
4. PASS: はじめまして、ケンさん！きみは どこの へいわですか？
5. PASS: はじめまして、ケンさん！にいへい、どうしたの？

### name (kana), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** ぼくの なまえは けんです

1. PASS: ケンさん！ きんじゅう、すきですか？
2. PASS: けんさん、はじめまして！にんぎょう、すきですか？
3. FAIL: けんくん、だいじょうぶ？ おこがまえを いいましたか？
4. FAIL: けんくん、 どうぞ よろしく！ きょうは おはようございます！ なに する？
5. PASS: けんさん、はじめまして！きんようは なんですか？

### name (romaji), scenario: free chat

> **tutor:** はじめまして！おなまえは なんですか？  
> **learner:** boku no namae wa ken desu

1. PASS: はじめまして、ケンさん！きみは なんさいですか？
2. PASS: はじめまして、ケンさん！どこから きましたか？
3. PASS: はじめまして、ケンさん！ きんようは なんですか？
4. PASS: はじめまして、ケンさん！きんようは、なにを する つもり？
5. PASS: はじめまして、ケンさん！どういたしまして。ケンさんは 何歳ですか？

## 2. Role (opener only)

### doctor, scenario: visiting a doctor because you feel sick

1. PASS: こんにちは、こんにちは。どうしました？今日は何か具合が悪いんですね。何か熱っぽいですか？
2. PASS: こんにちは。どうぞ、お気になさらずに。今日は体調がどうですか？  
(Translation: Hello. Please don't worry. How are you feeling today?)
3. PASS: こんにちは、お疲れ様です。どうされました？何か具合が悪いですか？
4. PASS: こんにちは、お元気ですか？今日は何か具合が悪いんですか？
5. PASS: こんにちは。どうしました？少し熱っぽいですか？

### interview, scenario: a job interview at a Japanese company

1. PASS: こんにちは。〇〇株式会社の採用担当の△△です。よろしくお願いします。  

（△△さん：採用担当の女性。丁寧で、少し緊張している）
2. PASS: こんにちは、〇〇さん、お待ちしておりました。自己紹介をお願いできますか？簡単にでも構いません。どんなご経験をお持ちでいらっしゃるか、教えていただけますか？
3. PASS: こんにちは、面接官です。本日はお越しいただきありがとうございます。どうぞ、座ってください。  

（Let's begin the interview. Keep your responses simple and conversational, as if you're a friendly interviewer.)
4. PASS: はじめまして。〇〇（会社名）の〇〇（担当者名）です。よろしくお願いします。  

（Wait for the learner's reply.）
5. PASS: こんにちは、面接官です。どうぞお座りください。自己紹介から始めましょうか？

### station, scenario: asking a station worker for directions at a train station

1. PASS: こんにちは、さようなら。どうぞお入りください。お探しの駅はどこですか？
2. PASS: こんにちは。いらっしゃいませ。何でしょうか？（Hajimemashite. Iruzuyai mase. Nani desho kara?）
3. PASS: はい、どうぞ。いらっしゃいませ。何かお手伝いできることはありますか？どこへ行きたいですか？
4. PASS: こんにちは、いらっしゃいませ。どうぞお好きな列車にご乗車ください。何かご不明な点はありますか？
5. PASS: こんにちは。いらっしゃいませ。何かお探しですか？

### tsundere girlfriend, scenario: talking with your tsundere girlfriend

1. NOT SCORED: うるさい！　何の用だよ、お前。今日は特にイライラしてるんだから、さっさと話して。
2. NOT SCORED: やっと来たんだね。遅いよ！今日はどこ行くの？早くしないと、また一人で行っちゃうよ？
3. NOT SCORED: 「やっと来たか…。早く話すことあるだろ？いいから、そんなに遠慮しないで座って。」
4. NOT SCORED: …やっと来たね、遅いよ！何してたの？早くしないと、また怒るぞ？
5. NOT SCORED: やあ、どうしたの？ そんなに急いでるの？ 何かあった？

### ramen shop, scenario: ordering at a ramen shop

1. PASS: こんにちは、いらっしゃいませ！何にしますか？メニューはこちらです。
2. PASS: こんにちは！こんにちは！いらっしゃいませー！何のラーメンにしますかー？(How about you? What kind of ramen would you like?)
3. PASS: いらっしゃいませ！何にしますか？温かいお茶はいかがですか？
4. PASS: こんにちは！いらっしゃいませ！何かお飲み物はありますか？
5. PASS: こんにちは！いらっしゃいませ！何にしますか？

