# NCAA football: the live model on bowls and the College Football Playoff

Generated 2026-12-08T21:46:53+00:00 by `python -m src.evaluation.ncaaf_postseason_check`. Walk-forward (games before each date only), deployed model column `mr_home_win`, FBS postseason games 2021-2025 from ESPN. A measurement: the live model's training data is unchanged.

| Games | n | Accuracy | Log loss | Brier | Avg. pick probability |
|---|---|---|---|---|---|
| Postseason (bowls + CFP) | 212 | 58.5% | 0.6590 | 0.2336 | 60.7% |
| of which College Football Playoff | 22 | 86.4% | 0.5100 | 0.1639 | 63.4% |
| Regular season, same run | 3683 | 70.2% | 0.5665 | 0.1924 | 68.8% |

Postseason minus regular-season log loss: +0.0926 (95% bootstrap CI +0.0558 to +0.1293) -> the model is **raw log loss is higher than in the regular season, because bowls pair closer teams (average pick probability 60.7% vs 68.8%)**.

**Like-for-like:**

* Calibration on postseason games: observed log loss 0.6590 vs 0.6572 if the model's probabilities were exactly right; calibration slope 0.94 (1 = perfect). Picks rated 60.7% won 58.5%.
* Regular-season games with the same mix of pick probabilities were won 62.0% of the time vs 58.5% in the postseason (-3.5 pts; one standard error of the postseason rate is 3.4 pts).

Postseason accuracy by season: 2021: 59% of 37, 2022: 62% of 42, 2023: 51% of 41, 2024: 57% of 46, 2025: 63% of 46.

Caveats: bowl games carry opt-outs, transfers and coaching changes the model cannot see; postseason samples are small (about 40 games a year); no historical postseason prices were collected, so there is no market comparison here. Live postseason games get market prices like any other game when bookmakers post them.
