# Eval: rules tagger · dev split (30 reviews)

| Metric | Score |
|---|---|
| Aspect precision | 98% |
| Aspect recall | 96% |
| Aspect F1 | 97% |
| Polarity accuracy (on correctly found aspects) | 100% |
| Review fully correct (all aspects + polarity) | 93% |

## Per aspect (TP / FP / FN)

| Aspect | TP | FP | FN |
|---|---|---|---|
| cleanliness | 8 | 0 | 0 |
| location | 5 | 0 | 0 |
| room | 5 | 0 | 1 |
| breakfast | 4 | 0 | 0 |
| noise | 5 | 0 | 0 |
| service | 7 | 0 | 0 |
| value | 4 | 0 | 0 |
| facilities | 5 | 1 | 0 |
| view | 5 | 0 | 0 |
| checkin | 3 | 0 | 1 |

## Reviews not fully correct

| id | review | gold | predicted |
|---|---|---|---|
| 5 | 가격 대비 방이 좁아요. 그래도 청소 상태는 괜찮았습니다. | cleanliness+ room- value-  | cleanliness+ value-  |
| 15 | 예약한 오션뷰 방이 아니라 주차장 뷰 방을 줬어요. 환불 요청합니다. | checkin- view-  | facilities- view-  |
