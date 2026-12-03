"""Meta-model features -- one definition used for both historical training
rows and live inference rows, so training and serving cannot drift.

Only inputs that exist BOTH in the historical record AND on the live
prediction rows are used (feature-availability matrix in the report):

confidence     p_sel (published probability of the pick), p_gap (pick
               minus runner-up), entropy, p_draw (soccer), sel_home
disagreement   model_minus_published (model-only probability of the pick
               minus the published one) and model_agrees -- market regime
               only, and not UCL (its live model column differs from the
               historical one)
context        team_games (fewer of the two sides' earlier games this
               season), early_season (team_games < 5), and for US sports
               neutral site, rest difference (pick minus opponent, days,
               capped at 4) and pick / opponent on a back-to-back

Not available consistently, so not used: opening prices / line movement
(no opening snapshot is stored for live games), cross-bookmaker
dispersion (no historical per-book prices outside soccer), injuries,
lineups, travel, weather (NFL weather already failed its own test).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.meta.config import US

CONFIDENCE = ["p_sel", "p_gap", "entropy", "p_draw", "sel_home"]
DISAGREEMENT = ["model_minus_published", "model_agrees"]
CONTEXT_ALL = ["team_games", "early_season"]
CONTEXT_US = ["neutral", "rest_diff", "sel_b2b", "opp_b2b"]


def feature_families(league_id: str, regime: str) -> dict[str, list[str]]:
    conf = [c for c in CONFIDENCE if not (c == "p_draw" and league_id in US)]
    fams = {"confidence": conf}
    if regime == "market" and league_id != "ucl":
        fams["disagreement"] = DISAGREEMENT
    fams["context"] = CONTEXT_ALL + (CONTEXT_US if league_id in US else [])
    return fams


def all_features(league_id: str, regime: str) -> list[str]:
    return [c for cols in feature_families(league_id, regime).values() for c in cols]


def team_games_before(rows: pd.DataFrame, games: pd.DataFrame) -> np.ndarray:
    """For each row, min over the two sides of games each played earlier
    in the same season (strictly earlier date: same-day games excluded)."""
    long = pd.concat([games[["season", "date", "home_team"]].rename(columns={"home_team": "team"}),
                      games[["season", "date", "away_team"]].rename(columns={"away_team": "team"})])
    long = long.sort_values("date")
    by = {k: v["date"].to_numpy() for k, v in long.groupby(["season", "team"])}
    out = np.zeros(len(rows))
    for i, (s, d, h, a) in enumerate(rows[["season", "date", "home_team", "away_team"]].itertuples(index=False)):
        dd = np.datetime64(d)
        n = [int(np.searchsorted(by.get((s, t), np.array([], dtype="datetime64[ns]")), dd, side="left")) for t in (h, a)]
        out[i] = min(n)
    return out


def add_features(df: pd.DataFrame, league_id: str, games: pd.DataFrame) -> pd.DataFrame:
    """df needs p_home/p_draw/p_away (published), optional m_* (model-only),
    season/date/home_team/away_team, and for US neutral/home_rest/away_rest."""
    d = df.copy()
    p = d[["p_home", "p_draw", "p_away"]].fillna(0.0).to_numpy(float)
    p = p / p.sum(axis=1, keepdims=True)
    names = np.array(["home_win", "draw", "away_win"])
    idx = p.argmax(axis=1)
    srt = np.sort(p, axis=1)
    d["selected"] = names[idx]
    d["p_sel"] = p[np.arange(len(d)), idx]
    d["p_gap"] = srt[:, -1] - srt[:, -2]
    with np.errstate(divide="ignore", invalid="ignore"):
        d["entropy"] = -np.nansum(np.where(p > 0, p * np.log(p), 0.0), axis=1)
    d["p_draw"] = p[:, 1]
    d["sel_home"] = (idx == 0).astype(float)
    m = d[["m_home", "m_draw", "m_away"]].to_numpy(float) if "m_home" in d else np.full_like(p, np.nan)
    m_sel = m[np.arange(len(d)), idx]
    d["model_minus_published"] = np.where(np.isnan(m_sel), 0.0, m_sel - d["p_sel"])
    d["model_agrees"] = np.where(np.isnan(m_sel), 1.0, (np.nan_to_num(m).argmax(axis=1) == idx).astype(float))
    d["model_available"] = ~np.isnan(m_sel)
    d["team_games"] = team_games_before(d, games)
    d["early_season"] = (d["team_games"] < 5).astype(float)
    if league_id in US:
        hr, ar = d["home_rest"].astype(float).fillna(4).to_numpy(), d["away_rest"].astype(float).fillna(4).to_numpy()
        sel_rest = np.where(idx == 0, hr, ar)
        opp_rest = np.where(idx == 0, ar, hr)
        d["rest_diff"] = sel_rest - opp_rest
        d["sel_b2b"] = (sel_rest <= 1).astype(float)
        d["opp_b2b"] = (opp_rest <= 1).astype(float)
        d["neutral"] = d["neutral"].fillna(False).astype(float)
    if "actual_result" in d:
        d["void"] = d["actual_result"].eq("tie") | d["actual_result"].isna()
        d["model_error"] = np.where(d["void"], np.nan, (d["actual_result"] != d["selected"]).astype(float))
    return d

