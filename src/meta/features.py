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

from src.meta import matchup
from src.meta.config import CONTINENTAL, SOCCER_DOMESTIC, US

CONFIDENCE = ["p_sel", "p_gap", "entropy", "p_draw", "sel_home"]
DISAGREEMENT = ["model_minus_published", "model_agrees"]
CONTEXT_ALL = ["team_games", "early_season"]
CONTEXT_US = ["neutral", "rest_diff", "sel_b2b", "opp_b2b"]
# v2 (proposal filters 2 and 5): line movement toward/against the pick,
# bookmaker dispersion, Elo disagreement and spread across models.
MOVEMENT, DISPERSION = ["movement"], ["dispersion"]
ELO = ["elo_minus_published", "ensemble_sd"]
MOVEMENT_LEAGUES = set(SOCCER_DOMESTIC) | {"nba", "ncaab"}  # leagues with a real earlier price in history


def feature_families(league_id: str, regime: str) -> dict[str, list[str]]:
    conf = [c for c in CONFIDENCE if not (c == "p_draw" and league_id in US)]
    fams = {"confidence": conf}
    if regime == "market" and league_id not in CONTINENTAL:
        fams["disagreement"] = DISAGREEMENT
    fams["context"] = CONTEXT_ALL + (CONTEXT_US if league_id in US else [])
    market_signals = []
    if regime == "market" and league_id in MOVEMENT_LEAGUES:
        market_signals += MOVEMENT
    if regime == "market" and league_id in SOCCER_DOMESTIC:
        market_signals += DISPERSION
    if market_signals:
        fams["market_signals"] = market_signals
    if league_id in US:
        fams["model_spread"] = ELO
    fams["matchup"] = matchup.features_for(league_id)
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


def _pick(arr: np.ndarray, idx: np.ndarray) -> np.ndarray:
    return arr[np.arange(len(idx)), idx]


def _cols(d: pd.DataFrame, prefix: str) -> np.ndarray:
    names = [f"{prefix}_home", f"{prefix}_draw", f"{prefix}_away"]
    if not all(c in d for c in names):
        return np.full((len(d), 3), np.nan)
    return d[names].apply(pd.to_numeric, errors="coerce").to_numpy(float)


def add_features(df: pd.DataFrame, league_id: str, games: pd.DataFrame, team_profile_games: pd.DataFrame | None = None) -> pd.DataFrame:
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
    # v2 market signals (NaN where the league has no such history; the
    # estimator fills NaN with its training median)
    e = _cols(d, "e")
    # capped: a few recorded opening prices are clearly wrong (50-point moves)
    d["movement"] = np.clip(_pick(p, idx) - _pick(e, idx), -0.25, 0.25)
    d["dispersion"] = _pick(_cols(d, "disp"), idx)
    odds = _cols(d, "odds")
    d["odds_sel"] = _pick(odds, idx)
    if league_id in US and "elo_home" in d:
        eh = pd.to_numeric(d["elo_home"], errors="coerce").to_numpy(float)
        elo_sel = np.where(idx == 0, eh, 1 - eh)
        d["elo_minus_published"] = elo_sel - d["p_sel"].to_numpy()
        stack = np.column_stack([d["p_sel"].to_numpy(), m_sel, elo_sel])
        with np.errstate(invalid="ignore"):
            d["ensemble_sd"] = np.nanstd(stack, axis=1)
    else:
        d["elo_minus_published"], d["ensemble_sd"] = np.nan, np.nan
    d = matchup.add_matchup_features(d, league_id, team_profile_games)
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

