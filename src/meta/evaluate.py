"""Walk-forward evaluation of the meta-model against simpler baselines.
Design fixed 2026-12-03 before any meta-model was fitted.

Target: model_error = 1 when the published pick (highest published
probability) is wrong; NFL ties are voids (excluded).

Periods: seasons when a league/regime spans 3+ seasons, otherwise five
chronological blocks (a date never straddles two blocks). Every period
after the first is predicted by candidates fitted only on games dated
strictly before it (so same-day games never leak). The LAST period is
the untouched holdout; the earlier test periods are validation.

Candidates (failure probability):
  baselines  raw     1 - p_sel (no fitting)
             platt   logistic on logit(p_sel)
             bucket  error rate in p_sel decile (train), smoothed
  meta (A, independent league):
             logit_conf / logit_conf_dis / logit_conf_ctx / logit_full
                     L2 logistic (C=0.5, standardized) on feature families
             hgb_full  HistGradientBoosting (depth 3, lr 0.05, 150 iters,
                     min leaf 40, l2 1.0) on all features
  meta (B, shared sport family): family_logit -- logit_full on every
             league of the same sport family and regime, + league dummies
  meta (C, hybrid): hybrid -- family_logit's logit refit per league
             (league-specific intercept and slope)

Selection: the meta candidate and the strongest baseline are each the
lowest mean log loss over the VALIDATION periods only. Deployment needs
calibrated output, so the deployable baseline is the better of platt
and bucket on validation; raw stays a comparison.

Meta-model validated (the project's standing bar) only if, over all
walk-forward test periods, the date-clustered paired-bootstrap 95% CI
on its log-loss gain over the strongest baseline excludes zero, it wins
a majority of the test periods, AND it also gains on the holdout alone.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

from src.meta import features as F
from src.meta import history
from src.meta.models import EPS, Bucket, Family, Hybrid, Platt, Raw, Standardized, logit  # noqa: F401
from src.meta.config import (FAMILY, GROUP_SIZES, LEAGUES, MIN_PERIOD_ROWS, MIN_TRAIN_ROWS, N_BOOTSTRAP,
                             N_UNCERTAINTY_FITS, OUT, REGIMES, REGISTRY, REJECTION_LEVELS, RISK_LABELS, SEED)
from src.utils.versioning import now_utc_iso

warnings.filterwarnings("ignore", category=UserWarning)
BASELINES = ["raw", "platt", "bucket"]
DEPLOYABLE_BASELINES = ["platt", "bucket"]


# ------------------------------------------------------------ helpers
def log_loss_rows(q, y):
    q = np.clip(q, EPS, 1 - EPS)
    return -(y * np.log(q) + (1 - y) * np.log(1 - q))


def assign_periods(df: pd.DataFrame) -> pd.Series:
    if df["season"].nunique() >= 3:
        order = sorted(df["season"].unique())
        per = df["season"].map({s: i for i, s in enumerate(order)})
        labels = {i: s for i, s in enumerate(order)}
    else:
        dates = np.sort(df["date"].unique())
        cuts = [dates[int(len(dates) * k / 5)] for k in range(1, 5)]
        per = pd.Series(np.searchsorted(np.array(cuts), df["date"].to_numpy(), side="right"), index=df.index)
        labels = {i: f"block{i + 1}" for i in range(5)}
    # merge undersized periods forward (last one backward)
    per = per.copy()
    ids = sorted(per.unique())
    for i in ids[:-1]:
        if (per == i).sum() < MIN_PERIOD_ROWS:
            per[per == i] = ids[ids.index(i) + 1]
    if (per == ids[-1]).sum() < MIN_PERIOD_ROWS and len(per.unique()) > 1:
        prev = sorted(per.unique())[-2]
        per[per == ids[-1]] = prev
    uniq = sorted(per.unique())
    remap = {old: new for new, old in enumerate(uniq)}
    return per.map(remap).astype(int), {remap[o]: labels.get(o, str(o)) for o in uniq}


def make_candidates(league_id: str, regime: str) -> dict:
    fams = F.feature_families(league_id, regime)
    conf, ctx, dis = fams["confidence"], fams["context"], fams.get("disagreement", [])
    signals = dis + fams.get("market_signals", []) + fams.get("model_spread", [])
    mu = fams.get("matchup", [])
    allf = F.all_features(league_id, regime)
    lr = lambda: LogisticRegression(C=0.5, max_iter=2000)  # noqa: E731
    c = {"raw": Raw, "platt": Platt, "bucket": Bucket,
         "logit_conf": lambda: Standardized(conf, lr()),
         "logit_conf_ctx": lambda: Standardized(conf + ctx, lr()),
         "logit_full": lambda: Standardized(allf, lr()),
         "hgb_full": lambda: Standardized(allf, HistGradientBoostingClassifier(
             max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=40, l2_regularization=1.0, random_state=SEED))}
    if dis:
        c["logit_conf_dis"] = lambda: Standardized(conf + dis, lr())
    if signals:  # v2: proposal filters 2 and 5 (market disagreement / movement / dispersion / model spread)
        c["logit_signals"] = lambda: Standardized(conf + signals, lr())
    if mu:  # v2: proposal filters 3 and 4 (matchup volatility, QB changes)
        c["logit_matchup"] = lambda: Standardized(conf + mu, lr())
    return c


def family_columns(regime: str, fam: str) -> list[str]:
    cols = []
    for lg in LEAGUES:
        if FAMILY[lg] == fam:
            cols += [c for c in F.all_features(lg, regime) if c not in cols]
    return cols


# ------------------------------------------------------------ metrics
def ece(q, y, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    b = np.clip(np.digitize(q, edges) - 1, 0, bins - 1)
    return float(sum(abs(y[b == k].mean() - q[b == k].mean()) * (b == k).sum() for k in range(bins) if (b == k).any()) / len(q))


def calib_slope_intercept(q, y):
    z = logit(q).reshape(-1, 1)
    try:
        m = LogisticRegression(C=1e6, max_iter=1000).fit(z, y)
        return float(m.intercept_[0]), float(m.coef_[0][0])
    except ValueError:
        return float("nan"), float("nan")


def metrics(q, y) -> dict:
    out = {"n": int(len(y)), "error_rate": float(y.mean()), "accuracy": float(1 - y.mean()),
           "brier": float(np.mean((q - y) ** 2)), "log_loss": float(log_loss_rows(q, y).mean()), "ece": ece(q, y)}
    if 0 < y.sum() < len(y):
        out["auroc"] = float(roc_auc_score(y, q))
        out["auprc"] = float(average_precision_score(y, q))
    out["calibration_intercept"], out["calibration_slope"] = calib_slope_intercept(q, y)
    return out


def date_bootstrap(diff: np.ndarray, dates: np.ndarray, n=N_BOOTSTRAP, seed=SEED) -> tuple[float, float, float]:
    """Mean of diff with a 95% CI resampling whole dates. Returns (mean, lo, hi)."""
    codes, uniq = pd.factorize(dates)
    sums = np.bincount(codes, weights=diff, minlength=len(uniq))
    cnts = np.bincount(codes, minlength=len(uniq)).astype(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(uniq), size=(n, len(uniq)))
    boot = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    return float(diff.mean()), float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))


def selective_curve(risk, y, dates, ref_risk=None) -> list[dict]:
    """Reject the riskiest r share (ties broken by row order); compare with
    rejecting the same number by ref_risk."""
    n, rows = len(y), []
    order = np.argsort(-risk, kind="stable")
    ref_order = np.argsort(-ref_risk, kind="stable") if ref_risk is not None else None
    for r in REJECTION_LEVELS:
        k = int(round(r * n))
        rej = np.zeros(n, bool); rej[order[:k]] = True
        keep = ~rej
        row = {"rejection": r, "coverage": float(keep.mean()), "retained": int(keep.sum()), "rejected": int(k),
               "retained_accuracy": float(1 - y[keep].mean()) if keep.any() else float("nan"),
               "incorrect_retained": int(y[keep].sum()), "incorrect_rejected": int(y[rej].sum()),
               "correct_rejected": int((1 - y[rej]).sum()),
               "error_capture": float(y[rej].sum() / max(y.sum(), 1)),
               "rejection_precision": float(y[rej].mean()) if k else float("nan")}
        if ref_order is not None:
            rref = np.zeros(n, bool); rref[ref_order[:k]] = True
            # per-row difference in "kept and correct" share, scaled to retained accuracy
            diff = ((~rej) * (1 - y) - (~rref) * (1 - y)) * n / max(n - k, 1)
            m, lo, hi = date_bootstrap(diff, dates)
            row.update({"ref_retained_accuracy": float(1 - y[~rref].mean()) if (~rref).any() else float("nan"),
                        "accuracy_gain_vs_ref": m, "gain_ci_low": lo, "gain_ci_high": hi})
        rows.append(row)
    return rows


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return float(c - h), float(c + h)


def group_eval(df: pd.DataFrame, q: np.ndarray) -> list[dict]:
    """Non-overlapping consecutive groups in date order (rule fixed in
    advance; never chosen with results)."""
    d = df.assign(q=q).sort_values(["date", "home_team"], kind="stable")
    y, succ = d["model_error"].to_numpy(), 1 - d["q"].to_numpy()
    out = []
    for k in GROUP_SIZES:
        m = len(d) // k
        if m == 0:
            continue
        Y = y[: m * k].reshape(m, k)
        S = succ[: m * k].reshape(m, k)
        allc = (Y.sum(axis=1) == 0)
        streak = best = 0
        for ok in allc:
            streak = 0 if ok else streak + 1
            best = max(best, streak)
        lo, hi = wilson(int(allc.sum()), m)
        dist = np.bincount(Y.sum(axis=1).astype(int), minlength=k + 1)
        out.append({"group_size": k, "n_groups": int(m), "observed_all_correct": float(allc.mean()), "all_correct_ci_low": lo,
                    "all_correct_ci_high": hi, "predicted_all_correct": float(np.prod(S, axis=1).mean()),
                    "expected_incorrect": float((1 - S).sum(axis=1).mean()), "observed_incorrect": float(Y.sum(axis=1).mean()),
                    "incorrect_distribution": dist.tolist(), "longest_run_of_failed_groups": int(best),
                    "reliable": bool(m >= 30)})
    return out


PARLAY_SIZES = [2, 3, 4, 5]


def _strategy_stats(d: pd.DataFrame, keep: np.ndarray, q: np.ndarray, all_losers: int) -> dict:
    k = d[keep]
    if k.empty:
        return {"n": 0}
    win = 1 - k["model_error"].to_numpy()
    odds = k["odds_sel"].to_numpy(float)
    ret = win * odds - 1
    m, lo, hi = date_bootstrap(ret, k["date"].to_numpy())
    out = {"n": int(len(k)), "coverage": float(keep.mean()), "win_rate": float(win.mean()),
           "losers_rejected": int(all_losers - (1 - win).sum()), "brier": float(np.mean(((1 - q[keep]) - win) ** 2)),
           "avg_odds": float(odds.mean()), "single_roi": m, "single_roi_ci_low": lo, "single_roi_ci_high": hi,
           "days_with_no_eligible_pick": float(1 - k["date"].nunique() / d["date"].nunique())}
    order = np.argsort(k["date"].to_numpy(), kind="stable")
    W, O = win[order], odds[order]
    out["parlays"] = []
    for size in PARLAY_SIZES:
        g = len(W) // size
        if g == 0:
            continue
        hits = W[: g * size].reshape(g, size).prod(axis=1)
        pay = O[: g * size].reshape(g, size).prod(axis=1)
        out["parlays"].append({"legs": size, "n_parlays": int(g), "hit_rate": float(hits.mean()),
                               "avg_payout_when_hit": float(pay[hits == 1].mean()) if hits.any() else None,
                               "net_return_per_unit": float((hits * pay - 1).mean()), "reliable": bool(g >= 30)})
    return out


def betting_eval(scored: pd.DataFrame, pol: str, meta: str, pas: np.ndarray) -> dict:
    """Proposal section 9: strategies compared on identical dates at the
    price actually recorded for each pick (bookmaker margin included).
    Parlays are consecutive retained picks in date order (rule fixed in
    advance); legs are assumed placeable together, which real books may
    restrict. Not a recommendation to bet."""
    ok = scored["odds_sel"].notna().to_numpy() & (scored["odds_sel"].to_numpy(float) > 1)
    if ok.mean() < 0.5:
        return {"available": False, "reason": "fewer than half the historical picks have a recorded price"}
    d = scored[ok].reset_index(drop=True)
    q = d[f"q_{pol}"].to_numpy()
    qm = d[f"q_{meta}"].to_numpy()
    pas = pas[ok]
    cov = pas.mean()
    k = int(round(cov * len(d)))
    top_prob = np.zeros(len(d), bool); top_prob[np.argsort(-d["p_sel"].to_numpy(), kind="stable")[:k]] = True
    top_meta = np.zeros(len(d), bool); top_meta[np.argsort(qm, kind="stable")[:k]] = True
    ev = (1 - q) * d["odds_sel"].to_numpy(float) - 1 > 0
    losers = int(d["model_error"].sum())
    return {"available": True, "n_priced": int(len(d)), "price_source": "closing or last pre-match price recorded for the pick",
            "strategies": {"all picks": _strategy_stats(d, np.ones(len(d), bool), q, losers),
                           "highest probability (same coverage)": _strategy_stats(d, top_prob, q, losers),
                           "risk filter: pass only": _strategy_stats(d, pas, q, losers),
                           f"best meta-model ({meta}, same coverage)": _strategy_stats(d, top_meta, q, losers),
                           "positive expected value (deployed probability x price)": _strategy_stats(d, ev, q, losers)}}


def same_day_error_correlation(df: pd.DataFrame, q: np.ndarray) -> float:
    """Average correlation between residual errors of two picks on the same
    date (0 = independent). Positive values make all-correct groups rarer
    than the product of probabilities implies."""
    r = (df["model_error"].to_numpy() - q) / np.sqrt(np.clip(q * (1 - q), EPS, None))
    s = pd.DataFrame({"d": df["date"].to_numpy(), "r": r}).groupby("d")["r"]
    tot, sq, cnt = s.sum(), s.apply(lambda x: (x ** 2).sum()), s.size()
    pairs = (cnt * (cnt - 1)).sum()
    return float(((tot ** 2 - sq).sum() / pairs)) if pairs else float("nan")


# ------------------------------------------------------------ walk-forward
def load_all() -> dict[str, pd.DataFrame]:
    data = {}
    for lg in LEAGUES:
        h = history.build(lg)
        d = F.add_features(h, lg, history.games_list(lg))
        data[lg] = d[~d["void"]].reset_index(drop=True)
    return data


def walk_forward(data: dict, league_id: str, regime: str) -> tuple[pd.DataFrame, dict]:
    df = data[league_id]
    df = df[df["regime"] == regime].sort_values(["date", "home_team"], kind="stable").reset_index(drop=True)
    per, labels = assign_periods(df)
    df["period"] = per.to_numpy()
    cands = make_candidates(league_id, regime)
    fam = FAMILY[league_id]
    fam_leagues = [lg for lg in LEAGUES if FAMILY[lg] == fam]
    fcols = family_columns(regime, fam)
    fam_df = pd.concat([data[lg][data[lg]["regime"] == regime] for lg in fam_leagues], ignore_index=True)
    preds = {name: np.full(len(df), np.nan) for name in list(cands) + ["family_logit", "hybrid"]}
    for k in sorted(df["period"].unique())[1:]:
        test = df["period"] == k
        t0 = df.loc[test, "date"].min()
        train = df[df["date"] < t0]
        if len(train) < MIN_TRAIN_ROWS:
            continue
        y = train["model_error"].to_numpy()
        for name, mk in cands.items():
            preds[name][test.to_numpy()] = mk().fit(train, y).predict(df[test])
        ftrain = fam_df[fam_df["date"] < t0]
        if len(fam_leagues) > 1 and ftrain["league"].nunique() > 1:
            fy = ftrain["model_error"].to_numpy()
            preds["family_logit"][test.to_numpy()] = Family(fcols, fam_leagues).fit(ftrain, fy).predict(df[test])
            preds["hybrid"][test.to_numpy()] = Hybrid(Family(fcols, fam_leagues), league_id).fit(ftrain, fy).predict(df[test])
    for name, p in preds.items():
        df[f"q_{name}"] = p
    return df, labels


def decide(df: pd.DataFrame, labels: dict) -> dict:
    scored = df.dropna(subset=["q_raw"]).copy()
    names = [c[2:] for c in df.columns if c.startswith("q_") and df[c].notna().sum() == len(scored) and len(scored)]
    if scored.empty:
        return {"status": "insufficient", "reason": "no walk-forward test period had enough earlier games"}
    periods = sorted(scored["period"].unique())
    holdout = periods[-1]
    val = scored[scored["period"] != holdout]
    sel_on = val if len(val) else scored
    y_sel = sel_on["model_error"].to_numpy()
    ll = {n: float(log_loss_rows(sel_on[f"q_{n}"].to_numpy(), y_sel).mean()) for n in names}
    metas = [n for n in names if n not in BASELINES]
    best_base = min(BASELINES, key=lambda n: ll[n])
    best_deploy_base = min(DEPLOYABLE_BASELINES, key=lambda n: ll[n])
    best_meta = min(metas, key=lambda n: ll[n])
    y = scored["model_error"].to_numpy()
    dates = scored["date"].to_numpy()
    gain = log_loss_rows(scored[f"q_{best_base}"].to_numpy(), y) - log_loss_rows(scored[f"q_{best_meta}"].to_numpy(), y)
    m, lo, hi = date_bootstrap(gain, dates)
    per_gain = scored.assign(g=gain).groupby("period")["g"].mean()
    wins = int((per_gain > 0).sum())
    hold_gain = float(per_gain.loc[holdout])
    validated = bool(lo > 0 and wins > len(per_gain) / 2 and hold_gain > 0)
    deployed = best_meta if validated else best_deploy_base
    return {"status": "evaluated", "selection_set": "validation periods" if len(val) else "all test periods (no separate validation)",
            "validation_log_loss": ll, "best_baseline": best_base, "best_deployable_baseline": best_deploy_base,
            "best_meta": best_meta, "gain_mean": m, "gain_ci_low": lo, "gain_ci_high": hi,
            "periods_won": wins, "n_periods": int(len(per_gain)), "holdout_period": labels[holdout], "holdout_gain": hold_gain,
            "per_period_gain": {labels[int(k)]: float(v) for k, v in per_gain.items()},
            "meta_validated": validated, "deployed_policy": deployed}


def risk_thresholds(q_val: np.ndarray) -> list[float]:
    return [float(x) for x in np.quantile(q_val, [0.2, 0.4, 0.6, 0.8])]


def risk_class(q: np.ndarray, thr: list[float]) -> np.ndarray:
    return np.array(RISK_LABELS)[np.searchsorted(np.array(thr), q, side="right")]


def fit_final(data, league_id, regime, policy, n_fits=N_UNCERTAINTY_FITS):
    """Deployed policy fitted on every available game, plus date-bootstrap
    refits for an uncertainty band."""
    df = data[league_id]
    df = df[df["regime"] == regime].reset_index(drop=True)
    fam = FAMILY[league_id]
    fam_leagues = [lg for lg in LEAGUES if FAMILY[lg] == fam]
    fcols = family_columns(regime, fam)
    fam_df = pd.concat([data[lg][data[lg]["regime"] == regime] for lg in fam_leagues], ignore_index=True)

    def build(frame_own, frame_fam):
        if policy == "family_logit":
            return Family(fcols, fam_leagues).fit(frame_fam, frame_fam["model_error"].to_numpy())
        if policy == "hybrid":
            return Hybrid(Family(fcols, fam_leagues), league_id).fit(frame_fam, frame_fam["model_error"].to_numpy())
        return make_candidates(league_id, regime)[policy]().fit(frame_own, frame_own["model_error"].to_numpy())

    model = build(df, fam_df)
    rng = np.random.default_rng(SEED)
    boots = []
    own_dates, fam_dates = df["date"].unique(), fam_df["date"].unique()
    for _ in range(n_fits):
        dsel = rng.choice(own_dates, size=len(own_dates), replace=True)
        cnt = pd.Series(dsel).value_counts()
        b_own = df.loc[df["date"].isin(cnt.index)].copy()
        b_own = b_own.loc[b_own.index.repeat(b_own["date"].map(cnt).astype(int))]
        b_fam = fam_df
        if policy in ("family_logit", "hybrid"):
            fsel = rng.choice(fam_dates, size=len(fam_dates), replace=True)
            fcnt = pd.Series(fsel).value_counts()
            b_fam = fam_df.loc[fam_df["date"].isin(fcnt.index)]
            b_fam = b_fam.loc[b_fam.index.repeat(b_fam["date"].map(fcnt).astype(int))]
        try:
            boots.append(build(b_own, b_fam))
        except ValueError:
            continue
    return model, boots


def evaluate_league(data: dict, league_id: str, regime: str) -> dict:
    df, labels = walk_forward(data, league_id, regime)
    dec = decide(df, labels)
    res = {"league": league_id, "regime": regime, "generated_at": now_utc_iso(), "n_rows": int(len(df)),
           "seasons": sorted(df["season"].unique().tolist()), "periods": {int(k): v for k, v in labels.items()},
           "source": "; ".join(sorted(df["source"].dropna().unique())), "decision": dec}
    OUT.mkdir(parents=True, exist_ok=True)
    keep = ["league", "regime", "season", "period", "date", "home_team", "away_team", "selected", "p_sel", "actual_result",
            "model_error"] + [c for c in df.columns if c.startswith("q_")]
    df[keep].to_csv(OUT / f"{league_id}_{regime}_oos_predictions.csv", index=False)
    if dec["status"] != "evaluated":
        return res
    scored = df.dropna(subset=["q_raw"]).reset_index(drop=True)
    y, dates = scored["model_error"].to_numpy(), scored["date"].to_numpy()
    holdout_mask = (scored["period"] == scored["period"].max()).to_numpy()
    cand_names = [c[2:] for c in scored.columns if c.startswith("q_") and scored[c].notna().all()]
    res["candidates"] = {n: {"all_test_periods": metrics(scored[f"q_{n}"].to_numpy(), y),
                             "holdout": metrics(scored.loc[holdout_mask, f"q_{n}"].to_numpy(), y[holdout_mask])} for n in cand_names}
    # ablation: feature families added one at a time (independent-league logistic)
    res["ablation"] = {n: res["candidates"][n]["all_test_periods"]["log_loss"] for n in cand_names if n.startswith("logit_")}
    pol, meta = dec["deployed_policy"], dec["best_meta"]
    raw = scored["q_raw"].to_numpy()
    res["selective"] = {"policy": selective_curve(scored[f"q_{pol}"].to_numpy(), y, dates, raw),
                        "best_meta": selective_curve(scored[f"q_{meta}"].to_numpy(), y, dates, raw),
                        "raw_probability": selective_curve(raw, y, dates)}
    # risk thresholds from validation periods only (holdout untouched)
    val_mask = ~holdout_mask if (~holdout_mask).any() else np.ones(len(scored), bool)
    thr = risk_thresholds(scored.loc[val_mask, f"q_{pol}"].to_numpy())
    cls = risk_class(scored[f"q_{pol}"].to_numpy(), thr)
    res["risk_thresholds"] = thr
    res["risk_classes"] = {}
    for lab in RISK_LABELS:
        for scope, mask in (("all_test_periods", np.ones(len(y), bool)), ("holdout", holdout_mask)):
            sel = (cls == lab) & mask
            lo, hi = wilson(int((1 - y[sel]).sum()), int(sel.sum()))
            res["risk_classes"].setdefault(lab, {})[scope] = {
                "n": int(sel.sum()), "success_rate": float(1 - y[sel].mean()) if sel.any() else None,
                "success_ci_low": lo, "success_ci_high": hi,
                "mean_failure_probability": float(scored.loc[sel, f"q_{pol}"].mean()) if sel.any() else None}
    # filter policy: PASS = Very Low + Low; validated if PASS picks beat all picks
    pas = np.isin(cls, RISK_LABELS[:2])
    diff = (pas * (1 - y)) * len(y) / max(pas.sum(), 1) - (1 - y)
    fm, flo, fhi = date_bootstrap(diff, dates)
    hold_pass_acc = float(1 - y[pas & holdout_mask].mean()) if (pas & holdout_mask).any() else float("nan")
    res["filter"] = {"pass_accuracy": float(1 - y[pas].mean()), "all_accuracy": float(1 - y.mean()), "pass_coverage": float(pas.mean()),
                     "gain": fm, "gain_ci_low": flo, "gain_ci_high": fhi,
                     "holdout_pass_accuracy": hold_pass_acc, "holdout_all_accuracy": float(1 - y[holdout_mask].mean()),
                     "validated": bool(flo > 0 and hold_pass_acc > float(1 - y[holdout_mask].mean()))}
    q_pol = scored[f"q_{pol}"].to_numpy()
    res["groups"] = {"all_picks": group_eval(scored, q_pol), "pass_picks": group_eval(scored[pas], q_pol[pas])}
    res["same_day_error_correlation"] = same_day_error_correlation(scored, q_pol)
    res["by_bucket"] = (scored.assign(b=pd.cut(scored["p_sel"], [0, .4, .5, .6, .7, .8, .9, 1.0]))
                        .groupby("b", observed=True).agg(n=("model_error", "size"), accuracy=("model_error", lambda s: 1 - s.mean()),
                                                         mean_p=("p_sel", "mean")).reset_index()
                        .assign(b=lambda x: x["b"].astype(str)).to_dict("records"))
    res["by_season"] = (scored.groupby("season").agg(n=("model_error", "size"), accuracy=("model_error", lambda s: 1 - s.mean()))
                        .reset_index().to_dict("records"))
    res["by_side"] = (scored.assign(side=np.where(scored["sel_home"] == 1, "home pick", np.where(scored["selected"] == "draw", "draw pick", "away pick")))
                      .groupby("side").agg(n=("model_error", "size"), accuracy=("model_error", lambda s: 1 - s.mean())).reset_index().to_dict("records"))
    if regime == "market":
        res["betting"] = betting_eval(scored, pol, meta, pas)
    # model regime: would the market have flagged the model's errors better? (report only)
    if regime == "model":
        mk = data[league_id]
        mk = mk[mk["regime"] == "market"][["date", "home_team", "away_team", "p_home", "p_draw", "p_away"]]
        j = scored.merge(mk, on=["date", "home_team", "away_team"], how="inner", suffixes=("", "_mk"))
        if len(j) >= 200 and 0 < j["model_error"].sum() < len(j):
            col = {"home_win": "p_home_mk", "draw": "p_draw_mk", "away_win": "p_away_mk"}
            mp = np.array([r[col[s]] for s, r in zip(j["selected"], j.to_dict("records"))])
            yj = j["model_error"].to_numpy()
            res["market_as_error_detector"] = {"n": int(len(j)), "auroc_market": float(roc_auc_score(yj, 1 - mp)),
                                               f"auroc_{pol}": float(roc_auc_score(yj, j[f"q_{pol}"])),
                                               "auroc_raw": float(roc_auc_score(yj, j["q_raw"]))}
    # final fit, artifacts, uncertainty
    model, boots = fit_final(data, league_id, regime, pol)
    feats = getattr(model, "cols", None) or (model.family.cols if isinstance(model, Hybrid) else getattr(model, "cols", []))
    art = {"league": league_id, "regime": regime, "policy": pol, "meta_validated": dec["meta_validated"],
           "filter_validated": res["filter"]["validated"], "features": list(feats), "thresholds": thr, "model": model,
           "bootstrap_models": boots, "trained_through": str(df["date"].max().date()), "generated_at": res["generated_at"],
           "risk_classes": res["risk_classes"]}
    blob = pickle.dumps(art)
    version = hashlib.sha256(blob).hexdigest()[:12]
    art["version"] = version
    REGISTRY.mkdir(parents=True, exist_ok=True)
    (REGISTRY / "history").mkdir(exist_ok=True)
    with open(REGISTRY / "history" / f"{league_id}_{regime}_{version}.pkl", "wb") as f:
        pickle.dump(art, f)
    with open(REGISTRY / f"{league_id}_{regime}.pkl", "wb") as f:
        pickle.dump(art, f)
    res["artifact_version"] = version
    return res


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main(leagues: list[str] | None = None) -> list[dict]:
    data = load_all()
    results = []
    for lg in leagues or LEAGUES:
        for regime in REGIMES:
            r = evaluate_league(data, lg, regime)
            results.append(r)
            (OUT / f"{lg}_{regime}_evaluation.json").write_text(json.dumps(_jsonable(r), indent=1))
            d = r["decision"]
            if d.get("status") == "evaluated":
                print(f"{lg:10} {regime:6} n={r['n_rows']:6} best_meta={d['best_meta']:14} vs {d['best_baseline']:6} "
                      f"gain {d['gain_mean']:+.4f} CI [{d['gain_ci_low']:+.4f},{d['gain_ci_high']:+.4f}] periods {d['periods_won']}/{d['n_periods']} "
                      f"holdout {d['holdout_gain']:+.4f} -> meta_validated={d['meta_validated']} deployed={d['deployed_policy']} "
                      f"filter_validated={r['filter']['validated']}")
            else:
                print(f"{lg:10} {regime:6} {d}")
    return results


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", action="append")
    main(ap.parse_args().league)
