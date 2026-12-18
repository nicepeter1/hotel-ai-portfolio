# Rule baseline vs LLM tagger · test split (20 held-out reviews)

| Metric | Rules | LLM (claude-sonnet-5-5) |
|---|---|---|
| Aspect precision | 91% | 97% |
| Aspect recall | 94% | 100% |
| Aspect F1 | 92% | 98% |
| Polarity accuracy | 97% | 100% |
| Review fully correct | 75% (15/20) | **95% (19/20)** |

## Every review where at least one tagger was wrong

| id | review | gold | rules | LLM |
|---|---|---|---|---|
| 31 | Overpriced for such a small room. | room- value- | value- ❌ | room- value- ✅ |
| 33 | 침대 시트에 얼룩이 있었어요. 교체 요청했는데 그대로였어요. | cleanliness- service- | cleanliness- room- ❌ | cleanliness- service- ✅ |
| 38 | 가격은 저렴한데 그만큼 시설이 낡았어요. | facilities- value+ | facilities- value- ❌ | facilities- value+ ✅ |
| 49 | 체크인 안내 문자가 친절하게 와서 찾아가기 쉬웠어요. | checkin+ | checkin+ service+ ❌ | checkin+ service+ ❌ |
| 50 | 직원이 제 개인정보를 큰 소리로 말해서 불쾌했어요. 사과도 없었어요. | service- | noise- service- ❌ | service- ✅ |
