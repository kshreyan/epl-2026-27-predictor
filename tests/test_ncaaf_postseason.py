"""Bowl / College Football Playoff coverage (2026-12-08)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data_collection import espn_api  # noqa: E402
from src.models.predict_team_sport_matches import postseason_note  # noqa: E402


def _event(eid, date, home, away, headline, done=False):
    return {"id": eid, "date": date, "competitions": [{
        "status": {"type": {"completed": done, "name": "STATUS_FINAL" if done else "STATUS_SCHEDULED"}},
        "competitors": [{"homeAway": "home", "team": {"displayName": home}, "score": "31" if done else None},
                        {"homeAway": "away", "team": {"displayName": away}, "score": "24" if done else None}],
        "venue": {"fullName": "Some Stadium"}, "neutralSite": True, "notes": [{"headline": headline}]}]}


class _Resp:
    def __init__(self, data):
        self._d = data

    def json(self):
        return self._d


def test_postseason_fetch_keeps_decided_games_in_the_season_window(monkeypatch):
    events = [_event("1", "2026-12-20T17:00Z", "Alabama Crimson Tide", "Cincinnati Bearcats", "Gasparilla Bowl"),
              _event("2", "2027-01-01T17:00Z", "Notre Dame Fighting Irish", "TBD", "College Football Playoff Quarterfinal"),
              _event("3", "2026-03-01T17:00Z", "A", "B", "Spring game"),          # outside the window -> dropped
              _event("4", "2027-01-26T00:30Z", "Georgia Bulldogs", "Texas Longhorns", "National Championship", done=True)]
    monkeypatch.setattr(espn_api, "espn_get", lambda url, params: _Resp({"events": events}))
    g = espn_api.fetch_postseason_games("ncaaf", 2026)
    assert [x["event_id"] for x in g] == ["1", "4"]
    assert g[0]["stage"] == "Gasparilla Bowl" and g[0]["neutral_site"] and g[1]["home_score"] == 31


def test_postseason_predictions_carry_a_label_regular_ones_do_not():
    assert "POSTSEASON (Gasparilla Bowl)" in postseason_note(pd.Series({"stage": "Gasparilla Bowl"}))
    assert postseason_note(pd.Series({"stage": "regular_season"})) == ""
    assert postseason_note(pd.Series({"stage": float("nan")})) == ""
    assert postseason_note(pd.Series({"home_team": "A"})) == ""   # fixtures from before the stage column


def test_reliability_layer_reads_postseason_stages(tmp_path, monkeypatch):
    from src.meta import history, live
    raw = tmp_path / "raw"
    raw.mkdir()
    pd.DataFrame({"match_id": ["R1", "P1"], "stage": ["regular_season", "Gasparilla Bowl"]}).to_csv(raw / "ncaaf_2026_27_fixtures.csv", index=False)
    monkeypatch.setattr(history, "RAW", raw)
    assert live.postseason_stages("ncaaf") == {"P1": "Gasparilla Bowl"}
    assert live.postseason_stages("nba") == {}
