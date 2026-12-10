# UEFA Europa League Model Selection Report

**Genuinely thin backtest -- read with real caution.** UEFA Europa League has only 9 real cycles (2017-18, 2018-19, 2019-20, 2020-21, 2021-22, 2022-23, 2023-24, 2024-25, 2025-26) to validate on under the current 36-team Swiss-model league phase -- versus 2,000+ real matches for each domestic league in this project. This backtest scores 1128 real LEAGUE-PHASE matches (every league-phase round after the very first, which has no real prior data to fit on); real knockout-round results from the real historical cycle(s) feed every model's fit but are not themselves scored (knockout-stage prediction is a separate, not-yet-built capability). Dixon-Coles/Elo/Simple-Poisson hyperparameters are reused unchanged from the domestic config (config/model_config.yaml); there is not enough real data here to independently tune them without overfitting to noise.

## Model comparison (lower log loss / Brier / RPS is better)

| model                                |   n_matches |   log_loss |   brier_score |   ranked_probability_score | selected   |
|:-------------------------------------|------------:|-----------:|--------------:|---------------------------:|:-----------|
| Elo + pooled Dixon-Coles, 50/50 pool |        1128 |    0.98701 |      0.586416 |                   0.20804  | True       |
| Elo-only, pooled UEFA history        |        1128 |    1.01074 |      0.604119 |                   0.216621 | False      |
| Elo-only, flat start                 |        1128 |    1.01103 |      0.604396 |                   0.216672 | False      |
| Elo-only, domestic-Elo-seeded        |        1128 |    1.01315 |      0.605934 |                   0.217482 | False      |
| Dixon-Coles, pooled UEFA history     |        1128 |    1.03238 |      0.60532  |                   0.215644 | False      |
| Dixon-Coles (main model)             |        1128 |    1.06619 |      0.624561 |                   0.223978 | False      |
| Simple Poisson baseline              |        1128 |    1.1598  |      0.663694 |                   0.237877 | False      |

## Selected model

**Elo + pooled Dixon-Coles, 50/50 pool** is used as the primary model for 2026-27 league-phase predictions (log loss 0.9870).

The lowest log loss belongs to **Elo + pooled Dixon-Coles, 50/50 pool**, a candidate added in the 2026-12-10 rebuild, so it had to beat the best original candidate (**Elo-only, flat start**) on a paired bootstrap: gain +0.0240, 95% CI [+0.0069, +0.0411], better in 7/9 seasons -- it clears the bar and is selected. Its ingredients and the 50/50 weight were fixed before scoring; note that the pool candidate was added after the single-model results above had been seen, which is why it must clear the bootstrap bar rather than just have the lowest number.

## Cross-competition Elo seed (src/models/cross_competition_elo.py)

51 of this backtest's 163 real historical-window teams have a real domestic Elo rating (EPL/La Liga/Serie A/Bundesliga/Ligue 1) to seed from; the rest start flat at 1500, same as before this existed. Scored as its own candidate ("Elo-only, domestic-Elo-seeded") above, not assumed better: the real backtest result is what decides whether this competition's predictions actually use it -- it did NOT win here, so predictions use the flat-start Elo instead.

## Pooled UEFA history (src/evaluation/backtest_continental_cup.py)

The two "pooled UEFA history" candidates fit on every UCL, UEL and UECL match before each round (3,587 matches, 224 clubs in all), so a club's results in the other two competitions count toward its strength here. The selected model uses the pooled fit.

## Limitations

- Sample size (see above) is far too small for isotonic calibration (this project's own 500-match minimum) -- raw model probabilities are used uncalibrated.
- No football-data.co.uk coverage exists for this competition, but a real model+market blend backtest does exist via ESPN's real pickcenter odds (collect_espn_continental_cup_odds.py, backtest_continental_cup_market_blend.py) -- see reports/uel_market_blend_report.md for whether that blend is actually significant for this competition; it is only applied in live predictions when it is.
- Time-decay half-life (269 days) and all other hyperparameters are the domestic, club-football-tuned defaults, not independently validated for this competition's much sparser real match calendar.
- The domestic-Elo seed only covers a club playing in one of the 5 domestic leagues this project tracks -- the majority of smaller-league entrants (and every non-European-covered country) get no real cross-competition signal at all.
