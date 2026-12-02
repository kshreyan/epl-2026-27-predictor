"""Margin ratings for NFL/NBA/NCAA football/NCAA basketball: a
recency-weighted, ridge-shrunk least-squares rating on point margins
(the Massey/SRS family that KenPom-style college ratings build on).

    margin(home - away) = h * (not neutral) + r_home - r_away + noise

- every earlier game is weighted 0.5 ** (age_days / HALF_LIFE_DAYS), so
  last season fades over the off-season instead of a fixed reversion;
- ratings are shrunk toward 0 (league average) by RIDGE_LAMBDA, in the
  same units as one full-weight game -- a team with little recent
  history stays near average;
- each game's margin is capped at the training games' 95th percentile of
  |margin|, so running up the score on a weak opponent doesn't count
  as much as winning;
- a game is "neutral" (no home advantage) when it isn't played at the
  home team's usual home venue (its most frequent venue as the listed
  home side) -- college basketball plays many neutral-site games and
  the data has no explicit flag;
- win probability = Phi(predicted margin / sigma), sigma measured on
  OUT-OF-SAMPLE residuals (games predicted before being played) once
  enough exist, else the fit's own weighted residual spread. Leagues
  with ties (NFL) give the training tie rate to the tie.

Settings are fixed in advance (2026-12-02), not tuned on the test:
see src/evaluation/team_rating_test.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import norm

HALF_LIFE_DAYS = {"nba": 60.0, "ncaab": 60.0, "nfl": 200.0, "ncaaf": 200.0}
RIDGE_LAMBDA = 2.0
MARGIN_CAP_PERCENTILE = 95
MIN_OOS_RESIDUALS = 300
MAX_HISTORY_DAYS = 3 * 365  # older games carry ~0 weight anyway


@dataclass
class MarginRatings:
    ratings: dict[str, float]
    home_advantage: float
    fit_sigma: float
    as_of: pd.Timestamp


def home_venues(games: pd.DataFrame, venue_col: str = "venue") -> dict[str, str]:
    """Each team's most frequent venue as the listed home side."""
    g = games.dropna(subset=[venue_col])
    g = g[g[venue_col].astype(str).str.len() > 0]
    if g.empty:
        return {}
    return g.groupby("home_team")[venue_col].agg(lambda s: s.value_counts().index[0]).to_dict()


def is_neutral(home_team: str, venue, venues: dict[str, str]) -> bool:
    if venue is None or (isinstance(venue, float) and np.isnan(venue)) or str(venue) == "" or home_team not in venues:
        return False
    return str(venue) != venues[home_team]


def fit(games: pd.DataFrame, as_of: pd.Timestamp, league_id: str) -> MarginRatings:
    """`games`: date, home_team, away_team, home_score, away_score,
    neutral (bool). Uses only games strictly before `as_of`."""
    past = games[(games["date"] < as_of) & (games["date"] >= as_of - pd.Timedelta(days=MAX_HISTORY_DAYS))]
    if len(past) < 10:
        return MarginRatings({}, 0.0, 12.0, as_of)
    teams = pd.Index(pd.unique(pd.concat([past["home_team"], past["away_team"]])))
    n, t = len(past), len(teams)
    hi = teams.get_indexer(past["home_team"])
    ai = teams.get_indexer(past["away_team"])
    margin = (past["home_score"] - past["away_score"]).to_numpy(float)
    cap = float(np.percentile(np.abs(margin), MARGIN_CAP_PERCENTILE))
    y = np.clip(margin, -cap, cap)
    home_col = (~past["neutral"].to_numpy(bool)).astype(float)
    age = (as_of - past["date"]).dt.days.to_numpy(float)
    w = 0.5 ** (age / HALF_LIFE_DAYS[league_id])

    rows = np.concatenate([np.arange(n), np.arange(n), np.arange(n)])
    cols = np.concatenate([hi, ai, np.full(n, t)])
    vals = np.concatenate([np.ones(n), -np.ones(n), home_col])
    X = sparse.csr_matrix((vals, (rows, cols)), shape=(n, t + 1))
    XtW = X.T.multiply(w).tocsr()
    A = (XtW @ X).toarray()
    A[np.arange(t), np.arange(t)] += RIDGE_LAMBDA  # shrink ratings, not the home advantage
    b = XtW @ y
    beta = np.linalg.solve(A, b)
    resid = margin - X @ beta
    fit_sigma = float(np.sqrt(np.average(resid ** 2, weights=w)))
    return MarginRatings(dict(zip(teams, beta[:t])), float(beta[t]), fit_sigma, as_of)


def predicted_margin(m: MarginRatings, home: str, away: str, neutral: bool) -> float:
    return (0.0 if neutral else m.home_advantage) + m.ratings.get(home, 0.0) - m.ratings.get(away, 0.0)


def win_probabilities(mu: float, sigma: float, tie_rate: float = 0.0) -> tuple[float, float, float]:
    p_home = float(norm.cdf(mu / sigma))
    return p_home * (1 - tie_rate), tie_rate, (1 - p_home) * (1 - tie_rate)


def oos_sigma(residuals: np.ndarray, fallback: float) -> float:
    """RMS of out-of-sample residuals once there are enough of them."""
    residuals = residuals[~np.isnan(residuals)]
    return float(np.sqrt(np.mean(residuals ** 2))) if len(residuals) >= MIN_OOS_RESIDUALS else fallback
