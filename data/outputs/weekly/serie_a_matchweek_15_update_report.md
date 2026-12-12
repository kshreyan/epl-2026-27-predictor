# SERIE_A Matchweek 15 Update Report

Generated: 2026-12-12T05:51:23+00:00

Locked 1 real result(s). 239 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team       |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------|---------------------------:|---------------------------:|--------------------------------:|
| Lazio      |                    0.00093 |                   -0.00121 |                         0       |
| Roma       |                    0.0008  |                   -0.00107 |                         0       |
| Milan      |                    0.00064 |                    0.00062 |                         0       |
| Juventus   |                    2e-05   |                    0.00069 |                         1e-05   |
| Bologna    |                    2e-05   |                    0.00064 |                        -4e-05   |
| Lecce      |                    0       |                    0       |                        -0.01143 |
| Genoa      |                    0       |                   -6e-05   |                        -0.0018  |
| Fiorentina |                    0       |                    0       |                        -0.00225 |
| Sassuolo   |                    0       |                    0       |                        -0.00899 |
| Udinese    |                    0       |                    0       |                         0.08818 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     0.9473 |  0.5636 | 0.2429 |
| operational | dc_raw     |           1 |     0.897  |  0.5413 | 0.2488 |
| operational | market     |           1 |     0.9118 |  0.5393 | 0.235  |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 101 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |         101 |     0.9277 |  0.5423 | 0.1915 |
| operational | dc_raw     |         101 |     0.9609 |  0.5614 | 0.2031 |
| operational | market     |          68 |     0.9719 |  0.5734 | 0.2087 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team   | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:------------|:----------------|------------------------------------------:|
| Udinese     | Frosinone   | away_win        |                                    0.3878 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
