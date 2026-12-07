# Sharp-bookmaker market test -- US sports

Every finished 2026/27 game with a pre-kickoff odds snapshot in git history: the live all-bookmaker average vs Pinnacle's price where Pinnacle quoted it (else the same average). Design fixed before running; see src/evaluation/us_sharp_market_test.py. Log loss, lower is better.

| League | Games | With Pinnacle | Average | Pinnacle-where-quoted |
|---|---|---|---|---|
| nba | 108 | 20 | 0.5881 | 0.5875 |
| ncaab | 472 | 160 | 0.4831 | 0.4834 |
| ncaaf | 326 | 57 | 0.5676 | 0.5673 |
| nfl | 80 | 1 | 0.5324 | 0.5325 |

All: CI on the gain [-0.0010, +0.0009], better in 4/20 league-blocks. **Not adopted**.
