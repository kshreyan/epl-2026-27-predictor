"""Champions League: ESPN fills results fixturedownload.com has not posted."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data_collection import fetch_continental_cup_live_results as fcc  # noqa: E402
from src.data_collection import fetch_espn_soccer_results as espn  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402


def _setup(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    pd.DataFrame({"match_id": ["UCL_A", "UCL_B"], "home_team": ["Villarreal", "Viking FK"], "away_team": ["Sabah FK", "Feyenoord"],
                  "kickoff_utc": ["2026-12-08T17:45:00+00:00", "2026-12-08T17:45:00+00:00"]}).to_csv(raw / "ucl_2026_27_fixtures.csv", index=False)
    monkeypatch.setattr(fcc, "REPO_ROOT", tmp_path)


def test_espn_adds_missing_results_and_fixturedownload_wins_disagreements(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch)
    espn_rows = pd.DataFrame([{"match_id": "UCL_A", "home_goals": 2, "away_goals": 0, "source_name": "espn", "source_timestamp": "t"},
                              {"match_id": "UCL_B", "home_goals": 9, "away_goals": 9, "source_name": "espn", "source_timestamp": "t"}])
    monkeypatch.setattr(espn, "fetch_espn_results", lambda lg, fx, days: (espn_rows, {"unknown_names": [], "unmatched": []}))
    fd = [{"match_id": "UCL_B", "home_goals": 1, "away_goals": 1, "source_name": "fixturedownload.com", "source_timestamp": "t"}]
    out = {r["match_id"]: r for r in fcc.with_espn_fallback(fd, "ucl")}
    assert out["UCL_B"]["home_goals"] == 1 and out["UCL_B"]["source_name"] == "fixturedownload.com"
    assert out["UCL_A"]["home_goals"] == 2 and out["UCL_A"]["source_name"] == "espn"
    assert "keeping fixturedownload.com's" in capsys.readouterr().out


def test_espn_outage_keeps_fixturedownload_results(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(espn, "fetch_espn_results", lambda *a, **k: (_ for _ in ()).throw(ConnectionError("down")))
    fd = [{"match_id": "UCL_B", "home_goals": 1, "away_goals": 1, "source_name": "fixturedownload.com", "source_timestamp": "t"}]
    assert [r["match_id"] for r in fcc.with_espn_fallback(fd, "ucl")] == ["UCL_B"]


def test_espn_spellings_resolve():
    assert normalize_team_name("Feyenoord Rotterdam", league_id="ucl") == "Feyenoord"
    assert normalize_team_name("LASK Linz", league_id="ucl") == "LASK"
