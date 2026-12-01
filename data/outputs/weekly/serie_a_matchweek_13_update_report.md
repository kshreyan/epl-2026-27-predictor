# SERIE_A Matchweek 13 Update Report

Generated: 2026-12-01T18:43:21+00:00

Locked 10 real result(s). 250 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team     |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:---------|---------------------------:|---------------------------:|--------------------------------:|
| Milan    |                    0.00659 |                    0.04973 |                         0       |
| Bologna  |                    2e-05   |                   -0.00044 |                        -4e-05   |
| Juventus |                    0       |                   -0.00627 |                         0       |
| Genoa    |                    0       |                   -9e-05   |                        -0.00089 |
| Parma    |                    0       |                    0       |                        -0.00821 |
| Lecce    |                    0       |                    0       |                         0.03808 |
| Sassuolo |                    0       |                    1e-05   |                        -0.00675 |
| Udinese  |                    0       |                   -1e-05   |                        -0.00545 |
| Cagliari |                    0       |                   -0.00037 |                         0.00605 |
| Torino   |                    0       |                   -3e-05   |                        -0.00272 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (10 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          10 |     0.792  |  0.4588 | 0.1471 |
| operational | dc_raw     |          10 |     0.7963 |  0.4678 | 0.1513 |
| operational | market     |           6 |     0.9896 |  0.5928 | 0.1825 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 90 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          90 |     0.8968 |  0.5212 | 0.1835 |
| operational | dc_raw     |          90 |     0.9099 |  0.5291 | 0.1898 |
| operational | market     |          57 |     0.9305 |  0.5463 | 0.1987 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team      | away_team   | actual_result   |   predicted_probability_of_actual_outcome |
|:---------------|:------------|:----------------|------------------------------------------:|
| Sassuolo       | Napoli      | draw            |                                    0.201  |
| Venezia        | Bologna     | draw            |                                    0.2837 |
| Udinese        | Fiorentina  | home_win        |                                    0.3377 |
| Como           | Juventus    | home_win        |                                    0.412  |
| Frosinone      | Parma       | home_win        |                                    0.4531 |
| Torino         | Lazio       | away_win        |                                    0.5292 |
| Lecce          | Atalanta    | away_win        |                                    0.6024 |
| Cagliari       | Milan       | away_win        |                                    0.6139 |
| Internazionale | Genoa       | home_win        |                                    0.704  |
| Roma           | Monza       | home_win        |                                    0.734  |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
