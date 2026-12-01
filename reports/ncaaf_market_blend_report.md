# NCAAF Model+Market Blend Report

Generated: 2026-12-01T20:24:19+00:00

Real backtest on 22 real historical games (one real recent season -- see collect_espn_ncaaf_odds.py for the real closing-line collection's own deliberate scope limit): this league's own real primary moneyline model (elo_home_win) vs. a 50/50 logit-space blend with the real closing moneyline, de-vigged by this league's own real backtested-best method (**multiplicative**).

- Model-only mean log loss: 0.56172
- Blend mean log loss: 0.54106
- Bootstrap 95% CI on the edge (positive favors the blend): [-0.02433, +0.06753]
- Season majority: 1/1

## Verdict

**No significant edge found** -- the CI does not exclude zero, or the blend does not win a real season majority. Model-only predictions remain primary; market odds are still shown for comparison only, not blended in. This is a real, honest result, not a bug.
