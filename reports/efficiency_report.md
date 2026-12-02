# Possession-based efficiency ratings test (NBA, NCAA basketball)

Walk-forward over 2022/23-2025/26 (2021/22 warm-up), each game day from earlier games only, each output compared with what is live for it. Lower is better (log loss for the moneyline, negative log density for the margin and total). Bar: 95% CI on the gain excludes zero AND at least 3 of 4 seasons. See src/evaluation/efficiency_test.py.

| League | Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons | Adopted |
|---|---|---|---|---|---|---|---|---|
| nba | moneyline | margin rating | 4921 | 0.6156 | 0.6164 | [-0.0017, +0.0001] | 1/4 | no |
| nba | margin_distribution | point-margin model | 4921 | 4.0566 | 4.0552 | [-0.0022, +0.0051] | 3/4 | no |
| nba | total_distribution | scoring ratings | 4921 | 4.3457 | 4.3442 | [+0.0000, +0.0029] | 3/4 | yes |
| ncaab | moneyline | margin rating | 22339 | 0.5481 | 0.5483 | [-0.0010, +0.0007] | 2/4 | no |
| ncaab | margin_distribution | margin rating | 22339 | 3.9090 | 3.9095 | [-0.0018, +0.0007] | 2/4 | no |
| ncaab | total_distribution | scoring ratings | 22339 | 4.2600 | 4.2585 | [-0.0012, +0.0037] | 3/4 | no |
