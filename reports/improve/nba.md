# NBA -- model review

Generated 2026-12-14T01:39:24+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 308 (58 with a market price)
- Log loss: published 0.6235, raw model 0.6295; on the 58 with a price: ours 0.6763 vs market 0.6698
- Accuracy (top pick right): ours 67.2%, market 56.9% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 207 |
| missed_no_market | 76 |
| upset | 25 |

Outcome bias (predicted vs observed rate): home_win 53.3% vs 50.3%, away_win 46.7% vs 49.7%
Expected calibration error: 0.046

Teams we keep over-rating: Charlotte Hornets (-0.60, n=19), Oklahoma City Thunder (-0.50, n=20), LA Clippers (-0.41, n=20), Cleveland Cavaliers (-0.40, n=22), Toronto Raptors (-0.20, n=20)
Teams we keep under-rating: Miami Heat (+0.55, n=20), Golden State Warriors (+0.30, n=20), Dallas Mavericks (+0.26, n=19), Memphis Grizzlies (+0.24, n=22), Chicago Bulls (+0.22, n=19)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (real prices).
Bets: 1, ROI 0.088, 95% CI None. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 5183 | 0.6168 | 0.6307 |
| full | 5183 | 0.6185 | 0.6473 |
| identity | 5183 | 0.6165 | 0.6295 |
| team | 5183 | 0.6172 | 0.6423 |
| temperature | 5183 | 0.6165 | 0.6353 |
| temperature_bias | 5183 | 0.6169 | 0.6355 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | -0.0001 | [-0.0008, 0.00066] | 0.56875 | 0.01 | 14/29 | -0.00577 | no |
| bias | -0.0004 | [-0.00081, 8e-05] | 0.94425 | 0.01 | 8/29 | -0.00114 | no |
| temperature_bias | -0.0004 | [-0.00131, 0.00045] | 0.8195 | 0.01 | 13/29 | -0.00602 | no |
| team | -0.0008 | [-0.00322, 0.00166] | 0.73625 | 0.01 | 14/29 | -0.01279 | no |
| full | -0.0020 | [-0.00452, 0.00043] | 0.943 | 0.01 | 12/29 | -0.01776 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Sacramento Kings v Minnesota Timberwolves | 109-106 | home_win | away_win | 0.1949 | 0.2184 | upset |
| 2026-12-10 | Orlando Magic v Chicago Bulls | 101-106 | away_win | home_win | 0.2352 | 0.2548 | upset |
| 2026-12-10 | Los Angeles Lakers v Utah Jazz | 119-120 | away_win | home_win | 0.3132 | 0.3275 | upset |
| 2026-12-10 | Washington Wizards v Indiana Pacers | 106-105 | home_win | away_win | 0.3424 | 0.3548 | upset |
| 2026-12-10 | Philadelphia 76ers v Detroit Pistons | 93-110 | away_win | home_win | 0.3602 | 0.3713 | upset |
| 2026-12-12 | Cleveland Cavaliers v Golden State Warriors | 106-116 | away_win | home_win | 0.4293 | 0.436 | upset |
| 2026-12-11 | Boston Celtics v San Antonio Spurs | 94-84 | home_win | away_win | 0.4309 | 0.4375 | upset |
| 2026-12-10 | Golden State Warriors v Denver Nuggets | 142-117 | home_win | away_win | 0.4565 | 0.4616 | upset |
| 2026-12-12 | Philadelphia 76ers v Orlando Magic | 100-118 | away_win | home_win | 0.4573 | 0.4623 | upset |
| 2026-12-12 | Portland Trail Blazers v Atlanta Hawks | 114-121 | away_win | home_win | 0.4729 | 0.477 | upset |
| 2026-12-07 | Chicago Bulls v Brooklyn Nets | 91-118 | away_win | home_win | 0.4738 | 0.4757 | upset |
| 2026-12-10 | Brooklyn Nets v New Orleans Pelicans | 121-116 | home_win | away_win | 0.4747 | 0.4787 | upset |
| 2026-12-12 | Phoenix Suns v Minnesota Timberwolves | 119-131 | away_win | away_win | 0.5135 | 0.5148 | correct |
| 2026-12-12 | Washington Wizards v Charlotte Hornets | 90-96 | away_win | away_win | 0.5168 | 0.5182 | correct |
| 2026-12-12 | Miami Heat v New York Knicks | 104-98 | home_win | home_win | 0.5323 | 0.5326 | correct |
| 2026-12-10 | Dallas Mavericks v Portland Trail Blazers | 129-95 | home_win | home_win | 0.5356 | 0.5356 | correct |
| 2026-12-07 | Indiana Pacers v Miami Heat | 138-110 | home_win | home_win | 0.5399 | 0.5373 | correct |
| 2026-12-10 | Miami Heat v Cleveland Cavaliers | 139-89 | home_win | home_win | 0.5556 | 0.5543 | correct |
| 2026-12-07 | New Orleans Pelicans v Golden State Warriors | 119-120 | away_win | away_win | 0.5685 | 0.5639 | correct |
| 2026-12-10 | Phoenix Suns v Oklahoma City Thunder | 104-123 | away_win | away_win | 0.6014 | 0.5973 | correct |
