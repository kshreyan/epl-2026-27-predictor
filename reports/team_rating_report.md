# US-sport model tests: margin ratings and NBA rest

Walk-forward over 2022/23-2025/26 (2021/22 only builds ratings); each game day predicted from earlier games only. Bar: paired-bootstrap 95% CI on the log-loss gain excludes zero AND at least 3 of 4 seasons won. Design fixed before running; see src/evaluation/team_rating_test.py. Log loss, lower is better.

| League | Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons won | Adopted |
|---|---|---|---|---|---|---|---|---|
| nfl | margin_rating | elo | 1087 | 0.6571 | 0.6601 | [-0.0102, +0.0041] | 1/4 | no |
| nfl | calibration | elo raw | 1084 | 0.6391 | 0.6463 | [-0.0227, +0.0065] | 1/4 | no |
| nba | margin_rating | elo | 4925 | 0.6256 | 0.6157 | [+0.0046, +0.0154] | 4/4 | yes |
| nba | rest | mr | 4925 | 0.6157 | 0.6138 | [-0.0002, +0.0040] | 3/4 | no |
| nba | calibration | mr raw | 4925 | 0.6157 | 0.6191 | [-0.0063, -0.0009] | 0/4 | no |
| ncaaf | margin_rating | elo | 2995 | 0.5663 | 0.5572 | [+0.0044, +0.0138] | 4/4 | yes |
| ncaaf | calibration | mr raw | 2995 | 0.5572 | 0.5644 | [-0.0122, -0.0024] | 1/4 | no |
| ncaab | margin_rating | elo | 22339 | 0.5524 | 0.5481 | [+0.0016, +0.0071] | 4/4 | yes |
| ncaab | calibration | mr raw | 22339 | 0.5481 | 0.5483 | [-0.0012, +0.0009] | 2/4 | no |
