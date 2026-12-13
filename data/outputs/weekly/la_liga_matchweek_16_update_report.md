# LA_LIGA Matchweek 16 Update Report

Generated: 2026-12-13T06:03:09+00:00

Locked 5 real result(s). 223 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team             |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------|---------------------------:|---------------------------:|--------------------------------:|
| FC Barcelona     |                    0.01751 |                    0       |                         0       |
| Villarreal CF    |                    1e-05   |                    0.0751  |                        -0.00026 |
| Athletic Club    |                    0       |                    0.01156 |                        -0.00012 |
| Sevilla FC       |                    0       |                    0.00736 |                         0.00013 |
| Celta Vigo       |                    0       |                    0.00041 |                        -0.00204 |
| CA Osasuna       |                    0       |                    0.00023 |                         0.00028 |
| R. Racing Club   |                    0       |                   -6e-05   |                        -0.02683 |
| Real Sociedad    |                    0       |                    0.00215 |                        -0.00026 |
| Deportivo Alavés |                    0       |                   -0.00038 |                        -0.00283 |
| Rayo Vallecano   |                    0       |                   -0.00096 |                         0.01914 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (5 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           5 |     1.009  |  0.5972 | 0.1221 |
| operational | dc_raw     |           5 |     1.0716 |  0.6565 | 0.1365 |
| operational | market     |           5 |     1.0023 |  0.6109 | 0.1273 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 103 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |         103 |     0.9357 |  0.5491 | 0.1857 |
| operational | dc_raw     |         103 |     0.9472 |  0.5599 | 0.1896 |
| operational | market     |          58 |     0.9213 |  0.5442 | 0.1741 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team     | away_team        | actual_result   |   predicted_probability_of_actual_outcome |
|:--------------|:-----------------|:----------------|------------------------------------------:|
| Real Betis    | R. Racing Club   | draw            |                                    0.1903 |
| Levante UD    | Deportivo Alavés | draw            |                                    0.2773 |
| Elche CF      | Sevilla FC       | draw            |                                    0.2865 |
| Villarreal CF | Rayo Vallecano   | home_win        |                                    0.5875 |
| Málaga CF     | FC Barcelona     | away_win        |                                    0.7253 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
