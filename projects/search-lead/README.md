# Search Signal Lab · No.05

**Travelers went up. Searches went down.**
Is search volume still a demand signal when guests can ask an AI, watch short videos or open a travel app instead?

여행객은 늘었는데, 검색은 줄었다. AI·숏폼·여행 앱이 있는 시대에도 검색량은 여전히 수요 신호일까?

- Dashboard: `web/index.html` (EN/KO)
- Video: `assets/Search_Signal_Lab_No05_EN.mp4` (71 s, 4:5)

## Result

| | Jan–Nov 2019 | Jan–Nov 2026 | Change |
|---|---|---|---|
| Japanese visitors to Korea (official) | 3,016,350 | 3,885,119 | **+28.8%** |
| Google searches for ‘韓国旅行’ (Korea trip) in Japan | index | index | **−33.1%** |
| Searches per traveler | | | **−48.1%** |

- **1 of 10 search series passes all four checks: Japan’s ‘韓国旅行’.** ‘韓国旅行’ per traveler sits 51% below its 2016–19 trend (95% CI −86% to −7%).
- **Some booking-stage searches still track demand.** In Japan ‘ソウル ホテル’ rose with travelers (+29.5% vs +28.8%). In Korea, Naver searches for Jeju rent-a-car moved with Jeju arrivals more closely than before COVID (year-over-year correlation 0.68 → 0.89). Not all: Naver ‘제주 숙소’ per traveler is 66% below its old trend, and Jeju flight searches correlate less than before (0.72 → 0.64).
- **Taiwan** searches per traveler were already falling before COVID; the 2025–26 level is close to where that old trend points (−7%, not significant).
- **Not proof that AI caused it.** AI answers, short video and travel apps all grew in the same years.

## Robustness checks

A result counts only if it passes all four. Monthly data, month-of-year controls, COVID months (2020-02 to 2022-12) dropped, bootstrap by calendar year (2,000 resamples).

1. **Break after 2023**: did the yearly slope of search-per-traveler change? (`src/verify.py`)
2. **Below the old trend**: 2025–26 level vs the 2016–19 trend extended; avoids the 2023 recovery bounce. (`src/verify2.py`)
3. **Placebo**: a fake break in 2018 must show nothing.
4. **Outliers**: drop one-off spikes (> 2.5× the 12-month median).

Google share check: generic ‘ホテル’ searches in Japan changed −1% (2019 → 2026), so the Korea-specific drop is not just Google's overall mix.

## The first attempt (kept on purpose)

I started with Jeju and Google Trends only and asked whether search predicts next month's arrivals. It barely helped (error 4.9% → 4.4% for rent-a-car, worse for other queries; `src/analyze.py`, `data/results.json`). That failure led to the better question above: use each market's own search engine, and look at search *per traveler*.

## Data (all public)

| File | Source |
|---|---|
| `data/kto_arrivals_by_country_monthly.csv` | Korea Tourism statistics, arrivals by nationality (know.tour.go.kr), read on screen |
| `data/cju_domestic_arrivals_monthly.csv` | Airportal, domestic arrivals at Jeju (airportal.go.kr), read on screen |
| `data/gt_inbound_*.csv`, `data/google_trends_jeju_kr_monthly.csv`, `data/gt_anchor_yearly.csv` | Google Trends, read from the chart's data table |
| `data/naver_trend_jeju_monthly.csv` | NAVER API HUB search-trend API, fetched with `src/naver_trend.py` on my own Mac (one topic per request; keys typed hidden, never stored) |

US and Singapore Google data are kept but excluded: a late-2025 spike in ‘korea travel’ searches (5–10×) did not match arrivals (+10–20%), which suggests news-driven searches.

## Limits

- 10 search series × 2 tests: about one false positive is expected by chance. Treat the Japan result as a strong lead, not proof.
- Confidence intervals rest on only 4 pre-COVID years (about 31 distinct bootstrap resamples) and are approximate; the old trend is extended 6–10 years ahead. The placebo check also has only 4 years, so it has little power.
- The Google share check rests on one generic term (‘ホテル’ −1%); generic ‘weather’ searches rose over the same years.
- Timing, not cause.
- Google Trends is a share of all Google searches, not a count. Naver is count-based.
- Air arrivals are a proxy for hotel demand, not hotel bookings.

## Reproduce

```bash
python3 src/verify.py      # break, placebo, outlier checks -> data/verify.json
python3 src/verify2.py     # vs old trend -> data/verify_gap.json
python3 src/build_web.py   # dashboard -> web/index.html
```

---
All data is public or synthetic. Built and tested without any guest, hotel or company data.
모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다.

Peter (Yousok) Joun · [linkedin.com/in/nicepeter](https://www.linkedin.com/in/nicepeter)
