"""NFL team ratings on expected points added (EPA) per play -- the
efficiency measure leading public NFL models are built on.

From src/data_collection/collect_nflverse_epa.py (offensive EPA per play
for each team-game). Fitted like src/models/margin_rating.py (recency
half-life, ridge on team terms, extreme values clipped to the 5th-95th
percentile):

    epa(offence, game) = base + home_edge * home + offence[team] + defence[opponent]

A game's predicted EPA edge is the home side's predicted offensive EPA per
play minus the away side's. src/evaluation/nfl_epa_test.py turns that edge
(together with the margin rating) into a point margin with a regression
fitted on earlier games only. Settings fixed in advance (2026-12-02).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse

from src.models.margin_rating import HALF_LIFE_DAYS, MARGIN_CAP_PERCENTILE, MAX_HISTORY_DAYS, RIDGE_LAMBDA


@dataclass
class EpaRatings:
    offence: dict[str, float]
    defence: dict[str, float]
    base: float
    home_edge: float


def add_epa(games: pd.DataFrame, epa: pd.DataFrame) -> pd.DataFrame:
    """Adds home_off_epa / away_off_epa to games whose match_id embeds an
    nflverse game id (NFL2627_W01_2021_01_DAL_TB -> 2021_01_DAL_TB)."""
    g = games.copy()
    g["game_id"] = g["match_id"].str.split("_", n=2).str[2]
    wide = epa.pivot_table(index="game_id", columns="side", values="off_epa_per_play", aggfunc="first")
    wide = wide.rename(columns={"home": "home_off_epa", "away": "away_off_epa"})
    return g.merge(wide, left_on="game_id", right_index=True, how="left")


def fit(games: pd.DataFrame, as_of: pd.Timestamp, league_id: str = "nfl") -> EpaRatings:
    past = games[(games["date"] < as_of) & (games["date"] >= as_of - pd.Timedelta(days=MAX_HISTORY_DAYS))]
    past = past.dropna(subset=["home_off_epa", "away_off_epa"])
    if len(past) < 10:
        return EpaRatings({}, {}, 0.0, 0.0)
    teams = pd.Index(pd.unique(pd.concat([past["home_team"], past["away_team"]])))
    n, t = len(past), len(teams)
    hi, ai = teams.get_indexer(past["home_team"]), teams.get_indexer(past["away_team"])
    home_col = (~past["neutral"].to_numpy(bool)).astype(float) if "neutral" in past else np.ones(n)
    y = np.concatenate([past["home_off_epa"].to_numpy(float), past["away_off_epa"].to_numpy(float)])
    lo, hi_cap = np.percentile(y, [100 - MARGIN_CAP_PERCENTILE, MARGIN_CAP_PERCENTILE])
    y = np.clip(y, lo, hi_cap)
    w = np.tile(0.5 ** ((as_of - past["date"]).dt.days.to_numpy(float) / HALF_LIFE_DAYS[league_id]), 2)
    r = np.arange(2 * n)
    rows = np.concatenate([r, r, r, r])
    cols = np.concatenate([np.concatenate([hi, ai]), np.concatenate([ai, hi]) + t, np.full(2 * n, 2 * t), np.full(2 * n, 2 * t + 1)])
    vals = np.concatenate([np.ones(2 * n), np.ones(2 * n), np.ones(2 * n), np.concatenate([home_col, np.zeros(n)])])
    X = sparse.csr_matrix((vals, (rows, cols)), shape=(2 * n, 2 * t + 2))
    XtW = X.T.multiply(w).tocsr()
    A = (XtW @ X).toarray()
    # Ridge strength is in full-weight-game units, so it means the same
    # thing ("2 average games") whatever the outcome's scale.
    A[np.arange(2 * t), np.arange(2 * t)] += RIDGE_LAMBDA
    beta = np.linalg.solve(A, XtW @ y)
    return EpaRatings(dict(zip(teams, beta[:t])), dict(zip(teams, beta[t:2 * t])), float(beta[2 * t]), float(beta[2 * t + 1]))


def epa_edge(e: EpaRatings, home: str, away: str, neutral: bool = False) -> float:
    """Home predicted offensive EPA/play minus away's."""
    h = e.base + (0.0 if neutral else e.home_edge) + e.offence.get(home, 0.0) + e.defence.get(away, 0.0)
    a = e.base + e.offence.get(away, 0.0) + e.defence.get(home, 0.0)
    return h - a
