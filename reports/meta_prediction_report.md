# Meta-prediction engine: research report

Generated 2026-12-03T21:00:34+00:00 by `python -m src.meta.report` from `data/outputs/meta/`. Historical figures are walk-forward backtests (every prediction made only from earlier games); prospective figures are this season's frozen pre-kickoff picks.

## Bottom line

* **No league's meta-model beat the simple alternative.** In every league and regime, a second-stage model (logistic regression on confidence, model-vs-market disagreement and schedule features, gradient boosting, and pooled sport-family and hybrid versions) failed the bar against just using the published probability (raw or recalibrated): a date-clustered bootstrap 95% CI on the log-loss gain excluding zero, a majority of test periods won, and a gain on the untouched holdout.
* What does work, and is deployed, is a **calibrated-probability filter**: the published probability, recalibrated walk-forward, split into five risk levels using thresholds learned on validation seasons. Picks in the Very Low / Low levels win clearly more often than average, and this is validated for most leagues (see the summary table). It is a statistical assessment, not a guarantee.
* Where a market price exists the published pick already **is** the market's pick (blend weight 1.0; UCL 0.9), so a meta-model would have to beat the bookmakers' own probabilities at spotting their own mistakes. None did.
* The '70-80% accuracy' figure holds only for the NCAA sports. Verified walk-forward accuracy of the published pick is about 52-55% in domestic soccer (three outcomes; draws are over half of all misses), about 62% in the Champions League, 64-69% in the NFL, 66% for NBA rating-model picks and 74% for market-priced NBA picks (one season), and 70-72% in NCAA football and basketball.

## League summary

Original accuracy = every published pick in the walk-forward test periods; Filtered = only picks the deployed filter passes; Coverage = share passed; Error capture = share of all wrong picks the filter screens out.

| League | Regime | Original Accuracy | Filtered Accuracy | Coverage | Error Capture | Best Model | Test Sample | Validation Status |
|---|---|---|---|---|---|---|---|---|
| Premier League | market | 54.7% | 67.6% | 39% | 72.0% | platt (best meta: logit_conf) | 2280 | Meta-model NOT validated; calibrated-probability filter validated |
| Premier League | model | 54.1% | 68.0% | 36% | 74.7% | platt (best meta: hybrid) | 1136 | Meta-model NOT validated; calibrated-probability filter validated |
| La Liga | market | 54.1% | 68.1% | 40% | 72.4% | platt (best meta: hybrid) | 2280 | Meta-model NOT validated; calibrated-probability filter validated |
| La Liga | model | 53.0% | 69.2% | 40% | 73.8% | platt (best meta: logit_conf_ctx) | 1137 | Meta-model NOT validated; calibrated-probability filter validated |
| Serie A | market | 53.8% | 68.0% | 40% | 72.5% | platt (best meta: family_logit) | 2279 | Meta-model NOT validated; calibrated-probability filter validated |
| Serie A | model | 52.9% | 63.1% | 41% | 67.7% | platt (best meta: family_logit) | 1136 | Meta-model NOT validated; calibrated-probability filter validated |
| Bundesliga | market | 52.8% | 68.3% | 39% | 73.6% | platt (best meta: family_logit) | 1836 | Meta-model NOT validated; calibrated-probability filter validated |
| Bundesliga | model | 52.4% | 65.9% | 37% | 73.6% | platt (best meta: hybrid) | 913 | Meta-model NOT validated; calibrated-probability filter validated |
| Ligue 1 | market | 52.7% | 64.6% | 40% | 70.0% | platt (best meta: family_logit) | 1678 | Meta-model NOT validated; calibrated-probability filter validated |
| Ligue 1 | model | 52.2% | 61.5% | 41% | 66.7% | platt (best meta: family_logit) | 916 | Meta-model NOT validated; calibrated-probability filter validated |
| Champions League | market | 62.4% | 80.5% | 29% | 84.8% | bucket (best meta: logit_conf) | 279 | Meta-model NOT validated; calibrated-probability filter validated |
| Champions League | model | 62.3% | 76.0% | 36% | 76.9% | bucket (best meta: hybrid) | 138 | Meta-model NOT validated; calibrated-probability filter NOT validated |
| NFL | market | 68.5% | 75.2% | 44% | 65.8% | platt (best meta: logit_conf_ctx) | 815 | Meta-model NOT validated; calibrated-probability filter NOT validated |
| NFL | model | 64.3% | 70.9% | 42% | 65.6% | platt (best meta: hgb_full) | 815 | Meta-model NOT validated; calibrated-probability filter NOT validated |
| NBA | market | 73.6% | 86.4% | 48% | 75.5% | platt (best meta: family_logit) | 617 | Meta-model NOT validated; calibrated-probability filter validated |
| NBA | model | 65.7% | 76.9% | 42% | 72.1% | platt (best meta: hybrid) | 4921 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Football | market | 71.7% | 88.3% | 36% | 84.9% | platt (best meta: family_logit) | 1125 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Football | model | 71.2% | 84.2% | 42% | 77.0% | platt (best meta: logit_conf) | 2995 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Basketball | market | 69.8% | 85.2% | 37% | 81.7% | platt (best meta: logit_conf) | 3843 | Meta-model NOT validated; calibrated-probability filter validated |
| NCAA Basketball | model | 71.5% | 85.4% | 41% | 79.0% | platt (best meta: logit_conf) | 22339 | Meta-model NOT validated; calibrated-probability filter validated |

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
| Opening price / line movement | historical only (no live opening snapshot) | historical only | historical only (ESPN open/close) | none |
| Cross-bookmaker dispersion | historical only (Max vs Avg) | none | none | NCAAF book count only |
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

*Prospective 2026-27 (frozen pre-kickoff picks):* 129 scored games, accuracy 49.6% (with a market price 49.6% on 129; model only n/a on 0).

**Games with a market price (published = de-vigged market)** -- 2660 historical games, seasons 2019-20..2025-26; source: football-data.co.uk pre-match average odds.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6562 | 0.2325 | 0.637 | 0.549 | 0.023 | 0.96 | 0.6700 |
| platt | 0.6569 | 0.2328 | 0.636 | 0.551 | 0.036 | 0.95 | 0.6715 |
| logit_conf | 0.6584 | 0.2335 | 0.635 | 0.549 | 0.033 | 0.92 | 0.6729 |
| hybrid | 0.6589 | 0.2337 | 0.634 | 0.547 | 0.025 | 0.93 | 0.6735 |
| family_logit | 0.6590 | 0.2338 | 0.634 | 0.548 | 0.020 | 0.88 | 0.6737 |
| logit_conf_ctx | 0.6590 | 0.2338 | 0.634 | 0.547 | 0.035 | 0.91 | 0.6762 |
| logit_conf_dis | 0.6603 | 0.2343 | 0.633 | 0.548 | 0.032 | 0.87 | 0.6724 |
| logit_full | 0.6609 | 0.2346 | 0.632 | 0.546 | 0.032 | 0.86 | 0.6758 |
| bucket | 0.6621 | 0.2350 | 0.630 | 0.544 | 0.023 | 0.90 | 0.6747 |
| hgb_full | 0.6776 | 0.2419 | 0.615 | 0.538 | 0.058 | 0.59 | 0.6784 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **raw**. Meta gain in log loss over all 6 test periods: -0.0022 (95% CI -0.0040 to -0.0004), periods won 0/6, holdout (2025-26) gain -0.0029 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 55.8% | 55.7% | +0.3 pts (-0.6, +1.2) | 12.2% | 55.3% |
| 20% | 80% | 57.2% | 57.6% | -0.3 pts (-1.1, +0.5) | 24.4% | 55.3% |
| 30% | 70% | 59.9% | 59.8% | +0.2 pts (-0.6, +1.0) | 38.0% | 57.5% |
| 50% | 50% | 65.4% | 65.7% | -0.1 pts (-1.0, +0.9) | 61.8% | 56.0% |

Validated filter (PASS = Very Low + Low risk): 39% of picks pass, accuracy 67.6% vs 54.7% for all picks (gain CI +9.2 to +16.5 pts; holdout 62.4% vs 49.5%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 428 | 73.8% (69.5%-77.8%) | 48 | 70.8% |
| Low Risk | 465 | 61.9% (57.4%-66.2%) | 85 | 57.6% |
| Moderate Risk | 485 | 54.4% (50.0%-58.8%) | 105 | 45.7% |
| High Risk | 466 | 38.6% (34.3%-43.1%) | 86 | 37.2% |
| Very High Risk | 436 | 45.6% (41.0%-50.3%) | 56 | 44.6% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1140 | 29.7% / 29.2%  | 446 | 45.5% / 45.7% |
| 3 | 760 | 16.4% / 15.7%  | 297 | 33.3% / 31.0% |
| 5 | 456 | 5.3% / 4.5%  | 178 | 14.0% / 14.1% |
| 10 | 228 | 0.0% / 0.2%  | 89 | 1.1% / 2.0% |

Same-day error correlation (0 = independent): 0.0027.
Feature-family ablation (log loss, lower is better): logit_conf 0.6584, logit_conf_ctx 0.6590, logit_conf_dis 0.6603, logit_full 0.6609.

**Games without a price (published = rating model)** -- 1513 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6588 | 0.2338 | 0.632 | 0.540 | 0.028 | 1.05 | 0.6828 |
| platt | 0.6597 | 0.2342 | 0.630 | 0.538 | 0.030 | 0.94 | 0.6844 |
| family_logit | 0.6617 | 0.2352 | 0.625 | 0.543 | 0.022 | 0.93 | 0.6846 |
| hybrid | 0.6618 | 0.2352 | 0.625 | 0.546 | 0.026 | 0.88 | 0.6848 |
| bucket | 0.6623 | 0.2351 | 0.629 | 0.564 | 0.017 | 1.02 | 0.6874 |
| logit_conf | 0.6628 | 0.2356 | 0.627 | 0.543 | 0.033 | 0.88 | 0.6868 |
| logit_conf_ctx | 0.6650 | 0.2366 | 0.622 | 0.540 | 0.024 | 0.84 | 0.6885 |
| logit_full | 0.6650 | 0.2366 | 0.622 | 0.540 | 0.024 | 0.84 | 0.6885 |
| hgb_full | 0.6765 | 0.2410 | 0.622 | 0.551 | 0.044 | 0.60 | 0.6935 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0029 (95% CI -0.0060 to +0.0001), periods won 0/3, holdout (2025-26) gain -0.0020 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 54.9% | 54.7% | +0.5 pts (-0.4, +1.4) | 11.5% | 52.6% |
| 20% | 80% | 56.3% | 56.5% | -0.3 pts (-1.4, +0.8) | 23.8% | 54.6% |
| 30% | 70% | 58.9% | 59.0% | -0.8 pts (-2.1, +0.5) | 37.2% | 56.9% |
| 50% | 50% | 65.0% | 64.6% | -0.5 pts (-2.4, +1.3) | 61.8% | 56.7% |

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
Where a price later existed (1136 games), the market's probability detected this model's errors with AUROC 0.646 vs 0.632 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6628, logit_conf_ctx 0.6650, logit_full 0.6650.

### La Liga

*Prospective 2026-27 (frozen pre-kickoff picks):* 57 scored games, accuracy 59.6% (with a market price 46.4% on 28; model only 72.4% on 29).

**Games with a market price (published = de-vigged market)** -- 2660 historical games, seasons 2019-20..2025-26; source: football-data.co.uk pre-match average odds.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| hybrid | 0.6524 | 0.2305 | 0.653 | 0.585 | 0.015 | 1.06 | 0.6440 |
| family_logit | 0.6526 | 0.2306 | 0.653 | 0.585 | 0.016 | 1.11 | 0.6444 |
| platt | 0.6535 | 0.2311 | 0.650 | 0.580 | 0.015 | 1.05 | 0.6430 |
| logit_conf | 0.6549 | 0.2316 | 0.648 | 0.575 | 0.017 | 1.01 | 0.6430 |
| logit_conf_dis | 0.6554 | 0.2318 | 0.648 | 0.578 | 0.020 | 0.99 | 0.6421 |
| raw | 0.6557 | 0.2320 | 0.651 | 0.579 | 0.032 | 1.14 | 0.6475 |
| logit_conf_ctx | 0.6563 | 0.2322 | 0.645 | 0.568 | 0.022 | 0.98 | 0.6440 |
| logit_full | 0.6565 | 0.2323 | 0.646 | 0.571 | 0.016 | 0.96 | 0.6429 |
| bucket | 0.6577 | 0.2329 | 0.639 | 0.566 | 0.016 | 1.05 | 0.6459 |
| hgb_full | 0.6715 | 0.2388 | 0.624 | 0.549 | 0.038 | 0.66 | 0.6424 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **platt**. Meta gain in log loss over all 6 test periods: +0.0011 (95% CI -0.0006 to +0.0027), periods won 4/6, holdout (2025-26) gain -0.0010 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 55.8% | 56.3% | -0.2 pts (-0.9, +0.4) | 13.5% | 61.8% |
| 20% | 80% | 57.9% | 57.8% | +0.5 pts (-0.3, +1.3) | 26.6% | 61.2% |
| 30% | 70% | 60.1% | 60.2% | -0.1 pts (-1.1, +0.9) | 39.2% | 59.9% |
| 50% | 50% | 64.7% | 64.6% | +0.4 pts (-0.8, +1.7) | 61.6% | 56.6% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 68.1% vs 54.1% for all picks (gain CI +10.2 to +17.8 pts; holdout 70.5% vs 54.5%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 457 | 76.1% (72.0%-79.8%) | 77 | 79.2% |
| Low Risk | 449 | 59.9% (55.3%-64.3%) | 69 | 60.9% |
| Moderate Risk | 447 | 50.1% (45.5%-54.7%) | 67 | 43.3% |
| High Risk | 473 | 45.7% (41.2%-50.2%) | 93 | 48.4% |
| Very High Risk | 454 | 38.8% (34.4%-43.3%) | 74 | 40.5% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1140 | 28.5% / 27.6%  | 453 | 45.7% / 43.5% |
| 3 | 760 | 15.1% / 14.4%  | 302 | 29.8% / 28.6% |
| 5 | 456 | 2.0% / 4.0%  | 181 | 13.3% / 12.4% |
| 10 | 228 | 0.0% / 0.2%  | 90 | 0.0% / 1.5% |

Same-day error correlation (0 = independent): -0.0054.
Feature-family ablation (log loss, lower is better): logit_conf 0.6549, logit_conf_dis 0.6554, logit_conf_ctx 0.6563, logit_full 0.6565.

**Games without a price (published = rating model)** -- 1514 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| platt | 0.6438 | 0.2267 | 0.670 | 0.610 | 0.028 | 1.34 | 0.6397 |
| raw | 0.6453 | 0.2271 | 0.674 | 0.614 | 0.040 | 1.50 | 0.6436 |
| logit_conf | 0.6461 | 0.2279 | 0.663 | 0.589 | 0.034 | 1.27 | 0.6435 |
| family_logit | 0.6463 | 0.2279 | 0.663 | 0.594 | 0.031 | 1.33 | 0.6434 |
| logit_conf_ctx | 0.6463 | 0.2280 | 0.662 | 0.584 | 0.039 | 1.22 | 0.6487 |
| logit_full | 0.6463 | 0.2280 | 0.662 | 0.584 | 0.039 | 1.22 | 0.6487 |
| hybrid | 0.6469 | 0.2282 | 0.662 | 0.596 | 0.027 | 1.29 | 0.6416 |
| bucket | 0.6529 | 0.2310 | 0.651 | 0.582 | 0.027 | 1.35 | 0.6458 |
| hgb_full | 0.6578 | 0.2337 | 0.639 | 0.573 | 0.044 | 0.83 | 0.6558 |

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
Where a price later existed (1137 games), the market's probability detected this model's errors with AUROC 0.689 vs 0.674 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6461, logit_conf_ctx 0.6463, logit_full 0.6463.

### Serie A

*Prospective 2026-27 (frozen pre-kickoff picks):* 90 scored games, accuracy 60.0% (with a market price 56.1% on 57; model only 66.7% on 33).

**Games with a market price (published = de-vigged market)** -- 2659 historical games, seasons 2019-20..2025-26; source: football-data.co.uk pre-match average odds.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| family_logit | 0.6520 | 0.2301 | 0.659 | 0.594 | 0.015 | 1.10 | 0.6646 |
| logit_conf | 0.6522 | 0.2302 | 0.657 | 0.599 | 0.018 | 1.09 | 0.6627 |
| logit_conf_dis | 0.6522 | 0.2302 | 0.657 | 0.598 | 0.017 | 1.07 | 0.6618 |
| hybrid | 0.6524 | 0.2303 | 0.657 | 0.595 | 0.015 | 1.07 | 0.6656 |
| raw | 0.6530 | 0.2306 | 0.658 | 0.601 | 0.026 | 1.15 | 0.6671 |
| platt | 0.6533 | 0.2307 | 0.655 | 0.595 | 0.017 | 1.07 | 0.6675 |
| logit_full | 0.6538 | 0.2311 | 0.653 | 0.592 | 0.014 | 1.04 | 0.6656 |
| logit_conf_ctx | 0.6539 | 0.2311 | 0.653 | 0.591 | 0.016 | 1.05 | 0.6663 |
| bucket | 0.6559 | 0.2319 | 0.650 | 0.591 | 0.016 | 1.09 | 0.6712 |
| hgb_full | 0.6751 | 0.2404 | 0.620 | 0.553 | 0.035 | 0.64 | 0.6780 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 6 test periods: +0.0009 (95% CI -0.0017 to +0.0035), periods won 4/6, holdout (2025-26) gain +0.0026 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 56.1% | 56.2% | -0.0 pts (-0.8, +0.6) | 14.4% | 66.7% |
| 20% | 80% | 58.1% | 58.5% | -0.1 pts (-0.9, +0.8) | 27.5% | 63.6% |
| 30% | 70% | 60.3% | 60.6% | -0.6 pts (-1.6, +0.3) | 39.8% | 61.3% |
| 50% | 50% | 65.9% | 65.7% | +0.2 pts (-1.0, +1.4) | 63.2% | 58.3% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 68.0% vs 53.8% for all picks (gain CI +10.3 to +18.2 pts; holdout 65.5% vs 54.2%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 458 | 73.6% (69.4%-77.4%) | 78 | 70.5% |
| Low Risk | 447 | 62.2% (57.6%-66.6%) | 67 | 59.7% |
| Moderate Risk | 438 | 52.5% (47.8%-57.1%) | 59 | 50.8% |
| High Risk | 440 | 45.0% (40.4%-49.7%) | 60 | 56.7% |
| Very High Risk | 496 | 36.9% (32.8%-41.2%) | 116 | 40.5% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 1139 | 28.4% / 29.9%  | 452 | 46.7% / 45.8% |
| 3 | 759 | 14.6% / 16.4%  | 301 | 31.6% / 31.1% |
| 5 | 455 | 4.4% / 4.9%  | 181 | 14.4% / 14.2% |
| 10 | 227 | 0.0% / 0.2%  | 90 | 2.2% / 2.0% |

Same-day error correlation (0 = independent): -0.0172.
Feature-family ablation (log loss, lower is better): logit_conf 0.6522, logit_conf_dis 0.6522, logit_full 0.6538, logit_conf_ctx 0.6539.

**Games without a price (published = rating model)** -- 1513 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| platt | 0.6672 | 0.2372 | 0.632 | 0.601 | 0.038 | 1.08 | 0.6739 |
| raw | 0.6674 | 0.2373 | 0.633 | 0.604 | 0.041 | 1.04 | 0.6749 |
| family_logit | 0.6676 | 0.2374 | 0.629 | 0.592 | 0.027 | 0.96 | 0.6741 |
| hybrid | 0.6678 | 0.2375 | 0.629 | 0.591 | 0.023 | 1.03 | 0.6737 |
| logit_conf | 0.6687 | 0.2379 | 0.626 | 0.586 | 0.017 | 1.01 | 0.6734 |
| logit_conf_ctx | 0.6692 | 0.2382 | 0.622 | 0.573 | 0.029 | 0.97 | 0.6771 |
| logit_full | 0.6692 | 0.2382 | 0.622 | 0.573 | 0.029 | 0.97 | 0.6771 |
| bucket | 0.6721 | 0.2397 | 0.605 | 0.556 | 0.022 | 0.96 | 0.6760 |
| hgb_full | 0.6866 | 0.2460 | 0.594 | 0.559 | 0.057 | 0.53 | 0.6905 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0002 (95% CI -0.0025 to +0.0020), periods won 2/3, holdout (2025-26) gain +0.0008 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 55.8% | 55.4% | -0.5 pts (-1.3, +0.3) | 15.5% | 72.8% |
| 20% | 80% | 57.2% | 57.4% | -0.3 pts (-1.5, +0.8) | 27.3% | 64.3% |
| 30% | 70% | 58.7% | 59.4% | -0.6 pts (-2.0, +0.8) | 38.7% | 60.7% |
| 50% | 50% | 62.0% | 61.8% | -0.4 pts (-1.9, +1.2) | 59.6% | 56.2% |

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
Where a price later existed (1136 games), the market's probability detected this model's errors with AUROC 0.666 vs 0.633 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6687, logit_conf_ctx 0.6692, logit_full 0.6692.

### Bundesliga

*Prospective 2026-27 (frozen pre-kickoff picks):* 71 scored games, accuracy 50.7% (with a market price 56.2% on 32; model only 46.2% on 39).

**Games with a market price (published = de-vigged market)** -- 2142 historical games, seasons 2019-20..2025-26; source: football-data.co.uk pre-match average odds.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6519 | 0.2301 | 0.657 | 0.595 | 0.013 | 1.07 | 0.6424 |
| platt | 0.6524 | 0.2304 | 0.656 | 0.590 | 0.019 | 1.02 | 0.6439 |
| family_logit | 0.6532 | 0.2308 | 0.655 | 0.592 | 0.017 | 1.01 | 0.6424 |
| hybrid | 0.6535 | 0.2309 | 0.655 | 0.590 | 0.020 | 0.97 | 0.6428 |
| bucket | 0.6554 | 0.2318 | 0.647 | 0.575 | 0.022 | 1.02 | 0.6450 |
| logit_conf | 0.6565 | 0.2323 | 0.647 | 0.584 | 0.017 | 0.94 | 0.6442 |
| logit_conf_dis | 0.6578 | 0.2328 | 0.648 | 0.583 | 0.024 | 0.90 | 0.6447 |
| logit_conf_ctx | 0.6582 | 0.2331 | 0.646 | 0.588 | 0.018 | 0.90 | 0.6461 |
| logit_full | 0.6593 | 0.2335 | 0.646 | 0.587 | 0.021 | 0.87 | 0.6464 |
| hgb_full | 0.6806 | 0.2421 | 0.626 | 0.576 | 0.062 | 0.56 | 0.6592 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 6 test periods: -0.0014 (95% CI -0.0043 to +0.0017), periods won 2/6, holdout (2025-26) gain -0.0001 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 54.9% | 54.8% | -0.1 pts (-0.9, +0.8) | 14.0% | 65.8% |
| 20% | 80% | 56.8% | 57.0% | -0.1 pts (-1.0, +0.8) | 26.8% | 63.2% |
| 30% | 70% | 59.1% | 58.8% | +0.1 pts (-0.8, +1.0) | 39.3% | 61.7% |
| 50% | 50% | 64.2% | 64.3% | +0.1 pts (-1.1, +1.3) | 62.0% | 58.5% |

Validated filter (PASS = Very Low + Low risk): 39% of picks pass, accuracy 68.3% vs 52.8% for all picks (gain CI +11.5 to +19.6 pts; holdout 73.0% vs 54.9%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 354 | 76.6% (71.9%-80.7%) | 48 | 85.4% |
| Low Risk | 369 | 60.4% (55.4%-65.3%) | 63 | 63.5% |
| Moderate Risk | 380 | 47.6% (42.7%-52.7%) | 74 | 51.4% |
| High Risk | 377 | 43.8% (38.8%-48.8%) | 71 | 50.7% |
| Very High Risk | 356 | 36.5% (31.7%-41.6%) | 50 | 26.0% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 918 | 28.5% / 26.4%  | 361 | 46.3% / 43.2% |
| 3 | 612 | 15.2% / 13.5%  | 241 | 33.2% / 28.3% |
| 5 | 367 | 3.8% / 3.5%  | 144 | 17.4% / 12.1% |
| 10 | 183 | 0.0% / 0.1%  | 72 | 4.2% / 1.5% |

Same-day error correlation (0 = independent): 0.0402.
Feature-family ablation (log loss, lower is better): logit_conf 0.6565, logit_conf_dis 0.6578, logit_conf_ctx 0.6582, logit_full 0.6593.

**Games without a price (published = rating model)** -- 1217 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6588 | 0.2330 | 0.647 | 0.591 | 0.024 | 1.06 | 0.6582 |
| platt | 0.6598 | 0.2335 | 0.645 | 0.591 | 0.029 | 1.12 | 0.6605 |
| family_logit | 0.6605 | 0.2340 | 0.638 | 0.584 | 0.030 | 0.95 | 0.6577 |
| hybrid | 0.6606 | 0.2341 | 0.638 | 0.585 | 0.045 | 1.08 | 0.6579 |
| logit_conf | 0.6628 | 0.2350 | 0.635 | 0.587 | 0.036 | 1.05 | 0.6624 |
| logit_conf_ctx | 0.6636 | 0.2354 | 0.633 | 0.578 | 0.035 | 1.02 | 0.6636 |
| logit_full | 0.6636 | 0.2354 | 0.633 | 0.578 | 0.035 | 1.02 | 0.6636 |
| bucket | 0.6677 | 0.2375 | 0.626 | 0.571 | 0.019 | 1.15 | 0.6606 |
| hgb_full | 0.7030 | 0.2527 | 0.580 | 0.537 | 0.073 | 0.39 | 0.6722 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0017 (95% CI -0.0047 to +0.0016), periods won 2/3, holdout (2025-26) gain +0.0002 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 54.1% | 54.4% | -0.5 pts (-1.7, +0.8) | 13.3% | 63.7% |
| 20% | 80% | 56.2% | 56.2% | +0.1 pts (-1.2, +1.6) | 26.4% | 62.8% |
| 30% | 70% | 57.4% | 57.7% | -0.5 pts (-2.3, +1.5) | 37.5% | 59.5% |
| 50% | 50% | 62.4% | 62.6% | -2.0 pts (-3.9, -0.2) | 60.5% | 57.7% |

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
Where a price later existed (913 games), the market's probability detected this model's errors with AUROC 0.684 vs 0.647 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6628, logit_conf_ctx 0.6636, logit_full 0.6636.

### Ligue 1

*Prospective 2026-27 (frozen pre-kickoff picks):* 71 scored games, accuracy 60.6% (with a market price 59.7% on 62; model only 66.7% on 9).

**Games with a market price (published = de-vigged market)** -- 2337 historical games, seasons 2019-20..2025-26; source: football-data.co.uk pre-match average odds.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6604 | 0.2344 | 0.634 | 0.571 | 0.014 | 1.06 | 0.6657 |
| platt | 0.6608 | 0.2346 | 0.633 | 0.564 | 0.014 | 1.03 | 0.6654 |
| family_logit | 0.6612 | 0.2347 | 0.634 | 0.573 | 0.010 | 0.98 | 0.6646 |
| hybrid | 0.6614 | 0.2348 | 0.634 | 0.570 | 0.013 | 0.99 | 0.6645 |
| logit_conf | 0.6632 | 0.2357 | 0.631 | 0.565 | 0.017 | 0.93 | 0.6656 |
| logit_conf_dis | 0.6633 | 0.2357 | 0.631 | 0.565 | 0.017 | 0.93 | 0.6636 |
| logit_conf_ctx | 0.6642 | 0.2361 | 0.629 | 0.566 | 0.021 | 0.90 | 0.6694 |
| logit_full | 0.6646 | 0.2363 | 0.629 | 0.565 | 0.024 | 0.89 | 0.6675 |
| bucket | 0.6671 | 0.2374 | 0.616 | 0.556 | 0.034 | 0.90 | 0.6697 |
| hgb_full | 0.6862 | 0.2448 | 0.605 | 0.552 | 0.051 | 0.53 | 0.6822 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 5 test periods: -0.0007 (95% CI -0.0032 to +0.0017), periods won 3/5, holdout (2025-26) gain +0.0011 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 54.2% | 54.3% | -0.1 pts (-0.9, +0.7) | 12.7% | 60.1% |
| 20% | 80% | 55.7% | 55.7% | +0.7 pts (-0.2, +1.6) | 25.1% | 59.2% |
| 30% | 70% | 57.9% | 57.9% | +0.1 pts (-1.0, +1.2) | 37.6% | 59.2% |
| 50% | 50% | 62.8% | 62.7% | +0.1 pts (-1.2, +1.4) | 60.7% | 57.3% |

Validated filter (PASS = Very Low + Low risk): 40% of picks pass, accuracy 64.6% vs 52.7% for all picks (gain CI +7.2 to +16.3 pts; holdout 62.9% vs 54.2%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 340 | 74.1% (69.2%-78.5%) | 65 | 76.9% |
| Low Risk | 333 | 55.0% (49.6%-60.2%) | 59 | 47.5% |
| Moderate Risk | 344 | 48.8% (43.6%-54.1%) | 70 | 55.7% |
| High Risk | 324 | 44.8% (39.4%-50.2%) | 50 | 34.0% |
| Very High Risk | 337 | 40.7% (35.5%-46.0%) | 62 | 51.6% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 839 | 27.7% / 28.1%  | 336 | 41.1% / 42.4% |
| 3 | 559 | 15.6% / 14.8%  | 224 | 26.8% / 27.5% |
| 5 | 335 | 4.5% / 4.1%  | 134 | 11.9% / 11.7% |
| 10 | 167 | 0.0% / 0.2%  | 67 | 1.5% / 1.4% |

Same-day error correlation (0 = independent): -0.0043.
Feature-family ablation (log loss, lower is better): logit_conf 0.6632, logit_conf_dis 0.6633, logit_conf_ctx 0.6642, logit_full 0.6646.

**Games without a price (published = rating model)** -- 1293 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6750 | 0.2412 | 0.601 | 0.557 | 0.022 | 0.88 | 0.6752 |
| family_logit | 0.6761 | 0.2417 | 0.599 | 0.553 | 0.013 | 0.81 | 0.6782 |
| platt | 0.6768 | 0.2420 | 0.600 | 0.554 | 0.026 | 0.75 | 0.6761 |
| hybrid | 0.6781 | 0.2425 | 0.599 | 0.549 | 0.026 | 0.72 | 0.6778 |
| logit_conf | 0.6794 | 0.2430 | 0.595 | 0.551 | 0.028 | 0.68 | 0.6772 |
| bucket | 0.6798 | 0.2433 | 0.593 | 0.544 | 0.014 | 0.77 | 0.6767 |
| logit_conf_ctx | 0.6828 | 0.2444 | 0.591 | 0.550 | 0.032 | 0.61 | 0.6860 |
| logit_full | 0.6828 | 0.2444 | 0.591 | 0.550 | 0.032 | 0.61 | 0.6860 |
| hgb_full | 0.6961 | 0.2504 | 0.584 | 0.544 | 0.073 | 0.45 | 0.7072 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0011 (95% CI -0.0041 to +0.0020), periods won 1/3, holdout (2025-26) gain -0.0029 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 53.5% | 53.8% | -0.6 pts (-1.7, +0.6) | 12.6% | 59.8% |
| 20% | 80% | 54.3% | 54.0% | -0.1 pts (-1.5, +1.4) | 23.5% | 56.3% |
| 30% | 70% | 55.4% | 55.4% | +0.3 pts (-1.1, +1.8) | 34.7% | 55.3% |
| 50% | 50% | 59.4% | 59.4% | +0.7 pts (-1.1, +2.5) | 57.5% | 55.0% |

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
Where a price later existed (916 games), the market's probability detected this model's errors with AUROC 0.642 vs 0.601 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.6794, logit_conf_ctx 0.6828, logit_full 0.6828.

### Champions League

*Prospective 2026-27 (frozen pre-kickoff picks):* 0 scored games, accuracy n/a.

**Games with a market price (published = de-vigged market)** -- 646 historical games, seasons 2020-21..2025-26; source: the-odds-api/espn pre-match + Dixon-Coles (0.9/0.1 pool).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| bucket | 0.6079 | 0.2109 | 0.688 | 0.528 | 0.024 | 1.17 | 0.6401 |
| logit_conf | 0.6185 | 0.2173 | 0.655 | 0.465 | 0.036 | 0.86 | 0.6528 |
| platt | 0.6191 | 0.2176 | 0.658 | 0.468 | 0.052 | 0.85 | 0.6549 |
| raw | 0.6212 | 0.2179 | 0.657 | 0.468 | 0.047 | 0.98 | 0.6527 |
| family_logit | 0.6222 | 0.2184 | 0.653 | 0.463 | 0.071 | 0.91 | 0.6564 |
| logit_conf_ctx | 0.6232 | 0.2194 | 0.649 | 0.464 | 0.050 | 0.80 | 0.6581 |
| logit_full | 0.6232 | 0.2194 | 0.649 | 0.464 | 0.050 | 0.80 | 0.6581 |
| hybrid | 0.6234 | 0.2192 | 0.653 | 0.463 | 0.065 | 0.81 | 0.6598 |
| hgb_full | 0.6495 | 0.2292 | 0.636 | 0.459 | 0.097 | 0.55 | 0.6708 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **bucket**. Meta gain in log loss over all 2 test periods: -0.0106 (95% CI -0.0202 to -0.0015), periods won 0/2, holdout (2025-26) gain -0.0127 -> **not validated**. Deployed policy: **bucket**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 65.3% | 62.2% | -0.4 pts (-2.2, +1.2) | 17.1% | 64.3% |
| 20% | 80% | 67.7% | 64.1% | +0.4 pts (+0.0, +1.4) | 31.4% | 58.9% |
| 30% | 70% | 70.3% | 68.2% | -0.5 pts (-1.7, +0.0) | 44.8% | 56.0% |
| 50% | 50% | 76.3% | 74.1% | -0.7 pts (-4.5, +2.9) | 68.6% | 51.4% |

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
Feature-family ablation (log loss, lower is better): logit_conf 0.6185, logit_conf_ctx 0.6232, logit_full 0.6232.

**Games without a price (published = rating model)** -- 445 historical games, seasons 2022-23..2025-26; source: walk-forward Dixon-Coles + xG ratings pool (uncalibrated).

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| bucket | 0.6462 | 0.2276 | 0.623 | 0.451 | 0.054 | 0.88 | 0.6462 |
| platt | 0.6478 | 0.2283 | 0.612 | 0.458 | 0.064 | 0.74 | 0.6478 |
| hybrid | 0.6488 | 0.2286 | 0.612 | 0.474 | 0.065 | 0.72 | 0.6488 |
| family_logit | 0.6492 | 0.2288 | 0.612 | 0.474 | 0.067 | 0.70 | 0.6492 |
| logit_conf | 0.6500 | 0.2293 | 0.616 | 0.465 | 0.058 | 0.72 | 0.6500 |
| logit_conf_ctx | 0.6515 | 0.2299 | 0.621 | 0.463 | 0.054 | 0.67 | 0.6515 |
| logit_full | 0.6515 | 0.2299 | 0.621 | 0.463 | 0.054 | 0.67 | 0.6515 |
| raw | 0.6529 | 0.2308 | 0.612 | 0.458 | 0.079 | 0.73 | 0.6529 |
| hgb_full | 0.7122 | 0.2543 | 0.565 | 0.427 | 0.125 | 0.23 | 0.7122 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **bucket**. Meta gain in log loss over all 1 test periods: -0.0026 (95% CI -0.0318 to +0.0266), periods won 0/1, holdout (2025-26) gain -0.0026 -> **not validated**. Deployed policy: **bucket**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 62.9% | 62.1% | +1.6 pts (-1.7, +4.5) | 11.5% | 42.9% |
| 20% | 80% | 64.5% | 64.5% | +0.0 pts (-4.0, +3.3) | 25.0% | 46.4% |
| 30% | 70% | 67.0% | 66.0% | -1.0 pts (-3.4, +0.0) | 38.5% | 48.8% |
| 50% | 50% | 71.0% | 71.0% | +1.4 pts (+0.0, +4.9) | 61.5% | 46.4% |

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
Feature-family ablation (log loss, lower is better): logit_conf 0.6500, logit_conf_ctx 0.6515, logit_full 0.6515.

### NFL

*Prospective 2026-27 (frozen pre-kickoff picks):* 0 scored games, accuracy n/a.

**Games with a market price (published = de-vigged market)** -- 1324 historical games, seasons 2021..2025; source: nflverse closing moneyline.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.6075 | 0.2102 | 0.604 | 0.391 | 0.042 | 0.78 | 0.6095 |
| platt | 0.6129 | 0.2128 | 0.593 | 0.373 | 0.049 | 0.68 | 0.6104 |
| logit_conf | 0.6144 | 0.2133 | 0.591 | 0.370 | 0.055 | 0.67 | 0.6117 |
| logit_conf_ctx | 0.6165 | 0.2142 | 0.587 | 0.368 | 0.058 | 0.63 | 0.6201 |
| hybrid | 0.6175 | 0.2149 | 0.583 | 0.367 | 0.050 | 0.62 | 0.6163 |
| logit_conf_dis | 0.6175 | 0.2147 | 0.586 | 0.367 | 0.053 | 0.64 | 0.6101 |
| bucket | 0.6179 | 0.2146 | 0.579 | 0.355 | 0.038 | 0.65 | 0.6094 |
| logit_full | 0.6201 | 0.2158 | 0.582 | 0.368 | 0.053 | 0.59 | 0.6192 |
| family_logit | 0.6203 | 0.2162 | 0.586 | 0.369 | 0.060 | 0.55 | 0.6195 |
| hgb_full | 0.6347 | 0.2201 | 0.579 | 0.384 | 0.067 | 0.40 | 0.6276 |

Chosen on validation periods: meta = **logit_conf_ctx**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0090 (95% CI -0.0140 to -0.0041), periods won 0/3, holdout (2025) gain -0.0106 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 69.3% | 69.6% | -0.4 pts (-2.7, +1.9) | 12.5% | 39.0% |
| 20% | 80% | 70.9% | 71.8% | -0.6 pts (-2.9, +1.8) | 26.1% | 41.1% |
| 30% | 70% | 71.8% | 71.8% | -0.2 pts (-3.7, +3.3) | 37.4% | 39.3% |
| 50% | 50% | 73.7% | 73.7% | -1.5 pts (-4.7, +1.6) | 58.4% | 36.8% |

Validated filter (PASS = Very Low + Low risk): 44% of picks pass, accuracy 75.2% vs 68.5% for all picks (gain CI -1.2 to +14.4 pts; holdout 73.9% vs 65.7%) -> filter **not validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 190 | 77.9% (71.5%-83.2%) | 82 | 79.3% |
| Low Risk | 165 | 72.1% (64.8%-78.4%) | 56 | 66.1% |
| Moderate Risk | 179 | 64.8% (57.6%-71.4%) | 70 | 58.6% |
| High Risk | 155 | 61.9% (54.1%-69.2%) | 51 | 54.9% |
| Very High Risk | 126 | 62.7% (54.0%-70.6%) | 12 | 58.3% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 407 | 47.7% / 43.2%  | 177 | 56.5% / 58.6% |
| 3 | 271 | 33.2% / 28.6%  | 118 | 44.9% / 44.9% |
| 5 | 163 | 16.6% / 12.3%  | 71 | 26.8% / 26.3% |
| 10 | 81 | 4.9% / 1.6%  | 35 | 8.6% / 6.9% |

Same-day error correlation (0 = independent): 0.0009.
Feature-family ablation (log loss, lower is better): logit_conf 0.6144, logit_conf_ctx 0.6165, logit_conf_dis 0.6175, logit_full 0.6201.

**Games without a price (published = rating model)** -- 1324 historical games, seasons 2021..2025; source: walk-forward nfl rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| logit_conf_ctx | 0.6374 | 0.2231 | 0.601 | 0.435 | 0.010 | 1.05 | 0.6361 |
| logit_full | 0.6374 | 0.2231 | 0.601 | 0.435 | 0.010 | 1.05 | 0.6361 |
| logit_conf | 0.6375 | 0.2231 | 0.603 | 0.442 | 0.014 | 1.06 | 0.6391 |
| hybrid | 0.6377 | 0.2232 | 0.605 | 0.438 | 0.028 | 1.12 | 0.6386 |
| platt | 0.6378 | 0.2233 | 0.606 | 0.453 | 0.048 | 1.11 | 0.6388 |
| raw | 0.6379 | 0.2230 | 0.608 | 0.453 | 0.026 | 0.78 | 0.6397 |
| family_logit | 0.6385 | 0.2233 | 0.606 | 0.439 | 0.035 | 0.76 | 0.6404 |
| hgb_full | 0.6400 | 0.2242 | 0.600 | 0.447 | 0.034 | 0.69 | 0.6530 |
| bucket | 0.6420 | 0.2251 | 0.577 | 0.430 | 0.019 | 0.84 | 0.6412 |

Chosen on validation periods: meta = **hgb_full**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0021 (95% CI -0.0171 to +0.0137), periods won 1/3, holdout (2025) gain -0.0133 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 66.2% | 66.2% | +0.4 pts (-1.8, +2.7) | 14.8% | 52.4% |
| 20% | 80% | 68.1% | 67.9% | -0.3 pts (-3.4, +2.8) | 28.5% | 50.9% |
| 30% | 70% | 70.2% | 70.1% | -1.8 pts (-5.5, +1.9) | 41.6% | 49.6% |
| 50% | 50% | 70.8% | 70.5% | -0.2 pts (-7.4, +7.4) | 59.1% | 42.2% |

Validated filter (PASS = Very Low + Low risk): 42% of picks pass, accuracy 70.9% vs 64.3% for all picks (gain CI -0.5 to +13.5 pts; holdout 69.8% vs 63.5%) -> filter **not validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 196 | 73.5% (66.9%-79.2%) | 87 | 74.7% |
| Low Risk | 148 | 67.6% (59.7%-74.6%) | 39 | 59.0% |
| Moderate Risk | 151 | 70.2% (62.5%-76.9%) | 43 | 69.8% |
| High Risk | 159 | 59.1% (51.4%-66.5%) | 50 | 56.0% |
| Very High Risk | 161 | 49.7% (42.1%-57.3%) | 52 | 50.0% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 407 | 42.0% / 41.2%  | 172 | 51.2% / 50.6% |
| 3 | 271 | 26.2% / 26.4%  | 114 | 36.0% / 36.0% |
| 5 | 163 | 8.6% / 10.8%  | 68 | 20.6% / 18.2% |
| 10 | 81 | 0.0% / 1.2%  | 34 | 5.9% / 3.3% |

Same-day error correlation (0 = independent): -0.0137.
Where a price later existed (815 games), the market's probability detected this model's errors with AUROC 0.665 vs 0.608 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf_ctx 0.6374, logit_full 0.6374, logit_conf 0.6375.

### NBA

*Prospective 2026-27 (frozen pre-kickoff picks):* 19 scored games, accuracy 47.4% (with a market price 50.0% on 16; model only 33.3% on 3).

**Games with a market price (published = de-vigged market)** -- 972 historical games, seasons 2025-26..2025-26; source: ESPN closing moneyline.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.5170 | 0.1721 | 0.730 | 0.481 | 0.051 | 1.26 | 0.4387 |
| family_logit | 0.5285 | 0.1776 | 0.720 | 0.442 | 0.067 | 1.02 | 0.4435 |
| platt | 0.5301 | 0.1771 | 0.731 | 0.486 | 0.066 | 1.58 | 0.4464 |
| logit_conf_ctx | 0.5314 | 0.1778 | 0.700 | 0.415 | 0.029 | 1.20 | 0.4483 |
| logit_full | 0.5323 | 0.1783 | 0.697 | 0.409 | 0.018 | 1.12 | 0.4474 |
| hgb_full | 0.5325 | 0.1778 | 0.694 | 0.433 | 0.059 | 0.85 | 0.4458 |
| hybrid | 0.5336 | 0.1787 | 0.721 | 0.445 | 0.064 | 1.45 | 0.4485 |
| logit_conf_dis | 0.5368 | 0.1793 | 0.711 | 0.437 | 0.064 | 1.38 | 0.4542 |
| logit_conf | 0.5372 | 0.1791 | 0.717 | 0.461 | 0.068 | 1.56 | 0.4574 |
| bucket | 0.5422 | 0.1807 | 0.709 | 0.446 | 0.072 | 1.64 | 0.4603 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 3 test periods: -0.0115 (95% CI -0.0194 to -0.0039), periods won 0/3, holdout (block5) gain -0.0048 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 77.5% | 77.7% | -1.4 pts (-3.0, +0.2) | 23.3% | 61.3% |
| 20% | 80% | 80.2% | 80.8% | -1.0 pts (-3.4, +1.5) | 39.9% | 52.8% |
| 30% | 70% | 82.9% | 81.9% | +0.2 pts (-2.8, +3.0) | 54.6% | 48.1% |
| 50% | 50% | 85.8% | 86.4% | -0.3 pts (-3.8, +3.1) | 73.0% | 38.6% |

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
Feature-family ablation (log loss, lower is better): logit_conf_ctx 0.5314, logit_full 0.5323, logit_conf_dis 0.5368, logit_conf 0.5372.

**Games without a price (published = rating model)** -- 6113 historical games, seasons 2021-22..2025-26; source: walk-forward nba rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| hybrid | 0.6145 | 0.2133 | 0.640 | 0.447 | 0.012 | 1.08 | 0.5944 |
| family_logit | 0.6147 | 0.2135 | 0.639 | 0.446 | 0.012 | 0.94 | 0.5945 |
| raw | 0.6156 | 0.2137 | 0.638 | 0.447 | 0.012 | 1.14 | 0.5959 |
| platt | 0.6159 | 0.2138 | 0.638 | 0.445 | 0.012 | 1.19 | 0.5952 |
| logit_conf_ctx | 0.6163 | 0.2140 | 0.636 | 0.450 | 0.019 | 1.01 | 0.5951 |
| logit_full | 0.6163 | 0.2140 | 0.636 | 0.450 | 0.019 | 1.01 | 0.5951 |
| logit_conf | 0.6165 | 0.2140 | 0.637 | 0.446 | 0.010 | 1.17 | 0.5950 |
| bucket | 0.6192 | 0.2150 | 0.629 | 0.439 | 0.017 | 1.08 | 0.5951 |
| hgb_full | 0.6224 | 0.2164 | 0.625 | 0.445 | 0.023 | 0.80 | 0.5959 |

Chosen on validation periods: meta = **hybrid**, strongest baseline = **raw**. Meta gain in log loss over all 4 test periods: +0.0011 (95% CI -0.0013 to +0.0034), periods won 2/4, holdout (2025-26) gain +0.0015 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 67.5% | 67.5% | -0.3 pts (-1.1, +0.5) | 14.7% | 50.4% |
| 20% | 80% | 68.8% | 69.0% | -0.4 pts (-1.6, +0.8) | 27.3% | 46.8% |
| 30% | 70% | 70.4% | 70.4% | +0.3 pts (-1.0, +1.7) | 39.7% | 45.4% |
| 50% | 50% | 75.5% | 75.3% | -0.3 pts (-2.0, +1.4) | 64.3% | 44.1% |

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
Feature-family ablation (log loss, lower is better): logit_conf_ctx 0.6163, logit_full 0.6163, logit_conf 0.6165.

### NCAA Football

*Prospective 2026-27 (frozen pre-kickoff picks):* 0 scored games, accuracy n/a.

**Games with a market price (published = de-vigged market)** -- 1699 historical games, seasons 2023..2025; source: The Odds API pre-match snapshot.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.5361 | 0.1810 | 0.711 | 0.453 | 0.032 | 1.20 | 0.5201 |
| platt | 0.5376 | 0.1817 | 0.709 | 0.448 | 0.028 | 0.86 | 0.5196 |
| logit_conf | 0.5381 | 0.1817 | 0.709 | 0.447 | 0.025 | 0.86 | 0.5196 |
| family_logit | 0.5382 | 0.1822 | 0.706 | 0.429 | 0.035 | 0.98 | 0.5216 |
| logit_conf_dis | 0.5397 | 0.1825 | 0.706 | 0.442 | 0.029 | 0.83 | 0.5193 |
| logit_conf_ctx | 0.5400 | 0.1823 | 0.708 | 0.441 | 0.030 | 0.81 | 0.5243 |
| hybrid | 0.5406 | 0.1827 | 0.707 | 0.433 | 0.056 | 0.80 | 0.5230 |
| logit_full | 0.5421 | 0.1833 | 0.705 | 0.434 | 0.027 | 0.79 | 0.5243 |
| bucket | 0.5424 | 0.1834 | 0.699 | 0.424 | 0.028 | 0.94 | 0.5219 |
| hgb_full | 0.5635 | 0.1894 | 0.685 | 0.420 | 0.054 | 0.61 | 0.5403 |

Chosen on validation periods: meta = **family_logit**, strongest baseline = **raw**. Meta gain in log loss over all 2 test periods: -0.0021 (95% CI -0.0068 to +0.0024), periods won 0/2, holdout (2025) gain -0.0015 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 73.9% | 73.9% | -0.4 pts (-1.9, +1.0) | 17.0% | 48.2% |
| 20% | 80% | 76.9% | 77.3% | -0.8 pts (-3.2, +1.8) | 34.6% | 48.9% |
| 30% | 70% | 78.8% | 78.9% | +1.5 pts (-0.8, +3.9) | 47.5% | 44.7% |
| 50% | 50% | 83.5% | 83.5% | -0.2 pts (-2.2, +1.8) | 70.8% | 40.0% |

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
Feature-family ablation (log loss, lower is better): logit_conf 0.5381, logit_conf_dis 0.5397, logit_conf_ctx 0.5400, logit_full 0.5421.

**Games without a price (published = rating model)** -- 3683 historical games, seasons 2021..2025; source: walk-forward ncaaf rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| raw | 0.5572 | 0.1891 | 0.683 | 0.418 | 0.030 | 1.25 | 0.5478 |
| logit_conf | 0.5616 | 0.1905 | 0.682 | 0.418 | 0.044 | 1.17 | 0.5463 |
| platt | 0.5621 | 0.1909 | 0.679 | 0.415 | 0.045 | 1.33 | 0.5460 |
| hybrid | 0.5654 | 0.1924 | 0.673 | 0.404 | 0.047 | 1.06 | 0.5475 |
| family_logit | 0.5657 | 0.1923 | 0.672 | 0.404 | 0.045 | 1.16 | 0.5479 |
| logit_conf_ctx | 0.5660 | 0.1927 | 0.672 | 0.410 | 0.050 | 1.03 | 0.5471 |
| logit_full | 0.5660 | 0.1927 | 0.672 | 0.410 | 0.050 | 1.03 | 0.5471 |
| bucket | 0.5661 | 0.1921 | 0.669 | 0.408 | 0.041 | 1.10 | 0.5498 |
| hgb_full | 0.5726 | 0.1948 | 0.664 | 0.402 | 0.050 | 0.80 | 0.5552 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **raw**. Meta gain in log loss over all 4 test periods: -0.0044 (95% CI -0.0069 to -0.0018), periods won 1/4, holdout (2025) gain +0.0014 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 72.7% | 72.7% | +0.3 pts (-0.8, +1.3) | 14.7% | 42.3% |
| 20% | 80% | 75.1% | 74.8% | +0.1 pts (-0.9, +1.1) | 31.0% | 44.7% |
| 30% | 70% | 77.5% | 77.4% | +0.0 pts (-1.3, +1.3) | 45.4% | 43.7% |
| 50% | 50% | 82.2% | 83.0% | +0.0 pts (-1.8, +1.7) | 69.2% | 39.9% |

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
Feature-family ablation (log loss, lower is better): logit_conf 0.5616, logit_conf_ctx 0.5660, logit_full 0.5660.

### NCAA Basketball

*Prospective 2026-27 (frozen pre-kickoff picks):* 115 scored games, accuracy 74.8% (with a market price 71.3% on 94; model only 90.5% on 21).

**Games with a market price (published = de-vigged market)** -- 4519 historical games, seasons 2025-26..2025-26; source: ESPN closing moneyline.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| platt | 0.5581 | 0.1908 | 0.693 | 0.443 | 0.018 | 1.03 | 0.5789 |
| raw | 0.5585 | 0.1907 | 0.693 | 0.440 | 0.012 | 1.16 | 0.5799 |
| logit_conf | 0.5589 | 0.1910 | 0.692 | 0.438 | 0.017 | 1.03 | 0.5791 |
| bucket | 0.5597 | 0.1913 | 0.692 | 0.439 | 0.022 | 1.12 | 0.5800 |
| logit_conf_dis | 0.5613 | 0.1920 | 0.686 | 0.437 | 0.015 | 0.97 | 0.5804 |
| family_logit | 0.5643 | 0.1933 | 0.679 | 0.420 | 0.017 | 0.99 | 0.5835 |
| hybrid | 0.5649 | 0.1938 | 0.679 | 0.418 | 0.018 | 0.91 | 0.5834 |
| logit_conf_ctx | 0.5678 | 0.1948 | 0.679 | 0.421 | 0.029 | 0.92 | 0.5830 |
| logit_full | 0.5709 | 0.1962 | 0.675 | 0.413 | 0.030 | 0.86 | 0.5845 |
| hgb_full | 0.5788 | 0.1988 | 0.659 | 0.410 | 0.038 | 0.71 | 0.5891 |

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
Feature-family ablation (log loss, lower is better): logit_conf 0.5589, logit_conf_dis 0.5613, logit_conf_ctx 0.5678, logit_full 0.5709.

**Games without a price (published = rating model)** -- 27492 historical games, seasons 2021-22..2025-26; source: walk-forward ncaab rating backtest.

| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |
|---|---|---|---|---|---|---|---|
| platt | 0.5475 | 0.1855 | 0.691 | 0.431 | 0.008 | 1.13 | 0.5453 |
| logit_conf | 0.5476 | 0.1854 | 0.691 | 0.425 | 0.008 | 1.08 | 0.5453 |
| hybrid | 0.5479 | 0.1855 | 0.691 | 0.425 | 0.009 | 1.06 | 0.5452 |
| family_logit | 0.5479 | 0.1855 | 0.691 | 0.426 | 0.011 | 1.08 | 0.5453 |
| logit_conf_ctx | 0.5480 | 0.1856 | 0.690 | 0.423 | 0.009 | 1.06 | 0.5453 |
| logit_full | 0.5480 | 0.1856 | 0.690 | 0.423 | 0.009 | 1.06 | 0.5453 |
| raw | 0.5481 | 0.1856 | 0.691 | 0.427 | 0.014 | 1.15 | 0.5459 |
| hgb_full | 0.5490 | 0.1859 | 0.689 | 0.418 | 0.006 | 1.02 | 0.5444 |
| bucket | 0.5496 | 0.1860 | 0.687 | 0.415 | 0.007 | 1.07 | 0.5473 |

Chosen on validation periods: meta = **logit_conf**, strongest baseline = **platt**. Meta gain in log loss over all 4 test periods: -0.0001 (95% CI -0.0007 to +0.0005), periods won 2/4, holdout (2025-26) gain +0.0000 -> **not validated**. Deployed policy: **platt**.

| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |
|---|---|---|---|---|---|---|
| 10% | 90% | 73.6% | 73.6% | +0.1 pts (-0.2, +0.4) | 16.6% | 47.4% |
| 20% | 80% | 75.9% | 75.9% | +0.1 pts (-0.3, +0.4) | 32.3% | 46.0% |
| 30% | 70% | 78.3% | 78.3% | +0.1 pts (-0.3, +0.4) | 46.5% | 44.2% |
| 50% | 50% | 82.9% | 82.9% | +0.1 pts (-0.4, +0.6) | 70.0% | 39.8% |

Validated filter (PASS = Very Low + Low risk): 41% of picks pass, accuracy 85.4% vs 71.5% for all picks (gain CI +11.5 to +16.4 pts; holdout 84.9% vs 71.1%) -> filter **validated**.

| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |
|---|---|---|---|---|
| Very Low Risk | 4700 | 91.3% (90.5%-92.1%) | 1356 | 91.2% |
| Low Risk | 4439 | 79.2% (77.9%-80.3%) | 1095 | 77.2% |
| Moderate Risk | 4378 | 70.1% (68.7%-71.4%) | 1034 | 69.0% |
| High Risk | 4322 | 61.9% (60.4%-63.3%) | 978 | 58.9% |
| Very High Risk | 4500 | 54.0% (52.5%-55.5%) | 1155 | 54.1% |

| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |
|---|---|---|---|---|
| 2 | 11169 | 51.4% / 51.1%  | 4569 | 72.9% / 70.8% |
| 3 | 7446 | 37.1% / 36.6%  | 3046 | 62.6% / 59.7% |
| 5 | 4467 | 19.3% / 18.9%  | 1827 | 46.1% / 42.4% |
| 10 | 2233 | 3.4% / 3.8%  | 913 | 22.3% / 18.2% |

Same-day error correlation (0 = independent): 0.0058.
Where a price later existed (4519 games), the market's probability detected this model's errors with AUROC 0.719 vs 0.682 for the model's own probability.
Feature-family ablation (log loss, lower is better): logit_conf 0.5476, logit_conf_ctx 0.5480, logit_full 0.5480.

## Answers to the fifteen questions

1. **Verified accuracy:** see the summary table (walk-forward) and each league's prospective line.
2. **Calibration:** see ECE and calibration slope per candidate; the market-priced picks are well calibrated in every league with enough data; slopes of the raw published probability range 0.73-1.50, mostly 0.9-1.2.
3. **What it gets wrong most:** picks with low published probability -- close games, and in soccer any game where the favourite is below about 50% (draws are the largest single source of misses). See the risk-level tables.
4. **Features with incremental value:** none passed the bar. The published probability already carries the information the other features contain.
5. **Promising features that failed:** model-vs-market disagreement, season stage, rest and back-to-backs, neutral site, nonlinear interactions (gradient boosting), pooling across a sport family.
6. **Beats simple probability filtering?** No, in any league.
7. **Beats a no-vig market baseline?** For priced games the baseline *is* the market and the meta-model does not beat it. For model-only games, the market's probability (where a price later existed) flagged the model's errors better than the model's own probability in all nine leagues with data (AUROC 0.64-0.74 vs 0.60-0.68): waiting for a price is the most effective error filter found.
8. **Best architecture:** none validated; the deployed policy is the recalibrated published probability (Platt, or decile buckets for UCL).
9. **Appropriate coverage:** the PASS filter keeps 29-48% of picks (about 40% in most leagues); the selective tables show the trade-off at 10-50% rejection.
10-11. **Errors identified and the cost:** see 'Error capture' and 'Rejection precision' per league -- rejecting the riskiest 20% screens out 24-40% of the wrong picks; in soccer 55-64% of the rejected picks were wrong, in the US sports only 41-53%, so about half of what is rejected there was in fact correct.
12-13. **Statistically reliable / stable across seasons?** The filter's gain is (CI excludes zero in most leagues); the meta-model's is not.
14. **Largest data gaps:** injuries and lineups (every league), line movement and bookmaker dispersion for live games, only one season of NBA/NCAAB historical prices, UCL's short pre-kickoff record.
15. **Ready for deployment?** The meta-model: no (not deployed). The calibrated-probability filter: yes where marked validated; elsewhere the site shows MODEL NOT VALIDATED.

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
| Official injury reports, nba_api, hoopR, StatsBomb open data | various | **not integrated** | -- | free | not evaluated in this run; injuries are the most likely source of real lift and are the recommended next step |

## Operations

* `python -m src.meta.live` runs after every daily update and near-kickoff refresh; it never alters a primary prediction and a failure is only a warning.
* Every assessment within 7 days of kickoff is appended to `data/outputs/meta/<league>_meta_prospective_log.csv` (append-only; a row is added only when the assessment changes). The last row logged before kickoff is scored against the real result and shown as the prospective record.
* `python -m src.meta.evaluate` re-runs the whole walk-forward study every Sunday. A new meta-model can only be deployed by passing the same bar; each artifact is versioned by content hash and kept in `model_registry/meta/history/`. Roll back by copying a history file over `model_registry/meta/<league>_<regime>.pkl`.

## Limitations

* Historical model-only soccer probabilities omit the live isotonic calibration step (it cannot be reproduced point-in-time).
* UCL market-regime history pools market with Dixon-Coles at 0.9/0.1, while the live model side is a Dixon-Coles + xG pool.
* Historical 'pre-match' prices are snapshots of varying timing (football-data pre-match, ESPN/nflverse closing); live prices are refreshed up to 25-45 minutes before kickoff.
* Few test periods in some regimes (UCL 1-2, NCAAF market 2, NBA/NCAAB market 4 blocks of one season), so CIs are wide.
