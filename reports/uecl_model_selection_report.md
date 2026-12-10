# UEFA Conference League Model Selection Report

**Genuinely thin backtest -- read with real caution.** UEFA Conference League has only 5 real cycles (2021-22, 2022-23, 2023-24, 2024-25, 2025-26) to validate on under the current 36-team Swiss-model league phase -- versus 2,000+ real matches for each domestic league in this project. This backtest scores 488 real LEAGUE-PHASE matches (every league-phase round after the very first, which has no real prior data to fit on); real knockout-round results from the real historical cycle(s) feed every model's fit but are not themselves scored (knockout-stage prediction is a separate, not-yet-built capability). Dixon-Coles/Elo/Simple-Poisson hyperparameters are reused unchanged from the domestic config (config/model_config.yaml); there is not enough real data here to independently tune them without overfitting to noise.

## Model comparison (lower log loss / Brier / RPS is better)

| model                                |   n_matches |   log_loss |   brier_score |   ranked_probability_score | selected   |
|:-------------------------------------|------------:|-----------:|--------------:|---------------------------:|:-----------|
| Elo + pooled Dixon-Coles, 50/50 pool |         488 |    1.01322 |      0.603997 |                   0.214054 | False      |
| Elo-only, flat start                 |         488 |    1.02079 |      0.611412 |                   0.219052 | True       |
| Elo-only, domestic-Elo-seeded        |         488 |    1.02134 |      0.611845 |                   0.219274 | False      |
| Elo-only, pooled UEFA history        |         488 |    1.02509 |      0.614656 |                   0.220675 | False      |
| Dixon-Coles, pooled UEFA history     |         488 |    1.08834 |      0.636286 |                   0.227011 | False      |
| Dixon-Coles (main model)             |         488 |    1.12971 |      0.65117  |                   0.23385  | False      |
| Simple Poisson baseline              |         488 |    1.31569 |      0.714226 |                   0.255551 | False      |

## Selected model

**Elo-only, flat start** is used as the primary model for 2026-27 league-phase predictions (log loss 1.0208).

The lowest log loss belongs to **Elo + pooled Dixon-Coles, 50/50 pool**, a candidate added in the 2026-12-10 rebuild, so it had to beat the best original candidate (**Elo-only, flat start**) on a paired bootstrap: gain +0.0076, 95% CI [-0.0236, +0.0373], better in 2/5 seasons -- it does NOT clear the bar, so **Elo-only, flat start** stays selected. Its ingredients and the 50/50 weight were fixed before scoring; note that the pool candidate was added after the single-model results above had been seen, which is why it must clear the bootstrap bar rather than just have the lowest number.

## Cross-competition Elo seed (src/models/cross_competition_elo.py)

20 of this backtest's 135 real historical-window teams have a real domestic Elo rating (EPL/La Liga/Serie A/Bundesliga/Ligue 1) to seed from; the rest start flat at 1500, same as before this existed. Scored as its own candidate ("Elo-only, domestic-Elo-seeded") above, not assumed better: the real backtest result is what decides whether this competition's predictions actually use it -- it did NOT win here, so predictions use the flat-start Elo instead.

## Pooled UEFA history (src/evaluation/backtest_continental_cup.py)

The two "pooled UEFA history" candidates fit on every UCL, UEL and UECL match before each round (3,587 matches, 224 clubs in all), so a club's results in the other two competitions count toward its strength here. The selected model does not use the pooled fit, so live predictions use this competition's own history only.

## Limitations

- Sample size (see above) is far too small for isotonic calibration (this project's own 500-match minimum) -- raw model probabilities are used uncalibrated.
- No football-data.co.uk coverage exists for this competition, but a real model+market blend backtest does exist via ESPN's real pickcenter odds (collect_espn_continental_cup_odds.py, backtest_continental_cup_market_blend.py) -- see reports/uecl_market_blend_report.md for whether that blend is actually significant for this competition; it is only applied in live predictions when it is.
- Time-decay half-life (269 days) and all other hyperparameters are the domestic, club-football-tuned defaults, not independently validated for this competition's much sparser real match calendar.
- The domestic-Elo seed only covers a club playing in one of the 5 domestic leagues this project tracks -- the majority of smaller-league entrants (and every non-European-covered country) get no real cross-competition signal at all.
