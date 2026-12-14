# UEFA Champions League -- model review

Generated 2026-12-14T01:39:19+00:00. Active correction: **identity**.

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
| bias | 402 | 0.9206 | 1.3863 |
| full | 402 | 0.9407 | 1.4965 |
| identity | 402 | 0.9176 | 1.3219 |
| team | 402 | 0.9232 | 1.412 |
| temperature | 402 | 0.9164 | 1.428 |
| temperature_bias | 402 | 0.9226 | 1.4328 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | +0.0012 | [-0.01395, 0.01564] | 0.43875 | 0.01 | 11/17 | -0.10605 | no |
| bias | -0.0031 | [-0.01289, 0.00605] | 0.732 | 0.01 | 10/17 | -0.06438 | no |
| temperature_bias | -0.0051 | [-0.02192, 0.01054] | 0.7265 | 0.01 | 10/17 | -0.11089 | no |
| team | -0.0056 | [-0.01458, 0.00311] | 0.888 | 0.01 | 5/17 | -0.0901 | no |
| full | -0.0231 | [-0.04911, 0.00047] | 0.97175 | 0.01 | 9/17 | -0.17454 | no |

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
