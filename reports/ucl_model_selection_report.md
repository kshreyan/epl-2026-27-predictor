# UEFA Champions League Model Selection Report

**Genuinely thin backtest -- read with real caution.** UEFA Champions League has only 9 real cycles (2017-18, 2018-19, 2019-20, 2020-21, 2021-22, 2022-23, 2023-24, 2024-25, 2025-26) to validate on under the current 36-team Swiss-model league phase -- versus 2,000+ real matches for each domestic league in this project. This backtest scores 944 real LEAGUE-PHASE matches (every league-phase round after the very first, which has no real prior data to fit on); real knockout-round results from the real historical cycle(s) feed every model's fit but are not themselves scored (knockout-stage prediction is a separate, not-yet-built capability). Dixon-Coles/Elo/Simple-Poisson hyperparameters are reused unchanged from the domestic config (config/model_config.yaml); there is not enough real data here to independently tune them without overfitting to noise.

## Model comparison (lower log loss / Brier / RPS is better)

| model                                |   n_matches |   log_loss |   brier_score |   ranked_probability_score | selected   |
|:-------------------------------------|------------:|-----------:|--------------:|---------------------------:|:-----------|
| Elo + pooled Dixon-Coles, 50/50 pool |         944 |   0.901328 |      0.529004 |                   0.187861 | True       |
| Dixon-Coles, pooled UEFA history     |         944 |   0.909997 |      0.531847 |                   0.188573 | False      |
| Dixon-Coles (main model)             |         944 |   0.957724 |      0.555766 |                   0.199647 | False      |
| Elo-only, domestic-Elo-seeded        |         944 |   0.960366 |      0.568179 |                   0.206402 | False      |
| Elo-only, pooled UEFA history        |         944 |   0.964323 |      0.571139 |                   0.207675 | False      |
| Elo-only, flat start                 |         944 |   0.972436 |      0.577118 |                   0.210714 | False      |
| Simple Poisson baseline              |         944 |   1.03589  |      0.5889   |                   0.212887 | False      |

## Selected model

**Elo + pooled Dixon-Coles, 50/50 pool** is used as the primary model for 2026-27 league-phase predictions (log loss 0.9013).

The lowest log loss belongs to **Elo + pooled Dixon-Coles, 50/50 pool**, a candidate added in the 2026-12-10 rebuild, so it had to beat the best original candidate (**Dixon-Coles (main model)**) on a paired bootstrap: gain +0.0564, 95% CI [+0.0303, +0.0830], better in 9/9 seasons -- it clears the bar and is selected. The 50/50 pool's weight is untuned (the same rule the xG model and market blend use), but the pool itself was added after the single-model results above had been seen -- which is why a rebuild-era candidate must clear the bootstrap bar rather than just post the lowest number.

## Cross-competition Elo seed (src/models/cross_competition_elo.py)

42 of this backtest's 92 real historical-window teams have a real domestic Elo rating (EPL/La Liga/Serie A/Bundesliga/Ligue 1) to seed from; the rest start flat at 1500, same as before this existed. Scored as its own candidate ("Elo-only, domestic-Elo-seeded") above, not assumed better: the real backtest result is what decides whether this competition's predictions actually use it -- it was NOT selected here, so no prediction uses the seed.

## Pooled UEFA history (src/evaluation/backtest_continental_cup.py)

The two "pooled UEFA history" candidates fit on every UCL, UEL and UECL match before each round (3,587 matches, 224 clubs in all), so a club's results in the other two competitions count toward its strength here. The selected model uses the pooled fit.

## Limitations

- Sample size (see above) is far too small for isotonic calibration (this project's own 500-match minimum) -- raw model probabilities are used uncalibrated.
- No football-data.co.uk coverage exists for this competition, but a real model+market blend backtest does exist via ESPN's real pickcenter odds (collect_espn_continental_cup_odds.py, backtest_continental_cup_market_blend.py) -- see reports/ucl_market_blend_report.md for whether that blend is actually significant for this competition; it is only applied in live predictions when it is.
- Time-decay half-life (269 days) and all other hyperparameters are the domestic, club-football-tuned defaults, not independently validated for this competition's much sparser real match calendar.
- The domestic-Elo seed only covers a club playing in one of the 5 domestic leagues this project tracks -- the majority of smaller-league entrants (and every non-European-covered country) get no real cross-competition signal at all.
