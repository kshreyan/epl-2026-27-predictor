"""Margin ratings (src/models/margin_rating.py), the US-sport model tests'
helpers (src/evaluation/team_rating_test.py) and the US sharp-bookmaker
switch (src/evaluation/us_sharp_market_test.py)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation import team_rating_test, us_sharp_market_test  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402


def _games(rows):
    df = pd.DataFrame(rows, columns=["date", "home_team", "away_team", "home_score", "away_score"])
    return df.assign(date=pd.to_datetime(df["date"]), neutral=False)


def _round_robin(strength: dict, days: int = 40, hfa: float = 3.0, seed: int = 0):
    rng = np.random.default_rng(seed)
    teams, rows = list(strength), []
    for d in range(days):
        day = pd.Timestamp("2025-11-01") + pd.Timedelta(days=d)
        for i, h in enumerate(teams):
            a = teams[(i + 1 + d) % len(teams)]
            if a == h:
                continue
            m = hfa + strength[h] - strength[a] + rng.normal(0, 8)
            rows.append((day, h, a, 100 + m / 2, 100 - m / 2))
    return _games(rows)


def test_ratings_recover_strength_order_and_home_advantage():
    g = _round_robin({"A": 8, "B": 2, "C": -3, "D": -7})
    fit = mr.fit(g, pd.Timestamp("2026-01-01"), "nba")
    r = fit.ratings
    assert r["A"] > r["B"] > r["C"] > r["D"]
    assert 1.0 < fit.home_advantage < 5.0


def test_only_games_before_the_cutoff_are_used():
    g = _round_robin({"A": 5, "B": -5}, days=20)
    late = _games([("2026-03-01", "B", "A", 160, 60)])
    both = pd.concat([g, late], ignore_index=True)
    assert mr.fit(both, pd.Timestamp("2026-02-01"), "nba").ratings == pytest.approx(mr.fit(g, pd.Timestamp("2026-02-01"), "nba").ratings)


def test_ridge_keeps_a_one_game_team_near_average():
    g = pd.concat([_round_robin({"A": 5, "B": -5}, days=30), _games([("2025-12-15", "New", "A", 150, 80)])], ignore_index=True)
    r = mr.fit(g, pd.Timestamp("2026-01-01"), "nba").ratings
    assert abs(r["New"]) < 25  # capped margin + shrinkage, not the raw +70


def test_neutral_site_from_usual_home_venue():
    games = pd.DataFrame({"home_team": ["A", "A", "A", "B"], "venue": ["Arena A", "Arena A", "Bahamas", "Arena B"]})
    venues = mr.home_venues(games)
    assert not mr.is_neutral("A", "Arena A", venues)
    assert mr.is_neutral("A", "Bahamas", venues)
    assert not mr.is_neutral("Unknown", "Anywhere", venues)
    assert not mr.is_neutral("A", "", venues)


def test_neutral_game_has_no_home_advantage_and_probabilities_sum_to_one():
    fit = mr.MarginRatings({"A": 4.0, "B": 0.0}, 3.0, 11.0, pd.Timestamp("2026-01-01"))
    assert mr.predicted_margin(fit, "A", "B", neutral=True) == pytest.approx(4.0)
    assert mr.predicted_margin(fit, "A", "B", neutral=False) == pytest.approx(7.0)
    h, t, a = mr.win_probabilities(7.0, 11.0, tie_rate=0.003)
    assert h + t + a == pytest.approx(1.0) and h > a and t == pytest.approx(0.003)


def test_oos_sigma_needs_enough_residuals():
    assert mr.oos_sigma(np.full(10, 5.0), fallback=12.0) == 12.0
    assert mr.oos_sigma(np.full(400, 5.0), fallback=12.0) == pytest.approx(5.0)


def test_rest_days_back_to_back_and_cap():
    g = pd.DataFrame({"date": pd.to_datetime(["2025-11-01", "2025-11-02", "2025-11-10"]),
                      "home_team": ["A", "A", "B"], "away_team": ["B", "C", "A"]})
    out = team_rating_test.rest_days(g)
    assert out["home_rest"].tolist() == [4, 1, 4]  # A: opener, then back-to-back; B: 9 days -> capped
    assert out["away_rest"].tolist() == [4, 4, 4]


def test_offset_logistic_recovers_a_real_effect():
    rng = np.random.default_rng(1)
    x = rng.integers(0, 2, (5000, 1)).astype(float)
    offset = rng.normal(0, 1, 5000)
    y = (rng.uniform(size=5000) < 1 / (1 + np.exp(-(offset - 0.4 * x[:, 0])))).astype(float)
    b = team_rating_test.fit_offset_logistic(x, offset, y)
    assert b[0] == pytest.approx(-0.4, abs=0.1)


def test_model_choice_reads_each_test(tmp_path, monkeypatch):
    monkeypatch.setattr(team_rating_test, "COMPARISON", tmp_path / "c.csv")
    assert team_rating_test.model_choice("nba") == {"base": "elo", "rest": False, "calibrate": True}
    pd.DataFrame([
        {"league_id": "nba", "test": "margin_rating", "adopted": True},
        {"league_id": "nba", "test": "rest", "adopted": False},
        {"league_id": "nba", "test": "calibration", "adopted": False},
        {"league_id": "nfl", "test": "margin_rating", "adopted": False},
    ]).to_csv(tmp_path / "c.csv", index=False)
    assert team_rating_test.model_choice("nba") == {"base": "margin", "rest": False, "calibrate": False}
    assert team_rating_test.model_choice("nfl")["base"] == "elo"
    assert team_rating_test.primary_prefix("nba") == "mr_"


def test_us_market_source_switch(tmp_path, monkeypatch):
    monkeypatch.setattr(us_sharp_market_test, "COMPARISON", tmp_path / "c.csv")
    assert us_sharp_market_test.us_market_source("nba") == "average"
    pd.DataFrame([{"adopted": True}]).to_csv(tmp_path / "c.csv", index=False)
    assert us_sharp_market_test.us_market_source("nba") == "pinnacle"
    assert us_sharp_market_test.us_market_source("epl") == "average"


def test_market_pair_uses_pinnacle_only_when_quoted():
    from src.features.market_devig import DEVIG_METHODS
    fn = DEVIG_METHODS["multiplicative"] if "multiplicative" in DEVIG_METHODS else next(iter(DEVIG_METHODS.values()))
    rows = pd.DataFrame({"bookmaker": ["draftkings", "pinnacle"], "home_odds": [1.8, 1.5], "away_odds": [2.1, 2.7]})
    avg, sharp = us_sharp_market_test.market_pair(rows, fn)
    assert sharp is not None and sharp > avg
    avg2, sharp2 = us_sharp_market_test.market_pair(rows.iloc[:1], fn)
    assert sharp2 is None
