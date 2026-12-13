# Premier League -- model review

Generated 2026-12-13T21:34:21+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 144 (144 with a market price)
- Log loss: published 1.2152, raw model 1.0705; on the 144 with a price: ours 1.2152 vs market 1.044
- Accuracy (top pick right): ours 47.2%, market 46.5% (the practical ceiling)
- Published 0% outcomes that happened: 1

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| upset | 74 |
| correct | 65 |
| model_beat_market | 3 |
| model_error | 2 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 36 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 42.8% vs 41.0%, draw 25.0% vs 30.6%, away_win 32.2% vs 28.5%
Expected calibration error: 0.052

Teams we keep over-rating: Manchester United (-0.48, n=14), Crystal Palace (-0.42, n=14), Nottingham Forest (-0.20, n=14), Fulham (-0.20, n=15), Sunderland (-0.17, n=14)
Teams we keep under-rating: Hull City (+0.31, n=14), Brentford (+0.24, n=15), Leeds United (+0.23, n=15), Arsenal (+0.17, n=14), Coventry City (+0.15, n=14)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (fair prices).
Bets: 62, ROI 0.1408, 95% CI [-0.3234, 0.6718]. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 1280 | 0.9858 | 1.0668 |
| full | 1280 | 0.9947 | 1.0759 |
| identity | 1280 | 0.9842 | 1.0705 |
| team | 1280 | 0.9921 | 1.097 |
| temperature | 1280 | 0.9843 | 1.0683 |
| temperature_bias | 1280 | 0.9858 | 1.0694 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | -0.0000 | [-0.00194, 0.00188] | 0.51 | 0.01 | 21/38 | 0.00213 | no |
| bias | -0.0015 | [-0.00423, 0.00139] | 0.8605 | 0.01 | 16/38 | 0.00368 | no |
| temperature_bias | -0.0015 | [-0.00566, 0.00251] | 0.766 | 0.01 | 17/38 | 0.00113 | no |
| team | -0.0078 | [-0.01553, -0.00017] | 0.97725 | 0.01 | 14/38 | -0.0265 | no |
| full | -0.0104 | [-0.02043, -0.00082] | 0.983 | 0.01 | 13/38 | -0.00538 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-06 | Newcastle United v Sunderland | 0-1 | away_win | home_win | 0.2136 | 0.2136 | upset |
| 2026-12-12 | Manchester City v Chelsea | 3-3 | draw | home_win | 0.2193 | 0.2193 | upset |
| 2026-12-12 | Liverpool v Leeds United | 0-0 | draw | home_win | 0.2569 | 0.2569 | upset |
| 2026-12-06 | Tottenham Hotspur v Arsenal | 1-1 | draw | away_win | 0.2713 | 0.2713 | upset |
| 2026-12-06 | Everton v Fulham | 2-2 | draw | home_win | 0.2803 | 0.2803 | upset |
| 2026-12-12 | Fulham v Brentford | 0-2 | away_win | away_win | 0.4144 | 0.4144 | correct |
| 2026-12-12 | Ipswich Town v Newcastle United | 0-3 | away_win | away_win | 0.4763 | 0.4763 | correct |
