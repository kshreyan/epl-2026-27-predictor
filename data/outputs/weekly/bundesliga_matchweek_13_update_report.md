# BUNDESLIGA Matchweek 13 Update Report

Generated: 2026-12-12T05:52:10+00:00

Locked 1 real result(s). 197 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                     |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-------------------------|---------------------------:|---------------------------:|--------------------------------:|
| Borussia Dortmund        |                    0.00091 |                   -0.0006  |                         0       |
| Sport-Club Freiburg      |                    0.00031 |                    0.00516 |                         2e-05   |
| RB Leipzig               |                    0.00022 |                    0.0002  |                         0       |
| FC Augsburg              |                    4e-05   |                    0.00154 |                        -9e-05   |
| 1. FC Union Berlin       |                    0       |                    1e-05   |                         0.0034  |
| SV Werder Bremen         |                    0       |                   -0.00176 |                         0.00156 |
| SC Paderborn 07          |                    0       |                   -0.00084 |                        -0.01235 |
| Borussia Mönchengladbach |                    0       |                   -2e-05   |                         0.01053 |
| FC Schalke 04            |                    0       |                    3e-05   |                        -0.09256 |
| 1. FC Köln               |                    0       |                   -5e-05   |                         0.0059  |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     1.4571 |  0.9156 | 0.4252 |
| operational | dc_raw     |           1 |     2.1777 |  1.2429 | 0.5863 |
| operational | market     |           1 |     1.21   |  0.7528 | 0.3407 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 82 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          82 |     1.0142 |  0.6113 | 0.2148 |
| operational | dc_raw     |          82 |     1.0329 |  0.6173 | 0.2174 |
| operational | market     |          43 |     0.9945 |  0.5938 | 0.1982 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team    | away_team     | actual_result   |   predicted_probability_of_actual_outcome |
|:-------------|:--------------|:----------------|------------------------------------------:|
| Hamburger SV | FC Schalke 04 | away_win        |                                    0.2329 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
