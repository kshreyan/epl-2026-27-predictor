# EPL Matchweek 15 Update Report

Generated: 2026-12-13T06:02:23+00:00

Locked 4 real result(s). 236 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                   |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------------|---------------------------:|---------------------------:|--------------------------------:|
| Arsenal                |                    0.0421  |                   -0.0012  |                         0       |
| Brentford              |                    0.0119  |                    0.10279 |                        -0.00019 |
| Brighton & Hove Albion |                    0.00504 |                   -0.01051 |                        -2e-05   |
| Newcastle United       |                    0.00057 |                    0.01928 |                        -0.00755 |
| AFC Bournemouth        |                    0.00054 |                   -0.00384 |                        -0.00021 |
| Chelsea                |                    0.00052 |                    0.00959 |                        -0.00077 |
| Aston Villa            |                    0.0001  |                   -0.00312 |                        -0.0012  |
| Tottenham Hotspur      |                    7e-05   |                   -0.00058 |                        -0.00174 |
| Leeds United           |                    3e-05   |                   -0.00515 |                        -0.0009  |
| Manchester United      |                    1e-05   |                   -8e-05   |                        -0.01037 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (4 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |           4 |     1.1444 |   0.7098 |   0.1961 |
| operational | dc_raw     |           4 |     1.0647 |   0.6571 |   0.1666 |
| operational | market     |           4 |     1.1248 |   0.6914 |   0.1821 |
| preseason   | production |           4 |     1.0744 |   0.6778 |   0.1824 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

Cumulative, all 144 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |         144 |     1.2099 |   0.6228 |   0.2069 |
| operational | dc_raw     |         144 |     1.0548 |   0.6232 |   0.209  |
| operational | market     |         144 |     1.044  |   0.6283 |   0.2081 |
| preseason   | production |         144 |     1.0477 |   0.6314 |   0.2102 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team       | away_team        | actual_result   |   predicted_probability_of_actual_outcome |
|:----------------|:-----------------|:----------------|------------------------------------------:|
| Manchester City | Chelsea          | draw            |                                    0.2274 |
| Liverpool       | Leeds United     | draw            |                                    0.2584 |
| Fulham          | Brentford        | away_win        |                                    0.3317 |
| Ipswich Town    | Newcastle United | away_win        |                                    0.5275 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
