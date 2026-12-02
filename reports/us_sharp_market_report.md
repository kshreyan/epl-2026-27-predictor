# Sharp-bookmaker market test -- US sports

Every finished 2026/27 game with a pre-kickoff odds snapshot in git history: the live all-bookmaker average vs Pinnacle's price where Pinnacle quoted it (else the same average). Design fixed before running; see src/evaluation/us_sharp_market_test.py. Log loss, lower is better.

| League | Games | With Pinnacle | Average | Pinnacle-where-quoted |
|---|---|---|---|---|
| nba | 86 | 5 | 0.5721 | 0.5721 |
| ncaab | 267 | 11 | 0.4270 | 0.4270 |
| ncaaf | 316 | 47 | 0.5687 | 0.5687 |
| nfl | 72 | 1 | 0.5222 | 0.5223 |

All: CI on the gain [-0.0002, +0.0002], better in 1/20 league-blocks. **Not adopted**.
