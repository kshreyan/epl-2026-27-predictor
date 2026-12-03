# EPL Matchweek 13 Update Report

Generated: 2026-12-03T22:23:48+00:00

Locked 10 real result(s). 250 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                   |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------------|---------------------------:|---------------------------:|--------------------------------:|
| Manchester City        |                    0.00098 |                    0.00107 |                         0       |
| Leeds United           |                    0.00022 |                    0.00101 |                         0       |
| AFC Bournemouth        |                    0.00013 |                    0.00146 |                         4e-05   |
| Everton                |                    6e-05   |                    0.00027 |                        -0.00094 |
| Brighton & Hove Albion |                    2e-05   |                    0.00162 |                         1e-05   |
| Sunderland             |                    0       |                   -2e-05   |                        -0.00047 |
| Crystal Palace         |                    0       |                    3e-05   |                         0.00199 |
| Ipswich Town           |                    0       |                   -5e-05   |                         0.0014  |
| Hull City              |                    0       |                    0       |                         0.00108 |
| Nottingham Forest      |                    0       |                   -0.00012 |                         0.00052 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (10 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |          10 |     0.9528 |   0.5553 |   0.1505 |
| operational | dc_raw     |          10 |     0.874  |   0.5039 |   0.1335 |
| operational | market     |          10 |     0.909  |   0.5342 |   0.1437 |
| preseason   | production |          10 |     0.9186 |   0.5356 |   0.1419 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

Cumulative, all 130 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |         130 |     1.2143 |   0.6128 |   0.2071 |
| operational | dc_raw     |         130 |     1.0473 |   0.616  |   0.2105 |
| operational | market     |         130 |     1.0243 |   0.6152 |   0.2066 |
| preseason   | production |         130 |     1.0403 |   0.6251 |   0.2118 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team         | away_team              | actual_result   |   predicted_probability_of_actual_outcome |
|:------------------|:-----------------------|:----------------|------------------------------------------:|
| AFC Bournemouth   | Brighton & Hove Albion | draw            |                                    0.2416 |
| Brentford         | Arsenal                | draw            |                                    0.2594 |
| Hull City         | Nottingham Forest      | draw            |                                    0.2678 |
| Tottenham Hotspur | Fulham                 | draw            |                                    0.2719 |
| Coventry City     | Ipswich Town           | home_win        |                                    0.4115 |
| Newcastle United  | Manchester United      | home_win        |                                    0.4722 |
| Aston Villa       | Everton                | home_win        |                                    0.4788 |
| Manchester City   | Leeds United           | home_win        |                                    0.5322 |
| Chelsea           | Crystal Palace         | home_win        |                                    0.5382 |
| Liverpool         | Sunderland             | home_win        |                                    0.5984 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
