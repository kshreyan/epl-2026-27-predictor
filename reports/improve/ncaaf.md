# NCAA Football -- model review

Generated 2026-12-14T01:39:26+00:00. Active correction: **full**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 327 (10 with a market price)
- Log loss: published 0.6205, raw model 0.6224; on the 10 with a price: ours 0.529 vs market 0.5289
- Accuracy (top pick right): ours 60.9%, market 80.0% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 199 |
| missed_no_market | 126 |
| upset | 2 |

Outcome bias (predicted vs observed rate): home_win 58.0% vs 56.0%, away_win 42.0% vs 44.0%
Expected calibration error: 0.065

Teams we keep over-rating: Ball State Cardinals (-0.94, n=4), Kansas State Wildcats (-0.90, n=5), Virginia Tech Hokies (-0.88, n=4), Kent State Golden Flashes (-0.88, n=4), Mississippi State Bulldogs (-0.85, n=4)
Teams we keep under-rating: Louisiana Ragin' Cajuns (+0.87, n=4), Utah Utes (+0.84, n=6), Iowa Hawkeyes (+0.83, n=5), Kennesaw State Owls (+0.81, n=4), Georgia Southern Eagles (+0.81, n=6)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (none prices).
Bets: 0, ROI None, 95% CI None. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 3269 | 0.5643 | 0.6223 |
| full | 3269 | 0.5588 | 0.6077 |
| identity | 3269 | 0.5639 | 0.6224 |
| team | 3269 | 0.5603 | 0.609 |
| temperature | 3269 | 0.5620 | 0.6184 |
| temperature_bias | 3269 | 0.5618 | 0.6156 |

Gate vs the champion (full): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| identity | -0.0051 | [-0.00875, -0.00125] | 0.99375 | 0.01 | 7/21 | -0.0147 | no |
| temperature | -0.0033 | [-0.00615, -0.00041] | 0.987 | 0.01 | 7/21 | -0.01069 | no |
| bias | -0.0056 | [-0.00929, -0.00167] | 0.99725 | 0.01 | 6/21 | -0.01463 | no |
| temperature_bias | -0.0031 | [-0.0058, -0.00037] | 0.9865 | 0.01 | 6/21 | -0.00792 | no |
| team | -0.0016 | [-0.00448, 0.00133] | 0.86925 | 0.01 | 7/21 | -0.00128 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | Army Black Knights v Navy Midshipmen | 27-24 | home_win | home_win | 0.5329 |  | correct |
