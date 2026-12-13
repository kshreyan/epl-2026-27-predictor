# UEFA Champions League Model+Market Blend Report

Real backtest on 646 real historical games with pre-match odds from The Odds API historical endpoint (bookmaker median, pre-match snapshot) (see src/data_collection/collect_historical_odds_api.py), each paired with the walk-forward model probability from ucl_backtest_match_results.csv.

- Model-only mean log loss: 0.89635
- 50/50 blend mean log loss: 0.87068
- Bootstrap 95% CI on the edge (positive favors the blend): [+0.01479, +0.03662]
- Seasons won by the blend: 6/6

The blend's edge is statistically significant -- blending real market odds in for fixtures with real current market data. The market's share is cross-validated separately (reports/market_blend_weights_report.md).
