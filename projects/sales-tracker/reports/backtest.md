# Backtest | 백테스트

Question: if the team works the top 30% of actions first, ranked by expected value (chance to book × value), how much of the business that actually booked does it reach, compared with simple orders?

Learned booking rates from actions started more than 90 days ago; tested on the 68 newer actions that closed (booked or lost).

| Order | Share of booked value reached by the top 30% |
|---|---|
| Expected value (this tool) | **59%** |
| Largest deal first | 62% |
| Oldest first | 27% |

Learned booking rate by action type:

| Action | Rate |
|---|---|
| Pitch to host a conference | 52% |
| Room block for event attendees | 48% |
| Rooms & catering for a public tender event | 69% |
| Package for a new flight route | 44% |
| Re-activate a dormant account | 61% |
| Close a target gap | 69% |

**Caveat:** the outcome log is synthetic. The numbers show the ranking works as designed; they are not results from a real sales team.
