# LA_LIGA Matchweek 14 Update Report

Generated: 2026-11-30T17:33:39+00:00

Locked 9 real result(s). 242 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                      |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:--------------------------|---------------------------:|---------------------------:|--------------------------------:|
| FC Barcelona              |                    0.10828 |                    5e-05   |                         0       |
| Atlético de Madrid        |                    0.00394 |                    0.00978 |                         0       |
| Villarreal CF             |                    1e-05   |                    0.09204 |                        -0.00156 |
| Athletic Club             |                    0       |                    0.03066 |                        -0.00762 |
| R. Racing Club            |                    0       |                    0.00184 |                        -0.10429 |
| Elche CF                  |                    0       |                   -0.00088 |                         0.03269 |
| Sevilla FC                |                    0       |                    0.03589 |                        -0.01519 |
| Deportivo Alavés          |                    0       |                    0.02086 |                        -0.04579 |
| RCD Espanyol de Barcelona |                    0       |                    0.00101 |                         0.00221 |
| Celta Vigo                |                    0       |                   -0.00322 |                         0.03    |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (9 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           9 |     1.2699 |  0.764  | 0.3244 |
| operational | dc_raw     |           9 |     1.2578 |  0.7492 | 0.325  |
| operational | market     |           4 |     1.2797 |  0.7949 | 0.311  |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 84 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          84 |     0.9366 |  0.5497 | 0.1892 |
| operational | dc_raw     |          84 |     0.95   |  0.5607 | 0.1937 |
| operational | market     |          42 |     0.9164 |  0.5394 | 0.1753 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team     | away_team          | actual_result   |   predicted_probability_of_actual_outcome |
|:--------------|:-------------------|:----------------|------------------------------------------:|
| Real Madrid   | Deportivo Alavés   | away_win        |                                    0.0819 |
| Real Betis    | Rayo Vallecano     | away_win        |                                    0.1772 |
| Levante UD    | R. Racing Club     | away_win        |                                    0.2155 |
| Real Sociedad | Sevilla FC         | away_win        |                                    0.2417 |
| Valencia CF   | CA Osasuna         | draw            |                                    0.2812 |
| Málaga CF     | Athletic Club      | away_win        |                                    0.3662 |
| Celta Vigo    | Villarreal CF      | away_win        |                                    0.3773 |
| Elche CF      | Atlético de Madrid | away_win        |                                    0.5625 |
| RC Deportivo  | FC Barcelona       | away_win        |                                    0.6582 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
