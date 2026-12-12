# LA_LIGA Matchweek 16 Update Report

Generated: 2026-12-12T05:50:33+00:00

Locked 1 real result(s). 227 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team               |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-------------------|---------------------------:|---------------------------:|--------------------------------:|
| Atlético de Madrid |                     0.0001 |                    0.00136 |                         0       |
| Real Betis         |                     4e-05  |                    0.00473 |                         0       |
| Athletic Club      |                     0      |                    0.00319 |                         4e-05   |
| Villarreal CF      |                     0      |                    0.00029 |                         6e-05   |
| Celta Vigo         |                     0      |                    5e-05   |                        -0.00189 |
| CA Osasuna         |                     0      |                   -5e-05   |                        -0.00113 |
| Sevilla FC         |                     0      |                   -0.00976 |                        -0.00039 |
| Real Sociedad      |                     0      |                   -9e-05   |                        -0.0004  |
| Deportivo Alavés   |                     0      |                   -3e-05   |                         2e-05   |
| Rayo Vallecano     |                     0      |                    8e-05   |                        -0.00099 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     1.25   |  0.7659 | 0.1284 |
| operational | dc_raw     |           1 |     1.3583 |  0.8287 | 0.1384 |
| operational | market     |           1 |     1.3067 |  0.8297 | 0.1489 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 99 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          99 |     0.9352 |  0.5489 | 0.1883 |
| operational | dc_raw     |          99 |     0.9451 |  0.5577 | 0.1918 |
| operational | market     |          54 |     0.9209 |  0.5433 | 0.1779 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team   | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:------------|:----------------|------------------------------------------:|
| Elche CF    | Sevilla FC  | draw            |                                    0.2865 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
