"""ESPN-postponed/cancelled games must carry that status in the fixtures
file. Before 2026-11-30 every game was written "scheduled", so four NCAAB
games ESPN postponed on Nov 14-15 sat "scheduled" with a past kickoff and
looked like results the pipeline had failed to pick up."""
import csv
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection import collect_espn_schedule  # noqa: E402


def _game(event_id: str, status_name: str, completed: bool = False) -> dict:
    return {
        "event_id": event_id, "date": "2026-11-14T16:00Z", "home_team": "Atlanta Hawks", "away_team": "Boston Celtics",
        "home_score": 101 if completed else None, "away_score": 99 if completed else None, "completed": completed,
        "status_name": status_name, "week_number": None, "venue": "Arena",
    }


def test_postponed_and_cancelled_games_keep_espn_status(tmp_path, monkeypatch):
    games = [
        _game("1", "STATUS_SCHEDULED"), _game("2", "STATUS_POSTPONED"),
        _game("3", "STATUS_CANCELED"), _game("4", "STATUS_FINAL", completed=True),
    ]
    monkeypatch.setattr(collect_espn_schedule, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(collect_espn_schedule, "fetch_real_season_games", lambda *a, **k: games)
    monkeypatch.setattr(collect_espn_schedule, "log_data_version", lambda **k: None)

    collect_espn_schedule.main("nba")

    with open(tmp_path / "data" / "raw" / "nba_2026_27_fixtures.csv", newline="") as f:
        status = {r["match_id"].split("_")[2]: r["status"] for r in csv.DictReader(f)}
    assert status == {"1": "scheduled", "2": "postponed", "3": "cancelled", "4": "scheduled"}
    with open(tmp_path / "data" / "raw" / "nba_2026_27_real_results.csv", newline="") as f:
        assert [r["match_id"].split("_")[2] for r in csv.DictReader(f)] == ["4"]
