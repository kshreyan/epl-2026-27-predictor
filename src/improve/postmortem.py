"""Per-match post-mortem and per-league diagnostics.

For every finished match with an honest pre-kickoff prediction:
- what we published, what the market said, what happened;
- log loss of each, and the "surprise" (how unlikely the market thought
  the result was);
- an attribution of the outcome:
    correct            our top pick happened
    upset              we missed AND the market's top pick missed too
    model_error        we missed, the market's top pick was right
    model_beat_market  we were right, the market's top pick was wrong
    missed_no_market   we missed and no market price exists to compare
  plus, for soccer with xG, whether the result went against the run of
  play ("unlucky": the side with >= 0.5 more xG did not win).

Per league:
- scorecard: log loss and accuracy of published / raw model / market on
  the same matches, and the market's own accuracy (the practical ceiling);
- calibration: predicted vs observed frequency per probability bucket,
  expected calibration error;
- outcome bias: mean predicted vs observed home / draw / away rates;
- team residuals: teams whose results keep beating (or falling short of)
  our expectation;
- betting edge: flat 1-unit stakes on every outcome where our published
  probability beat the market's fair probability by >= EDGE_THRESHOLD,
  settled at the real decimal price where we have it (UEFA, US sports) or
  at the fair price (domestic leagues: their ledger keeps fair
  probabilities only, so their ROI ignores the bookmaker margin and is an
  upper bound). Bootstrap 95% CI on the ROI.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.improve.data import TWO_WAY, match_stats

EDGE_THRESHOLD = 0.03
N_BOOT = 2000
SEED = 20261213
LABELS = np.array(["home_win", "draw", "away_win"])


def _ll(P: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1))


def match_table(league_id: str, scored: pd.DataFrame) -> pd.DataFrame:
    two_way = league_id in TWO_WAY
    y = scored["actual"].to_numpy(int)
    pub = np.nan_to_num(scored[["pub_home", "pub_draw", "pub_away"]].to_numpy(float))
    raw = scored[["p_home", "p_draw", "p_away"]].to_numpy(float)
    mk = scored[["mk_home", "mk_draw", "mk_away"]].to_numpy(float)
    has_mk = ~np.isnan(mk[:, 0])
    if two_way:
        pub[:, 1] = 0.0 if pub[:, 1].max() == 0 else pub[:, 1]
    t = scored[["match_id", "date", "home_team", "away_team", "home_score", "away_score"]].copy()
    t["result"] = LABELS[y]
    t["pick"] = LABELS[pub.argmax(axis=1)]
    t["pub_prob_of_result"] = pub[np.arange(len(y)), y].round(4)
    t["pub_log_loss"] = _ll(pub, y).round(4)
    t["raw_log_loss"] = _ll(raw, y).round(4)
    mk_f = np.nan_to_num(mk)
    t["market_pick"] = np.where(has_mk, LABELS[mk_f.argmax(axis=1)], "")
    t["market_prob_of_result"] = np.where(has_mk, mk_f[np.arange(len(y)), y], np.nan).round(4)
    t["market_log_loss"] = np.where(has_mk, _ll(np.where(mk_f > 0, mk_f, 1e-12), y), np.nan).round(4)
    correct = t["pick"] == t["result"]
    mk_correct = t["market_pick"] == t["result"]
    t["attribution"] = np.select(
        [correct & has_mk & ~mk_correct, correct, ~has_mk, mk_correct],
        ["model_beat_market", "correct", "missed_no_market", "model_error"], default="upset")
    stats = match_stats(league_id)
    if not stats.empty:
        t = t.merge(stats, on=["date", "home_team", "away_team"], how="left")
        xg_gap = t["home_xg"] - t["away_xg"]
        winner_side = np.sign(t["home_score"] - t["away_score"])
        arp = ((xg_gap >= 0.5) & (winner_side <= 0)) | ((xg_gap <= -0.5) & (winner_side >= 0))
        t["against_run_of_play"] = arp.astype(object).where(t["home_xg"].notna(), None)
    return t


def _bootstrap_mean(x: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    if len(x) < 2:
        return float("nan"), float("nan")
    means = x[rng.integers(0, len(x), size=(N_BOOT, len(x)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def diagnostics(league_id: str, scored: pd.DataFrame, table: pd.DataFrame) -> dict:
    two_way = league_id in TWO_WAY
    rng = np.random.default_rng(SEED)
    y = scored["actual"].to_numpy(int)
    pub = np.nan_to_num(scored[["pub_home", "pub_draw", "pub_away"]].to_numpy(float))
    raw = scored[["p_home", "p_draw", "p_away"]].to_numpy(float)
    mk = scored[["mk_home", "mk_draw", "mk_away"]].to_numpy(float)
    has_mk = ~np.isnan(mk[:, 0])
    n = len(y)
    out: dict = {"league": league_id, "n_matches": int(n), "n_with_market": int(has_mk.sum())}
    if n == 0:
        return out
    out["scorecard"] = {
        "published_log_loss": round(float(_ll(pub, y).mean()), 4),
        "raw_model_log_loss": round(float(_ll(raw, y).mean()), 4),
        "published_accuracy": round(float((pub.argmax(1) == y).mean()), 4),
        "zero_probability_misses": int((pub[np.arange(n), y] <= 0).sum()),
    }
    if has_mk.any():
        m = np.nan_to_num(mk[has_mk])
        out["scorecard"].update({
            "same_matches_published_log_loss": round(float(_ll(pub[has_mk], y[has_mk]).mean()), 4),
            "same_matches_market_log_loss": round(float(_ll(np.where(m > 0, m, 1e-12), y[has_mk]).mean()), 4),
            "market_accuracy": round(float((m.argmax(1) == y[has_mk]).mean()), 4),
        })
    out["attribution"] = table["attribution"].value_counts().to_dict()
    if "against_run_of_play" in table:
        out["misses_against_run_of_play"] = int(((table["pick"] != table["result"]) & (table["against_run_of_play"] == True)).sum())  # noqa: E712

    k_out = [0, 2] if two_way else [0, 1, 2]
    out["outcome_bias"] = {LABELS[k]: {"predicted": round(float(pub[:, k].mean()), 4), "observed": round(float((y == k).mean()), 4)}
                           for k in k_out}

    # calibration over every (match, outcome) pair
    probs = np.concatenate([pub[:, k] for k in k_out])
    hits = np.concatenate([(y == k).astype(float) for k in k_out])
    edges = np.linspace(0, 1, 11)
    cal, ece = [], 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (probs >= lo) & (probs < hi if hi < 1 else probs <= hi)
        if m.sum() == 0:
            continue
        cal.append({"bucket": f"{lo:.1f}-{hi:.1f}", "n": int(m.sum()), "predicted": round(float(probs[m].mean()), 4),
                    "observed": round(float(hits[m].mean()), 4)})
        ece += m.sum() / len(probs) * abs(probs[m].mean() - hits[m].mean())
    out["calibration"], out["expected_calibration_error"] = cal, round(float(ece), 4)

    # team residuals: points-style "result minus expectation" from each team's side
    exp_home = pub[:, 0] - pub[:, 2]
    act_home = (y == 0).astype(float) - (y == 2).astype(float)
    res = pd.concat([
        pd.DataFrame({"team": scored["home_team"], "residual": act_home - exp_home}),
        pd.DataFrame({"team": scored["away_team"], "residual": -(act_home - exp_home)}),
    ])
    g = res.groupby("team")["residual"].agg(["mean", "size"])
    g = g[g["size"] >= 4].sort_values("mean")
    out["most_overrated_teams"] = [{"team": t, "mean_residual": round(float(r["mean"]), 3), "n": int(r["size"])} for t, r in g.head(5).iterrows()]
    out["most_underrated_teams"] = [{"team": t, "mean_residual": round(float(r["mean"]), 3), "n": int(r["size"])}
                                    for t, r in g.tail(5).iloc[::-1].iterrows()]

    # betting edge vs the market
    if has_mk.any():
        odds = scored[["odds_home", "odds_draw", "odds_away"]].to_numpy(float)
        stakes_ret, kinds = [], set()
        for i in np.where(has_mk)[0]:
            for k in k_out:
                if pub[i, k] - mk[i, k] >= EDGE_THRESHOLD and mk[i, k] > 0:
                    price = odds[i, k] if not np.isnan(odds[i, k]) else 1 / mk[i, k]
                    kinds.add("real" if not np.isnan(odds[i, k]) else "fair")
                    stakes_ret.append(price - 1 if y[i] == k else -1.0)
        r = np.array(stakes_ret)
        lo, hi = _bootstrap_mean(r, rng)
        out["betting_edge"] = {
            "rule": f"1 unit on every outcome our published probability rates >= {EDGE_THRESHOLD:.0%} above the market",
            "n_bets": int(len(r)), "roi": round(float(r.mean()), 4) if len(r) else None,
            "roi_ci95": [round(lo, 4), round(hi, 4)] if len(r) > 1 else None,
            "prices": "/".join(sorted(kinds)) or "none",
            "proven_edge": bool(len(r) >= 30 and lo > 0),
        }
    return out
