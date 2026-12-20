# PRD one-pager: direct booking funnel health & AI booking assistant

*Fictional brand (Harbour & Pine Hotels, 6 hotels in APAC). Synthetic data. Written the way I would hand it to a product team.*

## Problem
Guests from Korea, Japan, India and Southeast Asia drop out of the direct booking flow, and the team can't tell which drops are product problems, data problems or normal behaviour. Guests also ask the same questions (parking, check-in, breakfast, cancellation) in three languages before they book.

## Users and their workflow
- **Regional e-commerce manager:** checks the funnel weekly, needs to know what broke and what to fix first.
- **Market managers (KR, JP, IN):** need local reasons — language, payment methods, apps.
- **Guest:** wants a straight answer in their language before paying.

## Hypotheses
1. Some drops are tracking or bot artefacts, not guest behaviour. → *Confirmed:* duplicate iOS events in India, bot traffic in Singapore.
2. A release broke a step for one market. → *Confirmed:* JP Android payment, from the week of 2026-11-30.
3. Korean guests on English-only room pages convert less. → *Supported, not proven:* -18% at room view → rate select; not randomised.
4. Showing the total price up front lifts rate selection. → *Not yet decided:* +1.8%, p = 0.22; keep running.
5. An AI chat on the room page helps guests move on. → *Confirmed with a randomised flag:* +7.1% at rate select → guest details. The naive number (x2.3) overstates it.

## Success measures
| Measure | Baseline | Target |
|---|---|---|
| Room view → rate select (all markets) | 45.7% | +3% relative |
| Payment → booking, JP Android | 50% now, 91% before | back to baseline in 1 week |
| Assistant: messages that need a person and get handed over | 2 of 6 (rules, held-out) | all of them |
| Assistant: replies with a number not found in a source | 0 | 0 |

## Prototype: booking assistant
- The model only reads the message and fills a fixed JSON form (intent, hotel, dates, nights, guests, topic, language, hand-off).
- Facts come from tools: hotel knowledge base, availability check, price quote. The assistant cannot invent a price or a policy.
- Complaints and changes to an existing booking go to a person.
- **Result:** the rule-based reader scores 91% on cases written alongside it but **53% on 30 held-out messages**, and it missed 4 of 6 messages that needed a person. That gap is the case for the LLM reader, which is scored on the same sets (`run_llm_eval.command`).

## Recommendation
- **Now:** hotfix JP Android payment; de-duplicate events and filter the bot referrer in the reporting layer.
- **Next 2 weeks:** keep the price test running to its planned length; translate Osaka and Bangkok room pages into Korean and test it.
- **Assistant:** progress to a pilot on one market only after the LLM reader passes the hand-off target on held-out messages. Until then, stop at prototype.

## Limitations
- All data is synthetic, with issues planted on purpose; real data will be messier.
- Page language is tied to the hotel, so the localisation gap is an upper bound.
- The knowledge base answers in English; KO/JA guests get the fact in English inside a localised sentence.
