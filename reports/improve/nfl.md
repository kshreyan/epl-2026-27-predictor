# NFL -- model review

Generated 2026-12-13T21:34:36+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 87 (15 with a market price)
- Log loss: published 0.6051, raw model 0.6338; on the 15 with a price: ours 0.6406 vs market 0.6335
- Accuracy (top pick right): ours 70.1%, market 66.7% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 61 |
| missed_no_market | 21 |
| upset | 5 |

Outcome bias (predicted vs observed rate): home_win 55.4% vs 56.3%, away_win 42.3% vs 43.7%
Expected calibration error: 0.069

Teams we keep over-rating: Baltimore Ravens (-0.79, n=5), Atlanta Falcons (-0.73, n=5), Miami Dolphins (-0.68, n=6), Los Angeles Chargers (-0.54, n=6), Dallas Cowboys (-0.54, n=6)
Teams we keep under-rating: Chicago Bears (+0.89, n=5), San Francisco 49ers (+0.64, n=5), Los Angeles Rams (+0.37, n=5), Buffalo Bills (+0.31, n=6), Carolina Panthers (+0.31, n=6)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (none prices).
Bets: 0, ROI None, 95% CI None. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 4984 | 0.6295 | 0.6372 |
| full | 4984 | 0.6388 | 0.6527 |
| identity | 4984 | 0.6291 | 0.6338 |
| team | 4984 | 0.6397 | 0.6349 |
| temperature | 4984 | 0.6298 | 0.6365 |
| temperature_bias | 4984 | 0.6303 | 0.6409 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | -0.0007 | [-0.00167, 0.00029] | 0.90925 | 0.01 | 37/96 | -0.00268 | no |
| bias | -0.0004 | [-0.00163, 0.00087] | 0.73525 | 0.01 | 49/96 | -0.0034 | no |
| temperature_bias | -0.0012 | [-0.00275, 0.00031] | 0.942 | 0.01 | 45/96 | -0.00709 | no |
| team | -0.0106 | [-0.01504, -0.00647] | 1.0 | 0.01 | 37/96 | -0.00109 | no |
| full | -0.0096 | [-0.01378, -0.00541] | 1.0 | 0.01 | 34/96 | -0.01887 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-06 | New England Patriots v Buffalo Bills | 26-24 | home_win | away_win | 0.1817 | 0.2046 | upset |
| 2026-12-06 | Cleveland Browns v Cincinnati Bengals | 27-10 | home_win | away_win | 0.2338 | 0.2527 | upset |
| 2026-12-06 | Tennessee Titans v Washington Commanders | 27-20 | home_win | away_win | 0.3406 | 0.3521 | upset |
| 2026-12-06 | Arizona Cardinals v Philadelphia Eagles | 39-38 | home_win | away_win | 0.3425 | 0.3541 | upset |
| 2026-12-06 | Pittsburgh Steelers v Houston Texans | 13-10 | home_win | away_win | 0.4548 | 0.4599 | upset |
| 2026-12-06 | Chicago Bears v Jacksonville Jaguars | 27-9 | home_win | home_win | 0.6056 | 0.6007 | correct |
| 2026-12-10 | New England Patriots v Minnesota Vikings | 9-10 | away_win | away_win | 0.6865 | 0.677 | correct |
| 2026-12-07 | Seattle Seahawks v Dallas Cowboys | 36-10 | home_win | home_win | 0.7086 | 0.6964 | correct |
| 2026-12-06 | New Orleans Saints v Green Bay Packers | 20-33 | away_win | away_win | 0.7173 | 0.7035 | correct |
| 2026-12-06 | Tampa Bay Buccaneers v Los Angeles Chargers | 20-12 | home_win | home_win | 0.7263 | 0.7121 | correct |
| 2026-12-06 | New York Giants v San Francisco 49ers | 23-33 | away_win | away_win | 0.732 | 0.7178 | correct |
| 2026-12-06 | Atlanta Falcons v Detroit Lions | 12-20 | away_win | away_win | 0.7434 | 0.7285 | correct |
| 2026-12-06 | Minnesota Vikings v Carolina Panthers | 30-17 | home_win | home_win | 0.7496 | 0.7339 | correct |
| 2026-12-06 | Denver Broncos v Miami Dolphins | 41-10 | home_win | home_win | 0.9369 | 0.9093 | correct |
