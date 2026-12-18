# Hotel AI Portfolio

AI tools for a hotel's commercial team (Sales, Marketing, Revenue and F&B), by **Peter (Yousok) Joun**: a hotel Director of Sales & Marketing (12+ years in hotels, OTA and travel tech) who keeps building and testing the AI his work needs.

호텔 커머셜 팀(세일즈·마케팅·레비뉴·식음)을 위한 AI 도구를, 현직 세일즈·마케팅 디렉터가 직접 만들고 테스트하는 저장소입니다.

**Where this is going → [VISION.md](VISION.md)**: one connected set of tools that sets targets, says which action to take and when, tracks results, and starts from one hotel before growing to a regional view.

- Portfolio: https://claude.ai/artifact/7dygksXiT6ssHJKzZBj4c4
- LinkedIn: https://www.linkedin.com/in/nicepeter/

## Data principle | 데이터 원칙

Every project here uses **public data** (e.g. Korea Tourism Data Lab, public data portals) or **fictional sample data** only.
No employer, client or guest data is ever stored in this repository.

모든 프로젝트는 공개 데이터(한국관광 데이터랩, 공공데이터포털 등) 또는 가상 데이터만 사용합니다. 회사·고객 데이터는 절대 포함하지 않습니다.

## Projects

| Project | What it does | Status |
|---|---|---|
| [Reviews to Revenue](projects/reviews-to-revenue/) | Turns guest reviews into listing copy and a fix list ranked by revenue impact | MVP · live demo · being refined |
| [Review agent with evals](projects/reviews-to-revenue/#phase-2-measured-and-a-person-approves-every-reply--측정하고-사람이-승인한다) | Adds a 50-review evaluation set (held-out test: LLM 95% vs rule baseline 75% fully correct) and a human-approval reply queue with guardrails | Phase 2 done · larger eval set next |
| Revenue demand alerts | Flags dates when group, business or leisure demand is likely to rise, using public demand signals, and hands each alert to Sales and Marketing with a suggested action | Planned · next |
| Sales 3-month target & action tracker | Sets 3-month targets for rooms, catering and F&B, schedules actions and tracks their results | Planned |
| Marketing pillar tracker | Get found → Get booked → Get loved: actions and results per category | Planned |
| F&B outlet pace & review insights | Outlet reservations vs target and history, plus review strengths and fixes | Planned |
| Weekly commercial brief | Joins the four modules into one brief, then a regional multi-hotel view | Planned |

Full roadmap and module design: [VISION.md](VISION.md)

## How I build

1. **Problem first** — start from a recurring task that wastes time, and define what "good" looks like.
2. **Prototype in days** — build the first version with AI coding assistants.
3. **Measure** — track accuracy, time saved and real use, and write down what failed.
4. **Keep data safe** — public or fictional data only.
