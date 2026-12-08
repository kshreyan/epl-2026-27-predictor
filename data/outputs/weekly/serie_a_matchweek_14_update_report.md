# SERIE_A Matchweek 14 Update Report

Generated: 2026-12-08T00:48:22+00:00

Locked 10 real result(s). 240 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team           |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:---------------|---------------------------:|---------------------------:|--------------------------------:|
| Internazionale |                    0.00375 |                    0.00023 |                         0       |
| Como           |                    0.00062 |                    0.00235 |                         0       |
| Napoli         |                    0.00012 |                    0.0015  |                         1e-05   |
| Bologna        |                    7e-05   |                   -0.00023 |                         5e-05   |
| Frosinone      |                    1e-05   |                    4e-05   |                        -0.00145 |
| Lecce          |                    0       |                    0       |                         0.00431 |
| Sassuolo       |                    0       |                   -1e-05   |                         0.0916  |
| Fiorentina     |                    0       |                    7e-05   |                        -0.04994 |
| Genoa          |                    0       |                    2e-05   |                         0.00102 |
| Atalanta       |                    0       |                    1e-05   |                        -0.00011 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (10 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          10 |     1.204  |  0.73   | 0.2588 |
| operational | dc_raw     |          10 |     1.4265 |  0.8542 | 0.3181 |
| operational | market     |          10 |     1.2141 |  0.7311 | 0.2632 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 100 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |         100 |     0.9275 |  0.5421 | 0.191  |
| operational | dc_raw     |         100 |     0.9616 |  0.5616 | 0.2026 |
| operational | market     |          67 |     0.9728 |  0.5739 | 0.2083 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team      | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:---------------|:----------------|------------------------------------------:|
| Napoli      | Lecce          | away_win        |                                    0.1267 |
| Monza       | Como           | home_win        |                                    0.1888 |
| Frosinone   | Internazionale | draw            |                                    0.1898 |
| Bologna     | Roma           | home_win        |                                    0.2349 |
| Lazio       | Atalanta       | draw            |                                    0.2476 |
| Genoa       | Torino         | draw            |                                    0.2863 |
| Venezia     | Sassuolo       | home_win        |                                    0.3688 |
| Fiorentina  | Cagliari       | home_win        |                                    0.4875 |
| Juventus    | Udinese        | home_win        |                                    0.6418 |
| Milan       | Parma          | home_win        |                                    0.6766 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
