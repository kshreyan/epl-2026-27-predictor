# BUNDESLIGA Matchweek 12 Update Report

Generated: 2026-12-05T14:47:51+00:00

Locked 1 real result(s). 206 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:--------------------|---------------------------:|---------------------------:|--------------------------------:|
| FC Bayern München   |                    0.0061  |                    0.00063 |                         0       |
| VfB Stuttgart       |                    0.00015 |                   -0.00034 |                         5e-05   |
| Eintracht Frankfurt |                    6e-05   |                   -6e-05   |                         0.00051 |
| TSG Hoffenheim      |                    1e-05   |                    0.00012 |                         0.0019  |
| FC Schalke 04       |                    0       |                    8e-05   |                        -0.00563 |
| 1. FSV Mainz 05     |                    0       |                    0.00035 |                         0.00109 |
| SC Paderborn 07     |                    0       |                   -0.0002  |                        -0.00393 |
| Hamburger SV        |                    0       |                    0.00018 |                         0.00236 |
| 1. FC Köln          |                    0       |                    0.0003  |                         0.00253 |
| 1. FC Union Berlin  |                    0       |                    1e-05   |                         0.004   |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     0.2683 |  0.0855 | 0.0311 |
| operational | dc_raw     |           1 |     0.1391 |  0.0262 | 0.0094 |
| operational | market     |           1 |     0.19   |  0.0455 | 0.0173 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 73 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          73 |     1.0127 |  0.6107 | 0.2098 |
| operational | dc_raw     |          73 |     1.0197 |  0.6102 | 0.2094 |
| operational | market     |          34 |     0.9882 |  0.5887 | 0.1844 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team         | away_team       | actual_result   |   predicted_probability_of_actual_outcome |
|:------------------|:----------------|:----------------|------------------------------------------:|
| FC Bayern München | SC Paderborn 07 | home_win        |                                    0.7647 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
