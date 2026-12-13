# Eval: rules tagger · test split (20 reviews)

| Metric | Score |
|---|---|
| Aspect precision | 91% |
| Aspect recall | 94% |
| Aspect F1 | 92% |
| Polarity accuracy (on correctly found aspects) | 97% |
| Review fully correct (all aspects + polarity) | 75% |

## Per aspect (TP / FP / FN)

| Aspect | TP | FP | FN |
|---|---|---|---|
| cleanliness | 4 | 0 | 0 |
| location | 2 | 0 | 0 |
| room | 2 | 1 | 1 |
| breakfast | 2 | 0 | 0 |
| noise | 3 | 1 | 0 |
| service | 4 | 1 | 1 |
| value | 3 | 0 | 0 |
| facilities | 3 | 0 | 0 |
| view | 3 | 0 | 0 |
| checkin | 3 | 0 | 0 |

## Reviews not fully correct

| id | review | gold | predicted |
|---|---|---|---|
| 31 | Overpriced for such a small room. | room- value-  | value-  |
| 33 | 침대 시트에 얼룩이 있었어요. 교체 요청했는데 그대로였어요. | cleanliness- service-  | cleanliness- room-  |
| 38 | 가격은 저렴한데 그만큼 시설이 낡았어요. | facilities- value+  | facilities- value-  |
| 49 | 체크인 안내 문자가 친절하게 와서 찾아가기 쉬웠어요. | checkin+  | checkin+ service+  |
| 50 | 직원이 제 개인정보를 큰 소리로 말해서 불쾌했어요. 사과도 없었어요. | service-  | noise- service-  |
