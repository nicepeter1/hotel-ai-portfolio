# Eval: llm tagger · test split (20 reviews)

| Metric | Score |
|---|---|
| Aspect precision | 97% |
| Aspect recall | 100% |
| Aspect F1 | 98% |
| Polarity accuracy (on correctly found aspects) | 100% |
| Review fully correct (all aspects + polarity) | 95% |

## Per aspect (TP / FP / FN)

| Aspect | TP | FP | FN |
|---|---|---|---|
| cleanliness | 4 | 0 | 0 |
| location | 2 | 0 | 0 |
| room | 3 | 0 | 0 |
| breakfast | 2 | 0 | 0 |
| noise | 3 | 0 | 0 |
| service | 5 | 1 | 0 |
| value | 3 | 0 | 0 |
| facilities | 3 | 0 | 0 |
| view | 3 | 0 | 0 |
| checkin | 3 | 0 | 0 |

## Reviews not fully correct

| id | review | gold | predicted |
|---|---|---|---|
| 49 | 체크인 안내 문자가 친절하게 와서 찾아가기 쉬웠어요. | checkin+  | checkin+ service+  |
