# EPL Matchweek 13 Update Report

Generated: 2026-12-02T23:10:23+00:00

Locked 9 real result(s). 251 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team              |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:------------------|---------------------------:|---------------------------:|--------------------------------:|
| Manchester City   |                    0.05222 |                    0.04526 |                         0       |
| Liverpool         |                    0.0097  |                    0.03572 |                         0       |
| Aston Villa       |                    0.00033 |                    0.01516 |                        -0.00591 |
| Newcastle United  |                    0.00031 |                    0.01284 |                        -0.00504 |
| Chelsea           |                    0.00025 |                    0.00732 |                        -0.00366 |
| Tottenham Hotspur |                    7e-05   |                   -0.00085 |                        -0.00095 |
| Nottingham Forest |                    2e-05   |                   -0.00265 |                        -0.0005  |
| Coventry City     |                    1e-05   |                   -4e-05   |                        -0.06898 |
| Ipswich Town      |                    0       |                   -0.00018 |                         0.04695 |
| Crystal Palace    |                    0       |                   -2e-05   |                         0.03096 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (9 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |           9 |     0.914  |   0.5274 |   0.1519 |
| operational | dc_raw     |           9 |     0.8348 |   0.4757 |   0.134  |
| operational | market     |           9 |     0.8638 |   0.4999 |   0.1426 |
| preseason   | production |           9 |     0.869  |   0.5025 |   0.1422 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

Cumulative, all 129 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |         129 |     1.2136 |   0.6113 |   0.2077 |
| operational | dc_raw     |         129 |     1.046  |   0.6149 |   0.2111 |
| operational | market     |         129 |     1.022  |   0.6134 |   0.207  |
| preseason   | production |         129 |     1.0378 |   0.6235 |   0.2124 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team        | away_team              | actual_result   |   predicted_probability_of_actual_outcome |
|:-----------------|:-----------------------|:----------------|------------------------------------------:|
| AFC Bournemouth  | Brighton & Hove Albion | draw            |                                    0.2416 |
| Brentford        | Arsenal                | draw            |                                    0.2594 |
| Hull City        | Nottingham Forest      | draw            |                                    0.2678 |
| Coventry City    | Ipswich Town           | home_win        |                                    0.4115 |
| Newcastle United | Manchester United      | home_win        |                                    0.4722 |
| Aston Villa      | Everton                | home_win        |                                    0.4788 |
| Manchester City  | Leeds United           | home_win        |                                    0.5322 |
| Chelsea          | Crystal Palace         | home_win        |                                    0.5382 |
| Liverpool        | Sunderland             | home_win        |                                    0.5984 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
