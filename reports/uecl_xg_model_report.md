# Expected-goals model test -- UEFA Conference League

Walk-forward on every 2022/23-2025/26 UEFA Conference League league-phase match, xG ratings from all three UEFA club competitions' matches strictly before each match date (2021/22 warm-up); untuned 50/50 pool with UEFA Conference League's selected backtest model (shown in the 'Dixon-Coles' column below). Bar: CI excludes zero AND the pool wins at least 3 of 4 seasons. Log loss, lower is better.

| League | Matches | Selected model | xG model | 50/50 pool |
|---|---|---|---|---|
| uecl | 357 | 1.0163 | 1.0035 | 1.0053 |

UEFA Conference League: selected model 1.0163, xG 1.0035, pool 1.0053; paired-bootstrap 95% CI on the pool's gain [+0.0017, +0.0203], pool better in 4/4 league-seasons.

**Adopted**: live UEFA Conference League model-only probabilities are pooled with the xG model.
