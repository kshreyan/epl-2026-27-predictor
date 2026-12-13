# Expected-goals model test -- UEFA Champions League

Walk-forward on every 2022/23-2025/26 UCL league-phase match, ratings from UCL matches only (2021/22 warm-up); same model, settings and untuned 50/50 pool with UCL's selected backtest model (shown in the 'Selected model' column; Dixon-Coles until 2026-12-10) as the domestic test. Bar: CI excludes zero AND the pool wins at least 3 of 4 seasons. Log loss, lower is better.

| League | Matches | Selected model | xG model | 50/50 pool |
|---|---|---|---|---|
| ucl | 445 | 0.8984 | 0.9609 | 0.9171 |

UCL: selected model 0.8984, xG 0.9609, pool 0.9171; paired-bootstrap 95% CI on the pool's gain [-0.0313, -0.0058], pool better in 0/4 league-seasons.

**Not adopted**: the pool does not clear the bar; UCL's selected model alone stays.
