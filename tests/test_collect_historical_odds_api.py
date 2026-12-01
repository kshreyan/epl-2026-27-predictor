"""Historical Odds API event matching (collect_historical_odds_api.py)."""
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.collect_historical_odds_api import match_events  # noqa: E402


def _day(*pairs):
    return pd.DataFrame([{"match_id": f"M{i}", "home_team": h, "away_team": a} for i, (h, a) in enumerate(pairs)])


def test_exact_then_fuzzy_matching():
    day = _day(("Inter Milan", "Arsenal"), ("Lille", "Real Madrid"))
    events = [{"home_team": "Internazionale Milano", "away_team": "Arsenal"},
              {"home_team": "LOSC Lille", "away_team": "Real Madrid"}]
    out = match_events(day, events, "ucl")
    assert out["M0"]["home_team"] == "Internazionale Milano"
    assert out["M1"]["home_team"] == "LOSC Lille"


def test_never_maps_a_known_team_onto_a_different_known_team():
    """Neutral-site game listed home/away the other way round by the API:
    matching it would invert the prices."""
    day = _day(("North Carolina Tar Heels", "South Carolina Gamecocks"))
    events = [{"home_team": "South Carolina Gamecocks", "away_team": "North Carolina Tar Heels"}]
    assert match_events(day, events, "ncaaf") == {}


def test_ambiguous_fuzzy_candidates_are_dropped():
    day = _day(("Team Alpha United", "Team Beta City"))
    events = [{"home_team": "Team Alpha Utd", "away_team": "Team Beta Cty"},
              {"home_team": "Team Alpha Unite", "away_team": "Team Beta Citi"}]
    assert match_events(day, events, "ucl") == {}
