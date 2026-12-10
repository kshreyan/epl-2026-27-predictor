# UEFA Conference League Model+Market Blend Report

Real backtest on 342 real historical games with pre-match odds from The Odds API historical endpoint (bookmaker median, pre-match snapshot) (see src/data_collection/collect_historical_odds_api.py), each paired with the walk-forward model probability from uecl_backtest_match_results.csv.

- Model-only mean log loss: 1.00892
- 50/50 blend mean log loss: 0.92449
- Bootstrap 95% CI on the edge (positive favors the blend): [+0.06249, +0.10618]
- Seasons won by the blend: 4/4

The blend's edge is statistically significant -- blending real market odds in for fixtures with real current market data. The market's share is cross-validated separately (reports/market_blend_weights_report.md).
