"""Prints the leagues with at least one not-yet-played match kicking off
within the next N hours (space-separated), for the near-kickoff odds
workflow (.github/workflows/near_kickoff_odds.yml) -- so it spends Odds
API credits only on leagues where fresher odds can still change a
published prediction.

Reads each league's published predictions file (whose kickoff_utc is the
re-synced real time -- see refresh_fixture_times.py).

--min-odds-age-minutes skips a league whose real odds were fetched more
recently than that (read from the committed data-version manifest), so
the workflow can be scheduled hourly for redundancy -- GitHub skips some
scheduled slots -- while each league is still refreshed only about every
two hours. --final-minutes / --final-min-odds-age-minutes add a final
refresh shortly before each kickoff (see leagues_kicking_off_within).

Run: python -m src.data_collection.leagues_kicking_off_soon --hours 3 --min-odds-age-minutes 100 \
         --final-minutes 45 --final-min-odds-age-minutes 25
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import all_league_ids, league_path  # noqa: E402


MANIFEST = REPO_ROOT / "data" / "versions" / "epl_2026_27_data_version_manifest.csv"


def last_odds_fetch(league_id: str) -> pd.Timestamp | None:
    """When this league's real odds were last fetched from The Odds API."""
    if not MANIFEST.exists():
        return None
    m = pd.read_csv(MANIFEST, usecols=["dataset_name", "source_name", "source_timestamp"])
    m = m[(m["dataset_name"] == f"{league_id}_2026_27_real_odds") & (m["source_name"] == "the-odds-api.com")]
    if m.empty:
        return None
    return pd.to_datetime(m["source_timestamp"], utc=True, format="ISO8601").max()


def next_kickoff(league_id: str, now: pd.Timestamp) -> pd.Timestamp | None:
    """The league's earliest not-yet-played kickoff after `now`."""
    path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")
    if not path.exists():
        return None
    df = pd.read_csv(path, usecols=["kickoff_utc", "status"])
    kickoff = pd.to_datetime(df["kickoff_utc"], utc=True, format="ISO8601")
    upcoming = kickoff[(df["status"] == "scheduled") & (kickoff > now)]
    return None if upcoming.empty else upcoming.min()


def leagues_kicking_off_within(hours: float, now: pd.Timestamp | None = None, min_odds_age_minutes: float = 0,
                               final_minutes: float = 0, final_min_odds_age_minutes: float = 0) -> list[str]:
    """Leagues to refresh now. Two tiers:
    - a kickoff within `hours` and odds at least `min_odds_age_minutes` old;
    - "final call" (added 2026-12-02): a kickoff within `final_minutes` and
      odds at least `final_min_odds_age_minutes` old -- so the last odds
      before a kickoff are minutes old, not up to two hours. Closing prices
      are the most accurate (domestic 2019/20-2025/26: closing average
      0.9705 log loss vs 0.9729 for the earlier pre-match capture)."""
    now = now or pd.Timestamp.now(tz="UTC")
    soon = []
    for league_id in all_league_ids():
        kickoff = next_kickoff(league_id, now)
        if kickoff is None:
            continue
        fetched = last_odds_fetch(league_id)
        age = None if fetched is None else now - fetched
        until = kickoff - now
        regular = until <= pd.Timedelta(hours=hours) and (age is None or age >= pd.Timedelta(minutes=min_odds_age_minutes))
        final = (final_minutes > 0 and until <= pd.Timedelta(minutes=final_minutes)
                 and (age is None or age >= pd.Timedelta(minutes=final_min_odds_age_minutes)))
        if regular or final:
            soon.append(league_id)
    return soon


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=float, default=3.0)
    parser.add_argument("--min-odds-age-minutes", type=float, default=0.0, dest="min_age")
    parser.add_argument("--final-minutes", type=float, default=0.0)
    parser.add_argument("--final-min-odds-age-minutes", type=float, default=0.0, dest="final_min_age")
    args = parser.parse_args()
    print(" ".join(leagues_kicking_off_within(args.hours, min_odds_age_minutes=args.min_age,
                                              final_minutes=args.final_minutes, final_min_odds_age_minutes=args.final_min_age)))
