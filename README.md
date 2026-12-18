# Hotel AI Portfolio

AI and data projects for hotels and travel, by **Peter (Yousok) Joun** — a hospitality commercial leader (12+ years in hotels, OTA and travel tech) who builds his own tools with AI.

호텔·여행 업계 현장의 문제를 데이터와 AI로 해결하는 프로젝트 모음입니다.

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
| Hotel operations RAG assistant | Answers staff questions from hotel SOPs and FAQs with cited sources | Planned |
| Korea tourism data analysis | SQL/Python analysis of public accommodation and tourism data, with experiment design | Planned |

## How I build

1. **Problem first** — start from a recurring task that wastes time, and define what "good" looks like.
2. **Prototype in days** — build the first version with AI coding assistants.
3. **Measure** — track accuracy, time saved and real use, and write down what failed.
4. **Keep data safe** — public or fictional data only.
