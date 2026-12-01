# Expected-goals model test

Walk-forward on every 2022/23-2025/26 domestic match (ratings use only earlier matches; 2021/22, PitchAPI's first season, only builds ratings). Candidate: untuned 50/50 log-odds pool of Dixon-Coles and the xG model (src/models/xg_model.py). Log loss, lower is better.

| League | Matches | Dixon-Coles | xG model | 50/50 pool |
|---|---|---|---|---|
| bundesliga | 1217 | 0.9990 | 0.9979 | 0.9900 |
| epl | 1513 | 0.9881 | 0.9822 | 0.9753 |
| la_liga | 1514 | 0.9834 | 0.9857 | 0.9769 |
| ligue_1 | 1293 | 1.0055 | 1.0048 | 0.9957 |
| serie_a | 1513 | 0.9969 | 1.0022 | 0.9893 |

All leagues: Dixon-Coles 0.9941, xG 0.9941, pool 0.9849; paired-bootstrap 95% CI on the pool's gain [+0.0060, +0.0123], pool better in 17/20 league-seasons.

**Adopted**: live domestic model-only probabilities are pooled with the xG model.
