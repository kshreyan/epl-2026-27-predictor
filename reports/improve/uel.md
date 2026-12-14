# UEFA Europa League -- model review

Generated 2026-12-14T01:39:20+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 72 (72 with a market price)
- Log loss: published 0.9989, raw model 1.0327; on the 72 with a price: ours 0.9989 vs market 0.9668
- Accuracy (top pick right): ours 47.2%, market 59.7% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 32 |
| upset | 27 |
| model_error | 11 |
| model_beat_market | 2 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 9 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 46.7% vs 38.9%, draw 21.7% vs 22.2%, away_win 31.6% vs 38.9%
Expected calibration error: 0.060

Teams we keep over-rating: Sparta Praha (-0.92, n=4), Omonia (-0.82, n=4), FC Ararat-Armenia (-0.69, n=4), Hapoel Beer Sheva (-0.68, n=4), Sunderland (-0.62, n=4)
Teams we keep under-rating: N.E.C. (+0.90, n=4), Viktoria Plzen (+0.70, n=4), TSG Hoffenheim (+0.69, n=4), Anderlecht (+0.49, n=4), Celje (+0.49, n=4)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (real prices).
Bets: 69, ROI 0.0428, 95% CI [-0.4433, 0.6006]. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 456 | 0.9674 | 1.0478 |
| full | 456 | 0.9784 | 1.0503 |
| identity | 456 | 0.9632 | 1.0327 |
| team | 456 | 0.9664 | 1.0304 |
| temperature | 456 | 0.9619 | 1.0401 |
| temperature_bias | 456 | 0.9683 | 1.0473 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | +0.0013 | [-0.00525, 0.00733] | 0.33925 | 0.01 | 10/19 | -0.00734 | no |
| bias | -0.0042 | [-0.01251, 0.00417] | 0.83225 | 0.01 | 11/19 | -0.01512 | no |
| temperature_bias | -0.0050 | [-0.01513, 0.00411] | 0.852 | 0.01 | 9/19 | -0.0146 | no |
| team | -0.0032 | [-0.01296, 0.00676] | 0.7285 | 0.01 | 9/19 | 0.00231 | no |
| full | -0.0152 | [-0.03043, -0.00058] | 0.979 | 0.01 | 5/19 | -0.01759 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Bournemouth v Viktoria Plzen | 2-3 | away_win | home_win | 0.1377 | 0.1377 | upset |
| 2026-12-10 | Celje v Olympiacos | 1-1 | draw | away_win | 0.1972 | 0.1972 | upset |
| 2026-12-10 | Levski Sofia v Lillestrom | 3-3 | draw | home_win | 0.2487 | 0.2487 | upset |
| 2026-12-10 | Jagiellonia Bialystok v Crystal Palace | 2-2 | draw | away_win | 0.2491 | 0.2491 | upset |
| 2026-12-10 | Olympique Lyonnais v Union Saint-Gilloise | 2-2 | draw | home_win | 0.2635 | 0.2635 | upset |
| 2026-12-10 | Marseille v Celta Vigo | 1-1 | draw | home_win | 0.2834 | 0.2834 | upset |
| 2026-12-10 | Lech Poznan v Ferencváros | 2-1 | home_win | home_win | 0.3725 | 0.3725 | correct |
| 2026-12-10 | Anderlecht v TSG Hoffenheim | 1-4 | away_win | away_win | 0.4219 | 0.4219 | correct |
| 2026-12-10 | Omonia v Celtic | 2-3 | away_win | away_win | 0.4322 | 0.4322 | correct |
| 2026-12-10 | RB Salzburg v Sparta Praha | 1-0 | home_win | home_win | 0.4787 | 0.4787 | correct |
| 2026-12-10 | AC Milan v Sunderland | 3-0 | home_win | home_win | 0.4958 | 0.4958 | correct |
| 2026-12-10 | Stade Rennais FC v GNK Dinamo | 2-1 | home_win | home_win | 0.5526 | 0.5526 | correct |
| 2026-12-10 | AZ Alkmaar v Sturm Graz | 1-0 | home_win | home_win | 0.6288 | 0.6288 | correct |
| 2026-12-10 | FC Ararat-Armenia v N.E.C. | 2-3 | away_win | away_win | 0.6408 | 0.6408 | correct |
| 2026-12-10 | Bayer Leverkusen v Besiktas | 4-0 | home_win | home_win | 0.6715 | 0.6716 | correct |
| 2026-12-10 | Hapoel Beer Sheva v Juventus | 1-5 | away_win | away_win | 0.7545 | 0.7545 | correct |
| 2026-12-10 | Real Sociedad v Torreense | 3-2 | home_win | home_win | 0.8573 | 0.8573 | correct |
| 2026-12-10 | Benfica v OFI Crete | 6-1 | home_win | home_win | 0.8867 | 0.8867 | correct |
