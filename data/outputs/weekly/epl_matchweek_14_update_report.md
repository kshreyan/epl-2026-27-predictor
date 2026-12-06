# EPL Matchweek 14 Update Report

Generated: 2026-12-06T21:48:56+00:00

Locked 10 real result(s). 240 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team            |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:----------------|---------------------------:|---------------------------:|--------------------------------:|
| Liverpool       |                    0.00948 |                    0.03693 |                         1e-05   |
| Manchester City |                    0.00936 |                    0.01183 |                         0       |
| Chelsea         |                    0.0011  |                    0.02209 |                         0.00041 |
| Leeds United    |                    0.00102 |                    0.02989 |                        -0.00036 |
| Brentford       |                    0.00074 |                    0.02617 |                         4e-05   |
| Everton         |                    4e-05   |                   -0.0013  |                         0.01141 |
| Hull City       |                    4e-05   |                    0.00186 |                        -0.07999 |
| Fulham          |                    1e-05   |                    6e-05   |                         0.02119 |
| Sunderland      |                    1e-05   |                    0.00074 |                        -0.09607 |
| Crystal Palace  |                    0       |                    0       |                         0.01475 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (10 scored match(es)):

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |          10 |     1.1785 |   0.7175 |   0.2081 |
| operational | dc_raw     |          10 |     1.1482 |   0.7041 |   0.2062 |
| operational | market     |          10 |     1.2671 |   0.7738 |   0.2377 |
| preseason   | production |          10 |     1.1337 |   0.6942 |   0.1997 |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

Cumulative, all 140 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |    brier |      rps |
|:------------|:-----------|------------:|-----------:|---------:|---------:|
| operational | production |         140 |     1.2117 |   0.6203 |   0.2072 |
| operational | dc_raw     |         140 |     1.0546 |   0.6222 |   0.2102 |
| operational | market     |         140 |     1.0416 |   0.6265 |   0.2088 |
| preseason   | production |         140 |     1.0469 |   0.63   |   0.211  |
| preseason   | dc_raw     |           0 |   nan      | nan      | nan      |
| preseason   | market     |           0 |   nan      | nan      | nan      |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team         | away_team              | actual_result   |   predicted_probability_of_actual_outcome |
|:------------------|:-----------------------|:----------------|------------------------------------------:|
| AFC Bournemouth   | Hull City              | away_win        |                                    0.1988 |
| Aston Villa       | Crystal Palace         | draw            |                                    0.2294 |
| Newcastle United  | Sunderland             | away_win        |                                    0.2422 |
| Brentford         | Manchester City        | draw            |                                    0.2529 |
| Everton           | Fulham                 | draw            |                                    0.2682 |
| Nottingham Forest | Brighton & Hove Albion | draw            |                                    0.2692 |
| Tottenham Hotspur | Arsenal                | draw            |                                    0.2812 |
| Chelsea           | Liverpool              | home_win        |                                    0.326  |
| Manchester United | Coventry City          | home_win        |                                    0.6061 |
| Leeds United      | Ipswich Town           | home_win        |                                    0.6799 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
