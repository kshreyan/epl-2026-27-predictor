# Expected-goals model test

Walk-forward on 2025/26 domestic matches from 2025-10-15 (ratings use only earlier matches; PitchAPI free plan covers 2025/26 onward). Candidate: untuned 50/50 log-odds pool of Dixon-Coles and the xG model (src/models/xg_model.py). Log loss, lower is better.

| League | Matches | Dixon-Coles | xG model | 50/50 pool |
|---|---|---|---|---|
| bundesliga | 252 | 0.9687 | 0.9984 | 0.9756 |
| epl | 310 | 1.0434 | 1.0433 | 1.0343 |
| la_liga | 300 | 0.9832 | 0.9955 | 0.9815 |
| ligue_1 | 243 | 1.0291 | 1.0177 | 1.0132 |
| serie_a | 320 | 0.9871 | 1.0227 | 0.9938 |

All leagues: Dixon-Coles 1.0024, xG 1.0163, pool 1.0001; paired-bootstrap 95% CI on the pool's gain [-0.0046, +0.0091], pool better in 3/5 leagues.

**Not adopted**: the pool does not clear the bar; Dixon-Coles alone stays.
