"""Odds API events are matched to the right meeting when two teams play
each other more than once (src/data_collection/collect_odds.py)."""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.collect_odds import match_fixture  # noqa: E402

FIXTURES = [
    {"match_id": "DEC", "home_team": "Boston Celtics", "away_team": "Charlotte Hornets", "kickoff_utc": "2026-12-03T00:30:00+00:00"},
    {"match_id": "JAN", "home_team": "Boston Celtics", "away_team": "Charlotte Hornets", "kickoff_utc": "2027-01-24T00:00:00+00:00"},
    {"match_id": "OTHER", "home_team": "Charlotte Hornets", "away_team": "Boston Celtics", "kickoff_utc": "2026-12-05T00:00:00+00:00"},
]


def test_repeat_pairing_gets_the_meeting_nearest_the_event_time():
    assert match_fixture(FIXTURES, "Boston Celtics", "Charlotte Hornets", "2026-12-03T00:40:00Z")["match_id"] == "DEC"
    assert match_fixture(FIXTURES, "Boston Celtics", "Charlotte Hornets", "2027-01-24T00:00:00Z")["match_id"] == "JAN"


def test_no_meeting_close_enough_or_no_time_is_skipped():
    assert match_fixture(FIXTURES, "Boston Celtics", "Charlotte Hornets", "2026-12-20T00:00:00Z") is None
    assert match_fixture(FIXTURES, "Boston Celtics", "Charlotte Hornets", None) is None


def test_home_and_away_are_not_swapped():
    assert match_fixture(FIXTURES, "Charlotte Hornets", "Boston Celtics", "2026-12-03T00:30:00Z") is None
    assert match_fixture(FIXTURES, "Charlotte Hornets", "Boston Celtics", "2026-12-05T01:00:00Z")["match_id"] == "OTHER"


def test_a_moved_kickoff_within_36_hours_still_matches():
    assert match_fixture(FIXTURES, "Boston Celtics", "Charlotte Hornets", "2026-12-04T00:30:00Z")["match_id"] == "DEC"
