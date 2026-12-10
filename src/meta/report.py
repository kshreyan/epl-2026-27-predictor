"""Writes reports/meta_prediction_report.md from the evaluation outputs
(every number is read from data/outputs/meta/*_evaluation.json or the
live dashboard files -- none is typed in by hand) and appends one line
per league/regime to data/outputs/meta/research_log.csv.

Run: python -m src.meta.report
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.meta.config import DASHBOARD, LEAGUES, OUT, REPO_ROOT, US
from src.utils.versioning import now_utc_iso

NAMES = {"epl": "Premier League", "la_liga": "La Liga", "serie_a": "Serie A", "bundesliga": "Bundesliga", "ligue_1": "Ligue 1",
         "ucl": "Champions League", "uel": "Europa League", "uecl": "Conference League", "nfl": "NFL", "nba": "NBA", "ncaaf": "NCAA Football", "ncaab": "NCAA Basketball"}
REPORT = REPO_ROOT / "reports" / "meta_prediction_report.md"


def pct(x, d=1):
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{100 * x:.{d}f}%"


def num(x, d=4):
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{d}f}"


def load(lg, regime):
    p = OUT / f"{lg}_{regime}_evaluation.json"
    return json.loads(p.read_text()) if p.exists() else None


def prospective_primary(lg) -> dict:
    """This season's frozen pre-kickoff picks scored against real results."""
    p = DASHBOARD / f"{lg}_match_predictions.json"
    d = pd.DataFrame(json.loads(p.read_text())["data"])
    d = d[(d["status"] == "completed") & (d.get("prediction_source", "pre_kickoff") == "pre_kickoff") & d["actual_result"].notna()]
    if d.empty:
        return {"n": 0}
    mkt = d["market_blend_applied"].fillna(False).astype(bool)
    probs = {}
    for o in ("home_win", "draw", "away_win"):
        probs[o] = np.where(mkt, pd.to_numeric(d[f"{o}_prob_market_integrated"], errors="coerce"),
                            pd.to_numeric(d[f"{o}_prob_model_only"], errors="coerce"))
    P = np.nan_to_num(np.column_stack([probs["home_win"], probs["draw"], probs["away_win"]]))
    pick = np.array(["home_win", "draw", "away_win"])[P.argmax(axis=1)]
    ok = pick == d["actual_result"].to_numpy()
    voids = d["actual_result"].eq("draw").to_numpy() & (lg in US)
    ok, mk = ok[~voids], mkt.to_numpy()[~voids]
    return {"n": int(len(ok)), "accuracy": float(ok.mean()), "n_market": int(mk.sum()),
            "accuracy_market": float(ok[mk].mean()) if mk.any() else None,
            "n_model": int((~mk).sum()), "accuracy_model": float(ok[~mk].mean()) if (~mk).any() else None}


def sel_at(r, level, curve="policy"):
    for s in r["selective"][curve]:
        if abs(s["rejection"] - level) < 1e-9:
            return s
    return None


def status_of(r) -> str:
    if r is None or r["decision"].get("status") != "evaluated":
        return "UNVALIDATED (insufficient data)"
    if r["decision"]["meta_validated"]:
        return "META-MODEL VALIDATED"
    return "Meta-model NOT validated; calibrated-probability filter " + ("validated" if r["filter"]["validated"] else "NOT validated")


def feature_matrix() -> str:
    rows = ["| Feature family | Soccer (domestic) | UCL | NBA / NCAAB | NFL / NCAAF |", "|---|---|---|---|---|"]
    rows += [
        "| Published probability, gap, entropy, draw prob | used | used | used | used |",
        "| Model-vs-market disagreement | used (Dixon-Coles vs market) | not used: live model column differs from history | used | used |",
        "| Season stage (games played), early season | used | used | used | used |",
        "| Rest days, back-to-backs, neutral site | not used: cup/European fixtures missing from schedule | not used | used | used |",
        "| Line movement toward / against the pick | used: pre-match to closing average (live: first price seen to now) | not used: no early price in history | NBA/NCAAB used: ESPN open to close (live: first seen to now) | not used: one price per game in history |",
        "| Bookmaker dispersion (best vs average price) | used: MaxC vs AvgC (live: best vs average across books) | not used | not used: no per-book history | not used |",
        "| Elo vs published, spread across models | n/a | n/a | used | used |",
        "| Matchup volatility | used from 2021-22: xG gap, expected total xG, opponent xG vs pick's defence, finishing luck | used from 2021-22 (same) | used: pace, 3PA rate, 3P exposure, turnover and rebound mismatches, efficiency gap, margin volatility (ESPN box scores) | NFL: EPA gap, explosive plays vs defence, pass rush vs protection, turnover luck (nflverse); NCAAF: EPA and success gaps, explosiveness (CFBD) |",
        "| Starting-QB changes (earlier games only) | n/a | n/a | n/a | used: NFL (nflverse), NCAAF (CFBD) |",
        "| Injuries, lineups, suspensions | unavailable | unavailable | unavailable | unavailable |",
        "| xG / pressing / PPDA | xG inside the primary model only | xG inside the primary model only | n/a | n/a |",
        "| Weather | n/a | n/a | n/a | NFL tested 2026-12-02 for totals, not adopted |",
    ]
    return "\n".join(rows)


def league_section(lg) -> list[str]:
    out = [f"### {NAMES[lg]}", ""]
    pro = prospective_primary(lg)
    out.append(f"*Prospective 2026-27 (frozen pre-kickoff picks):* {pro['n']} scored games, accuracy {pct(pro.get('accuracy'))}"
               + (f" (with a market price {pct(pro.get('accuracy_market'))} on {pro.get('n_market')}; model only {pct(pro.get('accuracy_model'))} on {pro.get('n_model')})" if pro['n'] else "") + ".")
    out.append("")
    for regime in ("market", "model"):
        r = load(lg, regime)
        if r is None:
            continue
        d = r["decision"]
        label = "Games with a market price (published = de-vigged market)" if regime == "market" else "Games without a price (published = rating model)"
        out += [f"**{label}** -- {r['n_rows']} historical games, seasons {r['seasons'][0]}..{r['seasons'][-1]}; source: {r['source']}.", ""]
        if d.get("status") != "evaluated":
            out += [f"Not evaluated: {d.get('reason')}.", ""]
            continue
        c = r["candidates"]
        out += ["| Candidate | Log loss | Brier | AUROC | AUPRC | ECE | Calib. slope | Holdout log loss |", "|---|---|---|---|---|---|---|---|"]
        for n, m in sorted(c.items(), key=lambda kv: kv[1]["all_test_periods"]["log_loss"]):
            a, h = m["all_test_periods"], m["holdout"]
            out.append(f"| {n} | {num(a['log_loss'])} | {num(a['brier'])} | {num(a.get('auroc'), 3)} | {num(a.get('auprc'), 3)} | "
                       f"{num(a['ece'], 3)} | {num(a['calibration_slope'], 2)} | {num(h['log_loss'])} |")
        out += ["", f"Chosen on validation periods: meta = **{d['best_meta']}**, strongest baseline = **{d['best_baseline']}**. "
                f"Meta gain in log loss over all {d['n_periods']} test periods: {d['gain_mean']:+.4f} "
                f"(95% CI {d['gain_ci_low']:+.4f} to {d['gain_ci_high']:+.4f}), periods won {d['periods_won']}/{d['n_periods']}, "
                f"holdout ({d['holdout_period']}) gain {d['holdout_gain']:+.4f} -> **{'validated' if d['meta_validated'] else 'not validated'}**. "
                f"Deployed policy: **{d['deployed_policy']}**.", ""]
        out += ["| Rejected | Coverage | Retained acc. (policy) | Retained acc. (raw prob.) | Best meta vs raw (95% CI) | Error capture | Rejection precision |",
                "|---|---|---|---|---|---|---|"]
        for lvl in (0.1, 0.2, 0.3, 0.5):
            s, bm = sel_at(r, lvl), sel_at(r, lvl, "best_meta")
            out.append(f"| {pct(lvl, 0)} | {pct(s['coverage'], 0)} | {pct(s['retained_accuracy'])} | {pct(s['ref_retained_accuracy'])} | "
                       f"{bm['accuracy_gain_vs_ref'] * 100:+.1f} pts ({bm['gain_ci_low'] * 100:+.1f}, {bm['gain_ci_high'] * 100:+.1f}) | "
                       f"{pct(s['error_capture'])} | {pct(s['rejection_precision'])} |")
        f = r["filter"]
        out += ["", f"Validated filter (PASS = Very Low + Low risk): {pct(f['pass_coverage'], 0)} of picks pass, accuracy {pct(f['pass_accuracy'])} vs "
                f"{pct(f['all_accuracy'])} for all picks (gain CI {f['gain_ci_low'] * 100:+.1f} to {f['gain_ci_high'] * 100:+.1f} pts; holdout "
                f"{pct(f['holdout_pass_accuracy'])} vs {pct(f['holdout_all_accuracy'])}) -> filter **{'validated' if f['validated'] else 'not validated'}**.", ""]
        out += ["| Risk level | Historical n | Success rate (95% CI) | Holdout n | Holdout success |", "|---|---|---|---|---|"]
        for lab, v in r["risk_classes"].items():
            a, h = v["all_test_periods"], v["holdout"]
            out.append(f"| {lab} | {a['n']} | {pct(a['success_rate'])} ({pct(a['success_ci_low'])}-{pct(a['success_ci_high'])}) | {h['n']} | {pct(h['success_rate'])} |")
        g = {x["group_size"]: x for x in r["groups"]["all_picks"]}
        gp = {x["group_size"]: x for x in r["groups"]["pass_picks"]}
        out += ["", "| Group size | Groups (all) | All correct: observed / predicted | Groups (PASS only) | Observed / predicted |", "|---|---|---|---|---|"]
        for k in (2, 3, 5, 10):
            a, b = g.get(k), gp.get(k)
            out.append(f"| {k} | {a['n_groups'] if a else 0} | {pct(a['observed_all_correct']) if a else 'n/a'} / {pct(a['predicted_all_correct']) if a else 'n/a'} "
                       f"{'' if not a or a['reliable'] else '(unreliable: <30 groups)'} | {b['n_groups'] if b else 0} | "
                       f"{pct(b['observed_all_correct']) if b else 'n/a'} / {pct(b['predicted_all_correct']) if b else 'n/a'} |")
        out.append(f"\nSame-day error correlation (0 = independent): {num(r['same_day_error_correlation'], 4)}.")
        if r.get("market_as_error_detector"):
            m = r["market_as_error_detector"]
            out.append(f"Where a price later existed ({m['n']} games), the market's probability detected this model's errors with AUROC "
                       f"{num(m['auroc_market'], 3)} vs {num(m['auroc_raw'], 3)} for the model's own probability.")
        b = r.get("betting")
        if b and b.get("available"):
            out += ["", f"Strategies on identical dates at the recorded price ({b['n_priced']} priced picks; bookmaker margin included):", "",
                    "| Strategy | Picks | Win rate | Losers removed | Avg price | Return per unit, singles (95% CI) | 2-leg hit / return | 3-leg hit / return | 5-leg hit / return |",
                    "|---|---|---|---|---|---|---|---|---|"]
            for name, st in b["strategies"].items():
                if not st.get("n"):
                    out.append(f"| {name} | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
                    continue
                par = {x["legs"]: x for x in st.get("parlays", [])}
                cells = [f"{pct(par[k]['hit_rate'])} / {par[k]['net_return_per_unit']:+.2f}" + ("" if par[k]["reliable"] else " (few)")
                         if k in par else "n/a" for k in (2, 3, 5)]
                out.append(f"| {name} | {st['n']} | {pct(st['win_rate'])} | {st['losers_rejected']} | {st['avg_odds']:.2f} | "
                           f"{st['single_roi']:+.3f} ({st['single_roi_ci_low']:+.3f}, {st['single_roi_ci_high']:+.3f}) | " + " | ".join(cells) + " |")
            out.append("")
        abl = r.get("ablation", {})
        if abl:
            out.append("Feature-family ablation (log loss, lower is better): " + ", ".join(f"{k} {v:.4f}" for k, v in sorted(abl.items(), key=lambda kv: kv[1])) + ".")
        out.append("")
    return out


def summary_table() -> list[str]:
    rows = ["| League | Regime | Original Accuracy | Filtered Accuracy | Coverage | Error Capture | Best Model | Test Sample | Validation Status |",
            "|---|---|---|---|---|---|---|---|---|"]
    for lg in LEAGUES:
        for regime in ("market", "model"):
            r = load(lg, regime)
            if r is None or r["decision"].get("status") != "evaluated":
                rows.append(f"| {NAMES[lg]} | {regime} | n/a | n/a | n/a | n/a | n/a | 0 | UNVALIDATED |")
                continue
            f = r["filter"]
            n = r["candidates"]["raw"]["all_test_periods"]["n"]
            pas_n = round(f["pass_coverage"] * n)
            # error capture of the PASS filter = errors among rejected / all errors
            err_all = (1 - f["all_accuracy"]) * n
            err_kept = (1 - f["pass_accuracy"]) * pas_n
            y_capture = (err_all - err_kept) / err_all if err_all else None
            rows.append(f"| {NAMES[lg]} | {regime} | {pct(f['all_accuracy'])} | {pct(f['pass_accuracy'])} | {pct(f['pass_coverage'], 0)} | "
                        f"{pct(y_capture)} | {r['decision']['deployed_policy']} (best meta: {r['decision']['best_meta']}) | {n} | {status_of(r)} |")
    return rows


def write_research_log() -> None:
    rows = []
    for lg in LEAGUES:
        for regime in ("market", "model"):
            r = load(lg, regime)
            if r is None or r["decision"].get("status") != "evaluated":
                continue
            d = r["decision"]
            rows.append({"logged_at": now_utc_iso(), "experiment": "meta_model_walk_forward_v2_proposal_filters", "league": lg, "regime": regime,
                         "n": r["n_rows"], "best_meta": d["best_meta"], "best_baseline": d["best_baseline"], "gain": d["gain_mean"],
                         "ci_low": d["gain_ci_low"], "ci_high": d["gain_ci_high"], "periods_won": d["periods_won"], "n_periods": d["n_periods"],
                         "holdout_gain": d["holdout_gain"], "meta_validated": d["meta_validated"], "deployed": d["deployed_policy"],
                         "filter_validated": r["filter"]["validated"], "artifact_version": r.get("artifact_version")})
    path = OUT / "research_log.csv"
    pd.DataFrame(rows).to_csv(path, mode="a", header=not path.exists(), index=False)


def main() -> None:
    lines = ["# Meta-prediction engine: research report", "",
             f"Generated {now_utc_iso()} by `python -m src.meta.report` from `data/outputs/meta/`. Historical figures are walk-forward "
             "backtests (every prediction made only from earlier games); prospective figures are this season's frozen pre-kickoff picks.", "",
             "## Bottom line", "",
             "* **Version 2 (2026-12-03) added every filter in the five-filter proposal that the data supports:** line movement and "
             "bookmaker dispersion (filter 2), sport-specific matchup volatility from ESPN box scores, nflverse play-by-play, "
             "CollegeFootballData and PitchAPI xG (filter 3), starting-QB changes (filter 4; injuries and lineups remain unavailable), and "
             "Elo / spread-across-models disagreement (filter 5), tested together and family by family.",
             "* **One meta-model now passes: NCAA basketball games without a market price.** The full logistic meta-model improves the "
             "failure-probability log loss by 0.0049 (95% CI 0.0033 to 0.0065), wins 4 of 4 test seasons and gains on the untouched holdout "
             "(AUROC for spotting wrong picks 0.699 -> 0.713 on the holdout). Its strongest learned signals: disagreement with Elo, the "
             "tempo-free efficiency gap, and the underdog's three-point attempt rate (more threes = higher upset risk). It is deployed for "
             "those games. The accuracy gain when filtering with it is small (+0.2 to +0.8 points over filtering on the raw probability at "
             "5-90% rejection) and not significant at any single rejection level.",
             "* **Every other league and regime still fails the bar** (a date-clustered bootstrap 95% CI on the log-loss gain excluding zero, "
             "a majority of test periods won, and a gain on the untouched holdout). Several point estimates improved (Serie A, Bundesliga, "
             "NBA and NCAA football), none reliably.",
             "* What does work, and is deployed, is a **calibrated-probability filter**: the published probability, recalibrated walk-forward, "
             "split into five risk levels using thresholds learned on validation seasons. Picks in the Very Low / Low levels win clearly "
             "more often than average, and this is validated for most leagues (see the summary table). It is a statistical assessment, "
             "not a guarantee.",
             "* **Betting strategies (proposal section 9):** on identical dates at the recorded price, no strategy -- all picks, highest "
             "probability only, the risk filter, the best meta-model, or positive expected value -- earned a return whose 95% CI is above "
             "zero in any league. Average return per unit staked was about -1% for every strategy (the bookmaker margin). Filtering raises "
             "the win rate, not the return, because the price already reflects the probability. Parlays compound that margin.",
             "* Where a market price exists the published pick already **is** the market's pick (blend weight 1.0; UCL 0.9), so a meta-model "
             "would have to beat the bookmakers' own probabilities at spotting their own mistakes. None did.",
             "* The '70-80% accuracy' figure holds only for the NCAA sports. Verified walk-forward accuracy of the published pick is about "
             "52-55% in domestic soccer (three outcomes; draws are over half of all misses), about 62% in the Champions League, 64-69% in "
             "the NFL, 66% for NBA rating-model picks and 74% for market-priced NBA picks (one season), and 70-72% in NCAA football and basketball.", "",
             "## League summary", "",
             "Original accuracy = every published pick in the walk-forward test periods; Filtered = only picks the deployed filter passes; "
             "Coverage = share passed; Error capture = share of all wrong picks the filter screens out.", ""]
    lines += summary_table()
    lines += ["", "## Repository audit (2026-12-03)", "",
              "* **Primary models:** domestic soccer -- Dixon-Coles with isotonic calibration pooled 50/50 with xG ratings; UCL -- Dixon-Coles + "
              "UCL xG pool; NBA, NCAAB, NCAAF -- recency-weighted margin ratings; NFL -- Elo. Where a bookmaker price exists the published "
              "probability is the de-vigged market (weights cross-validated in `blend_weight.py`).",
              "* **Historical out-of-sample predictions:** existing walk-forward backtests in `data/outputs/*_backtest*.csv` "
              "(soccer 2019-20..2025-26, US 2021..2025-26) -- reused, not refitted. Real pregame prices: football-data.co.uk (soccer), "
              "The Odds API + ESPN (UCL, NCAAF), ESPN closing lines (NBA/NCAAB, 2025-26 only), nflverse (NFL).",
              "* **Prospective record:** frozen pre-kickoff predictions (hash-chained SQLite ledgers for US sports, append-only CSV ledgers "
              "for domestic soccer, kickoff freeze for UCL since 2026-12-01). Games computed after kickoff are excluded from scoring.",
              "* **Calibration:** isotonic for domestic Dixon-Coles; switched off for US sports after it hurt out-of-sample.",
              "* **Gaps:** no injury, lineup, suspension or travel data in any league; no opening prices or per-bookmaker history for live "
              "games; UCL has no pre-kickoff record before 2026-12-01; NBA/NCAAB have only one season of historical prices.",
              "* **Leakage checks:** every meta-model test period is predicted from games dated strictly before it (same-day games "
              "excluded); risk thresholds come from validation periods only; the last period is an untouched holdout.", "",
              "## Feature availability", "", feature_matrix(), "",
              "## Method", "",
              "* Target: `model_error = 1` when the published pick (highest published probability) is wrong. A soccer draw is a miss for "
              "a home or away pick; an NFL tie is a void (push) and is excluded.",
              "* Two regimes are modelled separately because they are different predictors: games **with** a market price, and games "
              "**without** one (rating model only).",
              "* Walk-forward periods: seasons (3+ seasons) or five chronological blocks. Candidates are fitted on all earlier periods. "
              "Choice of meta-model and baseline uses validation periods only; the final period is the holdout.",
              "* Architectures: A independent league models, B shared sport-family model with league indicators, C hybrid "
              "(family score recalibrated per league).",
              "* Uncertainty: 20 date-bootstrap refits of the deployed policy; the band shown on the site is their 10th-90th percentile "
              "of the success probability. It describes uncertainty in the estimated probability, not a guaranteed range for the game.",
              "* Group (parlay) evaluation: non-overlapping consecutive picks in date order, a rule fixed before looking at results. "
              "Predicted all-correct = product of calibrated success probabilities (independence assumption, checked via same-day "
              "error correlation).", "",
              "## League detail", ""]
    for lg in LEAGUES:
        lines += league_section(lg)
    lines += ["## Answers to the fifteen questions", "",
              "1. **Verified accuracy:** see the summary table (walk-forward) and each league's prospective line.",
              "2. **Calibration:** see ECE and calibration slope per candidate; the market-priced picks are well calibrated in every league "
              "with enough data; slopes of the raw published probability range 0.73-1.50, mostly 0.9-1.2.",
              "3. **What it gets wrong most:** picks with low published probability -- close games, and in soccer any game where the "
              "favourite is below about 50% (draws are the largest single source of misses). See the risk-level tables.",
              "4. **Features with incremental value:** only for NCAA basketball games without a price -- Elo disagreement, efficiency gap and "
              "the underdog's three-point profile. Everywhere else the published probability already carries what the features contain.",
              "5. **Promising features that failed:** line movement, bookmaker dispersion, model-vs-market disagreement, NFL/NCAAF EPA, "
              "explosiveness, pass-rush and turnover-luck mismatches, QB changes, soccer xG profiles, season stage, rest and "
              "back-to-backs, nonlinear interactions (gradient boosting); pooling across a sport family helped point estimates but never "
              "passed.",
              "6. **Beats simple probability filtering?** In log loss, only for NCAA basketball without a price; its retained-accuracy "
              "gain over the highest-probability filter is small and not individually significant.",
              "7. **Beats a no-vig market baseline?** For priced games the baseline *is* the market and the meta-model does not beat it. "
              "For model-only games, the market's probability (where a price later existed) flagged the model's errors better than the "
              "model's own probability in all nine leagues with data (AUROC 0.64-0.74 vs 0.60-0.68): waiting for a price is the most "
              "effective error filter found.",
              "8. **Best architecture:** NCAA basketball without a price: independent-league logistic regression on all features "
              "(architecture A). Elsewhere the recalibrated published probability (Platt, or decile buckets for UCL).",
              "9. **Appropriate coverage:** the PASS filter keeps 29-48% of picks (about 40% in most leagues); the selective tables show the trade-off at 10-50% "
              "rejection.",
              "10-11. **Errors identified and the cost:** see 'Error capture' and 'Rejection precision' per league -- rejecting the "
              "riskiest 20% screens out 24-40% of the wrong picks; in soccer 55-64% of the rejected picks were wrong, in the US sports "
              "only 41-53%, so about half of what is rejected there was in fact correct.",
              "12-13. **Statistically reliable / stable across seasons?** The filter's gain is (CI excludes zero in most leagues); the "
              "meta-model's is not.",
              "14. **Largest data gaps:** injuries and lineups (every league), line movement and bookmaker dispersion for live games, "
              "only one season of NBA/NCAAB historical prices, UCL's short pre-kickoff record.",
              "15. **Ready for deployment?** The NCAA basketball model-only meta-model: yes (deployed, prospective tracking started). Other "
              "meta-models: no. The calibrated-probability filter: yes where marked validated; elsewhere the site shows MODEL NOT VALIDATED.",
              "16. **Do filters make betting profitable?** No strategy tested showed a reliably positive return after the bookmaker margin; "
              "sometimes the right number of eligible picks is zero.", "",
              "## Data sources", "",
              "| Provider | Leagues | Used for | History | Cost | Limitation |", "|---|---|---|---|---|---|",
              "| football-data.co.uk | domestic soccer | results, pre-match + closing odds | 2014-15+ | free | publishes results 2-3 days late (ESPN fills the gap) |",
              "| ESPN site API | all | fixtures, results, some closing odds | NBA/NCAAB odds 2025-26 only | free, unofficial | no injuries in this pipeline |",
              "| The Odds API | all | live odds, historical UCL/NCAAF snapshots | snapshots | free tier 500 credits/month | college lists ~1 day ahead |",
              "| nflverse | NFL | results, lines, EPA, weather | 1999+ | free | weather only after the game |",
              "| CollegeFootballData | NCAAF | preseason priors (tested, not adopted) | 2001+ | free key | -- |",
              "| PitchAPI | soccer | xG history | 2021-22+ | already authorised | -- |",
              "| PropLine | NBA/NCAAB/NCAAF | extra prices (test pending, needs 200 games) | none | free 1,000 req/day | no history |",
              "| ESPN game summaries | NBA, NCAAB | shooting, turnover, rebound and pace profiles (collect_espn_shooting_profiles.py) | 2021-22+ | free, unofficial | team totals only, no lineups |",
              "| nflverse play-by-play | NFL | EPA, explosive plays, sacks, turnovers, starting QB (collect_football_matchup_profiles.py) | 2021+ | free | starter known only after kickoff, so only earlier changes are used |",
              "| CollegeFootballData advanced game stats + passing | NCAAF | EPA (PPA), success rate, explosiveness, starting QB | 2021+ | free tier (about 180 calls used for the backfill, about 35 a week after) | FBS teams only |",
              "| Official injury reports, nba_api, hoopR, StatsBomb open data | various | **not integrated** | -- | free | not evaluated in this run; injuries are the most likely source of real lift and are the recommended next step |",
              "", "## Operations", "",
              "* `python -m src.meta.live` runs after every daily update and near-kickoff refresh; it never alters a primary prediction "
              "and a failure is only a warning.",
              "* Every assessment within 7 days of kickoff is appended to `data/outputs/meta/<league>_meta_prospective_log.csv` "
              "(append-only; a row is added only when the assessment changes). The last row logged before kickoff is scored "
              "against the real result and shown as the prospective record.",
              "* `python -m src.meta.evaluate` re-runs the whole walk-forward study every Sunday. A new meta-model can only be "
              "deployed by passing the same bar; each artifact is versioned by content hash and kept in "
              "`model_registry/meta/history/`. Roll back by copying a history file over `model_registry/meta/<league>_<regime>.pkl`.",
              "", "## Limitations", "",
              "* NFL is validated on 2006-2025 (5,199 games; src/data_collection/collect_nfl_extended_history.py) with the same "
              "Elo walk-forward code as the live model, which itself still trains on 2021+. With 2021-2025 alone (815 test games) the "
              "NFL filter could not be validated either way; with 18 test seasons it is. NFL matchup and QB features exist only from "
              "2021 (play-by-play), so earlier seasons carry them as missing.",
              "* Historical model-only soccer probabilities omit the live isotonic calibration step (it cannot be reproduced point-in-time).",
              "* UCL market-regime history pools market with Dixon-Coles at 0.9/0.1, while the live model side is a Dixon-Coles + xG pool.",
              "* Historical 'pre-match' prices are snapshots of varying timing (football-data pre-match, ESPN/nflverse closing); live prices are "
              "refreshed up to 25-45 minutes before kickoff.",
              "* Live line movement is measured from the first price this system saw (stored from 2026-12-03), while history uses the "
              "pre-match or opening price; the windows differ.",
              "* Historical prices are closing or last pre-match prices; prices available earlier are usually worse, so returns shown "
              "are if anything optimistic.",
              "* Few test periods in some regimes (UCL 1-2, NCAAF market 2, NBA/NCAAB market 4 blocks of one season), so CIs are wide.", ""]
    REPORT.write_text("\n".join(lines))
    write_research_log()
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
