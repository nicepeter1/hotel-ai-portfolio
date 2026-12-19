# Commercial AI for Hotels | 호텔 커머셜 AI 로드맵

**Goal:** give a hotel's commercial team (Sales, Marketing, Revenue, F&B) one connected set of AI tools that sets targets, says which action to take and when, tracks what each action delivered, and suggests the next one, so no business is missed and new business is found.

**목표:** 세일즈·마케팅·레비뉴·식음 팀이 하나로 연결된 AI 도구로 목표를 정하고, 언제 어떤 액션을 할지 안내받고, 액션의 성과를 추적해 다음 액션으로 이어 가도록 합니다. 놓치는 비즈니스 없이 지키고(secure), 새로운 비즈니스를 발굴하는 것이 목적입니다.

Written from the point of view of a commercial director: one person accountable for rooms, catering and F&B revenue, and for what guests say afterwards.

> **Data principle | 데이터 원칙**
> Everything in this repository is built and tested on **public or synthetic data only**. No guest, hotel or company data is used. Where a module needs hotel data (PMS, reservations, F&B bookings), it runs on synthetic data shaped like a typical export.
> 이 저장소의 모든 작업은 **공공 데이터 또는 가상 데이터로만** 만들고 테스트합니다. 고객·호텔·회사 데이터는 사용하지 않습니다.

---

## How the four modules work together | 네 모듈의 연결

```
                 ┌───────────────────────────────┐
                 │  Commercial data layer         │
                 │  targets · forecast · actuals  │
                 │  public demand signals · DB    │
                 └──────────────┬────────────────┘
        ┌───────────────┬───────┴───────┬────────────────┐
        ▼               ▼               ▼                ▼
   ① SALES         ② MARKETING      ③ REVENUE         ④ F&B
   targets →       3 pillars →      pricing +         outlet pace +
   actions →       actions →        demand alerts ──► review insights
   results         results          to Sales & Mktg
        └───────────────┴───────┬───────┴────────────────┘
                                ▼
                 Weekly commercial brief + action tracker
                 (a person approves every action)
```

Every module follows the same loop: **Target → Signal → Action → Result → Next action.**
A person approves every action. Nothing reaches a guest or a client without approval.

---

## ① Sales | 세일즈

**Question it answers:** for the next 3 months, what business should we target in rooms (leisure, business, group), catering and F&B, which actions should we take and when, and did they work?

| Step | What the tool does |
|---|---|
| Target | Sets 3-month targets by segment (leisure / business / group rooms, catering, F&B) from history, pace and market signals |
| Signal | Watches the market: competitor activity, events, government tenders, conferences, flight and travel trends |
| Action | Builds an action plan with timing: who to call, which accounts to re-activate, which events to pitch, when |
| Track | Logs each action and its result (lead, proposal, booking, lost) |
| Next | Suggests the next action from what worked: follow up, change the offer, or drop the lead |

**Scaling | 확장:** starts with one hotel, then extends to a **regional view**: hotels selected in each region, the business each one targets, their action plans and results, side by side.

## ② Marketing | 마케팅

Three pillars, each with categories, actions and measured results (quantitative and qualitative).
세 가지 축을 기준으로, 축마다 세부 카테고리별 액션과 성과(정량·정성)를 관리합니다.

### Pillar 1. Get found | 알리기 (awareness)
| Category | Example actions | Quantitative | Qualitative |
|---|---|---|---|
| Search & AI search | Naver/Google search content, structured hotel info so AI assistants can find and describe the hotel | search rank, impressions, AI-answer mentions | how the hotel is described |
| Social & content | Instagram, short video, blog series | reach, saves, follower growth | comment themes |
| PR & partnerships | Media, influencers, tourism boards, airlines, local festivals | coverage count, partner referrals | tone of coverage |
| Local & B2B presence | City, university, business-park and event-organiser channels | leads from each channel | partner feedback |

### Pillar 2. Get booked | 연결하기 (conversion)
| Category | Example actions | Quantitative | Qualitative |
|---|---|---|---|
| Direct booking | Website and booking-engine funnel fixes, offers for direct bookers | conversion rate, direct share | friction points found |
| OTA & channels | Listing copy and photos, ranking, rate parity | listing score, ranking, OTA conversion | content gaps vs competitors |
| Packages & promotions | Offer design and launch timing tied to demand alerts | package pickup, revenue per offer | which offers guests mention |
| CRM & loyalty | Repeat-guest and lapsed-guest campaigns | repeat rate, campaign revenue | reasons guests return |

### Pillar 3. Get loved | 경험 (experience)
| Category | Example actions | Quantitative | Qualitative |
|---|---|---|---|
| Reviews & ratings | Reply to every review with approval, tag aspects | rating, review volume, reply time | strengths and complaints by aspect |
| Guest voice | Surveys, enquiries and complaints in one view | issues per 100 stays | recurring themes |
| UGC & advocacy | Encourage and reuse guest photos and posts | UGC volume | what guests choose to share |
| Service recovery | Route fixes to the right team, close the loop | time to fix, repeat complaints | before/after review tone |

## ③ Revenue | 레비뉴

**Question it answers:** to close each month on target (by segment, vs forecast, vs last year), what should each room type sell at today, and what demand is coming that Sales and Marketing should act on?

| Step | What the tool does |
|---|---|
| Position | Daily price positioning by room type against target, forecast and last year |
| Pace | Month-to-date and forward pace by segment; gap to target in rooms and revenue |
| Alert | Flags dates when group, business or leisure demand rose in past years or is rising now, early enough to act |
| Hand-off | Sends each alert to Sales and Marketing with a suggested action (pitch groups, launch an offer, hold rate) |
| Close | Month-end view: what moved the result, what to repeat next month |

## ④ F&B | 식음

**Question it answers:** for each outlet, are reservations and revenue on track against target and history, what action is needed, and what do guests say?

| Step | What the tool does |
|---|---|
| Pace | Reservations and covers by outlet vs target and the same period in past years (from a reservation-system export) |
| Gap | Revenue still needed to reach target, by outlet and week |
| Action | Suggested actions per outlet: promotions, partnerships, timing, staffing notes |
| Reviews | Public reviews per outlet tagged into strengths and fixes (the Reviews to Revenue engine) |

---

## Public data sources | 활용할 공공 데이터

| Source | Used for |
|---|---|
| Korea Tourism Data Lab (한국관광 데이터랩) | regional visitor demand, seasonality, spending |
| Public Data Portal (공공데이터포털) | festivals, events, holidays, regional statistics |
| Korea Meteorological Administration (기상청) | weather as a demand signal |
| KONEPS (나라장터) public tenders | government events and conferences as group leads |
| Airport and airline statistics | inbound travel trends |
| Synthetic hotel data | PMS, reservation, F&B and CRM data, generated to look like real exports |

Public sources are used within their terms of use. Anything that would need hotel or guest data stays synthetic in this repository.

---

## Roadmap | 로드맵

| Phase | Scope | Status |
|---|---|---|
| 0 | **Reviews to Revenue**: review tagging, eval set, approval queue | ✅ Done ([results](projects/reviews-to-revenue/)) |
| 1 | **Revenue demand alerts** on public demand signals + synthetic hotel history | ✅ First version ([results](projects/demand-alerts/)) |
| 2 | **Sales 3-month target & action tracker** (single hotel) | ✅ First version, Sejong–Daejeon–Cheongju ([results](projects/sales-tracker/)) |
| 3 | **Marketing pillar tracker** (3 pillars, categories, KPIs) | Planned |
| 4 | **F&B outlet pace + review insights** | Planned |
| 5 | **Weekly commercial brief** joining all four modules | Planned |
| 6 | **Regional view**: several hotels per region, targets, actions and results | Planned |

How each module is built: one workflow at a time, a labelled test set and published scores, and a person approving every action.
