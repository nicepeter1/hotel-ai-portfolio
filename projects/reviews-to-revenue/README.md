# Reviews to Revenue | 리뷰를 매출로

**Live demo:** https://claude.ai/artifact/P1r5pF3ws9DBCiVVPqL48C
Status: Phase 3 · reviews grouped and highlighted by sales channel (8 channels) on top of the Phase 2 evaluation and human-approval agent (Dec 2026). All properties and reviews are fictional.

## Problem
Small hotels and guesthouses read their reviews but rarely turn them into decisions:
what should we promote on our OTA listing, and what should we fix first?

소형 숙소는 리뷰를 읽지만, "무엇을 자랑하고 무엇을 먼저 고칠지" 결정으로 연결하지 못합니다.

## What it does
1. Paste reviews (rating | date | channel | text) and the current OTA listing copy.
2. An LLM tags each review across 10 aspects (cleanliness, location, room & bedding, breakfast, noise, staff & service, value, facilities & parking, view & ambience, check-in) with a short evidence quote.
3. The app ranks complaints by revenue impact and shows strengths guests praise.
4. A second LLM step writes listing-copy suggestions, concrete actions per complaint and reply drafts for low-rated reviews — for the owner to approve before posting.

## How priorities are ranked
Ranking is deterministic, not left to the model, so it stays explainable between runs:

`impact = (share of reviews complaining about the aspect) × (overall average rating − average rating of those reviews)`

## Built with
LLM prompting with structured JSON output · JavaScript single-page app · bilingual UI (Korean / English)

## Phase 3: by sales channel | 판매채널별 분석
Guests on different channels say different things, so the same reviews are now grouped by where they came from:

| Group | Channels | Rating scale |
|---|---|---|
| Domestic OTAs 국내 OTA | Yanolja 야놀자, Yeogi Eottae 여기어때 | 5, 10 |
| Global OTAs 글로벌 OTA | Agoda 아고다, Trip.com 트립닷컴, Booking.com 부킹닷컴, Expedia 익스피디아 | 10, 5, 10, 10 |
| Search & maps 검색·지도 | Google 구글, Naver 네이버 | 5, none |

- **One scale.** Each channel rates on its own scale, so every rating is converted to 5 points before averages and the impact score ([`src/channels.py`](src/channels.py)). Naver reviews have no star rating: they count as mentions but stay out of rating averages, and the rule tagger does not guess their polarity from a rating.
- **Highlights per channel.** For each channel: review count, average rating (native and /5), what guests praise most and complain about most, plus a channel × aspect table of positive − negative mentions → `outbox/channel_report.md`.
- **Where complaints come from.** Every fix-first item lists the channels its complaints came from, so the action can go to the right listing.
- **Filter.** `python src/agent.py --channel global_ota` (or `domestic_ota`, `search_maps`, or one channel such as `agoda`).
- **No scraping.** Reviews come in as a CSV exported from each channel's partner centre or typed in — the agent never collects reviews from OTA sites, in line with their terms. Input: `channel, rating, date, text` (+ optional `scale`).

Sample run on 26 fictional reviews across all 8 channels:
```
By channel (top praise / top complaint):
  야놀자           4 reviews  4.0/5      + 전망             - 소음
  여기어때          4 reviews  4.0/5      + 청결             - 부대시설
  ...
  네이버           4 reviews  no rating  + 서비스            - 소음
Fix first (by revenue impact):
  소음   complaints 3  impact 0.178  [야놀자 1, 부킹닷컴 1, 네이버 1]  → ...
```
Known limit of the rule baseline on this sample: "thin walls" is not caught as noise and "체크인 대기가 길었어요" has no cue word, so one review is escalated with no tags. The LLM tagger covers these; the evaluation numbers above are unchanged.

## Data
[`data/sample_reviews_multichannel.csv`](data/sample_reviews_multichannel.csv) — 26 fictional reviews across 8 channels, ratings on each channel's own scale (default input).  
[`data/sample_reviews.csv`](data/sample_reviews.csv) — 20 fictional reviews for a fictional seaside guesthouse.  
[`data/eval_set.csv`](data/eval_set.csv) — 50 fictional labelled reviews for evaluation.

## Phase 2: measured, and a person approves every reply | 측정하고, 사람이 승인한다

### 1. Evaluation set | 평가 세트
[`data/eval_set.csv`](data/eval_set.csv): 50 fictional reviews (Korean + English) with gold labels
(aspect + polarity), split into **dev (30)** for building the tagger and **test (20)** held out until the rules were frozen.
Includes hard cases on purpose: negation ("시끄럽지 않고"), mixed reviews, English reviews,
and room-assignment complaints that only look like a "view" problem.

### 2. Results: rule-based baseline | 규칙 기반 기준선 결과
| Metric | Dev (30) | Test (20, held out) |
|---|---|---|
| Aspect F1 | 97% | 92% |
| Polarity accuracy | 100% | 97% |
| Review fully correct | 93% | **75%** |

Full reports with every miss: [`reports/eval_rules_dev.md`](reports/eval_rules_dev.md) · [`reports/eval_rules_test.md`](reports/eval_rules_test.md)

**What the numbers say | 해석**
- Dev 93% → test 75%: the rules fit the data they were written on and generalise less well. That gap is the reason to measure on a held-out split.
- Error analysis on dev led to two fixes: generic words like "room/방" now count as the room aspect only when nothing more specific is in the clause, and a place named inside a noise complaint ("바비큐장에서 떠드는 소리") is treated as the noise source, not a facilities complaint. Dev went from 80% to 93% fully correct.
- Remaining misses need meaning, not keywords: "교체 요청했는데 그대로였어요" is a service failure; "저렴한데 시설이 낡았어요" is good value with old facilities. This is where the LLM tagger should earn its place.
- A spot check on the 20 unlabelled sample reviews showed the same pattern ("방은 깔끔했어요" missed as cleanliness; "벽이 얇아서… 다 들립니다" not tagged at all).
- Caveat: the same author wrote the reviews, labels and rules, so even the test score is likely optimistic. Labels are AI-assisted drafts, reviewed by hand.

### 2b. Results: LLM tagger vs baseline | LLM 분석기 비교 결과
Same harness, same 20 held-out reviews, model `claude-sonnet-5-5` (run on Dec 18, 2026):

| Metric (test, 20) | Rules | LLM |
|---|---|---|
| Aspect F1 | 92% | 98% |
| Polarity accuracy | 97% | 100% |
| Review fully correct | 75% (15/20) | **95% (19/20)** |

Side-by-side misses: [`reports/compare_test.md`](reports/compare_test.md) · full reports: [`reports/eval_llm_test.md`](reports/eval_llm_test.md), [`reports/eval_llm_dev.md`](reports/eval_llm_dev.md) (dev: 100%)

**What changed | 무엇이 달라졌나**
- The LLM fixed the four misses that needed meaning: "교체 요청했는데 그대로였어요" → service failure, "저렴한데 시설이 낡았어요" → good value + old facilities, "Overpriced for such a small room" → room size, and "개인정보를 큰 소리로" → a service/privacy problem, not noise.
- Its one miss (#49) is arguable: "친절한 안내 문자" tagged as service as well as check-in. That is a labelling-guideline question, which is worth writing down before scaling up.

**Why this is not the end | 한계**
- 20 reviews is small: 95% vs 75% is 19 vs 15 correct. A bigger, independently labelled set is the next step.
- The gold labels were drafted with help from an AI model from the same family, so the LLM may share its labelling habits. Labels from a second human reviewer would make the comparison fairer.
- Cost and speed matter in production: the rules run free and instantly; the LLM costs a small amount per review. A sensible design is rules first, LLM for reviews the rules can't tag or that score low, with a person approving every reply either way.

Run it yourself: `bash run_llm_eval.command` (asks for your own API key; the key is never saved).

### 3. Agent with human approval | 사람 승인 단계가 있는 에이전트
```
reviews.csv → tag (rules or LLM) → rank by revenue impact → draft replies → review_queue.json
                                                                   ↓
                                    manager: approve / edit / reject (approve.py)
                                                                   ↓
                                          approved_replies.md → posted by a person
```
Guardrails | 안전장치 — these never get an auto draft; a manager writes the reply:
- refund or compensation requests · property damage · personal data · hygiene or safety (bugs, mould)
- reviews where the tagger found no aspect at all (so a generic reply is never sent to an unhappy guest)

The agent never posts anything. 에이전트는 어떤 것도 자동 게시하지 않습니다.

### Run it | 실행 방법
```bash
cd projects/reviews-to-revenue
python src/evaluate.py --split test          # score the baseline
python src/agent.py                          # build the approval queue from the 8-channel sample
python src/approve.py list                   # review drafts
python src/approve.py approve 3              # or: edit 3 "my wording" / reject 3 "reason"
python src/approve.py export                 # approved replies → outbox/approved_replies.md
```
Python 3.10+, standard library only (the optional LLM tagger needs `pip install anthropic`).
Example output: [`outbox/review_queue.json`](outbox/review_queue.json)

## Roadmap
- [x] Evaluation set: 50 labelled reviews, dev/test split, baseline measured
- [x] Agent version: classify → rank → draft → **human approval** → export, with guardrails
- [x] LLM tagger measured on the same test split (95% vs 75% fully correct)
- [ ] Larger eval set with a second human labeller
- [ ] Multi-property comparison
- [ ] Rate suggestions linked to review trends
- [ ] Public review/tourism data from Korea Tourism Data Lab where licensing allows

## Design choices
- The model tags reviews; a fixed formula ranks priorities, so the same input always gives the same order and every rank can be explained.
- Each tag carries a short evidence quote from the review, so a wrong tag is easy to spot and correct.
- Reply drafts are suggestions only: the owner reviews them before posting.
