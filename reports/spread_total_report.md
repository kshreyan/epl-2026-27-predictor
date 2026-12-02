# US-sport spread and over/under tests

Walk-forward over 2022/23-2025/26 (2021/22 warm-up), each game day from earlier games only. Distribution tests score the negative log predictive density of the actual margin / total (lower is better); market tests score log loss of P(home covers) / P(over) at the NFL closing line vs the market's 50/50. Bar: 95% CI on the gain excludes zero AND at least 3 of 4 seasons. Design fixed before running; see src/evaluation/spread_total_test.py.

| League | Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons | Adopted |
|---|---|---|---|---|---|---|---|---|
| nfl | margin_distribution | point_margin | 1087 | 3.9798 | 3.9804 | [-0.0083, +0.0070] | 2/4 | no |
| nfl | total_distribution | all_time_average | 1087 | 4.0203 | 4.0215 | [-0.0147, +0.0130] | 2/4 | no |
| nfl | spread_vs_market | market 50/50 | 1058 | 0.6931 | 0.7161 | [-0.0358, -0.0106] | 0/4 | no |
| nfl | total_vs_market | market 50/50 | 1079 | 0.6931 | 0.7169 | [-0.0367, -0.0112] | 0/4 | no |
| nba | margin_distribution | point_margin | 4925 | 4.0579 | 4.0556 | [-0.0013, +0.0060] | 3/4 | no |
| nba | total_distribution | all_time_average | 4925 | 4.5732 | 4.3454 | [+0.2001, +0.2559] | 4/4 | yes |
| ncaaf | margin_distribution | point_margin | 2995 | 4.2338 | 4.2215 | [+0.0022, +0.0223] | 3/4 | yes |
| ncaaf | total_distribution | all_time_average | 2995 | 4.2186 | 4.2013 | [+0.0079, +0.0266] | 4/4 | yes |
| ncaab | margin_distribution | point_margin | 22339 | 3.9154 | 3.9090 | [+0.0017, +0.0110] | 4/4 | yes |
| ncaab | total_distribution | all_time_average | 22339 | 4.5433 | 4.2600 | [+0.2660, +0.3015] | 4/4 | yes |
