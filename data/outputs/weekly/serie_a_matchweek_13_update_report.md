# SERIE_A Matchweek 13 Update Report

Generated: 2026-11-30T17:34:28+00:00

Locked 8 real result(s). 252 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team           |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:---------------|---------------------------:|---------------------------:|--------------------------------:|
| Internazionale |                    0.01977 |                    0.01392 |                         0       |
| Como           |                    0.01579 |                    0.12094 |                         0       |
| Torino         |                    0       |                   -0.00024 |                         0.01199 |
| Cagliari       |                    0       |                   -2e-05   |                        -0.00123 |
| Venezia        |                    0       |                    0       |                        -0.00815 |
| Udinese        |                    0       |                    2e-05   |                        -0.10566 |
| Lecce          |                    0       |                    0       |                        -0.00588 |
| Monza          |                    0       |                    0       |                         0.01709 |
| Parma          |                    0       |                    0       |                         0.12838 |
| Fiorentina     |                    0       |                   -0.00011 |                         0.02962 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (8 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           8 |     0.8656 |  0.5158 | 0.1608 |
| operational | dc_raw     |           8 |     0.8591 |  0.5182 | 0.1627 |
| operational | market     |           6 |     0.9896 |  0.5928 | 0.1825 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 88 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          88 |     0.9059 |  0.5278 | 0.1856 |
| operational | dc_raw     |          88 |     0.9182 |  0.535  | 0.1917 |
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
| Internazionale | Genoa       | home_win        |                                    0.704  |
| Roma           | Monza       | home_win        |                                    0.734  |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
