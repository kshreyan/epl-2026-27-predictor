"""US-sport Elo with a real home advantage and tie rate, and the
calibration probability floor (all fixed 2026-12-01)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.calibration.calibrate_probabilities import PROBABILITY_FLOOR, apply_calibration  # noqa: E402
from src.evaluation.backtest_team_sport import (  # noqa: E402
    home_advantage_from_history,
    team_sport_elo_probabilities,
    tie_rate_from_history,
)


def _games(home_wins: int, away_wins: int, ties: int = 0) -> pd.DataFrame:
    scores = [(2, 1)] * home_wins + [(1, 2)] * away_wins + [(1, 1)] * ties
    return pd.DataFrame(scores, columns=["home_score", "away_score"])


def test_home_advantage_reproduces_the_home_win_rate_for_equal_teams():
    hfa = home_advantage_from_history(_games(60, 40))
    home, _, away = team_sport_elo_probabilities(1500, 1500, hfa, 0.0)
    assert home == pytest.approx(0.60)
    assert home + away == pytest.approx(1.0)


def test_no_home_edge_when_home_and_away_win_equally():
    assert home_advantage_from_history(_games(50, 50, ties=3)) == pytest.approx(0.0)


def test_nfl_ties_use_the_real_tie_rate_not_a_soccer_draw_band():
    train = _games(540, 457, ties=3)
    tie = tie_rate_from_history(train)
    home, draw, away = team_sport_elo_probabilities(1600, 1500, home_advantage_from_history(train), tie)
    assert draw == pytest.approx(0.003)
    assert home + draw + away == pytest.approx(1.0)
    assert home > away


def test_calibration_never_publishes_an_impossible_or_certain_outcome():
    class Iso:
        def __init__(self, value):
            self.value = value

        def predict(self, x):
            return [self.value]

    out = apply_calibration({"home_win": Iso(1.0), "away_win": Iso(0.0)}, {"home_win": 0.97, "away_win": 0.03}, classes=["home_win", "away_win"])
    assert 0 < out["away_win"] < 0.01 and out["home_win"] < 1
    assert out["away_win"] == pytest.approx(PROBABILITY_FLOOR / (1 - PROBABILITY_FLOOR + PROBABILITY_FLOOR))
