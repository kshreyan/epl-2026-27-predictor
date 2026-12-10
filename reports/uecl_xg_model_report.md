# Expected-goals model test -- UEFA Conference League

Walk-forward on every 2022/23-2025/26 UEFA Conference League league-phase match, xG ratings from all three UEFA club competitions' matches strictly before each match date (2021/22 warm-up); untuned 50/50 pool with UEFA Conference League's selected backtest model (shown in the 'Dixon-Coles' column below). Bar: CI excludes zero AND the pool wins at least 3 of 4 seasons. Log loss, lower is better.

| League | Matches | Selected model | xG model | 50/50 pool |
|---|---|---|---|---|
| uecl | 303 | 1.0099 | 0.9994 | 1.0003 |

All leagues: Dixon-Coles 1.0099, xG 0.9994, pool 1.0003; paired-bootstrap 95% CI on the pool's gain [-0.0004, +0.0199], pool better in 4/4 league-seasons.

**Not adopted**: the pool does not clear the bar; UEFA Conference League's selected model alone stays.
