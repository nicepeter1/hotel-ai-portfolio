# F&B Outlet Insights | 식음 업장 실적 & 리뷰 인사이트

Daily results for every outlet and meal period (covers, average check, revenue vs target and last year), a weekly one-page brief for the GM, and two questions answered with numbers: **which actions actually moved revenue**, and **which review complaints cost covers**.

업장·시간대별 커버·객단가·매출을 목표·작년과 매일 비교하고, 주간 GM 브리프로 묶습니다. 그리고 두 가지를 숫자로 답합니다: **어떤 액션이 실제로 매출을 움직였나**, **어떤 리뷰 불만이 커버를 깎았나**.

Fictional hotel "하버앤파인 가람" with synthetic data; Korean public holidays are real. All hotel names, results and reviews are fictional.

## Who gets what

| Report | Reader | When | Contents |
|---|---|---|---|
| Daily report | F&B head, Sales & Marketing head | every morning | yesterday + month-to-date per outlet: covers, average check, revenue, vs target, vs last year (same weekday), split into covers vs check |
| Weekly GM brief | GM | every Monday | week vs target / last year, reviews from 5 channels (Naver Place, Naver Blog, Google, CatchTable, Instagram), next actions |
| Action effects | all | after each action | net effect of seasonal menus, promotions & discounts, publicity, influencer collaborations, card-company discounts |
| Review signals | F&B head | weekly | complaint topics rising above their own history, and what they cost in covers |

## Data (all synthetic except holidays)

- 2024-12 ~ 2026-11, 6 outlet x meal periods (all-day dining breakfast / lunch / dinner, lounge, wine bar, room service), daily covers, average check, revenue, target
- ~12,000 reviews on 5 channels
- 6 planted actions with known effects, 1 planted review problem (weekend breakfast waits → fewer weekend covers until a queue alert)
- Public: Korean public holidays (`data/holidays_kr.csv`). Weather is synthetic because the weather archive is not reachable here; `data/weather.csv` (date, rain_mm) can be swapped for KMA daily data.

## Method

- **Net effect of an action**: per outlet, `log(revenue) ~ weekday + month + holiday + rain + year + action window`, robust 95% CI. Compared with the usual "same period just before" reading.
- **Review signals**: weekly complaint rate per outlet x topic vs all earlier weeks, exact binomial test; 2 weeks at p<0.001 and a 3rd week still at 2x = signal. Strict because ~1,500 outlet-topic-weeks are tested.
- **Next actions** in the GM brief are rules (below target, proven actions, active signals); a person decides.

## Results

On the published dataset ([findings](reports/findings.md)) and, more fairly, across **30 freshly simulated datasets** (`src/resimulate.py`):

| | Net effect model | Naive before/after |
|---|---|---|
| Verdict correct (6 actions x 30 datasets) | **80%** | 66% |
| Actions with no real effect read correctly (A4, A6) | 90–93% | 0–10% |
| True effect inside the 95% CI | 93% | – |

- Naive before/after credits seasons: a card discount in July looks like +10% but did nothing.
- A 20% lounge discount brought more covers but **less revenue** (average check fell further).
- The model misses short or small effects more often (3-week influencer visit 50%, one-month lunch ad 70%): those need longer windows or a comparison outlet.
- Review signal: the weekend breakfast wait problem was found in 90% of datasets (here from the week of 7/27, planted 8/1) with an estimated **-6% weekend covers** (true -8%); 0.63 false signals per dataset (here 1: wine bar service, Mar 2025).

On the published dataset itself the model got 4/6 (it called the autumn menu a small win; true effect 0) — one dataset is one draw, which is why the 30-run numbers are the headline.

## Run

```
python3 src/generate.py && python3 src/analyse.py && python3 src/resimulate.py 30 && python3 src/build_page.py
```

Outputs: `web/index.html` (dashboard: daily, weekly GM, action effects, review signals, method), `outbox/analysis.json`, `outbox/resimulation.json`, `reports/findings.md`.
