"""Possession-based (tempo-free) ratings for NBA and NCAA basketball --
the approach behind KenPom-style college ratings.

From team box scores (src/data_collection/collect_espn_team_boxscores.py):
    possessions = mean over both teams of FGA - OREB + TOV + 0.475 * FTA
    efficiency  = points per 100 possessions

Fitted like src/models/margin_rating.py (same recency half-life, ridge
strength, 95th-percentile cap, venue-based neutral sites):
    efficiency(team, game) = base + home_edge * home + offence[team] + defence[opponent]
    possessions(game)      = pace_base + pace[home] + pace[away]
Prediction for a game:
    margin = (eff_home - eff_away) / 100 * possessions
    total  = (eff_home + eff_away) / 100 * possessions
Win probability Phi(margin / sigma) with sigma from out-of-sample
residuals, as for the margin rating. Settings fixed in advance
(2026-12-02); see src/evaluation/efficiency_test.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse

from src.models.margin_rating import HALF_LIFE_DAYS, MARGIN_CAP_PERCENTILE, MAX_HISTORY_DAYS, RIDGE_LAMBDA

FTA_WEIGHT = 0.475


@dataclass
class EfficiencyRatings:
    offence: dict[str, float]
    defence: dict[str, float]
    base: float
    home_edge: float
    pace: dict[str, float]
    pace_base: float
    fit_sigma_margin: float
    fit_sigma_total: float
    as_of: pd.Timestamp


def add_possessions(games: pd.DataFrame, box: pd.DataFrame) -> pd.DataFrame:
    """Joins team box scores onto games (match_id) and adds possessions
    and both sides' efficiency; games without a usable box score get NaN."""
    b = box[box["side"].isin(["home", "away"])].copy()
    b["poss"] = b["fga"] - b["oreb"] + b["tov"] + FTA_WEIGHT * b["fta"]
    wide = b.pivot_table(index="match_id", columns="side", values="poss", aggfunc="first")
    wide = wide.rename(columns={"home": "home_poss_raw", "away": "away_poss_raw"})
    out = games.merge(wide, left_on="match_id", right_index=True, how="left")
    out["possessions"] = (out["home_poss_raw"] + out["away_poss_raw"]) / 2
    out["home_eff"] = 100 * out["home_score"] / out["possessions"]
    out["away_eff"] = 100 * out["away_score"] / out["possessions"]
    return out


def _ridge(X: sparse.csr_matrix, y: np.ndarray, w: np.ndarray, n_shrunk: int) -> np.ndarray:
    XtW = X.T.multiply(w).tocsr()
    A = (XtW @ X).toarray()
    A[np.arange(n_shrunk), np.arange(n_shrunk)] += RIDGE_LAMBDA
    return np.linalg.solve(A, XtW @ y)


def fit(games: pd.DataFrame, as_of: pd.Timestamp, league_id: str) -> EfficiencyRatings:
    """`games` from add_possessions plus a `neutral` column; uses only
    games strictly before `as_of` that have possessions."""
    past = games[(games["date"] < as_of) & (games["date"] >= as_of - pd.Timedelta(days=MAX_HISTORY_DAYS))]
    past = past[past["possessions"].notna() & (past["possessions"] > 0)]
    if len(past) < 10:
        return EfficiencyRatings({}, {}, 100.0, 0.0, {}, 70.0, 12.0, 20.0, as_of)
    teams = pd.Index(pd.unique(pd.concat([past["home_team"], past["away_team"]])))
    n, t = len(past), len(teams)
    hi, ai = teams.get_indexer(past["home_team"]), teams.get_indexer(past["away_team"])
    home_col = (~past["neutral"].to_numpy(bool)).astype(float)
    w_game = 0.5 ** ((as_of - past["date"]).dt.days.to_numpy(float) / HALF_LIFE_DAYS[league_id])

    eff = np.concatenate([past["home_eff"].to_numpy(float), past["away_eff"].to_numpy(float)])
    lo, hi_cap = np.percentile(eff, [100 - MARGIN_CAP_PERCENTILE, MARGIN_CAP_PERCENTILE])
    y = np.clip(eff, lo, hi_cap)
    r = np.arange(2 * n)
    rows = np.concatenate([r, r, r, r])
    cols = np.concatenate([np.concatenate([hi, ai]), np.concatenate([ai, hi]) + t, np.full(2 * n, 2 * t), np.full(2 * n, 2 * t + 1)])
    vals = np.concatenate([np.ones(2 * n), np.ones(2 * n), np.ones(2 * n), np.concatenate([home_col, np.zeros(n)])])
    beta = _ridge(sparse.csr_matrix((vals, (rows, cols)), shape=(2 * n, 2 * t + 2)), y, np.tile(w_game, 2), 2 * t)
    offence, defence = dict(zip(teams, beta[:t])), dict(zip(teams, beta[t:2 * t]))

    poss = past["possessions"].to_numpy(float)
    r = np.arange(n)
    Xp = sparse.csr_matrix((np.concatenate([np.ones(n), np.ones(n), np.ones(n)]),
                            (np.concatenate([r, r, r]), np.concatenate([hi, ai, np.full(n, t)]))), shape=(n, t + 1))
    pb = _ridge(Xp, poss, w_game, t)
    ratings = EfficiencyRatings(offence, defence, float(beta[2 * t]), float(beta[2 * t + 1]), dict(zip(teams, pb[:t])), float(pb[t]),
                                0.0, 0.0, as_of)
    off, dfn, pace = beta[:t], beta[t:2 * t], pb[:t]
    eff_h = beta[2 * t] + beta[2 * t + 1] * home_col + off[hi] + dfn[ai]
    eff_a = beta[2 * t] + off[ai] + dfn[hi]
    p_poss = pb[t] + pace[hi] + pace[ai]
    m_res = (past["home_score"] - past["away_score"]).to_numpy(float) - (eff_h - eff_a) / 100 * p_poss
    t_res = (past["home_score"] + past["away_score"]).to_numpy(float) - (eff_h + eff_a) / 100 * p_poss
    ratings.fit_sigma_margin = float(np.sqrt(np.average(m_res ** 2, weights=w_game)))
    ratings.fit_sigma_total = float(np.sqrt(np.average(t_res ** 2, weights=w_game)))
    return ratings


def predict(e: EfficiencyRatings, home: str, away: str, neutral: bool) -> tuple[float, float]:
    """(predicted home margin, predicted total points)."""
    eff_h = e.base + (0.0 if neutral else e.home_edge) + e.offence.get(home, 0.0) + e.defence.get(away, 0.0)
    eff_a = e.base + e.offence.get(away, 0.0) + e.defence.get(home, 0.0)
    poss = e.pace_base + e.pace.get(home, 0.0) + e.pace.get(away, 0.0)
    return (eff_h - eff_a) / 100 * poss, (eff_h + eff_a) / 100 * poss
