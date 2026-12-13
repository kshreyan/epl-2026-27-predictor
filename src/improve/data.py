"""One table per league for the improvement loop: what we published before
kickoff, the raw model output behind it, the market's price, the result,
and the match's own stats.

- history_rows(): walk-forward out-of-sample MODEL probabilities for past
  seasons, rebuilt by the pick-reliability engine (src/meta/history.py) the
  same way each league's live model is built. Training data only.
- live_rows(): this season's predictions file. Raw model probabilities come
  from the improvement log (data/outputs/improve/{league}_prediction_log.csv,
  written by apply.py) when a correction was applied, otherwise from the
  row's model-only columns (which ARE the raw output then). Market
  probabilities: the row's own odds columns (UEFA, US sports) or, for the
  domestic leagues, the last pre-kickoff market price in their ledger.
- match_stats(): xG and shots (PitchAPI) for soccer; final margin for US
  sports comes straight from the result columns.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path  # noqa: E402

OUT = REPO_ROOT / "data" / "outputs"
RAW = REPO_ROOT / "data" / "raw"
IMPROVE_OUT = OUT / "improve"
TWO_WAY = {"nfl", "nba", "ncaaf", "ncaab"}
DOMESTIC = {"epl", "la_liga", "serie_a", "bundesliga", "ligue_1"}
LEAGUES = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1", "ucl", "uel", "uecl", "nfl", "nba", "ncaaf", "ncaab"]
PRE_KICKOFF_SOURCES = {"pre_kickoff", "ledger_pre_kickoff"}
OUTCOME_INDEX = {"home_win": 0, "draw": 1, "away_win": 2}
RAW_COLS = ["raw_home_win", "raw_draw", "raw_away_win"]


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _normalize(P: np.ndarray, two_way: bool) -> np.ndarray:
    """Rows summing to 1, with every possible outcome at least
    probability_guard.FLOOR (0.5%) -- exactly what publishing does today.
    A raw 0 from before that floor existed (2026-12-03, e.g. Nottingham
    Forest v Coventry) would otherwise dominate every comparison; the
    post-mortem still scores what was actually published."""
    from src.utils.probability_guard import FLOOR
    P = np.where(np.isnan(P), 0.0, P).astype(float)
    P = np.clip(P, 0, None)
    if two_way:
        P[:, 1] = np.clip(P[:, 1], 0, 0.05)
        cols = [0, 2]
    else:
        cols = [0, 1, 2]
    s = P.sum(axis=1, keepdims=True)
    P = P / np.where(s > 0, s, 1)
    for _ in range(3):
        P[:, cols] = np.maximum(P[:, cols], FLOOR)
        P = P / P.sum(axis=1, keepdims=True)
    return P


def history_rows(league_id: str) -> pd.DataFrame:
    from src.meta import history
    h = history.build(league_id)
    h = h[h["regime"] == "model"].dropna(subset=["p_home", "p_away", "actual_result"]).copy()
    out = pd.DataFrame({
        "source": "history", "match_id": "", "season": h["season"].astype(str), "date": pd.to_datetime(h["date"]),
        "home_team": h["home_team"], "away_team": h["away_team"],
        "p_home": h["p_home"].astype(float), "p_draw": h["p_draw"].fillna(0).astype(float), "p_away": h["p_away"].astype(float),
        "actual": h["actual_result"].map(OUTCOME_INDEX),
    }).dropna(subset=["actual"])
    out["actual"] = out["actual"].astype(int)
    P = _normalize(out[["p_home", "p_draw", "p_away"]].to_numpy(float), league_id in TWO_WAY)
    out[["p_home", "p_draw", "p_away"]] = P
    return out.reset_index(drop=True)


def _domestic_market(league_id: str) -> pd.DataFrame:
    """Last pre-kickoff market price per match from the domestic ledger."""
    path = OUT / league_path(league_id, "2026_27_prediction_ledger.csv")
    if not path.exists():
        return pd.DataFrame(columns=["match_id", "mk_home", "mk_draw", "mk_away"])
    lg = pd.read_csv(path, usecols=["match_id", "kickoff_utc", "generated_at", "market_available",
                                    "market_home_win_prob", "market_draw_prob", "market_away_win_prob"])
    lg = lg[lg["market_available"].astype(str).str.lower() == "true"]
    lg = lg[pd.to_datetime(lg["generated_at"], utc=True) <= pd.to_datetime(lg["kickoff_utc"], utc=True)]
    lg = lg.sort_values("generated_at").groupby("match_id").tail(1)
    return lg.rename(columns={"market_home_win_prob": "mk_home", "market_draw_prob": "mk_draw",
                              "market_away_win_prob": "mk_away"})[["match_id", "mk_home", "mk_draw", "mk_away"]]


def prediction_log(league_id: str) -> pd.DataFrame:
    path = IMPROVE_OUT / f"{league_id}_prediction_log.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["match_id"] + RAW_COLS)


def live_rows(league_id: str) -> pd.DataFrame:
    """Every row of this season's predictions file (completed and
    scheduled), with raw / published / market probabilities aligned."""
    path = OUT / league_path(league_id, "2026_27_match_predictions.csv")
    d = pd.read_csv(path, dtype=str, keep_default_na=False)
    two_way = league_id in TWO_WAY
    model = np.column_stack([_num(d[f"{k}_prob_model_only"]) for k in ("home_win", "draw", "away_win")])
    mk_applied = d["market_blend_applied"].str.lower().eq("true").to_numpy()
    integ = np.column_stack([_num(d[f"{k}_prob_market_integrated"]) for k in ("home_win", "draw", "away_win")])
    published = np.where(mk_applied[:, None], integ, model)

    out = pd.DataFrame({
        "source": "live", "match_id": d["match_id"], "season": "2026-27", "date": pd.to_datetime(d["date"]),
        "kickoff_utc": d["kickoff_utc"], "status": d["status"], "prediction_source": d.get("prediction_source", ""),
        "home_team": d["home_team"], "away_team": d["away_team"],
        "home_score": _num(d["actual_home_goals"]), "away_score": _num(d["actual_away_goals"]),
        "actual": d["actual_result"].map(OUTCOME_INDEX),
    })
    P_model = _normalize(model.copy(), two_way)
    out[["model_home", "model_draw", "model_away"]] = P_model
    out[["pub_home", "pub_draw", "pub_away"]] = published  # as published (may hold a pre-floor 0)

    log = prediction_log(league_id)
    corr_cols = ["corrected_home_win", "corrected_draw", "corrected_away_win"]
    for c in corr_cols:
        if c not in log:
            log[c] = np.nan
    merged = out[["match_id"]].merge(log[["match_id"] + RAW_COLS + corr_cols], on="match_id", how="left")
    raw = merged[RAW_COLS].to_numpy(float)
    # The log's raw values only describe this row if the row still carries
    # the corrected values apply.py wrote (the predictor may have rewritten
    # it, with fresh raw output, since).
    same = np.all(np.abs(merged[corr_cols].to_numpy(float) - model) < 6e-5, axis=1)
    has_raw = ~np.isnan(raw).any(axis=1) & same
    P_raw = np.where(has_raw[:, None], _normalize(np.nan_to_num(raw), two_way), P_model)
    out[["p_home", "p_draw", "p_away"]] = P_raw

    # market fair probabilities
    if {"market_home_odds", "market_away_odds"} <= set(d.columns):
        odds = np.column_stack([_num(d[c]) for c in ("market_home_odds", "market_draw_odds", "market_away_odds")])
        inv = np.where(odds > 1, 1 / odds, np.nan)
        if two_way:
            inv[:, 1] = 0.0
        ok = ~np.isnan(inv[:, [0, 2]]).any(axis=1) & (two_way | ~np.isnan(inv[:, 1]))
        with np.errstate(invalid="ignore", divide="ignore"):
            fair = inv / np.nansum(inv, axis=1, keepdims=True)
        out[["mk_home", "mk_draw", "mk_away"]] = np.where(ok[:, None], fair, np.nan)
        out[["odds_home", "odds_draw", "odds_away"]] = np.where(ok[:, None], odds, np.nan)
    elif league_id in DOMESTIC:
        out = out.merge(_domestic_market(league_id), on="match_id", how="left")
        out[["odds_home", "odds_draw", "odds_away"]] = np.nan  # ledger keeps fair probabilities, not prices
    else:
        out[["mk_home", "mk_draw", "mk_away"]] = np.nan
        out[["odds_home", "odds_draw", "odds_away"]] = np.nan
    return out


def scored_live_rows(league_id: str) -> pd.DataFrame:
    """Completed matches with an honest pre-kickoff prediction."""
    d = live_rows(league_id)
    d = d[(d["status"] == "completed") & d["prediction_source"].isin(PRE_KICKOFF_SOURCES) & d["actual"].notna()].copy()
    d["actual"] = d["actual"].astype(int)
    return d.reset_index(drop=True)


def match_stats(league_id: str) -> pd.DataFrame:
    """Soccer xG/shots per (date, home, away); empty for US sports."""
    path = RAW / league_path(league_id, "xg_pitchapi.csv")
    if league_id in TWO_WAY or not path.exists():
        return pd.DataFrame(columns=["date", "home_team", "away_team", "home_xg", "away_xg", "home_shots", "away_shots"])
    x = pd.read_csv(path, usecols=["date", "home_team", "away_team", "home_xg", "away_xg", "home_shots", "away_shots"])
    x["date"] = pd.to_datetime(x["date"])
    return x.drop_duplicates(["date", "home_team", "away_team"])
