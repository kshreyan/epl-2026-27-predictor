# Expected-goals model test -- UEFA Champions League

Walk-forward on every 2022/23-2025/26 UCL league-phase match, ratings from UCL matches only (2021/22 warm-up); same model, settings and untuned 50/50 pool with UCL's Dixon-Coles as the domestic test. Bar: CI excludes zero AND the pool wins at least 3 of 4 seasons. Log loss, lower is better.

| League | Matches | Dixon-Coles | xG model | 50/50 pool |
|---|---|---|---|---|
| ucl | 445 | 0.9552 | 0.9609 | 0.9185 |

All leagues: Dixon-Coles 0.9552, xG 0.9609, pool 0.9185; paired-bootstrap 95% CI on the pool's gain [+0.0091, +0.0655], pool better in 4/4 league-seasons.

**Adopted**: live UCL model-only probabilities are pooled with the xG model.
