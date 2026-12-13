# Sharp-bookmaker market test -- US sports

Every finished 2026/27 game with a pre-kickoff odds snapshot in git history: the live all-bookmaker average vs Pinnacle's price where Pinnacle quoted it (else the same average). Design fixed before running; see src/evaluation/us_sharp_market_test.py. Log loss, lower is better.

| League | Games | With Pinnacle | Average | Pinnacle-where-quoted |
|---|---|---|---|---|
| nba | 142 | 52 | 0.6106 | 0.6106 |
| ncaab | 660 | 294 | 0.4703 | 0.4705 |
| ncaaf | 327 | 58 | 0.5684 | 0.5685 |
| nfl | 87 | 2 | 0.5414 | 0.5414 |

All: CI on the gain [-0.0011, +0.0008], better in 4/20 league-blocks. **Not adopted**.
