"""ESPN as a second (faster) source of domestic soccer results."""
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection import fetch_espn_soccer_results as espn  # noqa: E402
from src.data_collection import fetch_live_results as flr  # noqa: E402


def _event(home, away, hs, as_, status="STATUS_FULL_TIME", completed=True, date="2026-12-01T20:00Z"):
    return {"date": date, "competitions": [{"status": {"type": {"name": status, "completed": completed}}, "competitors": [
        {"homeAway": "away", "score": str(as_), "team": {"displayName": away}},
        {"homeAway": "home", "score": str(hs), "team": {"displayName": home}}]}]}


def test_scoreboard_keeps_only_finished_matches_with_home_and_away_right():
    data = {"events": [_event("Coventry City", "Ipswich Town", 2, 0),
                       _event("Chelsea", "Arsenal", 1, 1, status="STATUS_IN_PROGRESS", completed=False),
                       _event("Mystery FC", "Chelsea", 3, 1)]}
    matches, unknown = espn.parse_scoreboard(data, "epl")
    assert [(m["home"], m["away"], m["home_goals"], m["away_goals"]) for m in matches] == [("Coventry City", "Ipswich Town", 2, 0)]
    assert unknown == {"Mystery FC"}


def _fixtures():
    return pd.DataFrame({"match_id": ["M_COV_IPS", "M_CHE_ARS"], "home_team": ["Coventry City", "Chelsea"],
                         "away_team": ["Ipswich Town", "Arsenal"],
                         "kickoff_utc": ["2026-12-01T20:00:00+00:00", "2026-11-29T16:30:00+00:00"]})


def test_espn_fills_only_what_football_data_lacks_and_football_data_wins_disagreements(monkeypatch, capsys):
    espn_rows = pd.DataFrame([{"match_id": "M_COV_IPS", "home_goals": 2, "away_goals": 0, "source_name": "espn", "source_timestamp": "t"},
                              {"match_id": "M_CHE_ARS", "home_goals": 9, "away_goals": 9, "source_name": "espn", "source_timestamp": "t"}])
    monkeypatch.setattr(espn, "fetch_espn_results", lambda lg, fx, days: (espn_rows, {"unknown_names": [], "unmatched": []}))
    fd = pd.DataFrame([{"match_id": "M_CHE_ARS", "home_goals": 1, "away_goals": 1, "source_name": "football-data", "source_timestamp": "t"}])
    out = flr.add_espn_results(fd, _fixtures(), "epl").set_index("match_id")
    assert out.loc["M_CHE_ARS", "home_goals"] == 1 and out.loc["M_CHE_ARS", "source_name"] == "football-data"
    assert out.loc["M_COV_IPS", "home_goals"] == 2 and out.loc["M_COV_IPS", "source_name"] == "espn"
    assert "keeping football-data.co.uk's" in capsys.readouterr().out


def test_espn_outage_leaves_football_data_results(monkeypatch, capsys):
    def boom(*a, **k):
        raise ConnectionError("down")
    monkeypatch.setattr(espn, "fetch_espn_results", boom)
    fd = pd.DataFrame([{"match_id": "M_CHE_ARS", "home_goals": 1, "away_goals": 1, "source_name": "fd", "source_timestamp": "t"}])
    out = flr.add_espn_results(fd, _fixtures(), "epl")
    assert list(out["match_id"]) == ["M_CHE_ARS"]
    assert "football-data.co.uk only" in capsys.readouterr().out


def test_league_without_an_espn_feed_is_untouched():
    fd = pd.DataFrame(columns=flr.RESULTS_COLUMNS)
    assert flr.add_espn_results(fd, _fixtures(), "nfl") is fd  # no ESPN soccer feed (uel has one since 2026-12-10)


def test_fetch_maps_scoreboard_to_fixture_ids(monkeypatch):
    class Resp:
        def __init__(self, data):
            self._d = data

        def json(self):
            return self._d

    monkeypatch.setattr(espn, "espn_get", lambda url, params: Resp(
        {"events": [_event("Coventry City", "Ipswich Town", 2, 0)]} if params["dates"] == "20261201" else {"events": []}))
    res, rep = espn.fetch_espn_results("epl", _fixtures(), days=3, today=pd.Timestamp("2026-12-02T12:00Z"))
    assert list(res["match_id"]) == ["M_COV_IPS"] and rep["unmatched"] == []
