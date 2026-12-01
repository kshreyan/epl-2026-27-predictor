"""Prints the leagues with at least one not-yet-played match kicking off
within the next N hours (space-separated), for the near-kickoff odds
workflow (.github/workflows/near_kickoff_odds.yml) -- so it spends Odds
API credits only on leagues where fresher odds can still change a
published prediction.

Reads each league's published predictions file (whose kickoff_utc is the
re-synced real time -- see refresh_fixture_times.py).

Run: python -m src.data_collection.leagues_kicking_off_soon --hours 3
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import all_league_ids, league_path  # noqa: E402


def leagues_kicking_off_within(hours: float, now: pd.Timestamp | None = None) -> list[str]:
    now = now or pd.Timestamp.now(tz="UTC")
    soon = []
    for league_id in all_league_ids():
        path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")
        if not path.exists():
            continue
        df = pd.read_csv(path, usecols=["kickoff_utc", "status"])
        kickoff = pd.to_datetime(df["kickoff_utc"], utc=True, format="ISO8601")
        upcoming = (df["status"] == "scheduled") & (kickoff > now) & (kickoff <= now + pd.Timedelta(hours=hours))
        if upcoming.any():
            soon.append(league_id)
    return soon


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=float, default=3.0)
    args = parser.parse_args()
    print(" ".join(leagues_kicking_off_within(args.hours)))
