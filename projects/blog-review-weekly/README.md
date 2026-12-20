# Weekly Blog Review Report | 블로그 후기 주간 리포트

Every week the team gets one email: what guests wrote on blogs about the hotel, split by outlet (breakfast, lunch, dinner, rooms, lounge, wine bar, facilities, service) into 👍 praise and 🔧 things to fix, each with a link to the post.

매주 한 통의 메일로, 블로그에 올라온 호텔 후기를 업장별(조식·런치·디너·객실·라운지·와인바·부대시설·서비스) 👍 긍정 / 🔧 개선 의견으로 나눠 원문 링크와 함께 받습니다.

A version of this runs every week in my day job. This repository rebuilds it on a **fictional hotel** ("하버앤파인 가람", city "가람시") with **synthetic posts**, so the code and the email can be shown in public.

![Sample email](assets/email_preview.png)

The sample email uses the same layout as the weekly job: totals and four highlights, then per outlet a two-column table (👍 praise left, 🔧 fixes right) where each point is a one-line summary with links to every post that raised it, promotions spotted, and the full list of posts. It is built by `src/weekly_email.py` from `data/week_points.json`, a fixture in the shape the weekly LLM step returns.

## How it works

| Step | What happens |
|---|---|
| 1. Schedule | Sends on Friday 09:00; if Friday is a public holiday, one day earlier (and again if that day is a holiday). The window runs from the day after the last report to the day before this one, so no day is skipped. Example: 12/25 is a holiday → sent Thu 12/24, covering 12/19–12/23 |
| 2. Collect | Production: blog search API on a laptop (the cloud can't reach the search site). Here: `data/posts.json` |
| 3. Keep only real reviews | Hotel name and city must appear close together — drops other branches and unrelated businesses using the same words |
| 4. Privacy | Phone numbers and blogger nicknames are masked before anything is written to the email |
| 5. Classify & summarise | Each opinion → outlet + praise/fix; the same point from several posts becomes one summary line with every link |
| 6. Send | HTML email with totals, top praise and top fix at the top |

## Results (synthetic data)

| Check | Result |
|---|---|
| Relevance filter | 24/24 hotel posts kept, 4/4 off-topic posts dropped |
| Keyword classifier, sentences it was written with | 32/33 (97%); missed a negation ("비싸지 않을까 걱정했는데… 아깝지 않았어요" read as a complaint) |
| Keyword classifier, 20 held-out sentences written after the rules were frozen | **0/20** |
| LLM classifier (structured output) on both sets | run `run_llm_eval.command` locally — not yet scored |

The keyword rules only know the words they were written with. That is why the weekly job uses an LLM step for classification, and why every project here keeps a held-out set: 97% on familiar sentences said nothing about new ones.

키워드 규칙은 만들 때 쓴 문장에서는 97%였지만, 새로 쓴 문장 20개에서는 하나도 맞히지 못했습니다. 그래서 실제 운영에서는 분류를 LLM이 맡고, 모든 프로젝트에 처음 보는 문장(held-out)으로 다시 평가합니다.

## Files

- `src/generate.py` — fictional hotel, 28 posts with gold labels (incl. off-topic and out-of-window posts)
- `src/pipeline.py` — schedule, relevance, masking, keyword classifier, email, evaluation
- `src/heldout.py`, `data/heldout.jsonl` — held-out score
- `src/classify_llm.py`, `run_llm_eval.command` — LLM classifier; asks for the API key locally, never saved
- `src/weekly_email.py`, `data/week_points.json` → `outbox/email_2026-12-24.html` (sample email)
- `outbox/email_keyword_baseline.html`, `reports/eval.md` (keyword baseline and scores)

```
python3 src/generate.py && python3 src/pipeline.py && python3 src/heldout.py && python3 src/weekly_email.py
```

All hotel names, reviews, bloggers and links are fictional. 모든 호텔명·후기·작성자·링크는 가상 데이터입니다.
