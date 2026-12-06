# BUNDESLIGA Matchweek 12 Update Report

Generated: 2026-12-06T21:52:17+00:00

Locked 9 real result(s). 198 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:--------------------|---------------------------:|---------------------------:|--------------------------------:|
| Borussia Dortmund   |                    0.01778 |                    0.04379 |                         0       |
| Bayer 04 Leverkusen |                    0.00795 |                    0.07053 |                         0       |
| FC Bayern München   |                    0.0067  |                    0.00095 |                         0       |
| Eintracht Frankfurt |                    8e-05   |                    0.02625 |                        -0.00578 |
| FC Augsburg         |                    5e-05   |                    0.02238 |                        -0.01147 |
| 1. FSV Mainz 05     |                    4e-05   |                    0.01943 |                        -0.04345 |
| SV Elversberg       |                    3e-05   |                    0.00388 |                        -0.09458 |
| Hamburger SV        |                    1e-05   |                    0.00354 |                        -0.0811  |
| TSG Hoffenheim      |                    0       |                    0.00101 |                        -0.00863 |
| 1. FC Köln          |                    0       |                   -0.00259 |                         0.04072 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (9 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           9 |     0.8948 |  0.524  | 0.2119 |
| operational | dc_raw     |           9 |     0.9136 |  0.5401 | 0.2181 |
| operational | market     |           9 |     0.9048 |  0.5343 | 0.2145 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 81 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          81 |     1.0088 |  0.6076 | 0.2122 |
| operational | dc_raw     |          81 |     1.0188 |  0.6096 | 0.2129 |
| operational | market     |          42 |     0.9894 |  0.59   | 0.1948 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team           | away_team                | actual_result   |   predicted_probability_of_actual_outcome |
|:--------------------|:-------------------------|:----------------|------------------------------------------:|
| RB Leipzig          | 1. FSV Mainz 05          | away_win        |                                    0.1704 |
| Sport-Club Freiburg | TSG Hoffenheim           | draw            |                                    0.2724 |
| SV Elversberg       | VfB Stuttgart            | home_win        |                                    0.3285 |
| 1. FC Union Berlin  | Hamburger SV             | away_win        |                                    0.3456 |
| FC Augsburg         | 1. FC Köln               | home_win        |                                    0.4522 |
| Eintracht Frankfurt | SV Werder Bremen         | home_win        |                                    0.4621 |
| FC Schalke 04       | Borussia Dortmund        | away_win        |                                    0.6082 |
| Bayer 04 Leverkusen | Borussia Mönchengladbach | home_win        |                                    0.6212 |
| FC Bayern München   | SC Paderborn 07          | home_win        |                                    0.7647 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
