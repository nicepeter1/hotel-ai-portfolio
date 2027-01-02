# Hotel AI Portfolio

AI tools for a hotel's commercial team (Sales, Marketing, Revenue and F&B), by **Peter (Yousok) Joun**: a hotel Director of Sales & Marketing (12+ years in hotels, OTA and travel tech) who keeps building and testing the AI his work needs.

호텔 커머셜 팀(세일즈·마케팅·레비뉴·식음)을 위한 AI 도구를, 현직 세일즈·마케팅 디렉터가 직접 만들고 테스트하는 저장소입니다.

**Where this is going → [VISION.md](VISION.md)**: one connected set of tools that sets targets, says which action to take and when, tracks results, and starts from one hotel before growing to a regional view.

- Portfolio: https://claude.ai/artifact/7dygksXiT6ssHJKzZBj4c4
- LinkedIn: https://www.linkedin.com/in/nicepeter/

## Data principle | 데이터 원칙

Every project here uses **public data** (e.g. Korea Tourism Data Lab, public data portals) or **synthetic (fictional) data** only.
No employer, client or guest data is ever stored in this repository.

모든 프로젝트는 공공 데이터(한국관광 데이터랩, 공공데이터포털 등) 또는 가상 데이터만 사용합니다. 회사·고객 데이터는 절대 포함하지 않습니다.

## Projects

| Project | What it does | Status |
|---|---|---|
| [Reviews to Revenue](projects/reviews-to-revenue/) | Tags guest reviews from 8 sales channels (Yanolja, Yeogi Eottae, Agoda, Trip.com, Booking.com, Expedia, Google, Naver), highlights each channel, ranks fixes by revenue impact and queues reply drafts for manager approval. Held-out test: LLM 95% vs keyword baseline 75% fully correct | ✅ Phase 3 · by channel |
| [Demand alerts](projects/demand-alerts/) | Joins public event and holiday calendars (COEX, BEXCO, DCC, ICC Jeju) with booking pace for 3 fictional hotels and flags the next 90 nights: review rate up, sales push, find the cause, soft demand. Backtest: signals + pace catch 80% of spike nights at 71% precision; the business hotel shows what public calendars miss | ✅ Phase 1 · measured |
| [Regional sales opportunity radar](projects/sales-tracker/) | Sejong–Daejeon–Cheongju, no hotel data: public signals (international congresses, conferences, convention events, new routes, FISU 2027, tenders, holidays) grouped by market trend, each with when to act, whom to contact and what to offer | ✅ Phase 2 · first version |
| [Direct Booking Lab](projects/booking-funnel-lab/) | Fictional APAC hotel brand, 8 weeks of synthetic web data: SQL/Python funnel, data-quality fixes (duplicate events, bots), a broken release found, two experiments read honestly, and an EN/KO/JA booking assistant with structured outputs and tools. Rules score 91% on their own cases but 53% held-out | ✅ First version · measured |
| [Weekly blog review report](projects/blog-review-weekly/) | Fictional hotel: blog posts filtered (other branches, unrelated businesses), masked (phones, nicknames), sorted by outlet into praise / fixes with links, sent every Friday or one day earlier on holidays. Keyword rules 97% on their own sentences, 0/20 held-out → LLM step | ✅ First version · measured |
| [GEO Lab](projects/geo-lab/) | Does an AI answer name your hotel? RAG-based AI search sandbox: 15 fictional hotels, 30 KO/EN guest questions, 900 answers per condition. FAQ, JSON-LD schema and consistent OTA info tested one by one: Share of AI Voice 15% → 80%; 67% of misses came from channels disagreeing. Real-LLM cross-check (Claude writes the answers): 8% → 78%, 95% agreement | ✅ First version · measured |
| [Search Signal Lab](projects/search-lead/) | Is search still a demand signal? 131 months of public data in 3 markets, each on its own search engine (Google in Japan/Taiwan, Naver API in Korea). Japan: visitors +29%, searches for ‘韓国旅行’ −33% (Jan–Nov 2026 vs 2019), the only result passing all 4 robustness checks. Booking searches still track demand (Naver Jeju rent-a-car r 0.68 → 0.89) | ✅ First version · measured |
| Marketing pillar tracker | Get found → Get booked → Get loved: actions and results per category | Planned |
| [F&B outlet insights](projects/fnb-outlet-insights/) | 6 outlets x meal periods, daily covers / check / revenue vs target and last year, weekly GM brief, reviews from 5 channels. Net effect of menus, discounts, publicity, influencers and card offers vs naive before/after: 80% vs 66% correct across 30 simulated datasets; review complaint → cover loss found 90% | ✅ First version · measured |
| Weekly commercial brief | Joins the four modules into one brief, then a regional multi-hotel view | Planned |

Full roadmap and module design: [VISION.md](VISION.md)

## How I build

1. **One workflow at a time** — start from one recurring task that loses time or revenue, and define what "good" looks like.
2. **Prototype in days** — build the first version with AI coding assistants, then change it based on how people actually work.
3. **Measure** — a labelled test set and published scores for every project, including what failed.
4. **A person approves, data stays safe** — nothing reaches a guest without approval; public or synthetic data only.
