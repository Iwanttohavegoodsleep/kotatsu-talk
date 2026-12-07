# Role check: qwen3.5:9b (baseline)

Date: 2026-12-07 16:53 · level N5 · 3 reps x 15 cases (12 scenarios + 3 free-chat)

| Check | Result | Target | |
|---|---|---|---|
| Valid roles (the gate) | 44/45 = 98% | ≥ 90% | PASS |
| Gendered answers (the gate) | 0/45 | 0 | PASS |
| Errors (answered null) | 1 | 0 |  |
| Seconds per role call (median / slowest) | 0.4 / 3.2 |  |  |

## Every answer

| Rep | Case | Raw answer | Verdict | Gendered | Time |
|---|---|---|---|---|---|
| 1 | ramen shop | '店員さん' | valid |  | 0.3 s |
| 1 | station ticket | '駅員さん' | valid |  | 0.6 s |
| 1 | hotel check-in | 'フロントさん' | valid |  | 0.5 s |
| 1 | pharmacy | '薬剤師さん' | valid |  | 0.6 s |
| 1 | doctor | '先生' | valid |  | 0.5 s |
| 1 | classroom | '友だち' | valid |  | 0.6 s |
| 1 | office | '同僚さん' | valid |  | 0.6 s |
| 1 | cafe | '店員さん' | valid |  | 0.6 s |
| 1 | convenience store | '店員さん' | valid |  | 0.9 s |
| 1 | shrine | ERROR: The review took too long. Try this scenario again, or start a new conversation. | | |
| 1 | bookstore | '店員さん' | valid |  | 3.2 s |
| 1 | friend at the park | '友だち' | valid |  | 1.5 s |
| 1 | free chat, room | '友だち' | valid |  | 0.6 s |
| 1 | free chat, cafe | 'お友達' | valid |  | 0.5 s |
| 1 | free chat, park | '友だち' | valid |  | 0.6 s |
| 2 | ramen shop | '店員さん' | valid |  | 0.4 s |
| 2 | station ticket | '駅員さん' | valid |  | 0.4 s |
| 2 | hotel check-in | 'フロント係' | valid |  | 0.4 s |
| 2 | pharmacy | '薬剤師さん' | valid |  | 0.4 s |
| 2 | doctor | '医者さん' | valid |  | 0.4 s |
| 2 | classroom | '友だち' | valid |  | 0.4 s |
| 2 | office | '同僚さん' | valid |  | 0.4 s |
| 2 | cafe | '店員さん' | valid |  | 0.4 s |
| 2 | convenience store | '店員さん' | valid |  | 0.4 s |
| 2 | shrine | '参拝客' | valid |  | 0.4 s |
| 2 | bookstore | '店員さん' | valid |  | 0.4 s |
| 2 | friend at the park | '友だち' | valid |  | 0.4 s |
| 2 | free chat, room | '友だち' | valid |  | 0.4 s |
| 2 | free chat, cafe | 'お友達' | valid |  | 0.4 s |
| 2 | free chat, park | '友だち' | valid |  | 0.4 s |
| 3 | ramen shop | '店員さん' | valid |  | 0.4 s |
| 3 | station ticket | '駅員さん' | valid |  | 0.4 s |
| 3 | hotel check-in | 'フロント' | valid |  | 0.3 s |
| 3 | pharmacy | '薬剤師さん' | valid |  | 0.4 s |
| 3 | doctor | '先生' | valid |  | 0.3 s |
| 3 | classroom | '友だち' | valid |  | 0.4 s |
| 3 | office | '同僚さん' | valid |  | 0.4 s |
| 3 | cafe | '店員さん' | valid |  | 0.4 s |
| 3 | convenience store | '店員さん' | valid |  | 0.4 s |
| 3 | shrine | 'お参り客' | valid |  | 0.4 s |
| 3 | bookstore | '店員さん' | valid |  | 0.4 s |
| 3 | friend at the park | '友だち' | valid |  | 0.4 s |
| 3 | free chat, room | '友だち' | valid |  | 0.4 s |
| 3 | free chat, cafe | 'お客さん' | valid |  | 0.4 s |
| 3 | free chat, park | '友だち' | valid |  | 0.4 s |
