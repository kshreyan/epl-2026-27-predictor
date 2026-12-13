# Bundesliga -- model review

Generated 2026-12-13T21:34:30+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 86 (51 with a market price)
- Log loss: published 0.9964, raw model 0.9968; on the 51 with a price: ours 0.9825 vs market 0.9944
- Accuracy (top pick right): ours 50.0%, market 51.0% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 42 |
| upset | 24 |
| missed_no_market | 17 |
| model_error | 2 |
| model_beat_market | 1 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 15 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 43.6% vs 48.8%, draw 23.9% vs 22.1%, away_win 32.6% vs 29.1%
Expected calibration error: 0.043

Teams we keep over-rating: Borussia Mönchengladbach (-0.36, n=10), TSG Hoffenheim (-0.33, n=9), FC Schalke 04 (-0.29, n=10), VfB Stuttgart (-0.22, n=10), 1. FC Union Berlin (-0.21, n=10)
Teams we keep under-rating: Bayer 04 Leverkusen (+0.29, n=9), Hamburger SV (+0.29, n=10), SV Werder Bremen (+0.27, n=9), Sport-Club Freiburg (+0.26, n=9), Eintracht Frankfurt (+0.19, n=10)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (fair prices).
Bets: 18, ROI 0.8558, 95% CI [-0.3193, 2.2202]. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 999 | 0.9900 | 1.0025 |
| full | 999 | 0.9992 | 1.0287 |
| identity | 999 | 0.9882 | 0.9968 |
| team | 999 | 0.9953 | 1.0327 |
| temperature | 999 | 0.9896 | 0.9972 |
| temperature_bias | 999 | 0.9903 | 1.0072 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | -0.0014 | [-0.00258, -0.00021] | 0.98775 | 0.01 | 12/37 | -0.00042 | no |
| bias | -0.0018 | [-0.00564, 0.00208] | 0.81675 | 0.01 | 15/37 | -0.0057 | no |
| temperature_bias | -0.0021 | [-0.00686, 0.00257] | 0.818 | 0.01 | 16/37 | -0.01038 | no |
| team | -0.0071 | [-0.01555, 0.00132] | 0.9535 | 0.01 | 13/37 | -0.03586 | no |
| full | -0.0109 | [-0.02105, -0.00069] | 0.983 | 0.01 | 13/37 | -0.03191 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | Borussia Mönchengladbach v Eintracht Frankfurt | 2-2 | draw | away_win | 0.237 | 0.237 | upset |
| 2026-12-12 | 1. FC Köln v RB Leipzig | 4-1 | home_win | away_win | 0.2486 | 0.2486 | upset |
| 2026-12-06 | SV Elversberg v VfB Stuttgart | 5-2 | home_win | away_win | 0.2668 | 0.2668 | upset |
| 2026-12-11 | Hamburger SV v FC Schalke 04 | 1-3 | away_win | home_win | 0.2982 | 0.2982 | upset |
| 2026-12-12 | SC Paderborn 07 v SV Elversberg | 1-4 | away_win | home_win | 0.3633 | 0.3633 | upset |
| 2026-12-06 | FC Schalke 04 v Borussia Dortmund | 0-1 | away_win | away_win | 0.5829 | 0.5829 | correct |
| 2026-12-12 | Borussia Dortmund v FC Augsburg | 4-2 | home_win | home_win | 0.6094 | 0.6094 | correct |
| 2026-12-12 | VfB Stuttgart v 1. FC Union Berlin | 2-1 | home_win | home_win | 0.6315 | 0.6315 | correct |
