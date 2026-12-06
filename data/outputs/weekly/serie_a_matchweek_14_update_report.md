# SERIE_A Matchweek 14 Update Report

Generated: 2026-12-06T21:51:10+00:00

Locked 8 real result(s). 242 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team     |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:---------|---------------------------:|---------------------------:|--------------------------------:|
| Roma     |                    0.07271 |                    0.01537 |                         0       |
| Milan    |                    0.02511 |                    0.09052 |                         0       |
| Lazio    |                    0.00857 |                    0.0167  |                         0       |
| Juventus |                    0.00305 |                    0.07834 |                        -2e-05   |
| Atalanta |                    5e-05   |                    0.00275 |                        -2e-05   |
| Udinese  |                    0       |                    0       |                         0.11347 |
| Monza    |                    0       |                    2e-05   |                        -0.09984 |
| Bologna  |                    0       |                    0.00482 |                         0.0001  |
| Cagliari |                    0       |                    0.00012 |                         0.00835 |
| Genoa    |                    0       |                   -0.00016 |                         0.00558 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (8 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           8 |     1.2905 |   0.788 | 0.2704 |
| operational | dc_raw     |           8 |     1.4876 |   0.889 | 0.3161 |
| operational | market     |           8 |     1.3362 |   0.814 | 0.2878 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 98 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          98 |     0.9289 |  0.543  | 0.1906 |
| operational | dc_raw     |          98 |     0.9571 |  0.5584 | 0.2001 |
| operational | market     |          65 |     0.9804 |  0.5793 | 0.2097 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team      | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:---------------|:----------------|------------------------------------------:|
| Napoli      | Lecce          | away_win        |                                    0.1267 |
| Monza       | Como           | home_win        |                                    0.1888 |
| Frosinone   | Internazionale | draw            |                                    0.1898 |
| Bologna     | Roma           | home_win        |                                    0.2349 |
| Lazio       | Atalanta       | draw            |                                    0.2476 |
| Genoa       | Torino         | draw            |                                    0.2863 |
| Juventus    | Udinese        | home_win        |                                    0.6418 |
| Milan       | Parma          | home_win        |                                    0.6766 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
