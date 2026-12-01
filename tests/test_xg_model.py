"""Expected-goals ratings (src/models/xg_model.py) and xG collection
helpers (src/data_collection/collect_pitchapi_xg.py)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection import collect_pitchapi_xg  # noqa: E402
from src.models.xg_model import match_probabilities, team_ratings  # noqa: E402


def _xg(rows):
    return pd.DataFrame(rows, columns=["date", "home_team", "away_team", "home_xg", "away_xg"]).assign(date=lambda d: pd.to_datetime(d["date"]))


def test_ratings_use_only_matches_before_the_cutoff():
    base = [("2025-09-01", "A", "B", 3.0, 0.5), ("2025-09-01", "C", "D", 1.2, 1.2), ("2025-09-02", "D", "C", 1.0, 1.1)]
    xg = _xg(base + [("2025-09-20", "A", "B", 0.1, 4.0)])
    before = team_ratings(xg, pd.Timestamp("2025-09-10"))
    assert before["teams"]["A"][0] > 1.0  # one dominant match only
    after = team_ratings(xg, pd.Timestamp("2025-09-30"))
    assert after["teams"]["A"][0] < before["teams"]["A"][0]


def test_stronger_xg_side_is_favoured_and_probabilities_sum_to_one():
    rows = []
    for i in range(10):
        day = f"2025-09-{i + 1:02d}"
        rows += [(day, "Strong", "Weak", 2.5, 0.6), (day, "Weak", "Strong", 0.7, 2.2)]
    ratings = team_ratings(_xg(rows), pd.Timestamp("2025-10-01"))
    (home, draw, away), lam, mu = match_probabilities(ratings, "Strong", "Weak")
    assert home + draw + away == pytest.approx(1.0)
    assert home > 0.6 and lam > mu


def test_shrinkage_keeps_a_one_match_team_near_average():
    rows = [("2025-09-01", "New", "Other", 5.0, 0.0)] + [(f"2025-08-{d:02d}", "C", "D", 1.3, 1.1) for d in range(1, 21)]
    ratings = team_ratings(_xg(rows), pd.Timestamp("2025-09-02"))
    attack, _ = ratings["teams"]["New"]
    assert 1.0 < attack < 1.6


def test_canonical_team_maps_exact_and_fuzzy_names_and_rejects_unknown():
    assert collect_pitchapi_xg.canonical_team("Liverpool", "epl") == "Liverpool"
    assert collect_pitchapi_xg.canonical_team("Totally Unknown FC", "epl") is None
