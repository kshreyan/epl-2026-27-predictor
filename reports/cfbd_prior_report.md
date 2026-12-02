# NCAA football preseason prior test (CollegeFootballData)

Walk-forward 2022-2025 (2021 warm-up), margin rating shrunk toward a preseason estimate (talent, returning production, rating at season start; coefficients from earlier seasons only) vs toward average. Lower is better. Bar: 95% CI on the gain excludes zero AND at least 3 of 4 seasons. See src/evaluation/cfbd_prior_test.py.

| Test | Games | Live | With prior | 95% CI on gain | Seasons | Adopted |
|---|---|---|---|---|---|---|
| prior_moneyline | 2995 | 0.5572 | 0.5584 | [-0.0041, +0.0016] | 1/4 | no |
| prior_margin_distribution | 2995 | 4.2215 | 4.2197 | [-0.0031, +0.0067] | 3/4 | no |
