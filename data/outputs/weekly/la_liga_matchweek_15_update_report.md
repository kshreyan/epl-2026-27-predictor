# LA_LIGA Matchweek 15 Update Report

Generated: 2026-12-06T23:40:28+00:00

Locked 9 real result(s). 230 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                      |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:--------------------------|---------------------------:|---------------------------:|--------------------------------:|
| FC Barcelona              |                    0.00408 |                    0       |                         0       |
| Real Madrid               |                    0.00298 |                   -0.0005  |                         0       |
| Real Betis                |                    0.00011 |                    0.13279 |                        -7e-05   |
| Athletic Club             |                    0       |                   -0.01902 |                        -0.00029 |
| RC Deportivo              |                    0       |                   -0.00027 |                        -0.00216 |
| Sevilla FC                |                    0       |                   -0.01586 |                        -4e-05   |
| Real Sociedad             |                    0       |                   -0.00603 |                        -0.00038 |
| Deportivo Alavés          |                    0       |                   -0.00563 |                         0.00053 |
| RCD Espanyol de Barcelona |                    0       |                   -0.00153 |                         0.00029 |
| Rayo Vallecano            |                    0       |                   -0.00341 |                        -0.00015 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (9 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           9 |     0.9934 |  0.5924 | 0.2144 |
| operational | dc_raw     |           9 |     0.9954 |  0.5992 | 0.2167 |
| operational | market     |           9 |     1.0164 |  0.6151 | 0.2193 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 96 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          96 |     0.9354 |  0.5491 | 0.1891 |
| operational | dc_raw     |          96 |     0.9458 |  0.5584 | 0.1929 |
| operational | market     |          52 |     0.9235 |  0.5451 | 0.1807 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team          | away_team                 | actual_result   |   predicted_probability_of_actual_outcome |
|:-------------------|:--------------------------|:----------------|------------------------------------------:|
| Atlético de Madrid | Real Betis                | away_win        |                                    0.1835 |
| Athletic Club      | Real Madrid               | draw            |                                    0.2577 |
| R. Racing Club     | RC Deportivo              | away_win        |                                    0.2681 |
| Deportivo Alavés   | RCD Espanyol de Barcelona | draw            |                                    0.2959 |
| Getafe CF          | Valencia CF               | away_win        |                                    0.3317 |
| CA Osasuna         | Elche CF                  | home_win        |                                    0.4773 |
| Rayo Vallecano     | Levante UD                | home_win        |                                    0.5015 |
| Villarreal CF      | Real Sociedad             | home_win        |                                    0.5735 |
| FC Barcelona       | Celta Vigo                | home_win        |                                    0.7666 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
