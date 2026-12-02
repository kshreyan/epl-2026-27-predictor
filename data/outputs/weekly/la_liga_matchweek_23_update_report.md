# LA_LIGA Matchweek 23 Update Report

Generated: 2026-12-02T23:11:26+00:00

Locked 2 real result(s). 239 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team             |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------|---------------------------:|---------------------------:|--------------------------------:|
| Real Madrid      |                    0.01103 |                    0.00172 |                         0       |
| FC Barcelona     |                    0.0064  |                    0       |                         0       |
| Sevilla FC       |                    0       |                    0.00159 |                         5e-05   |
| Athletic Club    |                    0       |                    0.00134 |                        -5e-05   |
| Levante UD       |                    0       |                   -7e-05   |                         0.00467 |
| Elche CF         |                    0       |                    0.00015 |                         0.00113 |
| Real Sociedad    |                    0       |                   -0.02143 |                         0.0046  |
| Deportivo Alavés |                    0       |                    0.0014  |                        -0.00085 |
| Celta Vigo       |                    0       |                    0.00042 |                        -0.0024  |
| Rayo Vallecano   |                    0       |                    0.00043 |                        -0.0014  |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (2 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           2 |     0.541  |  0.2624 | 0.1066 |
| operational | dc_raw     |           2 |     0.4739 |  0.214  | 0.0875 |
| operational | market     |           1 |     0.3858 |  0.1539 | 0.0622 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 87 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          87 |     0.9294 |  0.5446 | 0.1865 |
| operational | dc_raw     |          87 |     0.9407 |  0.5542 | 0.1904 |
| operational | market     |          43 |     0.9041 |  0.5305 | 0.1727 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team     | away_team          | actual_result   |   predicted_probability_of_actual_outcome |
|:--------------|:-------------------|:----------------|------------------------------------------:|
| Real Sociedad | Real Madrid        | away_win        |                                    0.5613 |
| FC Barcelona  | Atlético de Madrid | home_win        |                                    0.6038 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
