# Serie A -- model review

Generated 2026-12-13T21:34:27+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 104 (72 with a market price)
- Log loss: published 0.9247, raw model 0.942; on the 72 with a price: ours 0.9937 vs market 0.9745
- Accuracy (top pick right): ours 58.7%, market 59.7% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 61 |
| upset | 29 |
| missed_no_market | 10 |
| model_error | 4 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 16 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 40.4% vs 50.0%, draw 25.1% vs 20.2%, away_win 34.4% vs 29.8%
Expected calibration error: 0.060

Teams we keep over-rating: Udinese (-0.50, n=11), Sassuolo (-0.46, n=11), Napoli (-0.32, n=10), Fiorentina (-0.23, n=10), Lecce (-0.20, n=11)
Teams we keep under-rating: Lazio (+0.54, n=10), Frosinone (+0.41, n=11), Milan (+0.37, n=10), Bologna (+0.35, n=11), Genoa (+0.25, n=10)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (fair prices).
Bets: 20, ROI -0.489, 95% CI [-0.8882, -0.0746]. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 1240 | 0.9832 | 0.946 |
| full | 1240 | 0.9868 | 0.9431 |
| identity | 1240 | 0.9828 | 0.942 |
| team | 1240 | 0.9846 | 0.9446 |
| temperature | 1240 | 0.9826 | 0.9399 |
| temperature_bias | 1240 | 0.9814 | 0.9494 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | +0.0002 | [-0.00201, 0.00242] | 0.40975 | 0.01 | 19/37 | 0.00216 | no |
| bias | -0.0004 | [-0.00444, 0.00364] | 0.56875 | 0.01 | 16/37 | -0.00395 | no |
| temperature_bias | +0.0014 | [-0.00431, 0.007] | 0.307 | 0.01 | 20/37 | -0.00738 | no |
| team | -0.0018 | [-0.00865, 0.0052] | 0.69725 | 0.01 | 19/37 | -0.00256 | no |
| full | -0.0040 | [-0.01371, 0.00546] | 0.79475 | 0.01 | 17/37 | -0.00112 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-06 | Lazio v Atalanta | 2-2 | draw | home_win | 0.244 | 0.244 | upset |
| 2026-12-06 | Genoa v Torino | 2-2 | draw | home_win | 0.3008 | 0.3008 | upset |
| 2026-12-12 | Cagliari v Venezia | 0-0 | draw | away_win | 0.3015 | 0.3015 | upset |
| 2026-12-12 | Lecce v Sassuolo | 0-1 | away_win | away_win | 0.3661 | 0.3661 | correct |
| 2026-12-11 | Udinese v Frosinone | 2-3 | away_win | away_win | 0.4018 | 0.4018 | correct |
| 2026-12-07 | Venezia v Sassuolo | 2-1 | home_win | home_win | 0.4185 | 0.4185 | correct |
| 2026-12-07 | Fiorentina v Cagliari | 3-1 | home_win | home_win | 0.5597 | 0.5597 | correct |
| 2026-12-12 | Como v Bologna | 2-1 | home_win | home_win | 0.5868 | 0.5869 | correct |
| 2026-12-06 | Juventus v Udinese | 4-0 | home_win | home_win | 0.6631 | 0.6631 | correct |
| 2026-12-06 | Milan v Parma | 1-0 | home_win | home_win | 0.778 | 0.778 | correct |
