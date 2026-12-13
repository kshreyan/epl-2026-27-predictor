# NCAA Basketball -- model review

Generated 2026-12-13T21:34:40+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 1557 (412 with a market price)
- Log loss: published 0.5165, raw model 0.5272; on the 412 with a price: ours 0.5076 vs market 0.5054
- Accuracy (top pick right): ours 72.5%, market 71.8% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 1128 |
| missed_no_market | 313 |
| upset | 116 |

Outcome bias (predicted vs observed rate): home_win 68.8% vs 69.8%, away_win 31.1% vs 30.2%
Expected calibration error: 0.028

Teams we keep over-rating: Bradley Braves (-0.91, n=8), Harvard Crimson (-0.76, n=9), Winthrop Eagles (-0.66, n=9), North Dakota State Bison (-0.62, n=11), Utah Utes (-0.57, n=7)
Teams we keep under-rating: Northern Illinois Huskies (+0.83, n=9), Fairleigh Dickinson Knights (+0.70, n=7), Tennessee Tech Golden Eagles (+0.66, n=9), Rice Owls (+0.65, n=8), Seton Hall Pirates (+0.62, n=9)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (none prices).
Bets: 0, ROI None, 95% CI None. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 23749 | 0.5474 | 0.5272 |
| full | 23749 | 0.5483 | 0.5396 |
| identity | 23749 | 0.5473 | 0.5272 |
| team | 23749 | 0.5474 | 0.5387 |
| temperature | 23749 | 0.5465 | 0.529 |
| temperature_bias | 23749 | 0.5462 | 0.5297 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | +0.0007 | [0.00022, 0.00125] | 0.0035 | 0.01 | 17/25 | -0.00179 | no |
| bias | -0.0002 | [-0.00027, -6e-05] | 0.9995 | 0.01 | 10/25 | -4e-05 | no |
| temperature_bias | +0.0010 | [0.0004, 0.00168] | 0.00125 | 0.01 | 18/25 | -0.00252 | no |
| team | -0.0001 | [-0.00092, 0.00071] | 0.60125 | 0.01 | 14/25 | -0.01156 | no |
| full | -0.0010 | [-0.00221, 0.00016] | 0.954 | 0.01 | 12/25 | -0.01246 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-09 | Utah Utes v California Baptist Lancers | 77-80 | away_win | home_win | 0.1233 | 0.1237 | upset |
| 2026-12-06 | Washington State Cougars v North Dakota State Bison | 86-95 | away_win | home_win | 0.1323 |  | missed_no_market |
| 2026-12-12 | Colorado Buffaloes v Central Arkansas Bears | 70-72 | away_win | home_win | 0.1537 | 0.154 | upset |
| 2026-12-06 | James Madison Dukes v Longwood Lancers | 79-81 | away_win | home_win | 0.1579 |  | missed_no_market |
| 2026-12-06 | Ohio State Buckeyes v Maryland Terrapins | 65-66 | away_win | home_win | 0.1618 |  | missed_no_market |
| 2026-12-06 | Tulane Green Wave v Louisiana Ragin' Cajuns | 73-78 | away_win | home_win | 0.1662 |  | missed_no_market |
| 2026-12-12 | UMass Lowell River Hawks v Stonehill Skyhawks | 66-72 | away_win | home_win | 0.2005 | 0.2012 | upset |
| 2026-12-06 | Indiana State Sycamores v Southern Indiana Screaming Eagles | 64-65 | away_win | home_win | 0.2088 |  | missed_no_market |
| 2026-12-09 | Weber State Wildcats v Washington State Cougars | 76-75 | home_win | away_win | 0.2313 | 0.2323 | upset |
| 2026-12-12 | South Dakota Coyotes v North Florida Ospreys | 82-89 | away_win | home_win | 0.2679 | 0.2691 | upset |
| 2026-12-08 | UAB Blazers v Belmont Bruins | 62-68 | away_win | home_win | 0.2727 | 0.274 | upset |
| 2026-12-09 | Rutgers Scarlet Knights v Michigan Wolverines | 83-73 | home_win | away_win | 0.2882 | 0.2896 | upset |
| 2026-12-11 | Kansas State Wildcats v Wichita State Shockers | 75-69 | home_win | away_win | 0.2914 | 0.2927 | upset |
| 2026-12-12 | Long Island University Sharks v Princeton Tigers | 84-83 | home_win | away_win | 0.3006 | 0.302 | upset |
| 2026-12-12 | Oklahoma Sooners v Oklahoma State Cowboys | 79-75 | home_win | away_win | 0.3025 | 0.3038 | upset |
| 2026-12-12 | Delaware State Hornets v Longwood Lancers | 91-80 | home_win | away_win | 0.3153 | 0.3167 | upset |
| 2026-12-12 | Lindenwood Lions v Northern Illinois Huskies | 67-61 | home_win | away_win | 0.32 | 0.3214 | upset |
| 2026-12-09 | East Carolina Pirates v Coastal Carolina Chanticleers | 53-59 | away_win | home_win | 0.3213 | 0.3228 | upset |
| 2026-12-09 | Wofford Terriers v Georgia Southern Eagles | 71-76 | away_win | home_win | 0.3305 | 0.3321 | upset |
| 2026-12-08 | Columbia Lions v Hofstra Pride | 59-69 | away_win | home_win | 0.331 | 0.3326 | upset |
