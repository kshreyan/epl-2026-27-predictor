"""Scores every upcoming game with the deployed meta policy, appends the
pre-kickoff assessment to an append-only prospective log, scores past
assessments against real results, and writes the dashboard JSON.

It never changes the primary predictions: the original pick and
probabilities are copied through untouched. A failure for one league is
reported as a warning and never stops the primary pipeline.

Run: python -m src.meta.live            (all leagues)
"""
from __future__ import annotations

import json
import pickle
import sys

import numpy as np
import pandas as pd

from src.meta import features as F
from src.meta import history
from src.meta.config import (DASHBOARD, LEAGUES, MIN_TEAM_GAMES, OUT, REGISTRY, RISK_LABELS, SOCCER_DOMESTIC,
                             STATUS_FAIL, STATUS_INSUFFICIENT, STATUS_PASS, STATUS_REVIEW, STATUS_UNVALIDATED, US)
from src.utils.versioning import now_utc_iso

LOG_COLUMNS = ["logged_at", "league", "match_id", "kickoff_utc", "home_team", "away_team", "regime", "selected",
               "base_probability", "meta_failure_probability", "risk_level", "filter_status", "policy", "artifact_version"]
STALE_HOURS = 36
LOG_HORIZON_DAYS = 7  # only games this close to kickoff are logged (keeps the log small)


def load_rows(league_id: str) -> pd.DataFrame:
    p = json.loads((DASHBOARD / f"{league_id}_match_predictions.json").read_text())
    d = pd.DataFrame(p["data"])
    d["kickoff"] = pd.to_datetime(d["kickoff_utc"], utc=True)
    return d


def live_frame(league_id: str, rows: pd.DataFrame) -> pd.DataFrame:
    """Every row (completed and scheduled) in the historical-feature schema."""
    d = rows.copy()
    mkt = d["market_blend_applied"].fillna(False).astype(bool)
    pub = {}
    for side, col in (("home", "home_win"), ("draw", "draw"), ("away", "away_win")):
        mi, mo = d.get(f"{col}_prob_market_integrated"), d.get(f"{col}_prob_model_only")
        pub[side] = np.where(mkt, pd.to_numeric(mi, errors="coerce"), pd.to_numeric(mo, errors="coerce"))
    out = pd.DataFrame({"match_id": d["match_id"], "season": d["season"].astype(str),
                        "date": pd.to_datetime(d["date"]), "home_team": d["home_team"], "away_team": d["away_team"],
                        "regime": np.where(mkt, "market", "model"),
                        "p_home": pub["home"], "p_draw": np.nan_to_num(pub["draw"]), "p_away": pub["away"]})
    if league_id in SOCCER_DOMESTIC and "dc_raw_home_win_prob" in d:
        m = d[["dc_raw_home_win_prob", "dc_raw_draw_prob", "dc_raw_away_win_prob"]].apply(pd.to_numeric, errors="coerce").to_numpy()
    elif league_id in US:
        m = d[["home_win_prob_model_only", "draw_prob_model_only", "away_win_prob_model_only"]].apply(pd.to_numeric, errors="coerce").to_numpy()
    else:
        m = np.full((len(d), 3), np.nan)
    m = np.where(mkt.to_numpy()[:, None], m, np.nan)  # disagreement only defined when a market price is published
    out[["m_home", "m_draw", "m_away"]] = m
    if league_id in US:
        from src.evaluation.team_rating_test import rest_days
        from src.models import margin_rating
        sched = out[["date", "home_team", "away_team"]].sort_values("date", kind="stable")
        rested = rest_days(sched)
        out["home_rest"], out["away_rest"] = rested["home_rest"].reindex(out.index), rested["away_rest"].reindex(out.index)
        hist = pd.read_csv(history.RAW / f"{league_id}_historical_matches.csv", usecols=["home_team", "venue"])
        venues = margin_rating.home_venues(pd.concat([hist, d.rename(columns={"stadium": "venue"})[["home_team", "venue"]]]))
        out["neutral"] = [margin_rating.is_neutral(h, v, venues) for h, v in zip(d["home_team"], d.get("stadium", ""))]
    return out


def load_artifact(league_id: str, regime: str) -> dict | None:
    path = REGISTRY / f"{league_id}_{regime}.pkl"
    if not path.exists():
        return None
    with open(path, "rb") as f:
        return pickle.load(f)


def explain(art: dict, row: pd.Series, contrib: np.ndarray | None) -> tuple[list[str], list[str]]:
    up, down = [], []
    if contrib is not None:
        names = art["model"].cols
        for i in np.argsort(-np.abs(contrib))[:4]:
            if abs(contrib[i]) < 0.05:
                continue
            txt = f"{names[i]} = {row[names[i]]:.3g} (log-odds {contrib[i]:+.2f})"
            (up if contrib[i] > 0 else down).append(txt)
    else:
        txt = f"published probability {row['p_sel']:.0%} for the pick (the only input of the deployed {art['policy']} policy)"
        (up if row["p_sel"] < 0.5 else down).append(txt)
    return up, down


def assess_league(league_id: str, now: pd.Timestamp | None = None) -> dict:
    now = now or pd.Timestamp.now(tz="UTC")
    rows = load_rows(league_id)
    frame = live_frame(league_id, rows)
    games = frame.loc[rows["status"].eq("completed").to_numpy(), ["season", "date", "home_team", "away_team"]]
    feats = F.add_features(frame.drop(columns=[], errors="ignore"), league_id, games)
    upcoming = (rows["status"].eq("scheduled") & (rows["kickoff"] > now)).to_numpy()
    out_rows = []
    policies = {}
    for regime in ("market", "model"):
        art = load_artifact(league_id, regime)
        sel = upcoming & (feats["regime"] == regime).to_numpy()
        if art is None:
            policies[regime] = None
            continue
        policies[regime] = {k: art[k] for k in ("policy", "meta_validated", "filter_validated", "version", "trained_through", "thresholds")}
        if not sel.any():
            continue
        sub = feats[sel].copy()
        q = art["model"].predict(sub)
        bq = np.array([b.predict(sub) for b in art["bootstrap_models"]]) if art["bootstrap_models"] else q[None, :]
        contrib = art["model"].contributions(sub) if hasattr(art["model"], "contributions") and hasattr(art["model"].model, "coef_") else None
        cls = np.array(RISK_LABELS)[np.searchsorted(np.array(art["thresholds"]), q, side="right")]
        src = rows[sel].reset_index(drop=True)
        for i, (_, r) in enumerate(sub.reset_index(drop=True).iterrows()):
            s = src.iloc[i]
            missing = ["injuries / lineups (not available to the model)"]
            if regime == "model":
                missing.append("no bookmaker price yet -- rating model only")
            quality = "market price + model" if regime == "market" else "model only (no market price)"
            age_h = (now - pd.Timestamp(s["generated_at"])).total_seconds() / 3600 if s.get("generated_at") else None
            if age_h is not None and age_h > STALE_HOURS:
                quality += f"; prediction {age_h:.0f}h old"
            if r["early_season"]:
                missing.append(f"early season: a side has played {int(r['team_games'])} game(s)")
            if not art["filter_validated"]:
                status = STATUS_UNVALIDATED
            elif regime == "model" and r["team_games"] < MIN_TEAM_GAMES:
                status = STATUS_INSUFFICIENT
            else:
                status = STATUS_PASS if cls[i] in RISK_LABELS[:2] else STATUS_REVIEW if cls[i] == RISK_LABELS[2] else STATUS_FAIL
            hist = art["risk_classes"][cls[i]]["all_test_periods"]
            up, down = explain(art, r, contrib[i] if contrib is not None else None)
            pick = {"home_win": s["home_team"], "away_win": s["away_team"], "draw": "Draw"}[r["selected"]]
            out_rows.append({
                "match_id": s["match_id"], "kickoff_utc": s["kickoff_utc"], "league": league_id,
                "home_team": s["home_team"], "away_team": s["away_team"], "regime": regime,
                "original_pick": pick, "original_outcome": r["selected"],
                "original_probabilities": {"home_win": r["p_home"], "draw": r["p_draw"], "away_win": r["p_away"]},
                "base_win_probability": round(float(r["p_sel"]), 4),
                "market_probability": round(float(r["p_sel"]), 4) if regime == "market" and league_id != "ucl" else None,
                "model_only_probability": None if np.isnan(r.get("m_home", np.nan)) else round(float(
                    {"home_win": r["m_home"], "draw": r["m_draw"], "away_win": r["m_away"]}[r["selected"]]), 4),
                "meta_failure_probability": round(float(q[i]), 4), "meta_success_probability": round(float(1 - q[i]), 4),
                "probability_adjustment": round(float(1 - q[i] - r["p_sel"]), 4),
                "uncertainty_low": round(float(1 - np.percentile(bq[:, i], 90)), 4),
                "uncertainty_high": round(float(1 - np.percentile(bq[:, i], 10)), 4),
                "risk_level": cls[i], "filter_status": status,
                "historical_comparable_accuracy": hist["success_rate"], "historical_comparable_n": hist["n"],
                "risk_factors_increasing": up, "risk_factors_decreasing": down, "missing_information": missing,
                "data_quality": quality, "policy": art["policy"], "meta_model_validated": art["meta_validated"],
                "artifact_version": art["version"], "last_updated": s.get("generated_at")})
    return {"league": league_id, "generated_at": now_utc_iso(), "policies": policies,
            "rows": sorted(out_rows, key=lambda x: x["kickoff_utc"])}


def append_log(league_id: str, assessed: list[dict]) -> int:
    """Append-only: a row is added only when a match's assessment changed;
    existing rows are never rewritten."""
    path = OUT / f"{league_id}_meta_prospective_log.csv"
    prev = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=LOG_COLUMNS)
    last = prev.groupby("match_id").tail(1).set_index("match_id") if len(prev) else pd.DataFrame()
    new = []
    horizon = pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=LOG_HORIZON_DAYS)
    for r in assessed:
        if pd.Timestamp(r["kickoff_utc"]) > horizon:
            continue
        key = (r["regime"], r["original_outcome"], round(r["meta_failure_probability"], 4), r["artifact_version"])
        if r["match_id"] in last.index:
            l = last.loc[r["match_id"]]
            if (l["regime"], l["selected"], round(float(l["meta_failure_probability"]), 4), l["artifact_version"]) == key:
                continue
        new.append({"logged_at": now_utc_iso(), "league": league_id, "match_id": r["match_id"], "kickoff_utc": r["kickoff_utc"],
                    "home_team": r["home_team"], "away_team": r["away_team"], "regime": r["regime"], "selected": r["original_outcome"],
                    "base_probability": r["base_win_probability"], "meta_failure_probability": r["meta_failure_probability"],
                    "risk_level": r["risk_level"], "filter_status": r["filter_status"], "policy": r["policy"],
                    "artifact_version": r["artifact_version"]})
    if new:
        OUT.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(new, columns=LOG_COLUMNS).to_csv(path, mode="a", header=not path.exists(), index=False)
    return len(new)


def prospective_scores(league_id: str, rows: pd.DataFrame) -> dict:
    """Last assessment logged before kickoff, matched to the real result."""
    path = OUT / f"{league_id}_meta_prospective_log.csv"
    if not path.exists():
        return {"n": 0}
    log = pd.read_csv(path)
    log = log[pd.to_datetime(log["logged_at"], utc=True) < pd.to_datetime(log["kickoff_utc"], utc=True)]
    last = log.groupby("match_id").tail(1)
    done = rows[rows["status"].eq("completed")][["match_id", "actual_result"]]
    j = last.merge(done, on="match_id")
    j = j[j["actual_result"].notna()]
    if j.empty:
        return {"n": 0}
    y = (j["actual_result"] != j["selected"]).astype(float).to_numpy()
    q = j["meta_failure_probability"].to_numpy(float)
    by = j.assign(y=y).groupby("risk_level").agg(n=("y", "size"), success_rate=("y", lambda s: 1 - s.mean())).reset_index()
    return {"n": int(len(j)), "accuracy": float(1 - y.mean()), "brier": float(np.mean((q - y) ** 2)),
            "mean_predicted_success": float(1 - q.mean()), "by_risk_level": by.to_dict("records")}


def performance_summary(prospective: dict) -> dict:
    leagues = {}
    for lg in LEAGUES:
        leagues[lg] = {}
        for regime in ("market", "model"):
            p = OUT / f"{lg}_{regime}_evaluation.json"
            if p.exists():
                leagues[lg][regime] = json.loads(p.read_text())
        leagues[lg]["prospective"] = prospective.get(lg, {"n": 0})
    return {"generated_at": now_utc_iso(), "leagues": leagues,
            "note": "Historical figures are walk-forward backtests; 'prospective' counts only assessments logged before kickoff."}


def main(leagues: list[str] | None = None) -> None:
    prospective = {}
    for lg in leagues or LEAGUES:
        try:
            res = assess_league(lg)
            n_new = append_log(lg, res["rows"])
            prospective[lg] = prospective_scores(lg, load_rows(lg))
            res["prospective"] = prospective[lg]
            (DASHBOARD / f"{lg}_meta_assessment.json").write_text(json.dumps(res, indent=1, default=str))
            print(f"{lg:10} assessed {len(res['rows'])} upcoming games, {n_new} new log rows, prospective n={prospective[lg]['n']}")
        except Exception as e:  # never block the primary pipeline
            print(f"::warning::meta assessment failed for {lg}: {type(e).__name__}: {e}")
    from src.meta.evaluate import _jsonable
    (DASHBOARD / "meta_performance.json").write_text(json.dumps(_jsonable(performance_summary(prospective)), indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
