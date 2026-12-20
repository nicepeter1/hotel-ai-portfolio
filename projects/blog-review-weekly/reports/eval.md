# Evaluation (synthetic gold labels)

- Relevance filter: 24 kept correctly, 0 off-topic kept, 0 relevant dropped
- Opinions in the window: 33
- Fully correct (category + positive/improvement): 32/33 (97%)
- Wrong category: 0 · wrong polarity: 1 · missed: 0
- Extra opinions not in gold: 0

## Errors

| Type | Sentence | Gold | Predicted |
|---|---|---|---|
| 긍·부정 틀림 | 조식이 비싸지 않을까 걱정했는데 막상 먹어보니 전혀 아깝지 않았어요. | 조식/pos | 조식/neg |

- Held-out fully correct: 0/20 (0%) · category correct: 0/20

## Held-out (20 sentences written after the rules were frozen)

| Sentence | Gold | Predicted |
|---|---|---|
| 아침 식사로 나온 죽이 속이 편해서 좋았어요. | 조식/pos | 미분류 |
| 조식당 테이블 정리가 늦어서 빈자리가 없었어요. | 조식/neg | 미분류 |
| 브런치 메뉴 중 에그베네딕트는 다시 먹고 싶어요. | 조식/pos | 미분류 |
| 점심 세트에 나온 샐러드는 평범했어요. | 런치/neg | 미분류 |
| 런치 가격이 착해서 동료들이랑 또 오기로 했어요. | 런치/pos | 미분류 |
| 저녁 코스 마지막 디저트가 너무 달았어요. | 디너/neg | 미분류 |
| 디너 서버분이 메뉴 설명을 자세히 해주셔서 감동했어요. | 디너/pos | 미분류 |
| 방이 생각보다 작았지만 동선은 효율적이었어요. | 객실/neg | 미분류 |
| 창밖으로 보이는 강 풍경 덕분에 힐링했어요. | 객실/pos | 미분류 |
| 에어컨 소음 때문에 밤에 두 번 깼어요. | 객실/neg | 미분류 |
| 베개가 높이별로 준비되어 있어서 세심하다고 느꼈어요. | 객실/pos | 미분류 |
| 라운지 디저트는 비주얼은 예쁜데 맛은 그냥 그랬어요. | 카페·라운지/neg | 미분류 |
| 카페 직원분이 아이 음료를 따로 챙겨주셨어요. | 카페·라운지/pos | 미분류 |
| 와인 리스트가 생각보다 짧아서 고를 게 많지 않았어요. | 와인바/neg | 미분류 |
| 바 분위기가 조용해서 대화 나누기 좋았어요. | 와인바/pos | 미분류 |
| 수영장 물이 조금 차가웠어요. | 부대시설/neg | 미분류 |
| 발렛 주차가 빨라서 시간 아꼈어요. | 부대시설/pos | 미분류 |
| 레이트 체크아웃 요청을 흔쾌히 들어주셨어요. | 서비스/pos | 미분류 |
| 체크인할 때 객실 업그레이드 안내가 없어서 섭섭했어요. | 서비스/neg | 미분류 |
| 컨시어지가 택시를 바로 불러주셔서 편리했어요. | 서비스/pos | 미분류 |
