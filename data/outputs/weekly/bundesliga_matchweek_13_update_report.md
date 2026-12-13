# BUNDESLIGA Matchweek 13 Update Report

Generated: 2026-12-13T06:04:50+00:00

Locked 6 real result(s). 192 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                     |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-------------------------|---------------------------:|---------------------------:|--------------------------------:|
| Borussia Dortmund        |                    0.02066 |                    0.02732 |                         0       |
| VfB Stuttgart            |                    6e-05   |                    0.02527 |                        -0.00207 |
| 1. FSV Mainz 05          |                    1e-05   |                    0.00543 |                         0.00114 |
| 1. FC Köln               |                    1e-05   |                    0.00844 |                        -0.09054 |
| SC Paderborn 07          |                    0       |                   -0.00157 |                         0.09017 |
| 1. FC Union Berlin       |                    0       |                   -1e-05   |                         0.02378 |
| Hamburger SV             |                    0       |                    0.00031 |                         0.00737 |
| Borussia Mönchengladbach |                    0       |                   -4e-05   |                         0.02872 |
| FC Schalke 04            |                    0       |                    4e-05   |                         0.01012 |
| SV Elversberg            |                   -1e-05   |                    0.00525 |                        -0.07539 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (6 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           6 |     1.0208 |  0.6076 | 0.2339 |
| operational | dc_raw     |           6 |     1.1849 |  0.6949 | 0.2784 |
| operational | market     |           6 |     1.0015 |  0.5955 | 0.2271 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 87 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          87 |     1.0096 |  0.6076 | 0.2137 |
| operational | dc_raw     |          87 |     1.0302 |  0.6155 | 0.2174 |
| operational | market     |          48 |     0.9909 |  0.5907 | 0.1988 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team                | away_team           | actual_result   |   predicted_probability_of_actual_outcome |
|:-------------------------|:--------------------|:----------------|------------------------------------------:|
| Hamburger SV             | FC Schalke 04       | away_win        |                                    0.2329 |
| Borussia Mönchengladbach | Eintracht Frankfurt | draw            |                                    0.2429 |
| 1. FC Köln               | RB Leipzig          | home_win        |                                    0.2934 |
| SC Paderborn 07          | SV Elversberg       | away_win        |                                    0.3499 |
| Borussia Dortmund        | FC Augsburg         | home_win        |                                    0.5967 |
| VfB Stuttgart            | 1. FC Union Berlin  | home_win        |                                    0.6314 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
