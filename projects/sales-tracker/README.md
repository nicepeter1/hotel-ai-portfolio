# Regional sales opportunity radar · Sejong–Daejeon–Cheongju

**Live view:** `web/index.html` (built by [`src/market.py`](src/market.py)) — public signals grouped by market trend, each with *when to act, whom to contact, what to offer*. **No hotel data is used**: the view is for any hotel sales team in the region.

| Market trend | Signals | When | To whom → what |
|---|---|---|---|
| International congresses won by Daejeon | PIERS 2027, ICOLD 2027, Carbon 2027 (DCC) | 150–45 days before | Organising committee / PCO → official room block, banquet |
| Major international sport | 2027 FISU World University Games | 365–120 days before | Organising committee, teams, sponsors → room blocks |
| Convention-centre events | DCC public calendar, events of 2+ days | 45–7 days before | Organisers, exhibitors → room blocks |
| Conferences held in the region | 2027 society calendars | 120–30 days before | Secretariat / PCO → delegate block |
| Conferences with no venue yet | 2027 society calendars | 180–90 days before | Secretariat → pitch to host |
| Cheongju airport routes | New routes, winter schedule | 60 days before to 30 after | Travel agents → route packages |
| Public tenders | 나라장터 (collector: `src/g2b.py`) | Posting → deadline | Buying agency / event agency → bid or supply |
| Holidays and school breaks | 2027 national calendar | 45–7 days before | Families, local guests → packages |

Lead times are working assumptions and live in `RULES` in `src/market.py`. Status per opportunity: **late** (usual moment passed, event still ahead), **now**, **soon** (starts within 30 days), **later**.

---

The earlier single-hotel version (synthetic hotel, targets, expected value, backtest) is kept below and still builds `web/hotel.html`.

# Sales 3-month Target & Action Tracker | 세일즈 3개월 목표·액션 트래커

**Live dashboard:** https://claude.ai/artifact/53mzpsyokti7dmv924V7EJ
Status: Phase 2 · first version, Sejong–Daejeon–Cheongju (Dec 2026). The hotel, sales team, accounts and results are fictional; demand signals are public.

## Problem
A hotel sales team knows its monthly target but not, week by week, which business to chase, who should chase it and when — and the result of each call lives in someone's notebook, so nobody learns which actions actually book.

세일즈 팀은 월 목표는 알지만, 이번 주에 어떤 비즈니스를 누가 언제 잡아야 하는지는 매주 새로 정해야 합니다. 액션의 결과도 개인 메모에 남아, 어떤 액션이 실제로 예약으로 이어지는지 배우지 못합니다.

## Five steps | 5단계
| Step | What the tool does |
|---|---|
| ① Target | 3-month targets for business, group and leisure rooms, catering and F&B (last year + 6%), compared with what is on the books plus last year's pickup → the gap per month and segment |
| ② Signal | Public signals for the region: 2027 academic-society meetings (venue undecided or held in the region), multi-day events at Daejeon Convention Center, new Cheongju flight routes, FISU 2027 and ICOLD 2027, and public tenders (나라장터) |
| ③ Action | Each signal becomes an action with an owner, a due date worked back from when that business is decided (conferences 90 days ahead, event blocks 30, route packages 21, tenders before the deadline) and an expected value = chance to book × value. Dormant accounts and target gaps become actions too |
| ④ Track | A log of every action: lead → proposal → booked or lost (with the reason) |
| ⑤ Next | Rules for the next step: no reply for 7 days → follow up · lost on price → re-offer on value · lost on date → alternative dates · long silence → park for 90 days · recent booking → upsell catering and F&B |

Outputs: manager dashboard ([`web/index.html`](web/index.html)), team tracker workbook ([`outbox/sales_tracker.xlsx`](outbox/sales_tracker.xlsx): this week's actions with a status dropdown, targets, accounts, log), Monday brief ([`outbox/weekly_brief.md`](outbox/weekly_brief.md)).

## Measured | 측정
Question: if the team works the top 30% of actions first, which order reaches the most business that actually booked? Booking rates are learned from actions older than 90 days and tested on the 68 newer ones that closed ([`reports/backtest.md`](reports/backtest.md)).

| Order | Booked value reached by the top 30% |
|---|---|
| Expected value (this tool) | **59%** |
| Largest deal first | 62% |
| Oldest first | 27% |

**What it says | 해석**
- Ranking by expected value is far better than working in the order leads arrived (59% vs 27%).
- But it is no better than simply chasing the largest deals first. A booking rate per action type is too coarse; the next version should learn per account and per segment (who books, after how many follow-ups).
- **Caveat:** the outcome log is synthetic. These numbers show the method works as designed, not results of a real sales team.

## Data | 데이터
- [`data/conferences_2027.csv`](data/conferences_2027.csv) — 112 meetings of Korean medical societies in 2027 (date, society, event, venue, region), taken from each society's public website. Used: those whose venue is not decided yet, or that are held in Daejeon, Sejong or Chungcheong.
- Daejeon Convention Center events — shared with [demand alerts](../demand-alerts/data/signals_venues.csv).
- [`data/signals_market.csv`](data/signals_market.csv) — new Cheongju routes, FISU 2027, ICOLD 2027, with news sources.
- Public tenders: [`src/g2b.py`](src/g2b.py) collects 나라장터 notices (which also carry agencies' own e-procurement systems and school trip/lodging tenders) through the free data.go.kr Open API, filtered to the region and to hotel-related words (숙박, 수련, 수학여행, 워크숍, 세미나, 행사 …). Run `./run_g2b.command`: it asks for your own API key and never saves it. Until it has run, [`data/g2b_sample.csv`](data/g2b_sample.csv) holds **fictional** examples in the same format.
- All sources, what each gives a hotel and their status: [`data/signal_sources.md`](data/signal_sources.md).
- Hotel, team, accounts, history, on-the-books and outcome log: generated by [`src/model.py`](src/model.py) and [`src/engine.py`](src/engine.py) with fixed seeds.
- Not yet covered: competitor openings in the region (none announced for this window in public news).

## Run it | 실행
```bash
cd projects/sales-tracker
python src/run.py                    # today = 2026-12-21
python src/run.py --today 2027-01-04
```
Needs Python 3 only (openpyxl just for the .xlsx export).

All data is public or synthetic. No guest, hotel or company data is used.
모든 데이터는 공공 데이터와 가상 데이터로 만들고 테스트했습니다.
