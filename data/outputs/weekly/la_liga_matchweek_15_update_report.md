# LA_LIGA Matchweek 15 Update Report

Generated: 2026-12-06T21:49:57+00:00

Locked 8 real result(s). 231 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team             |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------|---------------------------:|---------------------------:|--------------------------------:|
| FC Barcelona     |                    0.03744 |                    1e-05   |                         0       |
| Real Betis       |                    1e-05   |                   -0.01649 |                         3e-05   |
| Athletic Club    |                    0       |                   -0.00084 |                        -0.00214 |
| Villarreal CF    |                    0       |                    0.037   |                        -0.00051 |
| R. Racing Club   |                    0       |                   -0.00209 |                         0.05263 |
| Elche CF         |                    0       |                   -0.00177 |                         0.07321 |
| Sevilla FC       |                    0       |                   -0.00169 |                        -0.00033 |
| Real Sociedad    |                    0       |                   -0.01381 |                         0.0029  |
| Deportivo Alavés |                    0       |                   -0.00132 |                        -0.0015  |
| Rayo Vallecano   |                    0       |                    0.00293 |                        -0.02854 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (8 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           8 |     0.9056 |  0.5328 | 0.1774 |
| operational | dc_raw     |           8 |     0.9141 |  0.5448 | 0.1825 |
| operational | market     |           8 |     0.937  |  0.5604 | 0.1838 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 95 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          95 |     0.9274 |  0.5436 | 0.1858 |
| operational | dc_raw     |          95 |     0.9384 |  0.5534 | 0.1897 |
| operational | market     |          51 |     0.9093 |  0.5352 | 0.1744 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team        | away_team                 | actual_result   |   predicted_probability_of_actual_outcome |
|:-----------------|:--------------------------|:----------------|------------------------------------------:|
| Athletic Club    | Real Madrid               | draw            |                                    0.2577 |
| R. Racing Club   | RC Deportivo              | away_win        |                                    0.2681 |
| Deportivo Alavés | RCD Espanyol de Barcelona | draw            |                                    0.2959 |
| Getafe CF        | Valencia CF               | away_win        |                                    0.3317 |
| CA Osasuna       | Elche CF                  | home_win        |                                    0.4773 |
| Rayo Vallecano   | Levante UD                | home_win        |                                    0.5015 |
| Villarreal CF    | Real Sociedad             | home_win        |                                    0.5735 |
| FC Barcelona     | Celta Vigo                | home_win        |                                    0.7666 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
