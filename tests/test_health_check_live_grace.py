"""A game still in play is not a stuck result."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import prediction_health_check as hc  # noqa: E402


def test_only_games_past_the_grace_window_are_flagged(monkeypatch):
    now = datetime(2026, 12, 3, 1, 0, tzinfo=timezone.utc)
    flags = []
    monkeypatch.setattr(hc, "flag", lambda *a: flags.append(a))
    rows = [{"match_id": "LIVE", "status": "scheduled", "kickoff_utc": (now - timedelta(hours=1)).isoformat()},
            {"match_id": "STUCK", "status": "scheduled", "kickoff_utc": (now - timedelta(hours=5)).isoformat()}]
    hc.check_freshness("nba", {"generated_at": now.isoformat()}, rows, now)
    assert len(flags) == 1 and "STUCK" in flags[0][3] and "LIVE" not in flags[0][3]
