# Ligue 1 -- model review

Generated 2026-12-13T21:34:32+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 86 (86 with a market price)
- Log loss: published 0.9368, raw model 0.9527; on the 86 with a price: ours 0.9368 vs market 0.9286
- Accuracy (top pick right): ours 57.0%, market 57.0% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 48 |
| upset | 36 |
| model_beat_market | 1 |
| model_error | 1 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 11 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 43.6% vs 51.2%, draw 23.7% vs 15.1%, away_win 32.6% vs 33.7%
Expected calibration error: 0.059

Teams we keep over-rating: RC Strasbourg Alsace (-0.62, n=10), Stade Rennais FC (-0.30, n=9), Havre Athletic Club (-0.26, n=9), LOSC Lille (-0.22, n=9), Angers SCO (-0.21, n=10)
Teams we keep under-rating: Paris Saint-Germain (+0.45, n=10), Olympique de Marseille (+0.37, n=9), OGC Nice (+0.27, n=10), Toulouse FC (+0.20, n=10), FC Lorient (+0.19, n=9)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (fair prices).
Bets: 34, ROI -0.1632, 95% CI [-0.554, 0.2757]. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 1002 | 0.9979 | 0.9515 |
| full | 1002 | 1.0117 | 0.9898 |
| identity | 1002 | 0.9961 | 0.9527 |
| team | 1002 | 1.0070 | 0.9874 |
| temperature | 1002 | 0.9973 | 0.9522 |
| temperature_bias | 1002 | 0.9991 | 0.9526 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | -0.0012 | [-0.0035, 0.00109] | 0.85925 | 0.01 | 19/37 | 0.00051 | no |
| bias | -0.0018 | [-0.00442, 0.00085] | 0.90975 | 0.01 | 20/37 | 0.00123 | no |
| temperature_bias | -0.0030 | [-0.00685, 0.00078] | 0.93775 | 0.01 | 15/37 | 8e-05 | no |
| team | -0.0109 | [-0.01989, -0.00187] | 0.99075 | 0.01 | 12/37 | -0.03467 | no |
| full | -0.0156 | [-0.02555, -0.00562] | 0.9985 | 0.01 | 11/37 | -0.03706 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | Angers SCO v RC Strasbourg Alsace | 1-0 | home_win | away_win | 0.2326 | 0.2326 | upset |
| 2026-12-12 | Stade Brestois 29 v Estac Troyes | 0-1 | away_win | home_win | 0.2348 | 0.2348 | upset |
| 2026-12-11 | AJ Auxerre v Toulouse FC | 1-1 | draw | away_win | 0.2619 | 0.2619 | upset |
| 2026-12-12 | OGC Nice v RC Lens | 1-2 | away_win | home_win | 0.3373 | 0.3373 | upset |
| 2026-12-12 | Havre Athletic Club v Le Mans FC | 2-0 | home_win | away_win | 0.3437 | 0.3437 | upset |
| 2026-12-06 | Stade Rennais FC v Stade Brestois 29 | 4-3 | home_win | home_win | 0.4687 | 0.4687 | correct |
| 2026-12-06 | Olympique de Marseille v OGC Nice | 1-0 | home_win | home_win | 0.4809 | 0.4809 | correct |
| 2026-12-06 | Estac Troyes v Olympique Lyonnais | 1-2 | away_win | away_win | 0.4837 | 0.4837 | correct |
| 2026-12-12 | Paris Saint-Germain v Paris FC | 2-0 | home_win | home_win | 0.6017 | 0.6017 | correct |
