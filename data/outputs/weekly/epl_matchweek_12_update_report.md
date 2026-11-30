# EPL Matchweek 12 Update Report

Generated: 2026-11-30T17:33:00+00:00

Locked 10 real result(s). 260 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team              |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:------------------|---------------------------:|---------------------------:|--------------------------------:|
| Manchester City   |                    0.01512 |                   -0.00682 |                         0       |
| Brentford         |                    0.01046 |                    0.1311  |                        -0.00175 |
| AFC Bournemouth   |                    0.00444 |                    0.06364 |                        -0.00173 |
| Leeds United      |                    0.00255 |                    0.04498 |                        -0.00438 |
| Newcastle United  |                    0.00047 |                    0.02402 |                        -0.01877 |
| Tottenham Hotspur |                    0.00015 |                    0.01174 |                        -0.03157 |
| Everton           |                    3e-05   |                   -0.00345 |                        -0.009   |
| Hull City         |                    1e-05   |                    0.00033 |                        -0.11568 |
| Sunderland        |                    1e-05   |                   -0.00157 |                         0.09288 |
| Coventry City     |                    0       |                   -0.00023 |                         0.01184 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (10 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |          10 |     1.1599 |   0.7157 |   0.2467 |
| operational | dc_raw     |          10 |     1.1293 |   0.6971 |   0.2389 |
| operational | market     |          10 |     1.1703 |   0.7179 |   0.2527 |
| preseason   | production |          10 |     1.2031 |   0.7455 |   0.2625 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

Cumulative, all 120 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |         120 |     1.2361 |   0.6176 |   0.2119 |
| operational | dc_raw     |         120 |     1.0618 |   0.6253 |   0.2169 |
| operational | market     |         120 |     1.0339 |   0.6219 |   0.2119 |
| preseason   | production |         120 |     1.0504 |   0.6326 |   0.2177 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team              | away_team         | actual_result   |   predicted_probability_of_actual_outcome |
|:-----------------------|:------------------|:----------------|------------------------------------------:|
| Ipswich Town           | Aston Villa       | draw            |                                    0.1886 |
| Brighton & Hove Albion | Newcastle United  | away_win        |                                    0.2083 |
| Arsenal                | Manchester City   | draw            |                                    0.2539 |
| Everton                | Liverpool         | draw            |                                    0.2594 |
| Crystal Palace         | Hull City         | away_win        |                                    0.3314 |
| Fulham                 | AFC Bournemouth   | away_win        |                                    0.3314 |
| Sunderland             | Tottenham Hotspur | away_win        |                                    0.3314 |
| Manchester United      | Brentford         | away_win        |                                    0.3525 |
| Nottingham Forest      | Chelsea           | home_win        |                                    0.4042 |
| Leeds United           | Coventry City     | home_win        |                                    0.6837 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
