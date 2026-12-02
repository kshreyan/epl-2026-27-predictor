# NFL EPA ratings and rest tests

Walk-forward 2022-2025 (2021 warm-up), each game day from earlier games only. Moneyline/rest: log loss; margin: negative log predictive density. Lower is better. Bar: 95% CI on the gain excludes zero AND at least 3 of 4 seasons. Design fixed before running; see src/evaluation/nfl_epa_test.py.

| Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons | Adopted |
|---|---|---|---|---|---|---|---|
| epa_moneyline | Elo | 1087 | 0.6571 | 0.6630 | [-0.0160, +0.0039] | 1/4 | no |
| epa_margin_distribution | point-margin model | 1087 | 3.9798 | 3.9834 | [-0.0121, +0.0052] | 2/4 | no |
| rest | Elo | 784 | 0.6476 | 0.6484 | [-0.0041, +0.0024] | 1/3 | no |
