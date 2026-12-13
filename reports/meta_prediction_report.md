# Meta-prediction engine: research report

Generated 2026-12-13T09:52:48+00:00 by `python -m src.meta.report` from `data/outputs/meta/`. Historical figures are walk-forward backtests (every prediction made only from earlier games); prospective figures are this season's frozen pre-kickoff picks.

## Bottom line

* **Version 2 (2026-12-03) added every filter in the five-filter proposal that the data supports:** line movement and bookmaker dispersion (filter 2), sport-specific matchup volatility from ESPN box scores, nflverse play-by-play, CollegeFootballData and PitchAPI xG (filter 3), starting-QB changes (filter 4; injuries and lineups remain unavailable), and Elo / spread-across-models disagreement (filter 5), tested together and family by family.
* **One meta-model now passes: NCAA basketball games without a market price.** The full logistic meta-model improves the failure-probability log loss by 0.0049 (95% CI 0.0033 to 0.0065), wins 4 of 4 test seasons and gains on the untouched holdout (AUROC for spotting wrong picks 0.699 -> 0.713 on the holdout). Its strongest learned signals: disagreement with Elo, the tempo-free efficiency gap, and the underdog's three-point attempt rate (more threes = higher upset risk). It is deployed for those games. The accuracy gain when filtering with it is small (+0.2 to +0.8 points over filtering on the raw probability at 5-90% rejection) and not significant at any single rejection level.
* **Every other league and regime still fails the bar** (a date-clustered bootstrap 95% CI on the log-loss gain excluding zero, a majority of test periods won, and a gain on the untouched holdout). Several point estimates improved (Serie A, Bundesliga, NBA and NCAA football), none reliably.
* What does work, and is deployed, is a **calibrated-probability filter**: the published probability, recalibrated walk-forward, split into five risk levels using thresholds learned on validation seasons. Picks in the Very Low / Low levels win clearly more often than average, and this is validated for most leagues (see the summary table). It is a statistical assessment, not a guarantee.
* **Betting strategies (proposal section 9):** on identical dates at the recorded price, no strategy -- all picks, highest probability only, the risk filter, the best meta-model, or positive expected value -- earned a return whose 95% CI is above zero in any league. Average return per unit staked was about -1% for every strategy (the bookmaker margin). Filtering raises the win rate, not the return, because the price already reflects the probability. Parlays compound that margin.
* Where a market price exists the published pick already **is** the market's pick (blend weight 1.0; UCL 0.9), so a meta-model would have to beat the bookmakers' own probabilities at spotting their own mistakes. None did.
* The '70-80% accuracy' figure holds only for the NCAA sports. Verified walk-forward accuracy of the published pick is about 52-55% in domestic soccer (three outcomes; draws are over half of all misses), about 62% in the Champions League, 64-69% in the NFL, 66% for NBA rating-model picks and 74% for market-priced NBA picks (one season), and 70-72% in NCAA football and basketball.

## League summary

Original accuracy = every published pick in the walk-forward test periods; Filtered = only picks the deployed filter passes; Coverage = share passed; Error capture = share of all wrong picks the filter screens out.

| League | Regime | Original Accuracy | Filtered Accuracy | Coverage | Error Capture | Best Model | Test Sample | Validation Status |
|---|---|---|---|---|---|---|---|---|
| Premier League | market | 55.3% | 68.1% | 39% | 72.1% | platt (best meta: logit_conf) | 2280 | Meta-model NOT validated; calibrated-probability filter validated |
| Premier League | model | 54.1% | 68.0% | 36% | 74.7% | platt (best meta: logit_conf) | 1136 | Meta-model NOT validated; calibrated-probability filter validated |
| La Liga | market | 54.3% | 68.1% | 39% | 72.5% | platt (best meta: family_logit) | 2280 | Meta-model NOT validated; calibrated-probability filter validated |
| La Liga | model | 53.0% | 69.2% | 40% | 73.8% | platt (best meta: logit_conf_ctx) | 1137 | Meta-model NOT validated; calibrated-probability filter validated |
| Serie A | market | 54.3% | 67.4% | 40% | 71.4% | platt (best meta: logit_conf) | 2279 | Meta-model NOT validated; calibrated-probability filter validated |
| Serie A | model | 52.9% | 63.1% | 41% | 67.7% | platt (best meta: family_logit) | 1136 | Meta-model NOT validated; calibrated-probability filter validated |
| Bundesliga | market | 53.6% | 68.7% | 40% | 73.2% | platt (best meta: family_logit) | 1836 | Meta-model NOT validated; calibrated-probability filter validated |
| Bundesliga | model | 52.4% | 65.9% | 37% | 73.6% | platt (best meta: family_logit) | 913 | Meta-model NOT validated; calibrated-probability filter validated |
| Ligue 1 | market | 52.9% | 65.6% | 40% | 70.8% | platt (best meta: family_logit) | 1678 | Meta-model NOT validated; calibrated-probability filter validated |
| Ligue 1 | model | 52.2% | 61.5% | 41% | 66.7% | platt (best meta: family_logit) | 916 | Meta-model NOT validated; calibrated-probability filter validated |
| Champions League | market | 62.4% | 80.5% | 29% | 84.8% | bucket (best meta: hybrid) | 279 | Meta-model NOT validated; calibrated-probability filter validated |
| Champions League | model | 62.3% | 76.0% | 36% | 76.9% | bucket (best meta: hybrid) | 138 | Meta-model NOT validated; calibrated-probability filter NOT validated |
| Europa League | market | 60.1% | 74.7% | 41% | 73.7% | platt (best meta: hybrid) | 381 | Meta-model NOT validated; calibrated-probability filter validated |
| Europa League | model | 59.7% | 74.1% | 40% | 74.1% | platt (best meta: hybrid) | 144 | Meta-model NOT validated; calibrated-probability filter NOT validated |
| Conference League | market | n/a | n/a | n/a | n/a | n/a | 0 | UNVALIDATED |
| Conference League | model | n/a | n/a | n/a | n/a | n/a | 0 | UNVALIDATED |
| NFL | market | 66.8% | 78.2% | 40% | 73.5% | platt (best meta: logit_conf) | 4587 | Meta-model NOT validated; calibrated-probability filter validated |
| NFL | model | 64.7% | 74.9% | 40% | 71.5% | platt (best meta: logit_conf) | 4673 | Meta-model NOT validated; calibrated-probability filter validated |
| NBA | market | 73.6% | 86.4% | 48% | 75.5% | platt (best meta: family_logit) | 617 | Meta-model NOT validated; calibrated-probability filter validated |
| NBA | model | 65.7% | 76.9% | 42% | 72.1% | platt (best meta: hybrid) | 4921 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Football | market | 71.7% | 88.3% | 36% | 84.9% | platt (best meta: family_logit) | 1125 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Football | model | 71.2% | 84.2% | 42% | 77.0% | platt (best meta: logit_signals) | 2995 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Basketball | market | 69.8% | 85.2% | 37% | 81.7% | platt (best meta: logit_conf) | 3843 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Basketball | model | 71.5% | 86.0% | 40% | 80.1% | logit_full (best meta: logit_full) | 22339 | META-MODEL VALIDATED |

## Repository audit (2026-12-03)

* **Primary models:** domestic soccer -- Dixon-Coles with isotonic calibration pooled 50/50 with xG ratings; UCL -- Dixon-Coles + UCL xG pool; NBA, NCAAB, NCAAF -- recency-weighted margin ratings; NFL -- Elo. Where a bookmaker price exists the published probability is the de-vigged market (weights cross-validated in `blend_weight.py`).
* **Historical out-of-sample predictions:** existing walk-forward backtests in `data/outputs/*_backtest*.csv` (soccer 2019-20..2025-26, US 2021..2025-26) -- reused, not refitted. Real pregame prices: football-data.co.uk (soccer), The Odds API + ESPN (UCL, NCAAF), ESPN closing lines (NBA/NCAAB, 2025-26 only), nflverse (NFL).
* **Prospective record:** frozen pre-kickoff predictions (hash-chained SQLite ledgers for US sports, append-only CSV ledgers for domestic soccer, kickoff freeze for UCL since 2026-12-01). Games computed after kickoff are excluded from scoring.
* **Calibration:** isotonic for domestic Dixon-Coles; switched off for US sports after it hurt out-of-sample.
* **Gaps:** no injury, lineup, suspension or travel data in any league; no opening prices or per-bookmaker history for live games; UCL has no pre-kickoff record before 2026-12-01; NBA/NCAAB have only one season of historical prices.
* **Leakage checks:** every meta-model test period is predicted from games dated strictly before it (same-day games excluded); risk thresholds come from validation periods only; the last period is an untouched holdout.

## Feature availability

| Feature family | Soccer (domestic) | UCL | NBA / NCAAB | NFL / NCAAF |
|---|---|---|---|---|
| Published probability, gap, entropy, draw prob | used | used | used | used |
| Model-vs-market disagreement | used (Dixon-Coles vs market) | not used: live model column differs from history | used | used |
| Season stage (games played), early season | used | used | used | used |
| Rest days, back-to-backs, neutral site | not used: cup/European fixtures missing from schedule | not used | used | used |
| Line movement toward / against the pick | used: pre-match to closing average (live: first price seen to now) | not used: no early price in history | NBA/NCAAB used: ESPN open to close (live: first seen to now) | not used: one price per game in history |
| Bookmaker dispersion (best vs average price) | used: MaxC vs AvgC (live: best vs average across books) | not used | not used: no per-book history | not used |
| Elo vs published, spread across models | n/a | n/a | used | used |
| Matchup volatility | used from 2021-22: xG gap, expected total xG, opponent xG vs pick's defence, finishing luck | used from 2021-22 (same) | used: pace, 3PA rate, 3P exposure, turnover and rebound mismatches, efficiency gap, margin volatility (ESPN box scores) | NFL: EPA gap, explosive plays vs defence, pass rush vs protection, turnover luck (nflverse); NCAAF: EPA and success gaps, explosiveness (CFBD) |
| Starting-QB changes (earlier games only) | n/a | n/a | n/a | used: NFL (nflverse), NCAAF (CFBD) |
| Injuries, lineups, suspensions | unavailable | unavailable | unavailable | unavailable |
| xG / pressing / PPDA | xG inside the primary model only | xG inside the primary model only | n/a | n/a |
| Weather | n/a | n/a | n/a | NFL tested 2026-12-02 for totals, not adopted |

## Method

* Target: `model_error = 1` when the published pick (highest published probability) is wrong. A soccer draw is a miss for a home or away pick; an NFL tie is a void (push) and is excluded.
* Two regimes are modelled separately because they are different predictors: games **with** a market price, and games **without** one (rating model only).
* Walk-forward periods: seasons (3+ seasons) or five chronological blocks. Candidates are fitted on all earlier periods. Choice of meta-model and baseline uses validation periods only; the final period is the holdout.
* Architectures: A independent league models, B shared sport-family model with league indicators, C hybrid (family score recalibrated per league).
* Uncertainty: 20 date-bootstrap refits of the deployed policy; the band shown on the site is their 10th-90th percentile of the success probability. It describes uncertainty in the estimated probability, not a guaranteed range for the game.
* Group (parlay) evaluation: non-overlapping consecutive picks in date order, a rule fixed before looking at results. Predicted all-correct = product of calibrated success probabilities (independence assumption, checked via same-day error correlation).

## League detail

### Premier League

*Prospective 2026-27 (frozen pre-kickoff picks):* 144 scored games, accuracy 47.2% (with a market price 47.2% on 144; model only n/a on 0).

**Games with a market price (published = de-vigged market)** -- 2660 historical games, seasons 2019-20..2025-26; source: football-data.co.uk closing average odds (pre-match average for movement).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6556 | 0.2323 | 0.637 | 0.541 | 0.020 | 0.96 | 0.6691 |
| platt | 0.6563 | 0.2326 | 0.636 | 0.541 | 0.020 | 0.95 | 0.6713 |
| logit_conf | 0.6578 | 0.2332 | 0.634 | 0.541 | 0.023 | 0.92 | 0.6732 |
| hybrid | 0.6583 | 0.2335 | 0.633 | 0.546 | 0.014 | 0.92 | 0.6750 |
| logit_conf_ctx | 0.6584 | 0.2335 | 0.633 | 0.540 | 0.030 | 0.91 | 0.6762 |
| family_logit | 0.6584 | 0.2336 | 0.633 | 0.547 | 0.019 | 0.88 | 0.6751 |
| logit_conf_dis | 0.6597 | 0.2341 | 0.631 | 0.542 | 0.026 | 0.86 | 0.6727 |
| logit_signals | 0.6599 | 0.2341 | 0.632 | 0.546 | 0.025 | 0.85 | 0.6739 |
| logit_matchup | 0.6605 | 0.2345 | 0.631 | 0.547 | 0.030 | 0.86 | 0.6780 |
| bucket | 0.6626 | 0.2353 | 0.624 | 0.530 | 0.020 | 0.90 | 0.6747 |
| logit_full | 0.6645 | 0.2361 | 0.628 | 0.547 | 0.041 | 0.77 | 0.6819 |
| hgb_full | 0.6831 | 0.2441 | 0.606 | 0.532 | 0.065 | 0.53 | 0.6899 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **raw**. Meta gain in log loss over all 6 test periods: -0.0022 (95% CI -0.0041 to -0.0003), periods won 2/6, holdout (2025-26) gain -0.0041 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 56.3% | 56.3% | -0.1 pts (-1.0, +0.7) | 12.2% | 54.4% |
| 20% | 80% | 58.2% | 58.4% | -0.5 pts (-1.4, +0.3) | 25.2% | 56.4% |
| 30% | 70% | 60.4% | 60.3% | -0.2 pts (-1.2, +0.9) | 38.0% | 56.7% |
| 50% | 50% | 65.7% | 66.1% | +0.4 pts (-0.5, +1.2) | 61.7% | 55.2% |

Validated filter (PASS = Very Low + Low risk): 39% of picks pass, accuracy 68.1% vs 55.3% for all picks (gain CI +9.2 to +16.5 pts; holdout 64.9% vs 49.5%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 427 | 75.4% (71.1%-79.3%) | 47 | 72.3% |
| Low Risk | 467 | 61.5% (57.0%-65.8%) | 87 | 60.9% |
| Moderate Risk | 472 | 54.7% (50.2%-59.1%) | 92 | 43.5% |
| High Risk | 480 | 42.3% (38.0%-46.8%) | 100 | 39.0% |
| Very High Risk | 434 | 43.8% (39.2%-48.5%) | 54 | 40.7% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1140 | 30.3% / 29.4%  | 447 | 47.2% / 46.0% |
| 3 | 760 | 17.2% / 15.9%  | 298 | 32.9% / 31.2% |
| 5 | 456 | 5.9% / 4.6%  | 178 | 14.6% / 14.4% |
| 10 | 228 | 0.4% / 0.2%  | 89 | 2.2% / 2.1% |

Same-day error correlation (0 = independent): 0.0026.

Strategies on identical dates at the recorded price (2280 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 2280 | 55.3% | 0 | 1.88 | -0.011 (-0.052, +0.028) | 30.3% / -0.03 | 17.2% / +0.05 | 5.9% / +0.26 |
| highest probability (same coverage) | 894 | 68.3% | 737 | 1.44 | -0.029 (-0.074, +0.013) | 47.9% / -0.03 | 31.5% / -0.07 | 15.2% / -0.18 |
| risk filter: pass only | 894 | 68.1% | 735 | 1.44 | -0.032 (-0.077, +0.016) | 47.2% / -0.04 | 32.9% / -0.05 | 14.6% / -0.17 |
| best meta-model (logit_conf, same coverage) | 894 | 68.3% | 737 | 1.44 | -0.028 (-0.073, +0.018) | 47.4% / -0.04 | 32.2% / -0.08 | 14.0% / -0.17 |
| positive expected value (deployed probability x price) | 183 | 39.9% | 910 | 2.48 | -0.005 (-0.174, +0.157) | 14.3% / -0.15 | 8.2% / +0.29 | 2.8% / +1.69 |

Feature-family ablation (log loss, lower is better): logit_conf 0.6578, logit_conf_ctx 0.6584, logit_conf_dis 0.6597, logit_signals 0.6599, logit_matchup 0.6605, logit_full 0.6645.

**Games without a price (published = rating model)** -- 1513 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6588 | 0.2338 | 0.632 | 0.540 | 0.028 | 1.05 | 0.6828 |
| platt | 0.6597 | 0.2342 | 0.630 | 0.538 | 0.030 | 0.94 | 0.6844 |
| bucket | 0.6623 | 0.2351 | 0.629 | 0.564 | 0.017 | 1.02 | 0.6874 |
| family_logit | 0.6624 | 0.2355 | 0.627 | 0.557 | 0.020 | 0.86 | 0.6820 |
| hybrid | 0.6628 | 0.2357 | 0.627 | 0.557 | 0.021 | 0.83 | 0.6820 |
| logit_conf | 0.6628 | 0.2356 | 0.627 | 0.543 | 0.033 | 0.88 | 0.6868 |
| logit_conf_ctx | 0.6650 | 0.2366 | 0.622 | 0.540 | 0.024 | 0.84 | 0.6885 |
| logit_matchup | 0.6664 | 0.2373 | 0.623 | 0.546 | 0.019 | 0.78 | 0.6849 |
| logit_full | 0.6686 | 0.2383 | 0.618 | 0.540 | 0.024 | 0.75 | 0.6863 |
| hgb_full | 0.6808 | 0.2431 | 0.612 | 0.554 | 0.060 | 0.56 | 0.6881 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0040 (95% CI -0.0084 to +0.0004), periods won 0/3, holdout (2025-26) gain -0.0040 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 54.9% | 54.7% | +0.1 pts (-1.1, +1.3) | 11.5% | 52.6% |
| 20% | 80% | 56.3% | 56.5% | -0.3 pts (-1.8, +1.1) | 23.8% | 54.6% |
| 30% | 70% | 58.9% | 59.0% | +0.6 pts (-1.1, +2.3) | 37.2% | 56.9% |
| 50% | 50% | 65.0% | 64.6% | -0.2 pts (-2.8, +2.5) | 61.8% | 56.7% |

Validated filter (PASS = Very Low + Low risk): 36% of picks pass, accuracy 68.0% vs 54.1% for all picks (gain CI +8.3 to +19.7 pts; holdout 63.6% vs 49.9%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 179 | 74.3% (67.4%-80.1%) | 27 | 70.4% |
| Low Risk | 234 | 63.2% (56.9%-69.2%) | 83 | 61.4% |
| Moderate Risk | 221 | 53.8% (47.3%-60.3%) | 70 | 44.3% |
| High Risk | 246 | 41.1% (35.1%-47.3%) | 95 | 38.9% |
| Very High Risk | 256 | 44.5% (38.6%-50.7%) | 104 | 49.0% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 568 | 30.1% / 28.6%  | 206 | 46.6% / 45.8% |
| 3 | 378 | 15.6% / 15.3%  | 137 | 33.6% / 31.1% |
| 5 | 227 | 6.2% / 4.4%  | 82 | 18.3% / 14.3% |
| 10 | 113 | 0.0% / 0.2%  | 41 | 4.9% / 2.1% |

Same-day error correlation (0 = independent): 0.0239.
Where a price later existed (1136 games), the market's probability detected this model's errors with AUROC 0.660 vs 0.632 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6628, logit_conf_ctx 0.6650, logit_matchup 0.6664, logit_full 0.6686.

### La Liga

*Prospective 2026-27 (frozen pre-kickoff picks):* 73 scored games, accuracy 56.2% (with a market price 46.5% on 43; model only 70.0% on 30).

**Games with a market price (published = de-vigged market)** -- 2660 historical games, seasons 2019-20..2025-26; source: football-data.co.uk closing average odds (pre-match average for movement).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| family_logit | 0.6523 | 0.2305 | 0.652 | 0.584 | 0.014 | 1.06 | 0.6451 |
| hybrid | 0.6524 | 0.2305 | 0.652 | 0.582 | 0.013 | 1.10 | 0.6450 |
| platt | 0.6543 | 0.2313 | 0.649 | 0.573 | 0.022 | 1.09 | 0.6429 |
| raw | 0.6561 | 0.2321 | 0.650 | 0.575 | 0.033 | 1.09 | 0.6467 |
| logit_matchup | 0.6562 | 0.2320 | 0.646 | 0.568 | 0.022 | 1.01 | 0.6453 |
| logit_conf | 0.6563 | 0.2321 | 0.645 | 0.566 | 0.022 | 1.02 | 0.6434 |
| logit_conf_dis | 0.6567 | 0.2323 | 0.645 | 0.571 | 0.018 | 1.01 | 0.6428 |
| bucket | 0.6572 | 0.2327 | 0.641 | 0.558 | 0.014 | 1.06 | 0.6483 |
| logit_conf_ctx | 0.6583 | 0.2330 | 0.641 | 0.562 | 0.029 | 0.97 | 0.6436 |
| logit_signals | 0.6601 | 0.2333 | 0.642 | 0.562 | 0.017 | 0.91 | 0.6575 |
| logit_full | 0.6621 | 0.2343 | 0.638 | 0.558 | 0.026 | 0.85 | 0.6589 |
| hgb_full | 0.6748 | 0.2403 | 0.623 | 0.555 | 0.055 | 0.60 | 0.6548 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **platt**. Meta gain in log loss over all 6 test periods: +0.0020 (95% CI -0.0000 to +0.0039), periods won 5/6, holdout (2025-26) gain -0.0023 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 56.4% | 56.3% | +0.1 pts (-0.6, +0.9) | 14.0% | 64.0% |
| 20% | 80% | 58.5% | 58.4% | -0.2 pts (-1.1, +0.7) | 27.3% | 62.3% |
| 30% | 70% | 60.0% | 59.8% | +0.5 pts (-0.4, +1.4) | 38.6% | 58.8% |
| 50% | 50% | 64.6% | 64.8% | +0.5 pts (-0.9, +1.9) | 61.2% | 55.9% |

Validated filter (PASS = Very Low + Low risk): 39% of picks pass, accuracy 68.1% vs 54.3% for all picks (gain CI +10.0 to +17.3 pts; holdout 72.1% vs 54.5%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 451 | 75.6% (71.4%-79.3%) | 71 | 78.9% |
| Low Risk | 445 | 60.4% (55.8%-64.9%) | 65 | 64.6% |
| Moderate Risk | 467 | 52.0% (47.5%-56.5%) | 87 | 49.4% |
| High Risk | 453 | 46.1% (41.6%-50.7%) | 73 | 42.5% |
| Very High Risk | 464 | 38.1% (33.8%-42.6%) | 84 | 41.7% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1140 | 28.9% / 28.0%  | 448 | 45.3% / 43.1% |
| 3 | 760 | 15.4% / 14.7%  | 298 | 29.5% / 28.3% |
| 5 | 456 | 3.1% / 4.1%  | 179 | 14.5% / 12.2% |
| 10 | 228 | 0.0% / 0.2%  | 89 | 1.1% / 1.5% |

Same-day error correlation (0 = independent): 0.0003.

Strategies on identical dates at the recorded price (2280 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 2280 | 54.3% | 0 | 1.97 | +0.013 (-0.028, +0.055) | 28.9% / +0.01 | 15.4% / +0.03 | 3.1% / -0.19 |
| highest probability (same coverage) | 896 | 67.9% | 753 | 1.51 | +0.010 (-0.037, +0.055) | 45.1% / +0.00 | 29.2% / -0.03 | 12.3% / -0.09 |
| risk filter: pass only | 896 | 68.1% | 755 | 1.51 | +0.014 (-0.034, +0.061) | 45.3% / +0.00 | 29.5% / -0.00 | 14.5% / +0.08 |
| best meta-model (family_logit, same coverage) | 896 | 68.9% | 762 | 1.52 | +0.031 (-0.015, +0.077) | 46.0% / +0.03 | 30.9% / +0.04 | 11.7% / -0.11 |
| positive expected value (deployed probability x price) | 730 | 43.0% | 625 | 2.33 | -0.013 (-0.097, +0.067) | 16.7% / -0.13 | 6.2% / -0.31 | 0.0% / -1.00 |

Feature-family ablation (log loss, lower is better): logit_matchup 0.6562, logit_conf 0.6563, logit_conf_dis 0.6567, logit_conf_ctx 0.6583, logit_signals 0.6601, logit_full 0.6621.

**Games without a price (published = rating model)** -- 1514 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| platt | 0.6438 | 0.2267 | 0.670 | 0.610 | 0.028 | 1.34 | 0.6397 |
| family_logit | 0.6448 | 0.2270 | 0.671 | 0.597 | 0.032 | 1.30 | 0.6440 |
| raw | 0.6453 | 0.2271 | 0.674 | 0.614 | 0.040 | 1.50 | 0.6436 |
| hybrid | 0.6454 | 0.2274 | 0.669 | 0.598 | 0.030 | 1.24 | 0.6426 |
| logit_conf | 0.6461 | 0.2279 | 0.663 | 0.589 | 0.034 | 1.27 | 0.6435 |
| logit_conf_ctx | 0.6463 | 0.2280 | 0.662 | 0.584 | 0.039 | 1.22 | 0.6487 |
| bucket | 0.6529 | 0.2310 | 0.651 | 0.582 | 0.027 | 1.35 | 0.6458 |
| logit_matchup | 0.6547 | 0.2319 | 0.643 | 0.569 | 0.023 | 0.95 | 0.6440 |
| logit_full | 0.6558 | 0.2324 | 0.641 | 0.565 | 0.031 | 0.89 | 0.6492 |
| hgb_full | 0.6726 | 0.2401 | 0.617 | 0.553 | 0.056 | 0.65 | 0.6582 |

Chosen on validation periods: meta = **logit_conf_ctx**, strongest baseline = **platt**. Meta gain in log loss over all 3 test periods: -0.0025 (95% CI -0.0062 to +0.0012), periods won 1/3, holdout (2025-26) gain -0.0090 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 55.2% | 55.4% | -0.9 pts (-2.4, +0.5) | 14.2% | 66.7% |
| 20% | 80% | 56.8% | 57.1% | -0.1 pts (-2.1, +1.8) | 26.4% | 62.1% |
| 30% | 70% | 59.7% | 58.9% | +0.1 pts (-2.2, +2.5) | 39.9% | 62.5% |
| 50% | 50% | 66.3% | 65.9% | -1.1 pts (-3.6, +1.4) | 64.0% | 60.2% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 69.2% vs 53.0% for all picks (gain CI +10.9 to +21.4 pts; holdout 68.2% vs 51.7%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 237 | 77.6% (71.9%-82.5%) | 85 | 76.5% |
| Low Risk | 217 | 59.9% (53.3%-66.2%) | 66 | 57.6% |
| Moderate Risk | 195 | 47.7% (40.8%-54.7%) | 43 | 51.2% |
| High Risk | 212 | 44.3% (37.8%-51.1%) | 61 | 36.1% |
| Very High Risk | 276 | 37.0% (31.5%-42.8%) | 124 | 39.5% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 568 | 27.1% / 29.0%  | 227 | 49.3% / 43.7% |
| 3 | 379 | 14.0% / 15.5%  | 151 | 31.8% / 28.9% |
| 5 | 227 | 3.1% / 4.5%  | 90 | 14.4% / 12.7% |
| 10 | 113 | 0.0% / 0.2%  | 45 | 2.2% / 1.6% |

Same-day error correlation (0 = independent): -0.0046.
Where a price later existed (1137 games), the market's probability detected this model's errors with AUROC 0.690 vs 0.674 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6461, logit_conf_ctx 0.6463, logit_matchup 0.6547, logit_full 0.6558.

### Serie A

*Prospective 2026-27 (frozen pre-kickoff picks):* 104 scored games, accuracy 58.7% (with a market price 54.9% on 71; model only 66.7% on 33).

**Games with a market price (published = de-vigged market)** -- 2659 historical games, seasons 2019-20..2025-26; source: football-data.co.uk closing average odds (pre-match average for movement).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| logit_conf | 0.6548 | 0.2315 | 0.649 | 0.579 | 0.011 | 1.02 | 0.6632 |
| family_logit | 0.6552 | 0.2317 | 0.647 | 0.572 | 0.009 | 1.00 | 0.6647 |
| hybrid | 0.6555 | 0.2318 | 0.647 | 0.571 | 0.008 | 1.00 | 0.6648 |
| logit_conf_dis | 0.6555 | 0.2319 | 0.647 | 0.578 | 0.014 | 1.00 | 0.6628 |
| platt | 0.6556 | 0.2319 | 0.647 | 0.581 | 0.010 | 1.03 | 0.6657 |
| raw | 0.6557 | 0.2319 | 0.649 | 0.582 | 0.025 | 1.07 | 0.6662 |
| logit_signals | 0.6560 | 0.2321 | 0.646 | 0.571 | 0.015 | 0.98 | 0.6623 |
| logit_conf_ctx | 0.6561 | 0.2322 | 0.645 | 0.577 | 0.012 | 0.99 | 0.6666 |
| logit_matchup | 0.6565 | 0.2323 | 0.647 | 0.570 | 0.011 | 0.94 | 0.6628 |
| logit_full | 0.6592 | 0.2335 | 0.641 | 0.567 | 0.020 | 0.87 | 0.6656 |
| bucket | 0.6592 | 0.2335 | 0.641 | 0.558 | 0.012 | 1.00 | 0.6699 |
| hgb_full | 0.6804 | 0.2425 | 0.615 | 0.549 | 0.049 | 0.57 | 0.6834 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **raw**. Meta gain in log loss over all 6 test periods: +0.0009 (95% CI -0.0023 to +0.0040), periods won 5/6, holdout (2025-26) gain +0.0030 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 56.5% | 56.4% | +0.0 pts (-0.7, +0.6) | 14.2% | 64.9% |
| 20% | 80% | 58.3% | 58.7% | -0.5 pts (-1.5, +0.4) | 27.0% | 61.6% |
| 30% | 70% | 60.4% | 60.5% | -0.6 pts (-1.7, +0.6) | 39.3% | 59.8% |
| 50% | 50% | 65.0% | 65.2% | +0.4 pts (-1.2, +2.1) | 61.7% | 56.3% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 67.4% vs 54.3% for all picks (gain CI +9.2 to +16.9 pts; holdout 65.4% vs 53.9%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 456 | 75.0% (70.8%-78.8%) | 76 | 73.7% |
| Low Risk | 457 | 59.7% (55.2%-64.1%) | 77 | 57.1% |
| Moderate Risk | 431 | 54.3% (49.6%-58.9%) | 52 | 48.1% |
| High Risk | 451 | 45.5% (40.9%-50.1%) | 71 | 53.5% |
| Very High Risk | 484 | 38.0% (33.8%-42.4%) | 104 | 40.4% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1139 | 29.6% / 29.9%  | 456 | 45.0% / 45.5% |
| 3 | 759 | 15.4% / 16.4%  | 304 | 31.6% / 30.7% |
| 5 | 455 | 4.6% / 4.9%  | 182 | 13.7% / 14.0% |
| 10 | 227 | 0.0% / 0.2%  | 91 | 1.1% / 2.0% |

Same-day error correlation (0 = independent): -0.0221.

Strategies on identical dates at the recorded price (2279 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 2279 | 54.3% | 0 | 1.92 | -0.014 (-0.051, +0.025) | 29.6% / -0.01 | 15.4% / -0.01 | 4.6% / +0.03 |
| highest probability (same coverage) | 913 | 67.7% | 746 | 1.48 | -0.010 (-0.054, +0.035) | 46.5% / -0.00 | 31.9% / +0.00 | 12.6% / -0.13 |
| risk filter: pass only | 913 | 67.4% | 743 | 1.48 | -0.015 (-0.059, +0.030) | 45.0% / -0.04 | 31.6% / -0.02 | 13.7% / -0.07 |
| best meta-model (logit_conf, same coverage) | 913 | 68.0% | 749 | 1.49 | -0.000 (-0.045, +0.043) | 46.1% / -0.01 | 32.2% / +0.03 | 12.6% / -0.19 |
| positive expected value (deployed probability x price) | 575 | 47.7% | 740 | 2.09 | -0.037 (-0.116, +0.050) | 22.6% / -0.06 | 8.4% / -0.37 | 0.0% / -1.00 |

Feature-family ablation (log loss, lower is better): logit_conf 0.6548, logit_conf_dis 0.6555, logit_signals 0.6560, logit_conf_ctx 0.6561, logit_matchup 0.6565, logit_full 0.6592.

**Games without a price (published = rating model)** -- 1513 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| family_logit | 0.6652 | 0.2362 | 0.636 | 0.599 | 0.029 | 0.97 | 0.6777 |
| hybrid | 0.6657 | 0.2365 | 0.634 | 0.592 | 0.025 | 1.06 | 0.6774 |
| platt | 0.6672 | 0.2372 | 0.632 | 0.601 | 0.038 | 1.08 | 0.6739 |
| raw | 0.6674 | 0.2373 | 0.633 | 0.604 | 0.041 | 1.04 | 0.6749 |
| logit_full | 0.6676 | 0.2374 | 0.626 | 0.582 | 0.014 | 0.91 | 0.6819 |
| logit_matchup | 0.6678 | 0.2374 | 0.627 | 0.588 | 0.022 | 0.92 | 0.6798 |
| logit_conf | 0.6687 | 0.2379 | 0.626 | 0.586 | 0.017 | 1.01 | 0.6734 |
| logit_conf_ctx | 0.6692 | 0.2382 | 0.622 | 0.573 | 0.029 | 0.97 | 0.6771 |
| bucket | 0.6721 | 0.2397 | 0.605 | 0.556 | 0.022 | 0.96 | 0.6760 |
| hgb_full | 0.6897 | 0.2471 | 0.599 | 0.557 | 0.064 | 0.50 | 0.6867 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: +0.0023 (95% CI -0.0016 to +0.0063), periods won 2/3, holdout (2025-26) gain -0.0028 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 55.8% | 55.4% | -0.2 pts (-1.2, +0.8) | 15.5% | 72.8% |
| 20% | 80% | 57.2% | 57.4% | +0.1 pts (-1.2, +1.5) | 27.3% | 64.3% |
| 30% | 70% | 58.7% | 59.4% | +0.4 pts (-1.4, +2.2) | 38.7% | 60.7% |
| 50% | 50% | 62.0% | 61.8% | +0.5 pts (-1.8, +2.8) | 59.6% | 56.2% |

Validated filter (PASS = Very Low + Low risk): 41% of picks pass, accuracy 63.1% vs 52.9% for all picks (gain CI +5.2 to +14.8 pts; holdout 59.6% vs 53.6%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 222 | 67.6% (61.2%-73.4%) | 70 | 68.6% |
| Low Risk | 247 | 59.1% (52.9%-65.1%) | 96 | 53.1% |
| Moderate Risk | 214 | 55.1% (48.4%-61.7%) | 63 | 55.6% |
| High Risk | 211 | 46.0% (39.4%-52.7%) | 60 | 46.7% |
| Very High Risk | 242 | 37.2% (31.3%-43.4%) | 90 | 45.6% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 568 | 27.6% / 26.6%  | 234 | 41.5% / 38.2% |
| 3 | 378 | 12.7% / 13.7%  | 156 | 23.7% / 23.7% |
| 5 | 227 | 4.4% / 3.6%  | 93 | 7.5% / 9.1% |
| 10 | 113 | 0.0% / 0.1%  | 46 | 0.0% / 0.8% |

Same-day error correlation (0 = independent): -0.0415.
Where a price later existed (1136 games), the market's probability detected this model's errors with AUROC 0.665 vs 0.633 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_full 0.6676, logit_matchup 0.6678, logit_conf 0.6687, logit_conf_ctx 0.6692.

### Bundesliga

*Prospective 2026-27 (frozen pre-kickoff picks):* 86 scored games, accuracy 50.0% (with a market price 53.2% on 47; model only 46.2% on 39).

**Games with a market price (published = de-vigged market)** -- 2142 historical games, seasons 2019-20..2025-26; source: football-data.co.uk closing average odds (pre-match average for movement).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6535 | 0.2311 | 0.648 | 0.576 | 0.022 | 1.01 | 0.6517 |
| family_logit | 0.6543 | 0.2314 | 0.650 | 0.577 | 0.025 | 1.00 | 0.6513 |
| hybrid | 0.6549 | 0.2316 | 0.651 | 0.578 | 0.028 | 0.91 | 0.6513 |
| platt | 0.6550 | 0.2317 | 0.650 | 0.577 | 0.033 | 0.94 | 0.6537 |
| logit_matchup | 0.6581 | 0.2332 | 0.641 | 0.566 | 0.028 | 0.90 | 0.6541 |
| logit_conf | 0.6586 | 0.2334 | 0.641 | 0.566 | 0.032 | 0.88 | 0.6534 |
| bucket | 0.6591 | 0.2335 | 0.640 | 0.563 | 0.026 | 0.94 | 0.6507 |
| logit_conf_dis | 0.6606 | 0.2342 | 0.641 | 0.568 | 0.033 | 0.84 | 0.6560 |
| logit_conf_ctx | 0.6606 | 0.2343 | 0.640 | 0.570 | 0.028 | 0.85 | 0.6550 |
| logit_signals | 0.6639 | 0.2356 | 0.636 | 0.568 | 0.037 | 0.79 | 0.6560 |
| logit_full | 0.6653 | 0.2363 | 0.634 | 0.570 | 0.029 | 0.75 | 0.6570 |
| hgb_full | 0.6813 | 0.2428 | 0.622 | 0.552 | 0.055 | 0.56 | 0.6758 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 6 test periods: -0.0008 (95% CI -0.0040 to +0.0024), periods won 4/6, holdout (2025-26) gain +0.0003 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 55.4% | 55.1% | +0.3 pts (-0.7, +1.3) | 13.4% | 62.0% |
| 20% | 80% | 57.0% | 57.3% | -0.1 pts (-1.3, +1.1) | 25.7% | 59.7% |
| 30% | 70% | 59.4% | 59.0% | -0.1 pts (-1.4, +1.3) | 38.7% | 59.7% |
| 50% | 50% | 65.1% | 64.9% | +0.2 pts (-1.2, +1.7) | 62.4% | 57.8% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 68.7% vs 53.6% for all picks (gain CI +10.9 to +19.1 pts; holdout 72.6% vs 56.5%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 349 | 75.1% (70.3%-79.3%) | 43 | 81.4% |
| Low Risk | 380 | 62.9% (57.9%-67.6%) | 74 | 67.6% |
| Moderate Risk | 390 | 46.9% (42.0%-51.9%) | 84 | 52.4% |
| High Risk | 375 | 44.3% (39.3%-49.3%) | 69 | 44.9% |
| Very High Risk | 342 | 39.5% (34.4%-44.7%) | 36 | 36.1% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 918 | 29.8% / 25.9%  | 364 | 47.3% / 43.2% |
| 3 | 612 | 16.8% / 13.2%  | 243 | 32.9% / 28.3% |
| 5 | 367 | 4.4% / 3.3%  | 145 | 17.2% / 12.2% |
| 10 | 183 | 0.0% / 0.1%  | 72 | 1.4% / 1.5% |

Same-day error correlation (0 = independent): 0.0205.

Strategies on identical dates at the recorded price (1836 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 1836 | 53.6% | 0 | 1.90 | -0.036 (-0.080, +0.009) | 29.8% / -0.03 | 16.8% / -0.03 | 4.4% / -0.26 |
| highest probability (same coverage) | 729 | 68.6% | 622 | 1.46 | -0.016 (-0.068, +0.039) | 49.5% / +0.02 | 32.1% / -0.06 | 17.9% / +0.13 |
| risk filter: pass only | 729 | 68.7% | 623 | 1.46 | -0.014 (-0.068, +0.035) | 47.3% / -0.03 | 32.9% / -0.03 | 17.2% / -0.00 |
| best meta-model (family_logit, same coverage) | 729 | 68.9% | 624 | 1.46 | -0.008 (-0.061, +0.044) | 48.4% / -0.00 | 32.5% / -0.04 | 17.9% / +0.10 |
| positive expected value (deployed probability x price) | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

Feature-family ablation (log loss, lower is better): logit_matchup 0.6581, logit_conf 0.6586, logit_conf_dis 0.6606, logit_conf_ctx 0.6606, logit_signals 0.6639, logit_full 0.6653.

**Games without a price (published = rating model)** -- 1217 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| hybrid | 0.6564 | 0.2322 | 0.646 | 0.587 | 0.041 | 1.02 | 0.6562 |
| family_logit | 0.6564 | 0.2321 | 0.647 | 0.588 | 0.034 | 0.94 | 0.6563 |
| raw | 0.6588 | 0.2330 | 0.647 | 0.591 | 0.024 | 1.06 | 0.6582 |
| platt | 0.6598 | 0.2335 | 0.645 | 0.591 | 0.029 | 1.12 | 0.6605 |
| logit_conf | 0.6628 | 0.2350 | 0.635 | 0.587 | 0.036 | 1.05 | 0.6624 |
| logit_conf_ctx | 0.6636 | 0.2354 | 0.633 | 0.578 | 0.035 | 1.02 | 0.6636 |
| bucket | 0.6677 | 0.2375 | 0.626 | 0.571 | 0.019 | 1.15 | 0.6606 |
| logit_matchup | 0.6701 | 0.2358 | 0.638 | 0.580 | 0.035 | 0.75 | 0.6618 |
| logit_full | 0.6704 | 0.2360 | 0.637 | 0.579 | 0.031 | 0.74 | 0.6627 |
| hgb_full | 0.6960 | 0.2506 | 0.581 | 0.533 | 0.081 | 0.45 | 0.6701 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: +0.0024 (95% CI -0.0023 to +0.0070), periods won 2/3, holdout (2025-26) gain +0.0019 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 54.1% | 54.4% | +0.1 pts (-1.1, +1.4) | 13.3% | 63.7% |
| 20% | 80% | 56.2% | 56.2% | +0.1 pts (-1.4, +1.7) | 26.4% | 62.8% |
| 30% | 70% | 57.4% | 57.7% | +0.0 pts (-1.7, +1.8) | 37.5% | 59.5% |
| 50% | 50% | 62.4% | 62.6% | -1.1 pts (-3.4, +1.1) | 60.5% | 57.7% |

Validated filter (PASS = Very Low + Low risk): 37% of picks pass, accuracy 65.9% vs 52.4% for all picks (gain CI +7.6 to +19.6 pts; holdout 71.3% vs 55.1%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 163 | 73.0% (65.7%-79.2%) | 41 | 80.5% |
| Low Risk | 174 | 59.2% (51.8%-66.2%) | 53 | 64.2% |
| Moderate Risk | 180 | 50.6% (43.3%-57.8%) | 58 | 56.9% |
| High Risk | 176 | 46.0% (38.8%-53.4%) | 55 | 52.7% |
| Very High Risk | 220 | 38.2% (32.0%-44.8%) | 98 | 39.8% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 456 | 28.9% / 26.9%  | 168 | 41.1% / 41.2% |
| 3 | 304 | 15.5% / 14.0%  | 112 | 26.8% / 26.4% |
| 5 | 182 | 5.5% / 3.8%  | 67 | 9.0% / 10.9% |
| 10 | 91 | 1.1% / 0.1%  | 33 | 0.0% / 1.1% |

Same-day error correlation (0 = independent): 0.0438.
Where a price later existed (913 games), the market's probability detected this model's errors with AUROC 0.685 vs 0.647 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6628, logit_conf_ctx 0.6636, logit_matchup 0.6701, logit_full 0.6704.

### Ligue 1

*Prospective 2026-27 (frozen pre-kickoff picks):* 86 scored games, accuracy 57.0% (with a market price 55.8% on 77; model only 66.7% on 9).

**Games with a market price (published = de-vigged market)** -- 2337 historical games, seasons 2019-20..2025-26; source: football-data.co.uk closing average odds (pre-match average for movement).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6611 | 0.2347 | 0.633 | 0.575 | 0.007 | 1.02 | 0.6629 |
| platt | 0.6616 | 0.2350 | 0.631 | 0.569 | 0.010 | 0.96 | 0.6628 |
| family_logit | 0.6619 | 0.2351 | 0.632 | 0.567 | 0.023 | 0.96 | 0.6613 |
| hybrid | 0.6624 | 0.2353 | 0.632 | 0.566 | 0.028 | 0.92 | 0.6612 |
| logit_matchup | 0.6636 | 0.2359 | 0.630 | 0.564 | 0.021 | 0.91 | 0.6638 |
| logit_conf | 0.6637 | 0.2360 | 0.628 | 0.559 | 0.022 | 0.91 | 0.6636 |
| logit_signals | 0.6647 | 0.2364 | 0.625 | 0.555 | 0.023 | 0.88 | 0.6611 |
| logit_conf_dis | 0.6649 | 0.2365 | 0.625 | 0.557 | 0.023 | 0.88 | 0.6627 |
| logit_conf_ctx | 0.6652 | 0.2367 | 0.625 | 0.559 | 0.023 | 0.87 | 0.6648 |
| bucket | 0.6659 | 0.2368 | 0.623 | 0.562 | 0.023 | 0.94 | 0.6643 |
| logit_full | 0.6663 | 0.2371 | 0.624 | 0.560 | 0.036 | 0.85 | 0.6630 |
| hgb_full | 0.6807 | 0.2431 | 0.607 | 0.557 | 0.052 | 0.60 | 0.6716 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 5 test periods: -0.0009 (95% CI -0.0038 to +0.0022), periods won 3/5, holdout (2025-26) gain +0.0017 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 54.2% | 54.4% | +0.0 pts (-0.8, +0.9) | 12.5% | 58.9% |
| 20% | 80% | 56.1% | 56.1% | +0.0 pts (-1.1, +1.1) | 25.5% | 60.1% |
| 30% | 70% | 57.4% | 57.5% | +0.1 pts (-1.0, +1.2) | 36.7% | 57.7% |
| 50% | 50% | 62.6% | 62.5% | +0.7 pts (-0.6, +2.0) | 60.3% | 56.9% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 65.6% vs 52.9% for all picks (gain CI +8.1 to +17.1 pts; holdout 64.2% vs 53.6%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 337 | 72.1% (67.1%-76.6%) | 62 | 75.8% |
| Low Risk | 335 | 59.1% (53.8%-64.2%) | 61 | 52.5% |
| Moderate Risk | 346 | 48.6% (43.3%-53.8%) | 72 | 50.0% |
| High Risk | 332 | 43.7% (38.4%-49.1%) | 58 | 44.8% |
| Very High Risk | 328 | 40.5% (35.4%-45.9%) | 53 | 43.4% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 839 | 27.9% / 28.1%  | 336 | 42.6% / 43.3% |
| 3 | 559 | 15.0% / 14.9%  | 224 | 29.5% / 28.5% |
| 5 | 335 | 4.5% / 4.1%  | 134 | 11.2% / 12.4% |
| 10 | 167 | 0.6% / 0.2%  | 67 | 3.0% / 1.5% |

Same-day error correlation (0 = independent): 0.0090.

Strategies on identical dates at the recorded price (1678 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 1678 | 52.9% | 0 | 1.92 | -0.034 (-0.082, +0.015) | 27.9% / -0.06 | 15.0% / -0.07 | 4.5% / -0.08 |
| highest probability (same coverage) | 672 | 65.8% | 561 | 1.50 | -0.028 (-0.082, +0.024) | 44.0% / -0.03 | 29.0% / -0.07 | 13.4% / -0.05 |
| risk filter: pass only | 672 | 65.6% | 560 | 1.50 | -0.031 (-0.085, +0.022) | 42.6% / -0.07 | 29.5% / -0.06 | 11.2% / -0.28 |
| best meta-model (family_logit, same coverage) | 672 | 65.5% | 559 | 1.50 | -0.031 (-0.088, +0.023) | 42.9% / -0.06 | 29.5% / -0.06 | 11.9% / -0.17 |
| positive expected value (deployed probability x price) | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

Feature-family ablation (log loss, lower is better): logit_matchup 0.6636, logit_conf 0.6637, logit_signals 0.6647, logit_conf_dis 0.6649, logit_conf_ctx 0.6652, logit_full 0.6663.

**Games without a price (published = rating model)** -- 1293 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| family_logit | 0.6749 | 0.2411 | 0.604 | 0.552 | 0.034 | 0.79 | 0.6768 |
| raw | 0.6750 | 0.2412 | 0.601 | 0.557 | 0.022 | 0.88 | 0.6752 |
| hybrid | 0.6755 | 0.2413 | 0.604 | 0.549 | 0.030 | 0.77 | 0.6752 |
| platt | 0.6768 | 0.2420 | 0.600 | 0.554 | 0.026 | 0.75 | 0.6761 |
| logit_conf | 0.6794 | 0.2430 | 0.595 | 0.551 | 0.028 | 0.68 | 0.6772 |
| bucket | 0.6798 | 0.2433 | 0.593 | 0.544 | 0.014 | 0.77 | 0.6767 |
| logit_matchup | 0.6820 | 0.2439 | 0.594 | 0.538 | 0.035 | 0.63 | 0.6849 |
| logit_conf_ctx | 0.6828 | 0.2444 | 0.591 | 0.550 | 0.032 | 0.61 | 0.6860 |
| logit_full | 0.6855 | 0.2455 | 0.589 | 0.538 | 0.031 | 0.57 | 0.6907 |
| hgb_full | 0.7113 | 0.2576 | 0.553 | 0.516 | 0.120 | 0.32 | 0.7117 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: +0.0001 (95% CI -0.0046 to +0.0050), periods won 2/3, holdout (2025-26) gain -0.0015 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 53.5% | 53.8% | -0.6 pts (-2.1, +0.8) | 12.6% | 59.8% |
| 20% | 80% | 54.3% | 54.0% | -0.5 pts (-2.4, +1.2) | 23.5% | 56.3% |
| 30% | 70% | 55.4% | 55.4% | +0.5 pts (-1.7, +2.6) | 34.7% | 55.3% |
| 50% | 50% | 59.4% | 59.4% | +0.9 pts (-1.6, +3.5) | 57.5% | 55.0% |

Validated filter (PASS = Very Low + Low risk): 41% of picks pass, accuracy 61.5% vs 52.2% for all picks (gain CI +3.5 to +14.8 pts; holdout 60.7% vs 52.8%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 196 | 66.8% (60.0%-73.0%) | 74 | 67.6% |
| Low Risk | 183 | 55.7% (48.5%-62.7%) | 61 | 52.5% |
| Moderate Risk | 197 | 48.2% (41.3%-55.2%) | 75 | 46.7% |
| High Risk | 179 | 46.9% (39.8%-54.2%) | 57 | 50.9% |
| Very High Risk | 161 | 41.0% (33.7%-48.7%) | 38 | 39.5% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 458 | 26.0% / 27.2%  | 189 | 35.4% / 40.8% |
| 3 | 305 | 11.5% / 14.1%  | 126 | 20.6% / 26.0% |
| 5 | 183 | 2.2% / 3.8%  | 75 | 6.7% / 10.6% |
| 10 | 91 | 0.0% / 0.1%  | 37 | 0.0% / 1.1% |

Same-day error correlation (0 = independent): 0.0155.
Where a price later existed (916 games), the market's probability detected this model's errors with AUROC 0.643 vs 0.601 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6794, logit_matchup 0.6820, logit_conf_ctx 0.6828, logit_full 0.6855.

### Champions League

*Prospective 2026-27 (frozen pre-kickoff picks):* 18 scored games, accuracy 33.3% (with a market price 33.3% on 18; model only n/a on 0).

**Games with a market price (published = de-vigged market)** -- 646 historical games, seasons 2020-21..2025-26; source: the-odds-api/espn pre-match + Dixon-Coles (0.90/0.10 pool).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| bucket | 0.6079 | 0.2109 | 0.688 | 0.528 | 0.024 | 1.17 | 0.6401 |
| logit_conf | 0.6185 | 0.2173 | 0.655 | 0.465 | 0.036 | 0.86 | 0.6528 |
| platt | 0.6191 | 0.2176 | 0.658 | 0.468 | 0.052 | 0.85 | 0.6549 |
| raw | 0.6212 | 0.2179 | 0.657 | 0.468 | 0.047 | 0.98 | 0.6527 |
| family_logit | 0.6215 | 0.2180 | 0.655 | 0.470 | 0.053 | 0.93 | 0.6588 |
| hybrid | 0.6227 | 0.2187 | 0.656 | 0.471 | 0.054 | 0.83 | 0.6625 |
| logit_conf_ctx | 0.6232 | 0.2194 | 0.649 | 0.464 | 0.050 | 0.80 | 0.6581 |
| logit_matchup | 0.6331 | 0.2229 | 0.640 | 0.466 | 0.056 | 0.72 | 0.6731 |
| logit_full | 0.6399 | 0.2258 | 0.634 | 0.459 | 0.067 | 0.65 | 0.6796 |
| hgb_full | 0.6639 | 0.2341 | 0.627 | 0.471 | 0.115 | 0.49 | 0.6955 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **bucket**. Meta gain in log loss over all 2 test periods: -0.0148 (95% CI -0.0288 to -0.0019), periods won 0/2, holdout (2025-26) gain -0.0224 -> **not validated**. Deployed policy: **bucket**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 65.3% | 62.2% | +0.0 pts (-2.1, +1.7) | 17.1% | 64.3% |
| 20% | 80% | 67.7% | 64.1% | +1.3 pts (-0.5, +3.2) | 31.4% | 58.9% |
| 30% | 70% | 70.3% | 68.2% | -0.5 pts (-2.9, +1.6) | 44.8% | 56.0% |
| 50% | 50% | 76.3% | 74.1% | +0.0 pts (-3.6, +3.6) | 68.6% | 51.4% |

Validated filter (PASS = Very Low + Low risk): 29% of picks pass, accuracy 80.5% vs 62.4% for all picks (gain CI +1.4 to +34.2 pts; holdout 69.7% vs 60.3%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 39 | 84.6% (70.3%-92.8%) | 21 | 76.2% |
| Low Risk | 43 | 76.7% (62.3%-86.8%) | 12 | 58.3% |
| Moderate Risk | 76 | 68.4% (57.3%-77.8%) | 42 | 71.4% |
| High Risk | 47 | 48.9% (35.3%-62.8%) | 28 | 53.6% |
| Very High Risk | 74 | 44.6% (33.8%-55.9%) | 33 | 42.4% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 139 | 38.1% / 39.3%  | 41 | 63.4% / 64.2% |
| 3 | 93 | 20.4% / 24.8%  | 27 | 51.9% / 51.3% |
| 5 | 55 | 7.3% / 9.8%  | 16 | 37.5% / 32.7% |
| 10 | 27 | 0.0% / 0.9% (unreliable: <30 groups) | 8 | 25.0% / 10.7% |

Same-day error correlation (0 = independent): -0.0176.

Strategies on identical dates at the recorded price (279 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 279 | 62.4% | 0 | 1.77 | +0.048 (-0.037, +0.138) | 38.1% / +0.08 | 20.4% / -0.17 | 7.3% / -0.36 |
| highest probability (same coverage) | 82 | 80.5% | 89 | 1.26 | -0.001 (-0.111, +0.101) | 63.4% / -0.04 | 51.9% / -0.01 (few) | 37.5% / +0.07 (few) |
| risk filter: pass only | 82 | 80.5% | 89 | 1.26 | -0.000 (-0.115, +0.102) | 63.4% / -0.03 | 51.9% / -0.02 (few) | 37.5% / +0.08 (few) |
| best meta-model (hybrid, same coverage) | 82 | 80.5% | 89 | 1.26 | +0.001 (-0.116, +0.103) | 65.9% / +0.01 | 51.9% / -0.01 (few) | 37.5% / +0.11 (few) |
| positive expected value (deployed probability x price) | 162 | 61.1% | 42 | 1.86 | +0.097 (-0.019, +0.222) | 37.0% / +0.07 | 20.4% / -0.06 | 9.4% / +0.39 |

Feature-family ablation (log loss, lower is better): logit_conf 0.6185, logit_conf_ctx 0.6232, logit_matchup 0.6331, logit_full 0.6399.

**Games without a price (published = rating model)** -- 445 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| hybrid | 0.6420 | 0.2262 | 0.618 | 0.518 | 0.067 | 0.82 | 0.6420 |
| logit_full | 0.6426 | 0.2265 | 0.637 | 0.495 | 0.070 | 0.78 | 0.6426 |
| family_logit | 0.6432 | 0.2269 | 0.618 | 0.518 | 0.068 | 0.76 | 0.6432 |
| logit_matchup | 0.6440 | 0.2272 | 0.629 | 0.504 | 0.072 | 0.80 | 0.6440 |
| bucket | 0.6462 | 0.2276 | 0.623 | 0.451 | 0.054 | 0.88 | 0.6462 |
| platt | 0.6478 | 0.2283 | 0.612 | 0.458 | 0.064 | 0.74 | 0.6478 |
| logit_conf | 0.6500 | 0.2293 | 0.616 | 0.465 | 0.058 | 0.72 | 0.6500 |
| logit_conf_ctx | 0.6515 | 0.2299 | 0.621 | 0.463 | 0.054 | 0.67 | 0.6515 |
| raw | 0.6529 | 0.2308 | 0.612 | 0.458 | 0.079 | 0.73 | 0.6529 |
| hgb_full | 0.6920 | 0.2441 | 0.590 | 0.451 | 0.098 | 0.33 | 0.6920 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **bucket**. Meta gain in log loss over all 1 test periods: +0.0042 (95% CI -0.0254 to +0.0325), periods won 1/1, holdout (2025-26) gain +0.0042 -> **not validated**. Deployed policy: **bucket**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 62.9% | 62.1% | +3.2 pts (-0.7, +7.1) | 11.5% | 42.9% |
| 20% | 80% | 64.5% | 64.5% | +0.0 pts (-6.6, +6.0) | 25.0% | 46.4% |
| 30% | 70% | 67.0% | 66.0% | +0.0 pts (-5.9, +5.4) | 38.5% | 48.8% |
| 50% | 50% | 71.0% | 71.0% | -2.9 pts (-13.1, +7.2) | 61.5% | 46.4% |

Validated filter (PASS = Very Low + Low risk): 36% of picks pass, accuracy 76.0% vs 62.3% for all picks (gain CI -1.3 to +28.2 pts; holdout 76.0% vs 62.3%) -> filter **not validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 25 | 84.0% (65.3%-93.6%) | 25 | 84.0% |
| Low Risk | 25 | 68.0% (48.4%-82.8%) | 25 | 68.0% |
| Moderate Risk | 13 | 61.5% (35.5%-82.3%) | 13 | 61.5% |
| High Risk | 40 | 55.0% (39.8%-69.3%) | 40 | 55.0% |
| Very High Risk | 35 | 51.4% (35.6%-67.0%) | 35 | 51.4% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 69 | 40.6% / 35.0%  | 25 | 60.0% / 51.0% |
| 3 | 46 | 19.6% / 20.8%  | 16 | 31.2% / 36.4% |
| 5 | 27 | 3.7% / 7.2% (unreliable: <30 groups) | 10 | 20.0% / 18.6% |
| 10 | 13 | 0.0% / 0.5% (unreliable: <30 groups) | 5 | 0.0% / 3.4% |

Same-day error correlation (0 = independent): -0.0081.
Feature-family ablation (log loss, lower is better): logit_full 0.6426, logit_matchup 0.6440, logit_conf 0.6500, logit_conf_ctx 0.6515.

### Europa League

*Prospective 2026-27 (frozen pre-kickoff picks):* 72 scored games, accuracy 47.2% (with a market price 63.9% on 36; model only 30.6% on 36).

**Games with a market price (published = de-vigged market)** -- 686 historical games, seasons 2020-21..2025-26; source: the-odds-api/espn pre-match + selected model (1.00/0.00 pool).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| platt | 0.6289 | 0.2202 | 0.668 | 0.532 | 0.019 | 1.10 | 0.6295 |
| hybrid | 0.6313 | 0.2215 | 0.661 | 0.526 | 0.023 | 1.09 | 0.6283 |
| family_logit | 0.6316 | 0.2214 | 0.661 | 0.526 | 0.028 | 1.14 | 0.6285 |
| logit_conf | 0.6343 | 0.2228 | 0.656 | 0.537 | 0.021 | 1.00 | 0.6305 |
| raw | 0.6368 | 0.2235 | 0.669 | 0.534 | 0.058 | 1.24 | 0.6435 |
| logit_conf_ctx | 0.6387 | 0.2245 | 0.651 | 0.503 | 0.028 | 0.90 | 0.6322 |
| bucket | 0.6425 | 0.2267 | 0.611 | 0.456 | 0.050 | 0.94 | 0.6272 |
| logit_matchup | 0.6495 | 0.2291 | 0.631 | 0.497 | 0.043 | 0.74 | 0.6449 |
| logit_full | 0.6513 | 0.2297 | 0.631 | 0.490 | 0.037 | 0.71 | 0.6441 |
| hgb_full | 0.6825 | 0.2423 | 0.606 | 0.476 | 0.094 | 0.42 | 0.6624 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **platt**. Meta gain in log loss over all 2 test periods: -0.0025 (95% CI -0.0092 to +0.0035), periods won 1/2, holdout (2025-26) gain +0.0012 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 61.8% | 62.1% | +0.3 pts (-1.6, +2.2) | 13.8% | 55.3% |
| 20% | 80% | 64.6% | 64.6% | +0.7 pts (-1.1, +2.6) | 28.9% | 57.9% |
| 30% | 70% | 66.7% | 66.7% | -0.4 pts (-2.9, +1.9) | 41.4% | 55.3% |
| 50% | 50% | 71.7% | 71.7% | +0.0 pts (-1.9, +2.1) | 64.5% | 51.6% |

Validated filter (PASS = Very Low + Low risk): 41% of picks pass, accuracy 74.7% vs 60.1% for all picks (gain CI +4.9 to +25.3 pts; holdout 71.4% vs 63.2%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 72 | 80.6% (70.0%-88.0%) | 24 | 83.3% |
| Low Risk | 86 | 69.8% (59.4%-78.5%) | 39 | 64.1% |
| Moderate Risk | 72 | 56.9% (45.4%-67.7%) | 25 | 60.0% |
| High Risk | 78 | 52.6% (41.6%-63.3%) | 31 | 61.3% |
| Very High Risk | 73 | 39.7% (29.3%-51.2%) | 25 | 48.0% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 190 | 35.8% / 34.9%  | 79 | 55.7% / 52.2% |
| 3 | 127 | 20.5% / 20.8%  | 52 | 32.7% / 37.7% |
| 5 | 76 | 9.2% / 7.4%  | 31 | 6.5% / 19.7% |
| 10 | 38 | 0.0% / 0.5%  | 15 | 0.0% / 4.0% |

Same-day error correlation (0 = independent): -0.0215.

Strategies on identical dates at the recorded price (381 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 381 | 60.1% | 0 | 1.86 | +0.061 (-0.011, +0.125) | 35.8% / +0.13 | 20.5% / +0.12 | 9.2% / +0.45 |
| highest probability (same coverage) | 158 | 74.7% | 112 | 1.46 | +0.080 (+0.020, +0.136) | 50.6% / +0.02 | 38.5% / +0.12 | 6.5% / -0.70 |
| risk filter: pass only | 158 | 74.7% | 112 | 1.46 | +0.080 (+0.019, +0.138) | 55.7% / +0.17 | 32.7% / -0.02 | 6.5% / -0.71 |
| best meta-model (hybrid, same coverage) | 158 | 72.8% | 109 | 1.47 | +0.052 (-0.028, +0.117) | 50.6% / +0.06 | 26.9% / -0.19 | 9.7% / -0.44 |
| positive expected value (deployed probability x price) | 379 | 59.9% | 0 | 1.86 | +0.057 (-0.014, +0.121) | 37.0% / +0.20 | 20.6% / +0.19 | 2.7% / -0.55 |

Feature-family ablation (log loss, lower is better): logit_conf 0.6343, logit_conf_ctx 0.6387, logit_matchup 0.6495, logit_full 0.6513.

**Games without a price (published = rating model)** -- 480 historical games, seasons 2022-23..2025-26; source: walk-forward selected model (xG not adopted; uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| hybrid | 0.6179 | 0.2155 | 0.699 | 0.602 | 0.082 | 1.26 | 0.6179 |
| family_logit | 0.6207 | 0.2163 | 0.699 | 0.602 | 0.084 | 1.49 | 0.6207 |
| logit_full | 0.6243 | 0.2173 | 0.697 | 0.621 | 0.107 | 1.01 | 0.6243 |
| platt | 0.6271 | 0.2189 | 0.697 | 0.615 | 0.084 | 1.87 | 0.6271 |
| logit_matchup | 0.6286 | 0.2183 | 0.702 | 0.600 | 0.088 | 1.01 | 0.6286 |
| raw | 0.6342 | 0.2222 | 0.697 | 0.615 | 0.102 | 1.81 | 0.6342 |
| logit_conf_ctx | 0.6354 | 0.2220 | 0.678 | 0.580 | 0.063 | 1.08 | 0.6354 |
| bucket | 0.6364 | 0.2223 | 0.688 | 0.556 | 0.060 | 1.28 | 0.6364 |
| logit_conf | 0.6366 | 0.2227 | 0.679 | 0.563 | 0.064 | 1.08 | 0.6366 |
| hgb_full | 0.6651 | 0.2351 | 0.656 | 0.557 | 0.089 | 0.65 | 0.6651 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **platt**. Meta gain in log loss over all 1 test periods: +0.0093 (95% CI -0.0068 to +0.0263), periods won 1/1, holdout (2025-26) gain +0.0093 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 63.1% | 63.1% | +0.8 pts (-1.6, +3.3) | 17.2% | 71.4% |
| 20% | 80% | 63.5% | 63.5% | +3.5 pts (+0.0, +8.0) | 27.6% | 55.2% |
| 30% | 70% | 68.3% | 68.3% | +2.0 pts (-4.7, +8.4) | 44.8% | 60.5% |
| 50% | 50% | 73.6% | 73.6% | -1.4 pts (-11.8, +8.3) | 67.2% | 54.2% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 74.1% vs 59.7% for all picks (gain CI -0.7 to +29.6 pts; holdout 74.1% vs 59.7%) -> filter **not validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 29 | 79.3% (61.6%-90.2%) | 29 | 79.3% |
| Low Risk | 29 | 69.0% (50.8%-82.7%) | 29 | 69.0% |
| Moderate Risk | 28 | 67.9% (49.3%-82.1%) | 28 | 67.9% |
| High Risk | 29 | 37.9% (22.7%-56.0%) | 29 | 37.9% |
| Very High Risk | 29 | 44.8% (28.4%-62.5%) | 29 | 44.8% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 72 | 33.3% / 30.1%  | 29 | 58.6% / 42.8% |
| 3 | 48 | 12.5% / 16.6%  | 19 | 52.6% / 27.8% |
| 5 | 28 | 3.6% / 5.0% (unreliable: <30 groups) | 11 | 27.3% / 12.0% |
| 10 | 14 | 0.0% / 0.3% (unreliable: <30 groups) | 5 | 0.0% / 1.4% |

Same-day error correlation (0 = independent): -0.0264.
Feature-family ablation (log loss, lower is better): logit_full 0.6243, logit_matchup 0.6286, logit_conf_ctx 0.6354, logit_conf 0.6366.

### Conference League

*Prospective 2026-27 (frozen pre-kickoff picks):* 72 scored games, accuracy 48.6% (with a market price 61.1% on 18; model only 44.4% on 54).

**Games with a market price (published = de-vigged market)** -- 342 historical games, seasons 2022-23..2025-26; source: the-odds-api/espn pre-match + selected model (1.00/0.00 pool).

Not evaluated: no walk-forward test period had enough earlier games.

**Games without a price (published = rating model)** -- 357 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

Not evaluated: no walk-forward test period had enough earlier games.

### NFL

*Prospective 2026-27 (frozen pre-kickoff picks):* 15 scored games, accuracy 66.7% (with a market price 66.7% on 15; model only n/a on 0).

**Games with a market price (published = de-vigged market)** -- 5051 historical games, seasons 2006..2025; source: nflverse closing moneyline.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6069 | 0.2100 | 0.640 | 0.434 | 0.009 | 1.04 | 0.6095 |
| platt | 0.6078 | 0.2104 | 0.639 | 0.430 | 0.015 | 0.97 | 0.6087 |
| logit_conf | 0.6078 | 0.2103 | 0.639 | 0.431 | 0.015 | 0.97 | 0.6083 |
| logit_conf_dis | 0.6083 | 0.2105 | 0.638 | 0.429 | 0.015 | 0.95 | 0.6086 |
| logit_signals | 0.6085 | 0.2106 | 0.638 | 0.428 | 0.016 | 0.94 | 0.6109 |
| logit_matchup | 0.6095 | 0.2110 | 0.634 | 0.426 | 0.017 | 0.94 | 0.6139 |
| logit_conf_ctx | 0.6101 | 0.2111 | 0.635 | 0.427 | 0.017 | 0.90 | 0.6136 |
| bucket | 0.6108 | 0.2116 | 0.627 | 0.416 | 0.016 | 0.96 | 0.6120 |
| logit_full | 0.6126 | 0.2122 | 0.630 | 0.421 | 0.017 | 0.85 | 0.6211 |
| hgb_full | 0.6194 | 0.2151 | 0.622 | 0.414 | 0.028 | 0.67 | 0.6264 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **raw**. Meta gain in log loss over all 18 test periods: -0.0009 (95% CI -0.0027 to +0.0008), periods won 9/18, holdout (2025) gain +0.0013 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 68.3% | 68.3% | -0.1 pts (-0.7, +0.6) | 14.2% | 47.3% |
| 20% | 80% | 70.1% | 70.2% | -0.1 pts (-0.8, +0.6) | 28.0% | 46.6% |
| 30% | 70% | 71.7% | 71.6% | +0.2 pts (-0.6, +1.1) | 40.4% | 44.8% |
| 50% | 50% | 76.0% | 76.4% | -0.3 pts (-1.4, +0.7) | 63.8% | 42.4% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 78.2% vs 66.8% for all picks (gain CI +8.2 to +14.7 pts; holdout 76.6% vs 65.7%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 941 | 82.7% (80.1%-85.0%) | 78 | 79.5% |
| Low Risk | 908 | 73.5% (70.5%-76.2%) | 46 | 71.7% |
| Moderate Risk | 912 | 64.4% (61.2%-67.4%) | 48 | 56.2% |
| High Risk | 921 | 59.5% (56.3%-62.6%) | 58 | 62.1% |
| Very High Risk | 905 | 53.4% (50.1%-56.6%) | 41 | 48.8% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 2293 | 45.2% / 42.8%  | 924 | 60.8% / 59.4% |
| 3 | 1529 | 29.8% / 28.0%  | 616 | 48.7% / 45.8% |
| 5 | 917 | 13.2% / 12.0%  | 369 | 29.3% / 27.2% |
| 10 | 458 | 1.3% / 1.5%  | 184 | 8.2% / 7.4% |

Same-day error correlation (0 = independent): -0.0010.

Strategies on identical dates at the recorded price (4587 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 4587 | 66.8% | 0 | 1.49 | -0.027 (-0.047, -0.006) | 45.2% / -0.04 | 29.8% / -0.07 | 13.2% / -0.13 |
| highest probability (same coverage) | 1849 | 78.4% | 1124 | 1.27 | -0.009 (-0.033, +0.015) | 62.2% / -0.00 | 47.9% / -0.02 | 33.6% / +0.11 |
| risk filter: pass only | 1849 | 78.2% | 1120 | 1.27 | -0.012 (-0.036, +0.012) | 60.8% / -0.03 | 48.7% / -0.01 | 29.3% / -0.05 |
| best meta-model (logit_conf, same coverage) | 1849 | 78.7% | 1130 | 1.27 | -0.004 (-0.028, +0.019) | 63.1% / +0.02 | 50.3% / +0.03 | 30.9% / +0.03 |
| positive expected value (deployed probability x price) | 6 | 100.0% | 1524 | 1.06 | +0.058 (+0.036, +0.080) | 100.0% / +0.12 (few) | 100.0% / +0.19 (few) | 100.0% / +0.27 (few) |

Feature-family ablation (log loss, lower is better): logit_conf 0.6078, logit_conf_dis 0.6083, logit_signals 0.6085, logit_matchup 0.6095, logit_conf_ctx 0.6101, logit_full 0.6126.

**Games without a price (published = rating model)** -- 5154 historical games, seasons 2006..2025; source: walk-forward nfl rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6297 | 0.2199 | 0.615 | 0.433 | 0.010 | 0.89 | 0.6393 |
| platt | 0.6298 | 0.2199 | 0.615 | 0.430 | 0.009 | 0.89 | 0.6381 |
| logit_conf | 0.6301 | 0.2200 | 0.615 | 0.436 | 0.014 | 0.85 | 0.6391 |
| logit_signals | 0.6301 | 0.2200 | 0.615 | 0.436 | 0.014 | 0.85 | 0.6391 |
| logit_matchup | 0.6308 | 0.2203 | 0.612 | 0.433 | 0.017 | 0.82 | 0.6373 |
| logit_conf_ctx | 0.6318 | 0.2205 | 0.612 | 0.432 | 0.017 | 0.80 | 0.6365 |
| logit_full | 0.6325 | 0.2209 | 0.609 | 0.429 | 0.021 | 0.78 | 0.6346 |
| bucket | 0.6329 | 0.2213 | 0.605 | 0.424 | 0.013 | 0.83 | 0.6425 |
| hgb_full | 0.6407 | 0.2242 | 0.599 | 0.426 | 0.046 | 0.59 | 0.6461 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **raw**. Meta gain in log loss over all 18 test periods: -0.0004 (95% CI -0.0020 to +0.0014), periods won 10/18, holdout (2025) gain +0.0002 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 65.8% | 65.8% | +0.2 pts (-0.5, +1.0) | 12.7% | 45.0% |
| 20% | 80% | 67.5% | 67.6% | -0.0 pts (-1.0, +0.9) | 26.3% | 46.4% |
| 30% | 70% | 69.1% | 68.9% | -0.3 pts (-1.3, +0.8) | 38.7% | 45.5% |
| 50% | 50% | 72.6% | 72.6% | -0.1 pts (-1.2, +1.0) | 61.2% | 43.2% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 74.9% vs 64.7% for all picks (gain CI +7.3 to +13.2 pts; holdout 73.5% vs 63.5%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 936 | 78.8% (76.1%-81.3%) | 55 | 69.1% |
| Low Risk | 938 | 71.0% (68.0%-73.8%) | 58 | 77.6% |
| Moderate Risk | 927 | 61.7% (58.5%-64.8%) | 47 | 59.6% |
| High Risk | 945 | 58.3% (55.1%-61.4%) | 65 | 63.1% |
| Very High Risk | 927 | 53.5% (50.3%-56.7%) | 46 | 43.5% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 2336 | 41.9% / 41.7%  | 937 | 56.8% / 56.6% |
| 3 | 1557 | 27.0% / 27.0%  | 624 | 41.7% / 42.6% |
| 5 | 934 | 11.3% / 11.3%  | 374 | 24.1% / 24.1% |
| 10 | 467 | 1.5% / 1.3%  | 187 | 3.7% / 5.9% |

Same-day error correlation (0 = independent): -0.0036.
Where a price later existed (4587 games), the market's probability detected this model's errors with AUROC 0.670 vs 0.616 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6301, logit_signals 0.6301, logit_matchup 0.6308, logit_conf_ctx 0.6318, logit_full 0.6325.

### NBA

*Prospective 2026-27 (frozen pre-kickoff picks):* 61 scored games, accuracy 55.7% (with a market price 56.9% on 58; model only 33.3% on 3).

**Games with a market price (published = de-vigged market)** -- 972 historical games, seasons 2025-26..2025-26; source: ESPN closing moneyline (opening for movement).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.5170 | 0.1721 | 0.730 | 0.481 | 0.051 | 1.26 | 0.4387 |
| family_logit | 0.5282 | 0.1774 | 0.722 | 0.466 | 0.075 | 1.01 | 0.4436 |
| platt | 0.5301 | 0.1771 | 0.731 | 0.486 | 0.066 | 1.58 | 0.4464 |
| logit_conf_ctx | 0.5314 | 0.1778 | 0.700 | 0.415 | 0.029 | 1.20 | 0.4483 |
| hybrid | 0.5318 | 0.1781 | 0.723 | 0.462 | 0.064 | 1.37 | 0.4477 |
| logit_conf_dis | 0.5368 | 0.1793 | 0.711 | 0.437 | 0.064 | 1.38 | 0.4542 |
| logit_conf | 0.5372 | 0.1791 | 0.717 | 0.461 | 0.068 | 1.56 | 0.4574 |
| logit_matchup | 0.5379 | 0.1797 | 0.695 | 0.429 | 0.053 | 1.09 | 0.4563 |
| bucket | 0.5422 | 0.1807 | 0.709 | 0.446 | 0.072 | 1.64 | 0.4603 |
| logit_full | 0.5449 | 0.1815 | 0.663 | 0.427 | 0.031 | 0.79 | 0.4610 |
| logit_signals | 0.5498 | 0.1842 | 0.681 | 0.433 | 0.079 | 1.05 | 0.4687 |
| hgb_full | 0.5506 | 0.1831 | 0.667 | 0.420 | 0.044 | 0.68 | 0.4682 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0112 (95% CI -0.0195 to -0.0037), periods won 0/3, holdout (block5) gain -0.0049 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 77.5% | 77.7% | -1.1 pts (-2.8, +0.6) | 23.3% | 61.3% |
| 20% | 80% | 80.2% | 80.8% | -0.8 pts (-3.6, +1.8) | 39.9% | 52.8% |
| 30% | 70% | 82.9% | 81.9% | -0.0 pts (-3.3, +3.1) | 54.6% | 48.1% |
| 50% | 50% | 85.8% | 86.4% | -0.6 pts (-5.1, +3.7) | 73.0% | 38.6% |

Validated filter (PASS = Very Low + Low risk): 48% of picks pass, accuracy 86.4% vs 73.6% for all picks (gain CI +4.1 to +21.6 pts; holdout 87.9% vs 79.2%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 191 | 88.5% (83.2%-92.3%) | 109 | 89.0% |
| Low Risk | 103 | 82.5% (74.1%-88.7%) | 23 | 82.6% |
| Moderate Risk | 106 | 78.3% (69.5%-85.1%) | 22 | 81.8% |
| High Risk | 108 | 63.0% (53.6%-71.5%) | 29 | 72.4% |
| Very High Risk | 109 | 45.0% (35.9%-54.3%) | 24 | 37.5% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 308 | 53.6% / 45.6%  | 147 | 75.5% / 61.4% |
| 3 | 205 | 36.6% / 30.8%  | 98 | 67.3% / 48.4% |
| 5 | 123 | 19.5% / 14.5%  | 58 | 56.9% / 30.3% |
| 10 | 61 | 4.9% / 2.3%  | 29 | 31.0% / 10.0% |

Same-day error correlation (0 = independent): 0.0097.

Strategies on identical dates at the recorded price (617 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 617 | 73.6% | 0 | 1.41 | -0.003 (-0.048, +0.044) | 53.6% / -0.03 | 36.6% / -0.12 | 19.5% / -0.19 |
| highest probability (same coverage) | 294 | 86.7% | 124 | 1.18 | +0.023 (-0.027, +0.070) | 75.5% / +0.05 | 66.3% / +0.08 | 55.2% / +0.26 |
| risk filter: pass only | 294 | 86.4% | 123 | 1.19 | +0.021 (-0.032, +0.072) | 75.5% / +0.06 | 67.3% / +0.11 | 56.9% / +0.34 |
| best meta-model (family_logit, same coverage) | 294 | 86.4% | 123 | 1.19 | +0.021 (-0.031, +0.068) | 73.5% / +0.02 | 64.3% / +0.05 | 55.2% / +0.26 |
| positive expected value (deployed probability x price) | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

Feature-family ablation (log loss, lower is better): logit_conf_ctx 0.5314, logit_conf_dis 0.5368, logit_conf 0.5372, logit_matchup 0.5379, logit_full 0.5449, logit_signals 0.5498.

**Games without a price (published = rating model)** -- 6113 historical games, seasons 2021-22..2025-26; source: walk-forward nba rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| hybrid | 0.6137 | 0.2130 | 0.642 | 0.447 | 0.007 | 1.05 | 0.5942 |
| family_logit | 0.6139 | 0.2130 | 0.642 | 0.447 | 0.014 | 0.94 | 0.5946 |
| raw | 0.6156 | 0.2137 | 0.638 | 0.447 | 0.012 | 1.14 | 0.5959 |
| platt | 0.6159 | 0.2138 | 0.638 | 0.445 | 0.012 | 1.19 | 0.5952 |
| logit_conf_ctx | 0.6163 | 0.2140 | 0.636 | 0.450 | 0.019 | 1.01 | 0.5951 |
| logit_full | 0.6163 | 0.2139 | 0.637 | 0.452 | 0.019 | 0.95 | 0.5951 |
| logit_conf | 0.6165 | 0.2140 | 0.637 | 0.446 | 0.010 | 1.17 | 0.5950 |
| logit_matchup | 0.6169 | 0.2142 | 0.634 | 0.449 | 0.013 | 1.03 | 0.5940 |
| logit_signals | 0.6170 | 0.2143 | 0.634 | 0.443 | 0.015 | 1.08 | 0.5950 |
| bucket | 0.6192 | 0.2150 | 0.629 | 0.439 | 0.017 | 1.08 | 0.5951 |
| hgb_full | 0.6272 | 0.2183 | 0.616 | 0.437 | 0.025 | 0.71 | 0.5948 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **raw**. Meta gain in log loss over all 4 test periods: +0.0019 (95% CI -0.0006 to +0.0042), periods won 3/4, holdout (2025-26) gain +0.0016 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 67.5% | 67.5% | -0.3 pts (-1.1, +0.4) | 14.7% | 50.4% |
| 20% | 80% | 68.8% | 69.0% | +0.2 pts (-0.9, +1.3) | 27.3% | 46.8% |
| 30% | 70% | 70.4% | 70.4% | +0.1 pts (-1.2, +1.4) | 39.7% | 45.4% |
| 50% | 50% | 75.5% | 75.3% | -0.2 pts (-2.0, +1.5) | 64.3% | 44.1% |

Validated filter (PASS = Very Low + Low risk): 42% of picks pass, accuracy 76.9% vs 65.7% for all picks (gain CI +8.3 to +14.1 pts; holdout 78.3% vs 68.7%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 1105 | 81.6% (79.2%-83.8%) | 366 | 82.5% |
| Low Risk | 939 | 71.4% (68.4%-74.2%) | 201 | 70.6% |
| Moderate Risk | 936 | 62.4% (59.2%-65.4%) | 198 | 69.7% |
| High Risk | 906 | 57.7% (54.5%-60.9%) | 168 | 60.1% |
| Very High Risk | 1035 | 53.4% (50.4%-56.5%) | 296 | 54.4% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 2460 | 43.5% / 41.8%  | 1022 | 58.3% / 55.0% |
| 3 | 1640 | 28.4% / 27.0%  | 681 | 45.1% / 40.8% |
| 5 | 984 | 11.1% / 11.3%  | 408 | 28.7% / 22.5% |
| 10 | 492 | 1.2% / 1.3%  | 204 | 11.8% / 5.1% |

Same-day error correlation (0 = independent): -0.0009.
Where a price later existed (972 games), the market's probability detected this model's errors with AUROC 0.695 vs 0.634 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf_ctx 0.6163, logit_full 0.6163, logit_conf 0.6165, logit_matchup 0.6169, logit_signals 0.6170.

### NCAA Football

*Prospective 2026-27 (frozen pre-kickoff picks):* 11 scored games, accuracy 81.8% (with a market price 80.0% on 10; model only 100.0% on 1).

**Games with a market price (published = de-vigged market)** -- 1699 historical games, seasons 2023..2025; source: The Odds API pre-match snapshot.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| logit_matchup | 0.5346 | 0.1803 | 0.717 | 0.452 | 0.034 | 0.85 | 0.5120 |
| family_logit | 0.5354 | 0.1808 | 0.711 | 0.448 | 0.032 | 1.01 | 0.5158 |
| raw | 0.5361 | 0.1810 | 0.711 | 0.453 | 0.032 | 1.20 | 0.5201 |
| hybrid | 0.5376 | 0.1812 | 0.712 | 0.450 | 0.041 | 0.82 | 0.5159 |
| platt | 0.5376 | 0.1817 | 0.709 | 0.448 | 0.028 | 0.86 | 0.5196 |
| logit_conf | 0.5381 | 0.1817 | 0.709 | 0.447 | 0.025 | 0.86 | 0.5196 |
| logit_conf_dis | 0.5397 | 0.1825 | 0.706 | 0.442 | 0.029 | 0.83 | 0.5193 |
| logit_conf_ctx | 0.5400 | 0.1823 | 0.708 | 0.441 | 0.030 | 0.81 | 0.5243 |
| logit_full | 0.5405 | 0.1827 | 0.712 | 0.439 | 0.040 | 0.77 | 0.5170 |
| logit_signals | 0.5409 | 0.1830 | 0.704 | 0.446 | 0.043 | 0.82 | 0.5201 |
| bucket | 0.5424 | 0.1834 | 0.699 | 0.424 | 0.028 | 0.94 | 0.5219 |
| hgb_full | 0.5636 | 0.1882 | 0.692 | 0.444 | 0.058 | 0.61 | 0.5252 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 2 test periods: +0.0006 (95% CI -0.0057 to +0.0061), periods won 1/2, holdout (2025) gain +0.0043 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 73.9% | 73.9% | -0.2 pts (-1.6, +1.3) | 17.0% | 48.2% |
| 20% | 80% | 76.9% | 77.3% | -0.8 pts (-2.7, +1.2) | 34.6% | 48.9% |
| 30% | 70% | 78.8% | 78.9% | +1.0 pts (-1.6, +3.6) | 47.5% | 44.7% |
| 50% | 50% | 83.5% | 83.5% | -0.2 pts (-3.1, +3.0) | 70.8% | 40.0% |

Validated filter (PASS = Very Low + Low risk): 36% of picks pass, accuracy 88.3% vs 71.7% for all picks (gain CI +8.7 to +25.6 pts; holdout 92.1% vs 74.1%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 192 | 95.3% (91.3%-97.5%) | 82 | 96.3% |
| Low Risk | 218 | 82.1% (76.5%-86.6%) | 107 | 88.8% |
| Moderate Risk | 238 | 72.7% (66.7%-78.0%) | 125 | 73.6% |
| High Risk | 271 | 62.0% (56.1%-67.6%) | 160 | 65.0% |
| Very High Risk | 206 | 50.5% (43.7%-57.2%) | 94 | 54.3% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 562 | 51.8% / 52.7%  | 205 | 78.5% / 81.4% |
| 3 | 375 | 35.5% / 38.2%  | 136 | 70.6% / 73.4% |
| 5 | 225 | 17.3% / 20.2%  | 82 | 59.8% / 59.8% |
| 10 | 112 | 3.6% / 4.2%  | 41 | 34.1% / 35.9% |

Same-day error correlation (0 = independent): 0.0028.

Strategies on identical dates at the recorded price (1125 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 1125 | 71.7% | 0 | 1.38 | -0.047 (-0.083, -0.015) | 51.8% / -0.09 | 35.5% / -0.19 | 17.3% / -0.39 |
| highest probability (same coverage) | 410 | 89.3% | 274 | 1.12 | -0.008 (-0.046, +0.029) | 79.5% / -0.02 | 73.5% / +0.01 | 61.0% / +0.03 |
| risk filter: pass only | 410 | 88.3% | 270 | 1.12 | -0.020 (-0.057, +0.016) | 78.5% / -0.03 | 70.6% / -0.03 | 59.8% / +0.00 |
| best meta-model (family_logit, same coverage) | 410 | 89.0% | 273 | 1.12 | -0.007 (-0.042, +0.030) | 80.0% / -0.00 | 72.1% / +0.00 | 57.3% / +0.00 |
| positive expected value (deployed probability x price) | 271 | 79.7% | 263 | 1.18 | -0.070 (-0.128, -0.023) | 65.9% / -0.10 | 54.4% / -0.13 | 37.0% / -0.22 |

Feature-family ablation (log loss, lower is better): logit_matchup 0.5346, logit_conf 0.5381, logit_conf_dis 0.5397, logit_conf_ctx 0.5400, logit_full 0.5405, logit_signals 0.5409.

**Games without a price (published = rating model)** -- 3683 historical games, seasons 2021..2025; source: walk-forward ncaaf rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| logit_signals | 0.5570 | 0.1894 | 0.683 | 0.418 | 0.038 | 0.91 | 0.5428 |
| raw | 0.5572 | 0.1891 | 0.683 | 0.418 | 0.030 | 1.25 | 0.5478 |
| logit_full | 0.5584 | 0.1900 | 0.681 | 0.414 | 0.031 | 0.89 | 0.5404 |
| hybrid | 0.5604 | 0.1909 | 0.675 | 0.399 | 0.021 | 0.91 | 0.5483 |
| family_logit | 0.5604 | 0.1908 | 0.675 | 0.401 | 0.020 | 0.92 | 0.5482 |
| logit_matchup | 0.5604 | 0.1904 | 0.678 | 0.412 | 0.029 | 1.02 | 0.5451 |
| logit_conf | 0.5616 | 0.1905 | 0.682 | 0.418 | 0.044 | 1.17 | 0.5463 |
| platt | 0.5621 | 0.1909 | 0.679 | 0.415 | 0.045 | 1.33 | 0.5460 |
| logit_conf_ctx | 0.5660 | 0.1927 | 0.672 | 0.410 | 0.050 | 1.03 | 0.5471 |
| bucket | 0.5661 | 0.1921 | 0.669 | 0.408 | 0.041 | 1.10 | 0.5498 |
| hgb_full | 0.5762 | 0.1962 | 0.658 | 0.404 | 0.041 | 0.69 | 0.5536 |

Chosen on validation periods: meta = **logit_signals**, strongest baseline = **raw**. Meta gain in log loss over all 4 test periods: +0.0002 (95% CI -0.0042 to +0.0045), periods won 2/4, holdout (2025) gain +0.0050 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 72.7% | 72.7% | +0.1 pts (-0.9, +1.2) | 14.7% | 42.3% |
| 20% | 80% | 75.1% | 74.8% | +0.3 pts (-0.9, +1.4) | 31.0% | 44.7% |
| 30% | 70% | 77.5% | 77.4% | -0.0 pts (-1.4, +1.3) | 45.4% | 43.7% |
| 50% | 50% | 82.2% | 83.0% | +0.7 pts (-0.9, +2.2) | 69.2% | 39.9% |

Validated filter (PASS = Very Low + Low risk): 42% of picks pass, accuracy 84.2% vs 71.2% for all picks (gain CI +9.0 to +17.3 pts; holdout 83.5% vs 72.9%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 656 | 90.2% (87.7%-92.3%) | 209 | 89.5% |
| Low Risk | 606 | 77.7% (74.2%-80.9%) | 160 | 75.6% |
| Moderate Risk | 614 | 69.1% (65.3%-72.6%) | 168 | 65.5% |
| High Risk | 569 | 59.1% (55.0%-63.0%) | 123 | 65.9% |
| Very High Risk | 550 | 56.0% (51.8%-60.1%) | 103 | 55.3% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1497 | 50.6% / 44.5%  | 631 | 70.5% / 61.0% |
| 3 | 998 | 37.2% / 29.7%  | 420 | 60.0% / 47.6% |
| 5 | 599 | 20.0% / 13.4%  | 252 | 42.9% / 29.1% |
| 10 | 299 | 3.7% / 1.9%  | 126 | 16.7% / 8.6% |

Same-day error correlation (0 = independent): 0.0133.
Where a price later existed (1699 games), the market's probability detected this model's errors with AUROC 0.741 vs 0.671 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_signals 0.5570, logit_full 0.5584, logit_matchup 0.5604, logit_conf 0.5616, logit_conf_ctx 0.5660.

### NCAA Basketball

*Prospective 2026-27 (frozen pre-kickoff picks):* 514 scored games, accuracy 73.3% (with a market price 71.8% on 412; model only 79.4% on 102).

**Games with a market price (published = de-vigged market)** -- 4519 historical games, seasons 2025-26..2025-26; source: ESPN closing moneyline (opening for movement).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| platt | 0.5581 | 0.1908 | 0.693 | 0.443 | 0.018 | 1.03 | 0.5789 |
| raw | 0.5585 | 0.1907 | 0.693 | 0.440 | 0.012 | 1.16 | 0.5799 |
| logit_conf | 0.5589 | 0.1910 | 0.692 | 0.438 | 0.017 | 1.03 | 0.5791 |
| bucket | 0.5597 | 0.1913 | 0.692 | 0.439 | 0.022 | 1.12 | 0.5800 |
| logit_matchup | 0.5609 | 0.1920 | 0.687 | 0.430 | 0.019 | 0.99 | 0.5803 |
| logit_conf_dis | 0.5613 | 0.1920 | 0.686 | 0.437 | 0.015 | 0.97 | 0.5804 |
| logit_signals | 0.5622 | 0.1924 | 0.684 | 0.430 | 0.014 | 0.97 | 0.5802 |
| logit_conf_ctx | 0.5678 | 0.1948 | 0.679 | 0.421 | 0.029 | 0.92 | 0.5830 |
| family_logit | 0.5687 | 0.1954 | 0.671 | 0.407 | 0.024 | 0.90 | 0.5861 |
| hybrid | 0.5698 | 0.1961 | 0.671 | 0.406 | 0.027 | 0.84 | 0.5862 |
| logit_full | 0.5762 | 0.1986 | 0.668 | 0.404 | 0.034 | 0.80 | 0.5852 |
| hgb_full | 0.5778 | 0.1984 | 0.663 | 0.413 | 0.039 | 0.73 | 0.5866 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **platt**. Meta gain in log loss over all 4 test periods: -0.0007 (95% CI -0.0018 to +0.0003), periods won 0/4, holdout (block5) gain -0.0003 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 71.6% | 71.8% | -0.0 pts (-0.8, +0.7) | 15.4% | 46.6% |
| 20% | 80% | 74.3% | 74.2% | -0.2 pts (-1.2, +0.8) | 31.9% | 48.2% |
| 30% | 70% | 76.7% | 76.6% | -0.2 pts (-1.1, +0.7) | 46.0% | 46.3% |
| 50% | 50% | 81.7% | 81.6% | +0.1 pts (-1.0, +1.3) | 69.7% | 42.1% |

Validated filter (PASS = Very Low + Low risk): 37% of picks pass, accuracy 85.2% vs 69.8% for all picks (gain CI +10.7 to +20.8 pts; holdout 85.8% vs 67.5%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 705 | 92.5% (90.3%-94.2%) | 142 | 93.7% |
| Low Risk | 736 | 78.3% (75.1%-81.1%) | 167 | 79.0% |
| Moderate Risk | 768 | 70.2% (66.9%-73.3%) | 214 | 70.6% |
| High Risk | 809 | 59.8% (56.4%-63.2%) | 234 | 56.8% |
| Very High Risk | 825 | 52.1% (48.7%-55.5%) | 256 | 52.7% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1921 | 48.7% / 50.6%  | 720 | 72.5% / 74.5% |
| 3 | 1281 | 34.7% / 36.2%  | 480 | 61.5% / 64.3% |
| 5 | 768 | 18.8% / 18.6%  | 288 | 45.5% / 48.0% |
| 10 | 384 | 3.9% / 3.7%  | 144 | 20.8% / 23.3% |

Same-day error correlation (0 = independent): -0.0015.

Strategies on identical dates at the recorded price (3843 priced picks; bookmaker margin included):

| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |
|---|---|---|---|---|---|---|---|---|
| all picks | 3843 | 69.8% | 0 | 1.42 | -0.043 (-0.062, -0.024) | 48.7% / -0.09 | 34.7% / -0.12 | 18.8% / -0.08 |
| highest probability (same coverage) | 1441 | 85.1% | 948 | 1.15 | -0.028 (-0.050, -0.008) | 72.9% / -0.05 | 62.1% / -0.08 | 45.5% / -0.14 |
| risk filter: pass only | 1441 | 85.2% | 949 | 1.15 | -0.027 (-0.050, -0.005) | 72.5% / -0.06 | 61.5% / -0.09 | 45.5% / -0.13 |
| best meta-model (logit_conf, same coverage) | 1441 | 85.1% | 947 | 1.15 | -0.029 (-0.050, -0.007) | 72.2% / -0.06 | 60.8% / -0.10 | 42.7% / -0.18 |
| positive expected value (deployed probability x price) | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

Feature-family ablation (log loss, lower is better): logit_conf 0.5589, logit_matchup 0.5609, logit_conf_dis 0.5613, logit_signals 0.5622, logit_conf_ctx 0.5678, logit_full 0.5762.

**Games without a price (published = rating model)** -- 27492 historical games, seasons 2021-22..2025-26; source: walk-forward ncaab rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| logit_full | 0.5426 | 0.1836 | 0.701 | 0.441 | 0.011 | 1.05 | 0.5396 |
| hybrid | 0.5428 | 0.1836 | 0.701 | 0.442 | 0.009 | 1.07 | 0.5399 |
| family_logit | 0.5429 | 0.1836 | 0.701 | 0.442 | 0.011 | 1.09 | 0.5400 |
| logit_signals | 0.5431 | 0.1836 | 0.701 | 0.441 | 0.012 | 1.07 | 0.5405 |
| hgb_full | 0.5438 | 0.1840 | 0.699 | 0.435 | 0.008 | 1.10 | 0.5397 |
| logit_matchup | 0.5438 | 0.1840 | 0.699 | 0.439 | 0.010 | 1.09 | 0.5414 |
| platt | 0.5475 | 0.1855 | 0.691 | 0.431 | 0.008 | 1.13 | 0.5453 |
| logit_conf | 0.5476 | 0.1854 | 0.691 | 0.425 | 0.008 | 1.08 | 0.5453 |
| logit_conf_ctx | 0.5480 | 0.1856 | 0.690 | 0.423 | 0.009 | 1.06 | 0.5453 |
| raw | 0.5481 | 0.1856 | 0.691 | 0.427 | 0.014 | 1.15 | 0.5459 |
| bucket | 0.5496 | 0.1860 | 0.687 | 0.415 | 0.007 | 1.07 | 0.5473 |

Chosen on validation periods: meta = **logit_full**, strongest baseline = **platt**. Meta gain in log loss over all 4 test periods: +0.0049 (95% CI +0.0033 to +0.0065), periods won 4/4, holdout (2025-26) gain +0.0057 -> **validated**. Deployed policy: **logit_full**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 73.9% | 73.6% | +0.2 pts (-0.2, +0.7) | 17.4% | 49.6% |
| 20% | 80% | 76.3% | 75.9% | +0.4 pts (-0.1, +0.9) | 33.4% | 47.6% |
| 30% | 70% | 78.6% | 78.3% | +0.4 pts (-0.3, +1.0) | 47.4% | 45.0% |
| 50% | 50% | 83.7% | 82.9% | +0.8 pts (-0.2, +1.8) | 71.4% | 40.7% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 86.0% vs 71.5% for all picks (gain CI +12.4 to +16.6 pts; holdout 86.0% vs 71.1%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 4657 | 92.2% (91.4%-93.0%) | 1313 | 92.7% |
| Low Risk | 4387 | 79.4% (78.1%-80.5%) | 1043 | 77.7% |
| Moderate Risk | 4441 | 71.4% (70.1%-72.7%) | 1097 | 70.9% |
| High Risk | 4487 | 61.0% (59.5%-62.4%) | 1143 | 59.1% |
| Very High Risk | 4367 | 52.5% (51.0%-54.0%) | 1022 | 50.3% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 11169 | 51.4% / 51.7%  | 4522 | 74.1% / 73.7% |
| 3 | 7446 | 37.1% / 37.3%  | 3014 | 63.9% / 63.3% |
| 5 | 4467 | 19.3% / 19.5%  | 1808 | 47.9% / 46.7% |
| 10 | 2233 | 3.4% / 3.9%  | 904 | 23.6% / 21.9% |

Same-day error correlation (0 = independent): 0.0055.
Where a price later existed (4519 games), the market's probability detected this model's errors with AUROC 0.719 vs 0.682 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_full 0.5426, logit_signals 0.5431, logit_matchup 0.5438, logit_conf 0.5476, logit_conf_ctx 0.5480.

## Answers to the fifteen questions

1. **Verified accuracy:** see the summary table (walk-forward) and each league's prospective line.
2. **Calibration:** see ECE and calibration slope per candidate; the market-priced picks are well calibrated in every league with enough data; slopes of the raw published probability range 0.73-1.50, mostly 0.9-1.2.
3. **What it gets wrong most:** picks with low published probability -- close games, and in soccer any game where the favourite is below about 50% (draws are the largest single source of misses). See the risk-level tables.
4. **Features with incremental value:** only for NCAA basketball games without a price -- Elo disagreement, efficiency gap and the underdog's three-point profile. Everywhere else the published probability already carries what the features contain.
5. **Promising features that failed:** line movement, bookmaker dispersion, model-vs-market disagreement, NFL/NCAAF EPA, explosiveness, pass-rush and turnover-luck mismatches, QB changes, soccer xG profiles, season stage, rest and back-to-backs, nonlinear interactions (gradient boosting); pooling across a sport family helped point estimates but never passed.
6. **Beats simple probability filtering?** In log loss, only for NCAA basketball without a price; its retained-accuracy gain over the highest-probability filter is small and not individually significant.
7. **Beats a no-vig market baseline?** For priced games the baseline *is* the market and the meta-model does not beat it. For model-only games, the market's probability (where a price later existed) flagged the model's errors better than the model's own probability in all nine leagues with data (AUROC 0.64-0.74 vs 0.60-0.68): waiting for a price is the most effective error filter found.
8. **Best architecture:** NCAA basketball without a price: independent-league logistic regression on all features (architecture A). Elsewhere the recalibrated published probability (Platt, or decile buckets for UCL).
9. **Appropriate coverage:** the PASS filter keeps 29-48% of picks (about 40% in most leagues); the selective tables show the trade-off at 10-50% rejection.
10-11. **Errors identified and the cost:** see 'Error capture' and 'Rejection precision' per league -- rejecting the riskiest 20% screens out 24-40% of the wrong picks; in soccer 55-64% of the rejected picks were wrong, in the US sports only 41-53%, so about half of what is rejected there was in fact correct.
12-13. **Statistically reliable / stable across seasons?** The filter's gain is (CI excludes zero in most leagues); the meta-model's is not.
14. **Largest data gaps:** injuries and lineups (every league), line movement and bookmaker dispersion for live games, only one season of NBA/NCAAB historical prices, UCL's short pre-kickoff record.
15. **Ready for deployment?** The NCAA basketball model-only meta-model: yes (deployed, prospective tracking started). Other meta-models: no. The calibrated-probability filter: yes where marked validated; elsewhere the site shows MODEL NOT VALIDATED.
16. **Do filters make betting profitable?** No strategy tested showed a reliably positive return after the bookmaker margin; sometimes the right number of eligible picks is zero.

## Data sources

| Provider | Leagues | Used for | History | Cost | Limitation |
|---|---|---|---|---|---|
| football-data.co.uk | domestic soccer | results, pre-match + closing odds | 2014-15+ | free | publishes results 2-3 days late (ESPN fills the gap) |
| ESPN site API | all | fixtures, results, some closing odds | NBA/NCAAB odds 2025-26 only | free, unofficial | no injuries in this pipeline |
| The Odds API | all | live odds, historical UCL/NCAAF snapshots | snapshots | free tier 500 credits/month | college lists ~1 day ahead |
| nflverse | NFL | results, lines, EPA, weather | 1999+ | free | weather only after the game |
| CollegeFootballData | NCAAF | preseason priors (tested, not adopted) | 2001+ | free key | -- |
| PitchAPI | soccer | xG history | 2021-22+ | already authorised | -- |
| PropLine | NBA/NCAAB/NCAAF | extra prices (test pending, needs 200 games) | none | free 1,000 req/day | no history |
| ESPN game summaries | NBA, NCAAB | shooting, turnover, rebound and pace profiles (collect_espn_shooting_profiles.py) | 2021-22+ | free, unofficial | team totals only, no lineups |
| nflverse play-by-play | NFL | EPA, explosive plays, sacks, turnovers, starting QB (collect_football_matchup_profiles.py) | 2021+ | free | starter known only after kickoff, so only earlier changes are used |
| CollegeFootballData advanced game stats + passing | NCAAF | EPA (PPA), success rate, explosiveness, starting QB | 2021+ | free tier (about 180 calls used for the backfill, about 35 a week after) | FBS teams only |
| Official injury reports, nba_api, hoopR, StatsBomb open data | various | **not integrated** | -- | free | not evaluated in this run; injuries are the most likely source of real lift and are the recommended next step |

## Operations

* `python -m src.meta.live` runs after every daily update and near-kickoff refresh; it never alters a primary prediction and a failure is only a warning.
* Every assessment within 7 days of kickoff is appended to `data/outputs/meta/<league>_meta_prospective_log.csv` (append-only; a row is added only when the assessment changes). The last row logged before kickoff is scored against the real result and shown as the prospective record.
* `python -m src.meta.evaluate` re-runs the whole walk-forward study every Sunday. A new meta-model can only be deployed by passing the same bar; each artifact is versioned by content hash and kept in `model_registry/meta/history/`. Roll back by copying a history file over `model_registry/meta/<league>_<regime>.pkl`.

## Limitations

* NFL is validated on 2006-2025 (5,199 games; src/data_collection/collect_nfl_extended_history.py) with the same Elo walk-forward code as the live model, which itself still trains on 2021+. With 2021-2025 alone (815 test games) the NFL filter could not be validated either way; with 18 test seasons it is. NFL matchup and QB features exist only from 2021 (play-by-play), so earlier seasons carry them as missing.
* Historical model-only soccer probabilities omit the live isotonic calibration step (it cannot be reproduced point-in-time).
* UCL market-regime history pools market with Dixon-Coles at 0.9/0.1, while the live model side is a Dixon-Coles + xG pool.
* Historical 'pre-match' prices are snapshots of varying timing (football-data pre-match, ESPN/nflverse closing); live prices are refreshed up to 25-45 minutes before kickoff.
* Live line movement is measured from the first price this system saw (stored from 2026-12-03), while history uses the pre-match or opening price; the windows differ.
* Historical prices are closing or last pre-match prices; prices available earlier are usually worse, so returns shown are if anything optimistic.
* Few test periods in some regimes (UCL 1-2, NCAAF market 2, NBA/NCAAB market 4 blocks of one season), so CIs are wide.
