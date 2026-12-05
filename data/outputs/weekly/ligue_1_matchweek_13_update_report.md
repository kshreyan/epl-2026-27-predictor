# LIGUE_1 Matchweek 13 Update Report

Generated: 2026-12-05T14:48:59+00:00

Locked 1 real result(s). 197 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                 |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:---------------------|---------------------------:|---------------------------:|--------------------------------:|
| Paris Saint-Germain  |                    0.03251 |                    0.00305 |                         0       |
| Le Mans FC           |                    1e-05   |                   -2e-05   |                        -0.00142 |
| Havre Athletic Club  |                    0       |                    0       |                         6e-05   |
| AJ Auxerre           |                    0       |                    0.00011 |                         0.00103 |
| Angers SCO           |                    0       |                    0       |                        -0.00123 |
| Estac Troyes         |                    0       |                    3e-05   |                        -0.00123 |
| FC Lorient           |                   -6e-05   |                    0.00035 |                        -0.00036 |
| RC Strasbourg Alsace |                   -8e-05   |                    0.00102 |                         0.0004  |
| OGC Nice             |                   -0.00051 |                    0.00228 |                        -0.00016 |
| Toulouse FC          |                   -0.00069 |                   -0.02441 |                         0.00323 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     0.663  |  0.3526 | 0.1492 |
| operational | dc_raw     |           1 |     0.5579 |  0.2748 | 0.111  |
| operational | market     |           1 |     0.4294 |  0.1833 | 0.0735 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 73 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          73 |     0.9114 |  0.536  | 0.2031 |
| operational | dc_raw     |          73 |     0.9287 |  0.5483 | 0.2079 |
| operational | market     |          64 |     0.8881 |  0.5196 | 0.1911 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team           | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:--------------------|:----------------|------------------------------------------:|
| Toulouse FC | Paris Saint-Germain | away_win        |                                    0.5153 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
