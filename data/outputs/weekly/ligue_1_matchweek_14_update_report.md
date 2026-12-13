# LIGUE_1 Matchweek 14 Update Report

Generated: 2026-12-13T06:05:38+00:00

Locked 6 real result(s). 183 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                 |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:---------------------|---------------------------:|---------------------------:|--------------------------------:|
| Paris Saint-Germain  |                    0.02332 |                    0.00105 |                         0       |
| AJ Auxerre           |                    0       |                    0.00015 |                         0.04343 |
| Le Mans FC           |                    0       |                   -0.00117 |                         0.10284 |
| Estac Troyes         |                    0       |                    0.00013 |                        -0.08893 |
| Havre Athletic Club  |                    0       |                    1e-05   |                        -0.05255 |
| Angers SCO           |                    0       |                    1e-05   |                        -0.06279 |
| Toulouse FC          |                   -2e-05   |                    0.00335 |                         0.00354 |
| RC Strasbourg Alsace |                   -3e-05   |                   -0.01277 |                         0.04025 |
| FC Lorient           |                   -9e-05   |                    0.00355 |                         0.0033  |
| RC Lens              |                   -9e-05   |                    0.07395 |                        -0.00128 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (6 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           6 |     1.1392 |  0.6943 | 0.2791 |
| operational | dc_raw     |           6 |     1.2201 |  0.733  | 0.2997 |
| operational | market     |           6 |     1.1517 |  0.7052 | 0.2793 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 87 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          87 |     0.9451 |  0.5596 | 0.2121 |
| operational | dc_raw     |          87 |     0.9629 |  0.5705 | 0.2166 |
| operational | market     |          78 |     0.9352 |  0.5532 | 0.2043 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team           | away_team            | actual_result   |   predicted_probability_of_actual_outcome |
|:--------------------|:---------------------|:----------------|------------------------------------------:|
| Stade Brestois 29   | Estac Troyes         | away_win        |                                    0.1826 |
| Angers SCO          | RC Strasbourg Alsace | home_win        |                                    0.2624 |
| AJ Auxerre          | Toulouse FC          | draw            |                                    0.2635 |
| Havre Athletic Club | Le Mans FC           | home_win        |                                    0.3565 |
| OGC Nice            | RC Lens              | away_win        |                                    0.4244 |
| Paris Saint-Germain | Paris FC             | home_win        |                                    0.5628 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
