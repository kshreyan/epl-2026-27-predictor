"""Preseason college-football team information from CollegeFootballData
(api.collegefootballdata.com; CFBD_API_KEY secret / .env), for preseason
rating priors (src/models/margin_rating.py fit(prior=...)).

Per season and FBS team, all known before the season starts:
- talent: 247Sports team talent composite (roster quality);
- returning_ppa: share of last season's offensive+defensive predicted
  points added that returns (returning production);
- recruiting_points: 247Sports points of that year's recruiting class.

Team names are mapped to this project's (ESPN "School Mascot") names via
CFBD's FBS team list (school + mascot); unmatched teams are reported and
left out, never guessed.

Writes data/raw/ncaaf_preseason_priors.csv.
Run: python -m src.data_collection.collect_cfbd_priors [--first-season 2021]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

try:
    from dotenv import load_dotenv
    load_dotenv(REPO_ROOT / ".env")
except ImportError:
    pass

BASE = "https://api.collegefootballdata.com"
OUT = REPO_ROOT / "data" / "raw" / "ncaaf_preseason_priors.csv"


def _get(path: str, params: dict) -> list[dict]:
    resp = requests.get(f"{BASE}/{path}", params=params, headers={"Authorization": f"Bearer {os.environ['CFBD_API_KEY']}"}, timeout=60)
    resp.raise_for_status()
    return resp.json()


def our_team_names() -> set[str]:
    names: set[str] = set()
    for f in ("ncaaf_historical_matches.csv", "ncaaf_2026_27_fixtures.csv"):
        p = REPO_ROOT / "data" / "raw" / f
        if p.exists():
            d = pd.read_csv(p, usecols=["home_team", "away_team"])
            names |= set(d["home_team"]) | set(d["away_team"])
    return names


def season_rows(year: int, known: set[str]) -> tuple[list[dict], list[str]]:
    teams = _get("teams/fbs", {"year": year})
    name_of = {}
    for t in teams:
        full = f"{t['school']} {t.get('mascot') or ''}".strip()
        if full in known:
            name_of[t["school"]] = full
    talent = {r["team"]: r["talent"] for r in _get("talent", {"year": year})}
    ret = {r["team"]: r.get("percentPPA") for r in _get("player/returning", {"year": year})}
    rec = {r["team"]: r.get("points") for r in _get("recruiting/teams", {"year": year})}
    rows = [{"season": year, "team": name_of[s], "talent": talent.get(s), "returning_ppa": ret.get(s), "recruiting_points": rec.get(s)}
            for s in name_of]
    unmatched = sorted(f"{t['school']} {t.get('mascot') or ''}".strip() for t in teams if t["school"] not in name_of)
    return rows, unmatched


def main(first_season: int) -> None:
    known = our_team_names()
    rows, unmatched = [], set()
    now = pd.Timestamp.now()
    for year in range(first_season, (now.year if now.month >= 8 else now.year - 1) + 1):
        r, u = season_rows(year, known)
        rows += r
        unmatched |= set(u)
    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df)} team-seasons to {OUT}; {len(unmatched)} CFBD FBS names not matched to this project's teams"
          + (f": {sorted(unmatched)[:15]}" if unmatched else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--first-season", type=int, default=2021)
    main(parser.parse_args().first_season)
