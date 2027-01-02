# GEO Lab · Does an AI answer name your hotel?

**Weekend Commercial AI Project No.04** · 주말-커머셜 AI 프로젝트 No.04

Guests increasingly ask an AI, not a search box. An AI answer names 2–3 hotels and the guest rarely looks further.
This lab measures how often three hotels get named, why they get missed, and which fixes move the number.

## Result (sandbox, 900 answers per condition)

| Condition | Share of AI Voice | Questions won (of 30) |
|---|---|---|
| Before | 15% | 5 |
| Schema markup (JSON-LD) only | 57% | 17 |
| FAQ only | 60% | 18 |
| Channel consistency only | 66% | 20 |
| **All three** | **80%** | **24** |

- **① How often?** Before the fixes, 5 of 30. The hotels appeared on generic questions ("best couple hotel in Busan") and were missing on almost every specific one ("ocean view with a bathtub").
- **② Why missed?** 67% of misses: channels disagreed (outdated OTA info). 33%: the fact was never written down (mood copy only). Even when named, the Jeju resort's answers carried a wrong fact 32% of the time.
- **③ Do fixes help?** 15% → 80%. The biggest single fix was making OTA info consistent. With all three, each hotel was named for every question it truly fits (80% is the ceiling: 6 of 30 questions ask for something the hotels lack) and was never wrongly named for the rest.
- **Real-LLM cross-check** (claude-sonnet-5-5 writes the answers from the same retrieved pages, 60 answers per condition): **8% → 78%**, 95% agreement with the sandbox. After the fixes: named in 47 of 48 questions the hotels truly fit, 0 of 12 wrong. Before the fixes, the LLM passed outdated OTA info to guests as fact ("seasonal outdoor pool only, closed in winter", "paid parking").
- Ad slots and OTA app cards: 0% for the targets before and after. Bigger bidders and higher-rated competitors held those. The organic answer was the only place the hotels could move without ad spend.

Dashboard (KO/EN): `web/index.html` · 75-second process video (4:5, incl. the real LLM run): `assets/GEO_Lab_No04_KO.mp4`, `assets/GEO_Lab_No04_EN.mp4`

## How it works

```
synthetic web (38 pages → 44 after fixes)
  → BM25 retrieval (Korean bigrams + English words) + multilingual need lexicon
  → read top 10 passages
  → per hotel: each guest need is stated / conflicting / missing; plus reputation
  → name up to 3 hotels  (+ sponsored slot by auction, + OTA app card by rating, tracked separately)
```

- 15 fictional hotels in Seoul, Jeju, Busan (3 targets + 12 competitors), 2 fictional OTAs
- 30 guest questions (half Korean, half English) × 3 phrasings × 10 randomised rounds
- Fixes tested one by one and together: FAQ page, JSON-LD schema, consistent OTA listings
- Stability: across 10 rounds the standard deviation of the overall share is at most 2.2 pt

```bash
cd src
python run.py 10        # sandbox A/B → data/results.json, data/runs.csv
python build_web.py     # dashboard → web/index.html
python llm_check.py     # optional: a real LLM writes the answers (needs ANTHROPIC_API_KEY)
```

## Limits

- The sandbox engine is a simplified model of published AI-search behaviour: prefer explicitly stated facts,
  avoid recommending when sources disagree. Its numbers are not ChatGPT's. Read it for direction and priority.
- `llm_check.py` gives the same retrieved pages to a real LLM and lets it write the answer, as a cross-check (results in `data/llm_check.json`).
- Real services also draw on model memory and live OTA data. This lab covers only the layer read through web search.

## Sources

- Aggarwal et al., *GEO: Generative Engine Optimization*, KDD 2024 — https://arxiv.org/abs/2311.09735
- Cogwheel Marketing, *ChatGPT Ads: Hotel Edition* (Hotel Online, 2026) — https://www.hotel-online.com/index.php/news/chatgpt-ads-hotel-edition

All data is public or synthetic. Built and tested without any guest, hotel or company data.
모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다.
