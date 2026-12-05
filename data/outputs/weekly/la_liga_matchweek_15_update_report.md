# LA_LIGA Matchweek 15 Update Report

Generated: 2026-12-05T14:45:28+00:00

Locked 1 real result(s). 238 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team               |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-------------------|---------------------------:|---------------------------:|--------------------------------:|
| FC Barcelona       |                    0.00048 |                   -1e-05   |                         0       |
| Atlético de Madrid |                    0.00026 |                   -6e-05   |                         0       |
| Villarreal CF      |                    1e-05   |                    0.00257 |                         3e-05   |
| Athletic Club      |                    0       |                    0.00131 |                         0.00035 |
| R. Racing Club     |                    0       |                    0       |                         0.00096 |
| Elche CF           |                    0       |                    0.00014 |                        -0.00018 |
| Sevilla FC         |                    0       |                    0.00084 |                         0.00025 |
| Real Sociedad      |                    0       |                    9e-05   |                         0.00044 |
| Deportivo Alavés   |                    0       |                   -0.0078  |                         0.00219 |
| Rayo Vallecano     |                    0       |                    0.00055 |                         0.00114 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     1.2177 |  0.7624 | 0.1333 |
| operational | dc_raw     |           1 |     1.216  |  0.759  | 0.132  |
| operational | market     |           1 |     1.2943 |  0.8235 | 0.1483 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 88 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          88 |     0.9327 |  0.5471 | 0.1859 |
| operational | dc_raw     |          88 |     0.9438 |  0.5565 | 0.1897 |
| operational | market     |          44 |     0.913  |  0.5371 | 0.1721 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team        | away_team                 | actual_result   |   predicted_probability_of_actual_outcome |
|:-----------------|:--------------------------|:----------------|------------------------------------------:|
| Deportivo Alavés | RCD Espanyol de Barcelona | draw            |                                    0.2959 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
