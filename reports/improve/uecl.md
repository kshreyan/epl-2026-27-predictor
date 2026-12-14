# UEFA Conference League -- model review

Generated 2026-12-14T01:39:20+00:00. Active correction: **identity**.

## Season scorecard (published pre-kickoff predictions)

- Matches scored: 72 (62 with a market price)
- Log loss: published 0.9782, raw model 1.0275; on the 62 with a price: ours 0.9799 vs market 0.9336
- Accuracy (top pick right): ours 48.6%, market 58.1% (the practical ceiling)
- Published 0% outcomes that happened: 0

## Where predictions went wrong

| Attribution | Matches |
|---|---|
| correct | 33 |
| upset | 24 |
| model_error | 8 |
| missed_no_market | 5 |
| model_beat_market | 2 |

Misses where the result went against the run of play (>= 0.5 xG the other way): 13 -- variance, not model error.

Outcome bias (predicted vs observed rate): home_win 43.9% vs 47.2%, draw 22.6% vs 19.4%, away_win 33.5% vs 33.3%
Expected calibration error: 0.053

Teams we keep over-rating: Getafe (-0.69, n=4), KuPS Kuopio (-0.56, n=4), Hearts (-0.52, n=4), Hajduk Split (-0.51, n=4), FC Thun (-0.48, n=4)
Teams we keep under-rating: Sint-Truidense (+0.80, n=4), Monaco (+0.79, n=4), AGF Aarhus (+0.53, n=4), Universitatea Craiova (+0.51, n=4), SC Freiburg (+0.49, n=4)

## Betting edge vs the market

Rule: 1 unit on every outcome our published probability rates >= 3% above the market (real prices).
Bets: 52, ROI 0.0008, 95% CI [-0.5813, 0.6163]. **No proven edge** -- do not bet on these disagreements.

## Candidate corrections (walk-forward, every score out of sample)

| Candidate | Matches | Log loss | This season |
|---|---|---|---|
| bias | 349 | 1.0117 | 1.0355 |
| full | 349 | 1.0231 | 1.0732 |
| identity | 349 | 1.0063 | 1.0275 |
| team | 349 | 1.0085 | 1.0459 |
| temperature | 349 | 1.0024 | 1.0254 |
| temperature_bias | 349 | 1.0073 | 1.0344 |

Gate vs the champion (identity): one-sided paired bootstrap, Bonferroni across 5 challengers, >= half the blocks, not worse on this season's matches.

| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |
|---|---|---|---|---|---|---|---|
| temperature | +0.0039 | [-0.01106, 0.018] | 0.3025 | 0.01 | 10/15 | 0.00215 | no |
| bias | -0.0054 | [-0.01962, 0.00868] | 0.77925 | 0.01 | 5/15 | -0.00796 | no |
| temperature_bias | -0.0010 | [-0.0192, 0.01691] | 0.52975 | 0.01 | 7/15 | -0.00688 | no |
| team | -0.0023 | [-0.01271, 0.00785] | 0.67275 | 0.01 | 8/15 | -0.01834 | no |
| full | -0.0168 | [-0.04152, 0.00669] | 0.914 | 0.01 | 5/15 | -0.04567 | no |

## Last 7 days, biggest misses first

| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Brighton & Hove Albion v Monaco | 2-2 | draw | home_win | 0.202 | 0.202 | upset |
| 2026-12-10 | SK Brann v Braga | 1-0 | home_win | away_win | 0.2252 | 0.2252 | upset |
| 2026-12-10 | Copenhagen v Lugano | 1-1 | draw | home_win | 0.2353 | 0.2353 | upset |
| 2026-12-10 | AGF Aarhus v FC Twente | 1-0 | home_win | away_win | 0.295 | 0.295 | upset |
| 2026-12-10 | Mjallby v Pafos | 0-1 | away_win | home_win | 0.3196 | 0.3196 | upset |
| 2026-12-10 | Sint-Truidense v Ajax | 2-0 | home_win | away_win | 0.3349 | 0.3349 | upset |
| 2026-12-10 | Hajduk Split v FC Nordsjaelland | 0-4 | away_win | home_win | 0.3456 | 0.3456 | upset |
| 2026-12-10 | Kairat Almaty v Universitatea Craiova | 0-3 | away_win | away_win | 0.4133 | 0.4133 | correct |
| 2026-12-10 | FC Thun v Gent | 2-3 | away_win | away_win | 0.4229 | 0.4229 | correct |
| 2026-12-10 | SC Freiburg v Panathinaikos | 2-1 | home_win | home_win | 0.548 | 0.548 | correct |
| 2026-12-10 | KF Egnatia v Kauno Zalgiris | 3-1 | home_win | home_win | 0.5758 | 0.5758 | correct |
| 2026-12-10 | KuPS Kuopio v CSKA Sofia | 0-1 | away_win | away_win | 0.5789 | 0.5789 | correct |
| 2026-12-10 | Hearts v Borac Banja Luka | 1-0 | home_win | home_win | 0.6456 | 0.6455 | correct |
| 2026-12-10 | Riga FC v Atalanta | 1-6 | away_win | away_win | 0.6573 | 0.6573 | correct |
| 2026-12-10 | Trabzonspor v Jablonec | 2-0 | home_win | home_win | 0.6866 | 0.6866 | correct |
| 2026-12-10 | FC Iberia 1999 v Crvena Zvezda | 0-1 | away_win | away_win | 0.7462 | 0.7461 | correct |
| 2026-12-10 | Lincoln Red Imps v Midtjylland | 0-4 | away_win | away_win | 0.7653 | 0.7653 | correct |
| 2026-12-10 | Getafe v Inter Club d'Escaldes | 4-1 | home_win | home_win | 0.8306 | 0.8305 | correct |
