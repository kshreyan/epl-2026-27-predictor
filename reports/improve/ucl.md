# UEFA Champions League -- model review

Generated 2026-12-13T21:34:35+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 18 (18 with a market price)
- Log loss: published 1.2011, raw model 1.3219; on the 18 with a price: ours 1.2011 vs market 1.1912
- Accuracy (top pick right): ours 33.3%, market 33.3% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| upset | 12 |
| correct | 6 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 6 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 45.7% vs 33.3%, draw 22.6% vs 38.9%, away_win 31.7% vs 27.8%
Expected calibration error: 0.152

Teams we keep over-rating: 
Teams we keep under-rating: 

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (none prices).
Bets: 0, ROI None, 95% CI None. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 377 | 0.9445 | 1.3921 |
| full | 377 | 0.9692 | 1.446 |
| identity | 377 | 0.9402 | 1.3219 |
| team | 377 | 0.9472 | 1.407 |
| temperature | 377 | 0.9468 | 1.3534 |
| temperature_bias | 377 | 0.9485 | 1.3772 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | -0.0067 | [-0.01391, 8e-05] | 0.97225 | 0.01 | 8/17 | -0.03152 | no |
| bias | -0.0044 | [-0.01794, 0.00847] | 0.74925 | 0.01 | 9/17 | -0.07022 | no |
| temperature_bias | -0.0083 | [-0.02293, 0.00528] | 0.879 | 0.01 | 7/17 | -0.05532 | no |
| team | -0.0070 | [-0.0164, 0.00191] | 0.94025 | 0.01 | 9/17 | -0.0851 | no |
| full | -0.0290 | [-0.05246, -0.00643] | 0.996 | 0.01 | 6/17 | -0.12409 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-08 | Bayern Munich v Slavia Praha | 3-5 | away_win | home_win | 0.0685 | 0.0715 | upset |
| 2026-12-09 | Liverpool v Porto | 1-2 | away_win | home_win | 0.1959 | 0.1992 | upset |
| 2026-12-08 | AS Roma v Sporting CP | 0-0 | draw | home_win | 0.202 | 0.2007 | upset |
| 2026-12-08 | Manchester United v RB Leipzig | 1-1 | draw | home_win | 0.2318 | 0.238 | upset |
| 2026-12-08 | Aston Villa v Paris Saint-Germain | 1-1 | draw | away_win | 0.2376 | 0.2406 | upset |
| 2026-12-09 | PSV Eindhoven v Atlético Madrid | 1-1 | draw | away_win | 0.2486 | 0.2517 | upset |
| 2026-12-09 | LASK v Fenerbahce | 2-2 | draw | away_win | 0.252 | 0.2584 | upset |
| 2026-12-09 | Real Betis v Como | 0-0 | draw | away_win | 0.2602 | 0.2657 | upset |
| 2026-12-08 | AEK Athens v Galatasaray | 3-3 | draw | home_win | 0.2689 | 0.2734 | upset |
| 2026-12-09 | VfB Stuttgart v Lille | 0-1 | away_win | home_win | 0.2758 | 0.2749 | upset |
| 2026-12-09 | Arsenal v Real Madrid | 2-4 | away_win | home_win | 0.3097 | 0.3161 | upset |
| 2026-12-09 | Borussia Dortmund v Inter Milan | 2-1 | home_win | away_win | 0.3472 | 0.3324 | upset |
| 2026-12-09 | RC Lens v Bodø/Glimt | 4-0 | home_win | home_win | 0.3827 | 0.4 | correct |
| 2026-12-08 | Viking FK v Feyenoord | 3-2 | home_win | home_win | 0.4545 | 0.4436 | correct |
| 2026-12-08 | Barcelona v Manchester City | 2-1 | home_win | home_win | 0.494 | 0.4796 | correct |
| 2026-12-08 | Napoli v Club Brugge | 2-1 | home_win | home_win | 0.5318 | 0.5458 | correct |
| 2026-12-09 | Slovan Bratislava v Shakhtar Donetsk | 0-3 | away_win | away_win | 0.5897 | 0.5914 | correct |
| 2026-12-08 | Villarreal v Sabah FK | 4-2 | home_win | home_win | 0.7806 | 0.7946 | correct |
