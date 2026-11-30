# BUNDESLIGA Matchweek 11 Update Report

Generated: 2026-11-30T17:35:11+00:00

Locked 9 real result(s). 207 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                     |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-------------------------|---------------------------:|---------------------------:|--------------------------------:|
| Bayer 04 Leverkusen      |                    0.03395 |                    0.14642 |                        -1e-05   |
| RB Leipzig               |                    0.0073  |                   -0.01712 |                        -1e-05   |
| Sport-Club Freiburg      |                    0.00117 |                   -0.0242  |                        -3e-05   |
| Eintracht Frankfurt      |                    0.00013 |                    0.00636 |                        -0.00449 |
| FC Augsburg              |                    4e-05   |                    0.01517 |                        -0.03503 |
| SV Werder Bremen         |                    3e-05   |                   -0.01686 |                         0.00168 |
| 1. FSV Mainz 05          |                    2e-05   |                    0.00108 |                        -0.01888 |
| Borussia Mönchengladbach |                    0       |                   -8e-05   |                        -0.00766 |
| 1. FC Union Berlin       |                    0       |                   -0.00015 |                         0.07975 |
| 1. FC Köln               |                    0       |                    0.00374 |                        -0.09582 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (9 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |           9 |     1.2344 |   0.779  |   0.2489 |
| operational | dc_raw     |           9 |     1.3239 |   0.8339 |   0.2505 |
| operational | market     |           0 |   nan      | nan      | nan      |
| preseason   | production |           0 |            |          |          |
| preseason   | dc_raw     |           0 |            |          |          |
| preseason   | market     |           0 |            |          |          |

Cumulative, all 72 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          72 |     1.023  |  0.618  | 0.2123 |
| operational | dc_raw     |          72 |     1.0319 |  0.6183 | 0.2122 |
| operational | market     |          33 |     1.0124 |  0.6051 | 0.1894 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team           | away_team                | actual_result   |   predicted_probability_of_actual_outcome |
|:--------------------|:-------------------------|:----------------|------------------------------------------:|
| Hamburger SV        | FC Bayern München        | draw            |                                    0.1816 |
| Borussia Dortmund   | Bayer 04 Leverkusen      | away_win        |                                    0.2194 |
| TSG Hoffenheim      | FC Augsburg              | away_win        |                                    0.2509 |
| VfB Stuttgart       | Eintracht Frankfurt      | draw            |                                    0.2632 |
| Sport-Club Freiburg | RB Leipzig               | draw            |                                    0.2871 |
| SV Werder Bremen    | Borussia Mönchengladbach | draw            |                                    0.3111 |
| 1. FC Köln          | SV Elversberg            | home_win        |                                    0.348  |
| SC Paderborn 07     | FC Schalke 04            | home_win        |                                    0.3654 |
| 1. FSV Mainz 05     | 1. FC Union Berlin       | home_win        |                                    0.5008 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
