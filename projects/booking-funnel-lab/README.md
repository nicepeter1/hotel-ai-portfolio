# Direct Booking Lab

**Funnel health and an AI booking assistant for a fictional APAC hotel brand.** Eight weeks of synthetic website data (82,902 clean sessions, 6 markets, web and app), explored with SQL and Python; data-quality problems fixed first; a broken release found; two experiments read honestly; and a booking assistant in English, Korean and Japanese built with structured outputs and tools — then measured on messages it never saw.

**Live page:** https://claude.ai/artifact/KHUCdqmN1Da25ksoBqEA26 · **Findings:** [reports/findings.md](reports/findings.md) · **PRD:** [docs/PRD.md](docs/PRD.md) · **Build log:** [docs/build-log.md](docs/build-log.md)

**1-minute demo:** [English](assets/Direct_Booking_Lab_demo_EN.mp4) · [한국어](assets/Direct_Booking_Lab_demo_KO.mp4)

[![Demo still](assets/demo_still.png)](assets/Direct_Booking_Lab_demo_EN.mp4)

> Harbour & Pine Hotels is fictional. All data is synthetic, with six issues planted on purpose; the analysis is checked against them on every run.

## What it found

| Finding | Type | Action |
|---|---|---|
| India iOS app sends every search twice from 16 Nov (896 extra events) | Data quality | De-duplicate; raise with the app team |
| 7,109 bot sessions from one aggregator referrer hid Singapore conversion (10.5% → 1.9%) | Data quality | Filter user agent, block referrer |
| JP Android payment → booking fell from 91% to 50% from the week of 30 Nov | Broken release | Hotfix / roll back; size lost bookings |
| Korean guests on English-only room pages: -18% at room view → rate select | Opportunity | Translate Osaka & Bangkok pages, then test |
| Total price up front: +1.8%, p = 0.22 | Experiment | Keep running — under-powered, don't call it |
| AI chat: naive x2.3 vs randomised +7.1% | Experiment | Report the fair number |

## Booking assistant

```
message ─► parse into a fixed JSON form (rules or LLM) ─► tools: retrieve · check_availability · quote_price ─► reply in the guest's language
                                                        └► complaints and booking changes → a person
```

| Reader | Own cases (45) | Held-out (30) | Hand-offs caught (held-out) | Invented numbers |
|---|---|---|---|---|
| Rules (baseline) | 91% | **53%** | **2 of 6** | 0 |
| LLM (structured output) | run `run_llm_eval.command` | | | |

The held-out messages were written after the rules were frozen, the way guests type ("hi! do you guys have a car park at namba?"). The rules collapse on them and miss most hand-offs — that is the case for the LLM reader, scored on the same sets with the same checks. Facts always come from tools, so even a wrong parse cannot invent a price.

## Run it

```bash
pip install duckdb pandas scipy
python src/generate.py          # synthetic events + ground truth
python src/analyse.py           # SQL in sql/, writes reports/findings.md
python prototype/evaluate.py --heldout
python prototype/assistant.py "도쿄 호텔 1월 15일부터 2박, 2명 방 있나요?"
python src/build_page.py        # web/index.html
```
LLM reader: `./run_llm_eval.command` asks for your Anthropic API key without showing it; the key is never stored.

## Files
- `src/generate.py` — synthetic event log with planted issues, `data/ground_truth.json`
- `sql/00–06` — cleaning, data-quality checks, funnel, anomaly series, localisation, experiment, chat
- `src/analyse.py` — statistics (two-proportion tests, sample ratio check, power, exact binomial anomaly rule), validation against the truth
- `prototype/` — assistant, knowledge base, 45 dev + 30 held-out labelled messages, evaluator with a grounding check
- `docs/PRD.md`, `docs/build-log.md`, `reports/findings.md`, `web/`

---
All data is public or synthetic. Built and tested without any guest, hotel or company data.
모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다.
