# Reviews to Revenue | 리뷰를 매출로

**Live demo:** https://claude.ai/artifact/P1r5pF3ws9DBCiVVPqL48C
Status: Phase 1 MVP · being refined. All properties and reviews are fictional.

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

## Data
[`data/sample_reviews.csv`](data/sample_reviews.csv) — 20 fictional reviews for a fictional seaside guesthouse.

## Roadmap
- [ ] Evaluation set: hand-labelled aspects for the sample reviews, to measure tagging accuracy
- [ ] Agent version: collect → classify → draft → **human approval** → publish, with guardrails
- [ ] Multi-property comparison
- [ ] Rate suggestions linked to review trends
- [ ] Public review/tourism data from Korea Tourism Data Lab where licensing allows

## Design choices
- The model tags reviews; a fixed formula ranks priorities, so the same input always gives the same order and every rank can be explained.
- Each tag carries a short evidence quote from the review, so a wrong tag is easy to spot and correct.
- Reply drafts are suggestions only: the owner reviews them before posting.
