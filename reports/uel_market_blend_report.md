# UEFA Europa League Model+Market Blend Report

**Genuinely thin -- read with real caution.** Only 2025-26 has a real collected ESPN closing line for this competition (see collect_espn_continental_cup_odds.py), so this backtest spans one real season and 54 real games, versus 2,660+ for a domestic league's own market-blend backtest. The 1-season breakdown below is real, not a typo -- there is only one.

## Model comparison (lower log loss is better)

| model | n_matches | log_loss | brier | rps |
|---|---:|---:|---:|---:|
| Model-only (Elo + pooled Dixon-Coles, 50/50 pool) | 54 | 0.8701 | 0.5041 | 0.1787 |
| Model + market blend | 54 | 0.8330 | 0.4790 | 0.1666 |

Paired bootstrap (10,000 resamples): point estimate +0.0371 (positive = blend better), 95% CI [+0.0079, +0.0683]. Season wins: blend beats model-only in 1/1 season(s).

**Blend significantly better than model-only: True**
