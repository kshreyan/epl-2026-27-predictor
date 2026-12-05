# EPL Matchweek 14 Update Report

Generated: 2026-12-05T14:44:26+00:00

Locked 1 real result(s). 249 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                   |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------------|---------------------------:|---------------------------:|--------------------------------:|
| Arsenal                |                    0.02093 |                    0.00132 |                         0       |
| Manchester City        |                    0.00656 |                    0.00122 |                         0       |
| Brighton & Hove Albion |                    0.00234 |                    0.01264 |                        -1e-05   |
| Chelsea                |                    0.00159 |                    0.06452 |                        -0.00333 |
| AFC Bournemouth        |                    0.00109 |                    0.01138 |                        -6e-05   |
| Brentford              |                    0.00086 |                    0.01136 |                        -2e-05   |
| Leeds United           |                    0.00041 |                    0.00929 |                        -0.00011 |
| Tottenham Hotspur      |                    0.00011 |                    0.00239 |                        -0.00045 |
| Newcastle United       |                    9e-05   |                    0.00412 |                         0.00017 |
| Aston Villa            |                    5e-05   |                    0.00378 |                        -0.00031 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (1 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |           1 |     1.1209 |   0.6948 |   0.3148 |
| operational | dc_raw     |           1 |     1.109  |   0.6898 |   0.3149 |
| operational | market     |           1 |     1.2472 |   0.7859 |   0.3625 |
| preseason   | production |           1 |     0.9243 |   0.551  |   0.2441 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

Cumulative, all 131 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |         131 |     1.2136 |   0.6134 |   0.208  |
| operational | dc_raw     |         131 |     1.0478 |   0.6165 |   0.2113 |
| operational | market     |         131 |     1.026  |   0.6165 |   0.2078 |
| preseason   | production |         131 |     1.0394 |   0.6245 |   0.2121 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team   | away_team   | actual_result   |   predicted_probability_of_actual_outcome |
|:------------|:------------|:----------------|------------------------------------------:|
| Chelsea     | Liverpool   | home_win        |                                     0.326 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
