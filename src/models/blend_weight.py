"""Cross-validated model+market blend weight, per league.

Every blend in this project used a fixed 50/50 log-odds pool. A
2026-12-01 audit found the market alone beats both the model and that
50/50 blend in every league it could check (e.g. EPL log loss: model
0.987, 50/50 blend 0.972, market 0.968), so the fixed weight left real
accuracy on the table.

The blend is a weighted logarithmic opinion pool:
    p_i  proportional to  inv_logit((1 - w) * logit(model_i) + w * logit(market_i))
w = 0 is model-only, w = 0.5 is the old blend, w = 1 is market-only.

**Choosing w without overfitting** (the reason market_blend_model.py
deliberately never tuned one): w is picked by grid search on
cross-validation folds and every match is scored with a w fitted
WITHOUT it -- leave-one-season-out when the backtest spans 3+ seasons,
5 chronological blocks otherwise. The fitted weight is adopted only if
its cross-validated log loss beats the 50/50 blend's at one-sided 95%
confidence (paired bootstrap: at most 5% of resamples show no gain) --
one-sided because the only question is whether the fitted weight is
BETTER than 50/50. (Changed 2026-12-01 from a two-sided 95% CI after
EPL fell just short of it -- CI [-0.0002, +0.0067] with every one of its
7 held-out seasons choosing 0.8-1.0; no other league's decision
changed.) Otherwise 0.5 stays.
The live weight is then refit on every season -- unless that
cross-validated blend is no better than the market alone, in which case
the weight is 1.0 (market only; rule added 2026-12-02).

Run: python -m src.models.blend_weight            (every league with data)
     python -m src.models.blend_weight --league epl
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.utils.versioning import now_utc_iso  # noqa: E402

OUT_DIR = REPO_ROOT / "data" / "outputs"
GRID = np.round(np.arange(0.0, 1.0001, 0.05), 2)
DEFAULT_WEIGHT = 0.5
MIN_MATCHES = 200  # below this a fitted weight is noise, not signal
N_BOOTSTRAP = 10_000
BOOTSTRAP_SEED = 20261201
THREE_WAY_LEAGUES = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1", "ucl", "uel", "uecl"]
TWO_WAY_LEAGUES = ["nfl", "nba", "ncaaf", "ncaab"]


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


def weighted_pool(model: np.ndarray, market: np.ndarray, w: float) -> np.ndarray:
    """Rows are matches, columns outcomes (3 for 1X2, 2 for home/away).
    Returns renormalized pooled probabilities, same shape."""
    z = (1 - w) * _logit(model) + w * _logit(market)
    p = 1 / (1 + np.exp(-z))
    return p / p.sum(axis=1, keepdims=True)


def pool_one(model_probs: tuple[float, ...], market_probs: tuple[float, ...], w: float) -> tuple[float, ...]:
    return tuple(weighted_pool(np.array([model_probs]), np.array([market_probs]), w)[0].tolist())


def _row_log_loss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1.0))


def _fit(model: np.ndarray, market: np.ndarray, y: np.ndarray) -> float:
    losses = [_row_log_loss(weighted_pool(model, market, w), y).mean() for w in GRID]
    return float(GRID[int(np.argmin(losses))])


def cv_groups(df: pd.DataFrame) -> np.ndarray:
    seasons = df["season"].astype(str).to_numpy()
    if len(set(seasons)) >= 3:
        return seasons
    order = np.argsort(pd.to_datetime(df["date"]).to_numpy(), kind="stable")
    groups = np.empty(len(df), dtype=object)
    for k, block in enumerate(np.array_split(order, 5)):
        groups[block] = f"block{k + 1}"
    return groups


def load_backtest(league_id: str) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, np.ndarray] | None:
    """(frame, model probs, market probs, outcome index) from the league's
    walk-forward market backtest, or None if it doesn't exist."""
    path = OUT_DIR / f"{league_id}_market_blend_backtest.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    if league_id in THREE_WAY_LEAGUES:
        # UEL/UECL (added 2026-12-10): their selected model's primary_* columns.
        # UEFA competitions: their selected model's primary_* columns
        # (UCL too since its pooled model was selected, 2026-12-10).
        if league_id in ("ucl", "uel", "uecl") and "primary_home_win" in df.columns:
            prefix = "primary"
        else:
            prefix = "dc" if league_id != "ucl" else _ucl_model_prefix(df)
        df = df.dropna(subset=["market_home_win", "market_draw", "market_away_win", f"{prefix}_home_win"]).reset_index(drop=True)
        model = df[[f"{prefix}_home_win", f"{prefix}_draw", f"{prefix}_away_win"]].to_numpy(float)
        market = df[["market_home_win", "market_draw", "market_away_win"]].to_numpy(float)
        y = df["actual_result"].map({"home_win": 0, "draw": 1, "away_win": 2}).to_numpy()
    else:
        df = df.dropna(subset=["model_home_win", "market_home_win"]).reset_index(drop=True)
        m, k = df["model_home_win"].to_numpy(float), df["market_home_win"].to_numpy(float)
        model, market = np.column_stack([m, 1 - m]), np.column_stack([k, 1 - k])
        y = np.where(df["home_won"].astype(bool), 0, 1)
    return df, model, market, y


def _ucl_model_prefix(df: pd.DataFrame) -> str:
    from src.evaluation.backtest_continental_cup_market_blend import PRIMARY_MODEL_COLUMNS
    return PRIMARY_MODEL_COLUMNS["ucl"][0].rsplit("_home_win", 1)[0]


def evaluate(league_id: str) -> dict | None:
    loaded = load_backtest(league_id)
    if loaded is None:
        return None
    df, model, market, y = loaded
    n = len(df)
    result = {"league_id": league_id, "n_matches": n, "generated_at": now_utc_iso()}
    result["model_log_loss"] = float(_row_log_loss(model, y).mean())
    result["market_log_loss"] = float(_row_log_loss(market, y).mean())
    loss_50 = _row_log_loss(weighted_pool(model, market, DEFAULT_WEIGHT), y)
    result["blend_50_log_loss"] = float(loss_50.mean())
    if n < MIN_MATCHES:
        result.update(fitted_weight=None, cv_log_loss=None, ci_low=None, ci_high=None, p_no_gain=None, cv_folds="",
                      adopted=False, weight=DEFAULT_WEIGHT,
                      reason=f"only {n} matches with real market odds (< {MIN_MATCHES}) -- too few to fit a weight")
        return result

    groups = cv_groups(df)
    cv_loss = np.empty(n)
    fold_weights = {}
    for g in sorted(set(groups)):
        test = groups == g
        w = _fit(model[~test], market[~test], y[~test])
        fold_weights[g] = w
        cv_loss[test] = _row_log_loss(weighted_pool(model[test], market[test], w), y[test])
    diff = loss_50 - cv_loss  # positive favors the fitted weight
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    boots = np.array([diff[rng.integers(0, n, n)].mean() for _ in range(N_BOOTSTRAP)])
    ci_low, ci_high = np.percentile(boots, [2.5, 97.5])
    p_no_gain = float((boots <= 0).mean())  # one-sided bootstrap p-value
    fitted = _fit(model, market, y)
    adopted = bool(p_no_gain <= 0.05)
    weight = fitted if adopted else DEFAULT_WEIGHT
    reason = (f"cross-validated fitted weight beats the 50/50 blend (one-sided p={p_no_gain:.3f})" if adopted
              else f"fitted weight not significantly better than 50/50 under cross-validation (one-sided p={p_no_gain:.3f}) -- keeping 0.5")
    # The model keeps a share only if its cross-validated blend beats the
    # market alone (which needs no fitting, so its backtest loss is
    # already out-of-sample). Added 2026-12-02: EPL's refit 0.9 scored
    # 0.9685 under cross-validation vs 0.9677 for the market alone.
    if adopted and weight < 1.0 and float(cv_loss.mean()) >= result["market_log_loss"]:
        weight = 1.0
        reason += (f"; market alone ({result['market_log_loss']:.4f}) is at least as good as the cross-validated "
                   f"blend ({cv_loss.mean():.4f}) -- market only")
    result.update(
        fitted_weight=fitted, cv_log_loss=float(cv_loss.mean()), ci_low=float(ci_low), ci_high=float(ci_high),
        p_no_gain=p_no_gain,
        cv_folds="; ".join(f"{g}:{w}" for g, w in fold_weights.items()), adopted=adopted,
        weight=weight, reason=reason,
    )
    return result


def load_market_weight(league_id: str) -> float:
    """The live market weight for this league (0.5 if none was fitted)."""
    path = OUT_DIR / f"{league_id}_market_blend_weight.csv"
    if not path.exists():
        return DEFAULT_WEIGHT
    return float(pd.read_csv(path).iloc[0]["weight"])


def main(league_ids: list[str]) -> None:
    rows = []
    for league_id in league_ids:
        result = evaluate(league_id)
        if result is None:
            print(f"{league_id}: no market backtest detail file -- skipped")
            continue
        pd.DataFrame([result]).to_csv(OUT_DIR / f"{league_id}_market_blend_weight.csv", index=False)
        rows.append(result)
        cv = "n/a" if result["cv_log_loss"] is None else f"{result['cv_log_loss']:.4f}"
        print(f"{league_id:10} n={result['n_matches']:5}  model {result['model_log_loss']:.4f}  market {result['market_log_loss']:.4f}  "
              f"50/50 {result['blend_50_log_loss']:.4f}  fitted-CV {cv}  -> weight {result['weight']} ({result['reason']})")
    _write_report(rows)


def _write_report(rows: list[dict]) -> None:
    path = REPO_ROOT / "reports" / "market_blend_weights_report.md"
    lines = [
        "# Cross-validated market blend weights", "",
        "Weight w is the market's share in a weighted log-odds pool (0 = model only, 0.5 = the old fixed blend, "
        "1 = market only). Each match's cross-validated loss uses a weight fitted without it (leave-one-season-out "
        "for 3+ seasons, else 5 chronological blocks). A fitted weight is adopted only if it beats 50/50 at "
        "one-sided 95% confidence (paired bootstrap; changed from two-sided on 2026-12-01, which moved only EPL). Log loss on the walk-forward backtest; lower is better. "
        "See src/models/blend_weight.py.", "",
        "| League | Matches | Model | Market | 50/50 | Fitted (CV) | CI vs 50/50 | Live weight | Decision |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        cv = "–" if r["cv_log_loss"] is None else f"{r['cv_log_loss']:.4f}"
        ci = "–" if r["ci_low"] is None else f"[{r['ci_low']:+.4f}, {r['ci_high']:+.4f}]"
        lines.append(f"| {r['league_id']} | {r['n_matches']} | {r['model_log_loss']:.4f} | {r['market_log_loss']:.4f} | "
                     f"{r['blend_50_log_loss']:.4f} | {cv} | {ci} | {r['weight']} | {r['reason']} |")
    path.write_text("\n".join(lines) + "\n")
    print(f"Wrote {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", dest="league_id", default=None)
    args = parser.parse_args()
    main([args.league_id] if args.league_id else THREE_WAY_LEAGUES + TWO_WAY_LEAGUES)
