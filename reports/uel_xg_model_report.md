# Expected-goals model test -- UEFA Europa League

Walk-forward on every 2022/23-2025/26 UEFA Europa League league-phase match, xG ratings from all three UEFA club competitions' matches strictly before each match date (2021/22 warm-up); untuned 50/50 pool with UEFA Europa League's selected backtest model (shown in the 'Dixon-Coles' column below). Bar: CI excludes zero AND the pool wins at least 3 of 4 seasons. Log loss, lower is better.

| League | Matches | Selected model | xG model | 50/50 pool |
|---|---|---|---|---|
| uel | 441 | 0.9433 | 0.9722 | 0.9463 |

All leagues: Dixon-Coles 0.9433, xG 0.9722, pool 0.9463; paired-bootstrap 95% CI on the pool's gain [-0.0168, +0.0112], pool better in 1/4 league-seasons.

**Not adopted**: the pool does not clear the bar; UEFA Europa League's selected model alone stays.
