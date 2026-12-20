# Findings: Harbour & Pine Hotels booking funnel (synthetic)

> All data is synthetic. Built to practise the work of a hotel digital product & data role: explore unfamiliar data, validate it, find what is broken, read experiments, and decide what to do next.

## 1. Baseline (clean data)

82,902 sessions over 8 weeks (26 Oct – 20 Dec 2026) after removing 7,109 bot sessions and 896 duplicate events.

| Step | Share of sessions |
|---|---|
| search | 62.3% |
| rooms_view | 48.6% |
| rate_select | 22.2% |
| guest_details | 14.2% |
| payment | 10.4% |
| booked | 9.0% |

By market (booked / sessions):

| Market | Sessions | Booked | Revenue (USD) |
|---|---|---|---|
| KR | 19,789 | 8.09% | 739,661 |
| JP | 18,280 | 9.22% | 723,761 |
| IN | 13,318 | 9.15% | 469,624 |
| SG | 11,749 | 9.43% | 458,886 |
| TH | 9,922 | 8.80% | 449,729 |
| AU | 9,844 | 9.58% | 436,665 |

## 2. Data quality — fix before trusting any number

- **Duplicate events:** IN iOS app sends every `search` twice from 2026-11-16 (896 extra events). Searches per session jumped from 0.67 to 1.36; an event-count funnel would show more searches than landings. Likely cause: app SDK update. Fix: de-duplicate on (session, event, timestamp) and raise with the app team.
- **Bot traffic:** 7,109 sessions from `dealsaggregator.example` with a script user agent, 7–13 Dec, SG only, landing page only. Bots were 82% of SG sessions that week and cut reported SG conversion from 10.53% to 1.91%. Fix: filter by user agent, block the referrer.

## 3. Anomaly — something broke

- **JP Android app, payment step:** from the week starting 2026-11-30, payment → booking fell from 91% to 50% and stayed down every week after (exact binomial p < 0.01 each week). No other market or platform stayed down, which points at a release, not demand. Recommendation: roll back or hotfix the Android payment flow for the `ja` locale; estimate lost bookings and tell the JP market team.
- Rule: a cell is **confirmed** when it is below its own baseline two weeks in a row (p < 0.01 each); one week alone is **watch**, because with ~30 payments a week per cell, single bad weeks happen by chance.
- On watch only (one week, then back to normal): IN web_mobile (week of 2026-11-16), KR app_android (week of 2026-11-16). No action beyond a look at release notes.

## 4. Localisation — a product opportunity

- Korean visitors who land on an **English-only** room page move on to a rate 37.7% of the time, vs 46.3% on a Korean page (-18.5% relative, p < 0.001). Osaka and Bangkok have no Korean room pages.
- Caveat: page language is not randomised (it depends on the hotel), so part of the gap could be the hotels themselves. Next step: translate the two hotels' room pages and test it, rather than assume the full gap.

## 5. Experiment — total price up front (B) vs nightly rate (A)

- Sample ratio check: p = 0.63 (no imbalance).
- **Primary metric, room view → rate select:** A 46.2%, B 47.1%, **+1.8% relative** (95% CI -0.5 to +2.2 pts, p = 0.217).
- Booking conversion: A 9.01%, B 9.09% (p = 0.76). Revenue per session: A $40.34, B $40.35.
- **Power:** with ~10,548 room views per arm the test can only detect a lift of about 4% relative (80% power). A 3% lift needs ~20,264 per arm, about 54 days at this traffic; it has run 28.
- **Recommendation: keep running, don't call it.** The interval still allows anything from about -1% to +5%, and a 3% lift on this step is worth having. Calling it 'no effect' now would be the wrong decision. Run to the planned length, then decide on the primary metric with booking conversion as a guardrail.

## 6. AI chat concierge — don't trust the naive number

- Naive view: sessions that **opened** chat booked x2.3 as often. That is mostly selection — people only see chat on a room page, so they were already further down the funnel.
- Fair view (chat was switched on at random for half of web sessions): rate select → guest details 62.0% without vs 66.4% with chat, **7.1% relative** (p < 0.001).
- Recommendation: keep chat; report the randomised effect, not the naive one; next test what chat answers (price, cancellation, location) to see where the lift comes from.

## 7. Did the analysis find what was planted?

The generator plants six issues and writes the truth to `data/ground_truth.json`. This check runs every time.

| Issue | Caught | Detail |
|---|---|---|
| JP Android payment bug (from 2026-11-30) | yes | first alert week starting 2026-11-30 · no false confirmed alerts · watch only: IN web_mobile, KR app_android |
| IN iOS duplicate search events (from 2026-11-16) | yes | 896 duplicates found, 896 planted |
| SG bot referral spike (2026-12-07..13) | yes | 7109 bot sessions removed, 7109 planted |
| KR English-only room pages | yes | estimated x0.82 vs true x0.78 |
| A/B: total price up front | no | estimated +1.8% vs true +6%. Missed: at this sample a true +6% is caught 98% of the time, and this run landed low. The report does not claim 'no effect'; it asks to keep running |
| AI chat effect (randomised flag) | yes | estimated +7.1% vs true +5%; naive booked ratio x2.3 |

---
All data is public or synthetic. Built and tested without any guest, hotel or company data.
모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다.
