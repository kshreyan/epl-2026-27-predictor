# SERIE_A Matchweek 15 Update Report

Generated: 2026-12-13T06:04:01+00:00

Locked 4 real result(s). 236 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team       |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------|---------------------------:|---------------------------:|--------------------------------:|
| Como       |                    0.01137 |                    0.05765 |                         0       |
| Frosinone  |                    1e-05   |                    0.00012 |                        -0.00046 |
| Atalanta   |                    0       |                   -0.00136 |                         1e-05   |
| Genoa      |                    0       |                    9e-05   |                        -0.00122 |
| Monza      |                    0       |                    1e-05   |                        -0.0018  |
| Udinese    |                    0       |                    0       |                        -0.00311 |
| Parma      |                    0       |                    0       |                        -0.00337 |
| Lecce      |                    0       |                    0       |                         0.09625 |
| Fiorentina |                    0       |                   -1e-05   |                        -0.00214 |
| Sassuolo   |                    0       |                    0       |                        -0.09679 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (4 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           4 |     0.977  |  0.5816 | 0.2014 |
| operational | dc_raw     |           4 |     0.954  |  0.5834 | 0.2005 |
| operational | market     |           4 |     0.9121 |  0.5335 | 0.1792 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 104 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |         104 |     0.9294 |  0.5436 | 0.1914 |
| operational | dc_raw     |         104 |     0.9613 |  0.5624 | 0.2026 |
| operational | market     |          71 |     0.9694 |  0.5716 | 0.2067 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team   | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:------------|:----------------|------------------------------------------:|
| Cagliari    | Venezia     | draw            |                                    0.2881 |
| Lecce       | Sassuolo    | away_win        |                                    0.3392 |
| Udinese     | Frosinone   | away_win        |                                    0.3878 |
| Como        | Bologna     | home_win        |                                    0.5298 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
