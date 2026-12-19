# Backtest | 백테스트

Truth = nights whose hidden (synthetic) demand uplift is ≥ +8 occupancy points.
Compared: signals alone (score ≥ 1.5) vs signals + booking pace (raise / sell / check alerts).

| Hotel | Spike nights | Signals only: precision | recall | Signals + pace: precision | recall |
|---|---|---|---|---|---|
| Fictional business hotel A (Sejong–Daejeon–Cheongju) | 7 | 0% | 0% | 10% | 14% |
| Fictional city hotel B (Seoul) | 42 | 100% | 79% | 92% | 86% |
| Fictional resort hotel C (Busan–Jeju) | 25 | 66% | 84% | 65% | 88% |
| **All** | 74 | **79%** | **73%** | **71%** | **80%** |

Missed spike nights: 15, of which 8 came from unlisted demand (group blocks or events no public calendar showed) and the rest mostly from nights too far out for bookings to show it yet.

**Caveat:** the truth is synthetic and generated from the same event list, with noise, dropped events and unlisted demand added on purpose. These numbers show the method works as designed; they are not a forecast-accuracy claim for a real hotel.
