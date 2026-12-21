# Findings (synthetic data, scored against planted truth)

## Actions

| Action | Outlet | True revenue effect | Model estimate (95% CI) | Model verdict | Naive before/after | Naive verdict |
|---|---|---|---|---|---|---|
| 봄 시즌 디너 메뉴 (디저트 코너 강화) | 파인 키친 디너 | +10.2% | +14.5% (+9.3% ~ +19.9%) | 효과 있음 ✅ | +17.1% | 효과 있음 ✅ |
| 와인 인플루언서 3인 방문·릴스 | 코르크 바 | +13.4% | +20.7% (+8.8% ~ +33.9%) | 효과 있음 ✅ | +34.5% | 효과 있음 ✅ |
| 라운지 음료 20% 할인 | 리버 라운지 | -8.2% | -8.5% (-13.9% ~ -2.8%) | 매출 감소 ✅ | -21.5% | 매출 감소 ✅ |
| 카드사 조식 15% 청구할인 (주말) | 파인 키친 조식 | +0.0% | +1.8% (-3.8% ~ +7.8%) | 효과 불분명 ✅ | +10.3% | 효과 있음 ❌ |
| 직장인 런치 SNS 광고 | 파인 키친 런치 | +9.0% | +5.5% (-1.9% ~ +13.5%) | 효과 불분명 ❌ | +26.5% | 효과 있음 ✅ |
| 가을 시즌 디너 메뉴 | 파인 키친 디너 | +0.0% | +5.4% (+0.1% ~ +10.9%) | 효과 있음 ❌ | -3.4% | 매출 감소 ❌ |

Model verdicts correct: 4/6 · naive before/after correct: 4/6

## Review signals

- 코르크 바 · 서비스: 2025-03-10 ~ 2025-03-30, complaint rate 2% → peak 25%, weekend share 33%
- 파인 키친 조식 · 대기: 2026-07-27 ~ 2026-10-18, complaint rate 2% → peak 21%, weekend share 75%

Planted issue found: True (detected from week of 2026-07-27, true start 2026-08-01); weekend cover effect -5.9% (CI -9.6% ~ -2.0%), true -8%
False review signals: 1
