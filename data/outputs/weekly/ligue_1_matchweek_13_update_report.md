# LIGUE_1 Matchweek 13 Update Report

Generated: 2026-12-06T21:53:22+00:00

Locked 9 real result(s). 189 fixtures remain to be predicted/simulated.

## Biggest title-probability movers

| team                   |   title_probability_change |   top_4_probability_change |   relegation_probability_change |
|:-----------------------|---------------------------:|---------------------------:|--------------------------------:|
| Paris Saint-Germain    |                    0.00959 |                    0.00043 |                         0       |
| Olympique de Marseille |                    0.00374 |                    0.09396 |                        -8e-05   |
| Olympique Lyonnais     |                    0.00211 |                    0.07702 |                        -0.00024 |
| Stade Rennais FC       |                    0.00068 |                    0.05512 |                        -0.00193 |
| AS Monaco              |                    0.00062 |                    0.04338 |                        -5e-05   |
| FC Lorient             |                    0.00018 |                    0.03474 |                        -0.01953 |
| Toulouse FC            |                    4e-05   |                    0.00683 |                         0.00124 |
| Havre Athletic Club    |                    0       |                    0       |                        -0.07074 |
| Estac Troyes           |                    0       |                   -0.00026 |                         0.06695 |
| AJ Auxerre             |                    0       |                   -3e-05   |                        -0.01592 |

## Scoring

Two tracks, never pooled: **preseason** is the frozen `preseason-2026-27-v2` tag's forecast (no dc_raw baseline available for it -- that field didn't exist yet when v2 was tagged); **operational** is the model's latest pre-kickoff prediction at any point in the season.

This matchweek (9 scored match(es)):

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |           9 |     1.057  |  0.6381 | 0.233  |
| operational | dc_raw     |           9 |     1.0237 |  0.6094 | 0.2201 |
| operational | market     |           9 |     1.0692 |  0.6501 | 0.2338 |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

Cumulative, all 81 real match(es) scored so far this season:

| track       | model      |   n_matches |   log_loss |   brier |    rps |
|:------------|:-----------|------------:|-----------:|--------:|-------:|
| operational | production |          81 |     0.9307 |  0.5496 | 0.2071 |
| operational | dc_raw     |          81 |     0.9438 |  0.5585 | 0.2105 |
| operational | market     |          72 |     0.9171 |  0.5406 | 0.198  |
| preseason   | production |           0 |            |         |        |
| preseason   | dc_raw     |           0 |            |         |        |
| preseason   | market     |           0 |            |         |        |

'production' is what the pipeline actually predicted (calibrated Dixon-Coles, or the ensemble on the seasons it's statistically justified, or a promoted challenger); 'dc_raw' is the uncalibrated Dixon-Coles baseline; 'market' is 0 matches until a real match-odds snapshot is logged for that fixture (see 'Data-quality warnings' below).

## Most surprising results

Matches where the actual outcome sat furthest into the model's predicted tail (lowest probability assigned to what actually happened):

| home_team              | away_team           | actual_result   |   predicted_probability_of_actual_outcome |
|:-----------------------|:--------------------|:----------------|------------------------------------------:|
| RC Lens                | Havre Athletic Club | away_win        |                                    0.1494 |
| Paris FC               | Le Mans FC          | draw            |                                    0.2039 |
| LOSC Lille             | AJ Auxerre          | draw            |                                    0.245  |
| RC Strasbourg Alsace   | FC Lorient          | away_win        |                                    0.2736 |
| Stade Rennais FC       | Stade Brestois 29   | home_win        |                                    0.4518 |
| Estac Troyes           | Olympique Lyonnais  | away_win        |                                    0.4766 |
| Olympique de Marseille | OGC Nice            | home_win        |                                    0.5058 |
| Toulouse FC            | Paris Saint-Germain | away_win        |                                    0.5153 |
| AS Monaco              | Angers SCO          | home_win        |                                    0.6446 |

## Recalibration gate

Not attempted this matchweek -- either fewer than 150 real completed matches exist yet, or this matchweek is not on the evaluation cadence (every 5th matchweek, recalibration_gate.py's EVALUATION_CADENCE_MATCHWEEKS, to avoid repeated-testing across the season). No automatic weekly recalibration ever runs; this gate only activates on cadence, and only promotes a challenger backed by a paired-bootstrap 95% CI on rolling-origin evaluations across the whole season so far.

## Data-quality warnings

- Injury and lineup data remain unavailable (see config/data_sources.yaml).
- Market-odds data is connected (ODDS_API_KEY) and feeds both the scoring baseline above and, for any fixture with real odds available, the model+market blend in live predictions -- see reports/epl_2026_27_model_report.md "Model+market blend". Most fixtures still have no real market posted this far from their own kickoff.
