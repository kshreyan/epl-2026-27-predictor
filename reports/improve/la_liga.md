# La Liga -- model review

Generated 2026-12-13T21:34:24+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 73 (44 with a market price)
- Log loss: published 0.9311, raw model 0.9355; on the 44 with a price: ours 0.9852 vs market 0.9793
- Accuracy (top pick right): ours 56.2%, market 47.7% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 41 |
| upset | 23 |
| missed_no_market | 8 |
| model_error | 1 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 12 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 46.1% vs 41.1%, draw 24.6% vs 20.5%, away_win 29.3% vs 38.4%
Expected calibration error: 0.042

Teams we keep over-rating: Málaga CF (-0.51, n=8), Real Sociedad (-0.40, n=7), Celta Vigo (-0.29, n=6), Getafe CF (-0.29, n=7), Levante UD (-0.27, n=8)
Teams we keep under-rating: Athletic Club (+0.39, n=7), Valencia CF (+0.37, n=6), Sevilla FC (+0.24, n=8), Villarreal CF (+0.23, n=8), R. Racing Club (+0.18, n=8)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (fair prices).
Bets: 7, ROI -0.0007, 95% CI [-1.0, 1.063]. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 1208 | 0.9704 | 0.9465 |
| full | 1208 | 0.9780 | 0.9748 |
| identity | 1208 | 0.9684 | 0.9355 |
| team | 1208 | 0.9732 | 0.9571 |
| temperature | 1208 | 0.9665 | 0.9314 |
| temperature_bias | 1208 | 0.9674 | 0.9393 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | +0.0019 | [-0.00229, 0.00582] | 0.179 | 0.01 | 21/37 | 0.00416 | no |
| bias | -0.0020 | [-0.00464, 0.00064] | 0.93225 | 0.01 | 17/37 | -0.01095 | no |
| temperature_bias | +0.0010 | [-0.00495, 0.00693] | 0.359 | 0.01 | 20/37 | -0.00373 | no |
| team | -0.0048 | [-0.01187, 0.00251] | 0.904 | 0.01 | 18/37 | -0.0216 | no |
| full | -0.0096 | [-0.02019, 0.00094] | 0.9635 | 0.01 | 12/37 | -0.03924 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | Real Betis v R. Racing Club | 1-1 | draw | home_win | 0.1818 | 0.1818 | upset |
| 2026-12-06 | Atlético de Madrid v Real Betis | 5-6 | away_win | home_win | 0.1917 | 0.1917 | upset |
| 2026-12-06 | Athletic Club v Real Madrid | 1-1 | draw | away_win | 0.2034 | 0.2034 | upset |
| 2026-12-11 | Elche CF v Sevilla FC | 0-0 | draw | away_win | 0.2707 | 0.2707 | upset |
| 2026-12-12 | Levante UD v Deportivo Alavés | 3-3 | draw | home_win | 0.2799 | 0.2799 | upset |
| 2026-12-06 | Getafe CF v Valencia CF | 0-3 | away_win | home_win | 0.3119 | 0.3119 | upset |
| 2026-12-09 | Rayo Vallecano v Athletic Club | 0-5 | away_win | home_win | 0.3462 | 0.4072 | model_error |
| 2026-12-06 | CA Osasuna v Elche CF | 2-0 | home_win | home_win | 0.4738 | 0.4738 | correct |
| 2026-12-12 | Villarreal CF v Rayo Vallecano | 2-0 | home_win | home_win | 0.5706 | 0.5705 | correct |
| 2026-12-07 | Sevilla FC v Málaga CF | 6-1 | home_win | home_win | 0.6716 | 0.6716 | correct |
| 2026-12-12 | Málaga CF v FC Barcelona | 0-6 | away_win | away_win | 0.8476 | 0.8476 | correct |
