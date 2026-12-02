# Sharp-bookmaker market test

Market probability alone, every 2019/20-2025/26 domestic match: the all-bookmaker average (current) vs Pinnacle's price (falls back to the average when missing), both de-vigged, captured at the same time by football-data.co.uk. Design fixed before running; see src/evaluation/sharp_market_test.py. Log loss, lower is better.

| League | Matches | Average | Pinnacle |
|---|---|---|---|
| bundesliga | 2142 | 0.9760 | 0.9759 |
| epl | 2660 | 0.9677 | 0.9679 |
| la_liga | 2660 | 0.9717 | 0.9708 |
| ligue_1 | 2337 | 0.9869 | 0.9870 |
| serie_a | 2659 | 0.9647 | 0.9642 |

All: average 0.9729, Pinnacle 0.9727 (Pinnacle price on 93.1% of matches); paired-bootstrap 95% CI on Pinnacle's gain [-0.0000, +0.0005], Pinnacle better in 24/35 league-seasons.

**Not adopted**: the all-bookmaker average stays.
