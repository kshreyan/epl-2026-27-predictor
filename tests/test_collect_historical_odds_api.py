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


def test_only_unmatched_refetches_just_the_gap_dates_and_keeps_existing_rows(tmp_path, monkeypatch):
    import src.data_collection.collect_historical_odds_api as c
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    pd.DataFrame({"match_id": ["A", "B", "C"], "season": ["2023-24"] * 3, "date": ["2023-10-05", "2023-10-05", "2023-10-26"],
                  "home_team": ["Lille", "Ballkani", "Lille"], "away_team": ["Ajax", "GNK Dinamo", "Ajax"]}
                 ).to_csv(raw / "uecl_historical_matches.csv", index=False)
    pd.DataFrame([{"match_id": "A", "season": "2023-24", "date": "2023-10-05", "home_team": "Lille", "away_team": "Ajax",
                   "home_odds": 1.5, "draw_odds": 4.0, "away_odds": 6.0},
                  {"match_id": "C", "season": "2023-24", "date": "2023-10-26", "home_team": "Lille", "away_team": "Ajax",
                   "home_odds": 1.6, "draw_odds": 4.0, "away_odds": 5.0}]).to_csv(raw / "uecl_historical_odds_api.csv", index=False)
    fetched = []

    def fake_snapshot(league_id, date):
        fetched.append(date)
        ev = {"home_team": "Lille", "away_team": "Ajax", "commence_time": f"{date}T19:00:00Z",
              "bookmakers": [{"markets": [{"key": "h2h", "outcomes": [{"name": "Lille", "price": 1.7}, {"name": "Ajax", "price": 4.5},
                                                                       {"name": "Draw", "price": 3.9}]}]}]}
        return {"timestamp": "t", "data": [ev]}

    monkeypatch.setattr(c, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(c, "fetch_snapshot", fake_snapshot)
    c.main("uecl", "2023-07-01", only_unmatched=True)
    assert fetched == ["2023-10-05"]  # 10-26 is complete, never re-fetched
    out = pd.read_csv(raw / "uecl_historical_odds_api.csv").set_index("match_id")
    assert set(out.index) == {"A", "C"} and out.loc["C", "home_odds"] == 1.6 and out.loc["A", "home_odds"] == 1.7
    un = pd.read_csv(raw / "uecl_historical_odds_api_unmatched.csv")
    assert list(un["match_id"]) == ["B"] and "Lille v Ajax" in un.loc[0, "snapshot_events_that_day"]
