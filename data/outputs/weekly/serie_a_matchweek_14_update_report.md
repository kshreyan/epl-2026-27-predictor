# SERIE_A Matchweek 14 Update Report

Generated: 2026-12-05T14:46:43+00:00

Locked 1 real result(s). 249 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team           |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:---------------|---------------------------:|---------------------------:|--------------------------------:|
| Internazionale |                    0.05911 |                    0.00109 |                         0       |
| Como           |                    0.01413 |                    0.00219 |                         0       |
| Lazio          |                    0.01133 |                    0.00759 |                         0       |
| Milan          |                    0.00768 |                    0.00778 |                         0       |
| Juventus       |                    0.00048 |                    0.00338 |                        -2e-05   |
| Napoli         |                    0.00036 |                    0.00214 |                         0       |
| Bologna        |                    6e-05   |                    0.00881 |                        -0.00097 |
| Atalanta       |                    4e-05   |                    0.00127 |                         3e-05   |
| Frosinone      |                    1e-05   |                    3e-05   |                         0.00064 |
| Torino         |                    0       |                    0       |                         0.00094 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           1 |     1.4486 |  0.9236 | 0.435  |
| operational | dc_raw     |           1 |     1.5251 |  0.9639 | 0.4531 |
| operational | market     |           1 |     1.595  |  1.0048 | 0.4741 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 91 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          91 |     0.9028 |  0.5257 | 0.1863 |
| operational | dc_raw     |          91 |     0.9167 |  0.5338 | 0.1927 |
| operational | market     |          58 |     0.9419 |  0.5542 | 0.2035 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team   | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:------------|:----------------|------------------------------------------:|
| Bologna     | Roma        | home_win        |                                    0.2349 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
