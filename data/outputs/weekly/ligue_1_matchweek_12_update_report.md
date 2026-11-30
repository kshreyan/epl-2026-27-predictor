# LIGUE_1 Matchweek 12 Update Report

Generated: 2026-11-30T17:35:55+00:00

Locked 9 real result(s). 198 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                   |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------------|---------------------------:|---------------------------:|--------------------------------:|
| Paris Saint-Germain    |                    0.05765 |                    0.00409 |                         0       |
| AS Monaco              |                    0.00694 |                    0.14623 |                        -0.00111 |
| Olympique de Marseille |                    0.00487 |                    0.10262 |                        -0.00049 |
| RC Lens                |                    0.00207 |                    0.07273 |                        -0.00123 |
| OGC Nice               |                    0.00044 |                    0.03264 |                        -0.00744 |
| Stade Brestois 29      |                    0.00043 |                    0.04835 |                        -0.00428 |
| Toulouse FC            |                    0.00017 |                    0.02291 |                        -0.01155 |
| RC Strasbourg Alsace   |                    5e-05   |                    0.01626 |                        -0.02048 |
| Angers SCO             |                    0       |                   -1e-05   |                         0.05466 |
| Estac Troyes           |                    0       |                   -0.00033 |                         0.03413 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (9 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |           9 |     0.8474 |   0.4893 |   0.216  |
| operational | dc_raw     |           9 |     0.8363 |   0.4781 |   0.2108 |
| operational | market     |           0 |   nan      | nan      | nan      |
| preseason   | production |           0 |            |          |          |
| preseason   | dc_raw     |           0 |            |          |          |
| preseason   | market     |           0 |            |          |          |

Cumulative, all 72 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          72 |     0.9149 |  0.5386 | 0.2038 |
| operational | dc_raw     |          72 |     0.9339 |  0.5521 | 0.2093 |
| operational | market     |          63 |     0.8954 |  0.5249 | 0.1929 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team           | away_team              | actual_result   |   predicted_probability_of_actual_outcome |
|:--------------------|:-----------------------|:----------------|------------------------------------------:|
| Le Mans FC          | LOSC Lille             | home_win        |                                    0.2201 |
| Olympique Lyonnais  | AS Monaco              | away_win        |                                    0.2837 |
| Stade Brestois 29   | Paris FC               | home_win        |                                    0.3461 |
| Toulouse FC         | Stade Rennais FC       | home_win        |                                    0.4015 |
| Havre Athletic Club | RC Strasbourg Alsace   | away_win        |                                    0.4904 |
| AJ Auxerre          | Olympique de Marseille | away_win        |                                    0.4979 |
| Angers SCO          | RC Lens                | away_win        |                                    0.5561 |
| OGC Nice            | Estac Troyes           | home_win        |                                    0.6199 |
| Paris Saint-Germain | FC Lorient             | home_win        |                                    0.667  |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
