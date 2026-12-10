"""Backfill real historical pre-match odds from The Odds API's historical
endpoint (paid plans only) for leagues whose market history was too thin
to validate a model+market blend: the UEFA Champions League (54 matches,
one ESPN season), NCAA Football (22 games), and -- since 2026-12-10 --
the Europa League and Conference League (54 / 36 ESPN matches).

For every date with a real historical match, it takes ONE snapshot of
the h2h market (region eu for UCL, us for NCAAF; 10 credits each) at
SNAPSHOT_HOUR_UTC on that date -- before the earliest kickoff of that
sport's typical slate -- and matches each of our matches that day to a
snapshot event: exact canonical team names first (team_names.py), then
an unambiguous fuzzy match on BOTH teams among that day's events only.
Unmatched matches are dropped and counted, never guessed. The
bookmaker-median decimal price per outcome is stored.

Raw snapshots are cached under data/external/odds_api_historical/, so a
re-run costs nothing for dates already fetched.

Run: python -m src.data_collection.collect_historical_odds_api --league ucl --since 2020-07-01
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path, load_league_config  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402

try:
    from dotenv import load_dotenv
    load_dotenv(REPO_ROOT / ".env")
except ImportError:
    pass

# UEL/UECL (added 2026-12-10): 12:00 UTC is before every UEFA club
# kickoff (the earliest UECL slots are 13:30-14:30 UTC).
SNAPSHOT_HOUR_UTC = {"ucl": 12, "uel": 12, "uecl": 12, "ncaaf": 14}
REGION = {"ucl": "eu", "uel": "eu", "uecl": "eu", "ncaaf": "us"}
EVENT_DATE_TZ = {"ucl": "UTC", "uel": "UTC", "uecl": "UTC", "ncaaf": "America/New_York"}  # how our history files date a match
FUZZY_MIN_RATIO = 0.6
CACHE_DIR = REPO_ROOT / "data" / "external" / "odds_api_historical"


def _canonical(name: str, league_id: str) -> str | None:
    try:
        return normalize_team_name(name, league_id=league_id)
    except KeyError:
        return None


def fetch_snapshot(league_id: str, date: str) -> dict:
    cache = CACHE_DIR / league_id / f"{date}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    cfg = load_league_config(league_id)
    resp = requests.get(
        f"https://api.the-odds-api.com/v4/historical/sports/{cfg.odds_api_sport_key}/odds",
        params={"apiKey": os.environ["ODDS_API_KEY"], "regions": REGION[league_id], "markets": "h2h",
                "oddsFormat": "decimal", "date": f"{date}T{SNAPSHOT_HOUR_UTC[league_id]:02d}:00:00Z"},
        timeout=60,
    )
    resp.raise_for_status()
    payload = resp.json()
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(payload))
    return payload


def _median_prices(event: dict) -> dict[str, float]:
    prices: dict[str, list[float]] = {}
    for book in event.get("bookmakers", []):
        for market in book.get("markets", []):
            if market.get("key") != "h2h":
                continue
            for outcome in market.get("outcomes", []):
                prices.setdefault(outcome["name"], []).append(float(outcome["price"]))
    return {name: float(np.median(p)) for name, p in prices.items()}


def match_events(day_matches: pd.DataFrame, events: list[dict], league_id: str) -> dict[str, dict]:
    """{our match_id: event} for this day's matches; exact canonical names
    first, then a unique fuzzy match on both teams."""
    out: dict[str, dict] = {}
    remaining = list(events)
    for _, m in day_matches.iterrows():
        exact = [e for e in remaining
                 if _canonical(e["home_team"], league_id) == m["home_team"] and _canonical(e["away_team"], league_id) == m["away_team"]]
        if len(exact) == 1:
            out[m["match_id"]] = exact[0]
            remaining.remove(exact[0])
    for _, m in day_matches.iterrows():
        if m["match_id"] in out:
            continue
        scored = []
        for e in remaining:
            # Never map a team the canonical table already knows onto a
            # DIFFERENT known team -- e.g. our North Carolina v South
            # Carolina (neutral site, home/away listed the other way
            # round by the API) must not match the API's South Carolina
            # v North Carolina with its prices inverted.
            if _canonical(e["home_team"], league_id) not in (None, m["home_team"]) or \
                    _canonical(e["away_team"], league_id) not in (None, m["away_team"]):
                continue
            h = difflib.SequenceMatcher(None, m["home_team"].lower(), e["home_team"].lower()).ratio()
            a = difflib.SequenceMatcher(None, m["away_team"].lower(), e["away_team"].lower()).ratio()
            if h >= FUZZY_MIN_RATIO and a >= FUZZY_MIN_RATIO:
                scored.append((h + a, e))
        scored.sort(key=lambda x: -x[0])
        if len(scored) == 1 or (len(scored) > 1 and scored[0][0] - scored[1][0] > 0.2):
            out[m["match_id"]] = scored[0][1]
            remaining.remove(scored[0][1])
    return out


def main(league_id: str, since: str) -> None:
    hist = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv"))
    hist = hist[hist["date"] >= since]
    rows, n_unmatched = [], 0
    for date, day in hist.groupby("date"):
        payload = fetch_snapshot(league_id, date)
        events = [e for e in payload.get("data", [])
                  if pd.Timestamp(e["commence_time"]).tz_convert(EVENT_DATE_TZ[league_id]).strftime("%Y-%m-%d") == date]
        matched = match_events(day, events, league_id)
        n_unmatched += len(day) - len(matched)
        for _, m in day.iterrows():
            e = matched.get(m["match_id"])
            if e is None:
                continue
            prices = _median_prices(e)
            home, away = prices.get(e["home_team"]), prices.get(e["away_team"])
            if home is None or away is None:
                n_unmatched += 1
                continue
            rows.append({
                "match_id": m["match_id"], "season": m["season"], "date": date,
                "home_team": m["home_team"], "away_team": m["away_team"],
                "odds_api_home_team": e["home_team"], "odds_api_away_team": e["away_team"],
                "commence_time": e["commence_time"], "snapshot_timestamp": payload.get("timestamp"),
                "n_bookmakers": len(e.get("bookmakers", [])),
                "home_odds": home, "draw_odds": prices.get("Draw", ""), "away_odds": away,
            })
    out = REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_odds_api.csv")
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"{league_id}: {len(rows)} matches with real pre-match odds from {hist['date'].nunique()} snapshots; "
          f"{n_unmatched} unmatched (dropped, not guessed) -> {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=sorted(SNAPSHOT_HOUR_UTC), dest="league_id")
    parser.add_argument("--since", required=True)
    args = parser.parse_args()
    main(args.league_id, args.since)
