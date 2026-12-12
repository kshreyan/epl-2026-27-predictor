# LIGUE_1 Matchweek 14 Update Report

Generated: 2026-12-12T05:52:58+00:00

Locked 1 real result(s). 188 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                   |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------------|---------------------------:|---------------------------:|--------------------------------:|
| AS Monaco              |                    0.00071 |                    0.00186 |                        -2e-05   |
| LOSC Lille             |                    0.00055 |                    0.00308 |                        -6e-05   |
| Olympique de Marseille |                    0.0005  |                    0.00059 |                        -2e-05   |
| RC Lens                |                    0.00019 |                    0.00023 |                         4e-05   |
| Olympique Lyonnais     |                    0.00016 |                    0.00134 |                         5e-05   |
| Stade Rennais FC       |                    5e-05   |                    0.00217 |                        -9e-05   |
| Angers SCO             |                    0       |                    0       |                        -0.00185 |
| Estac Troyes           |                    0       |                    5e-05   |                        -0.00079 |
| Havre Athletic Club    |                    0       |                    0       |                        -0.00022 |
| AJ Auxerre             |                    0       |                   -0.00028 |                         0.00306 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     1.3337 |  0.8203 | 0.1389 |
| operational | dc_raw     |           1 |     1.2957 |  0.7946 | 0.1335 |
| operational | market     |           1 |     1.3398 |  0.8522 | 0.1537 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 82 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          82 |     0.9356 |  0.5529 | 0.2063 |
| operational | dc_raw     |          82 |     0.9481 |  0.5614 | 0.2095 |
| operational | market     |          73 |     0.9229 |  0.5449 | 0.1974 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team   | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:------------|:----------------|------------------------------------------:|
| AJ Auxerre  | Toulouse FC | draw            |                                    0.2635 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
