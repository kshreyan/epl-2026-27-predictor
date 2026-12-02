"""Collect per-team box-score totals for NBA and NCAA basketball games from
ESPN's game-summary endpoint, for possession-based (tempo-free) ratings
(src/models/efficiency_rating.py).

Per team per game: field-goal attempts, free-throw attempts, offensive
rebounds, total turnovers, points. Possessions are estimated as
FGA - OREB + TOV + 0.475 * FTA (the standard box-score estimate).

Covers every game in {league}_historical_matches.csv plus this season's
finished games ({league}_2026_27_real_results.csv). Incremental (games
already collected are skipped), checkpointed every 500 games, a few
parallel workers with the shared ESPN retry helper. A game whose summary
has no usable box score is recorded as missing, never estimated.

Run: python -m src.data_collection.collect_espn_team_boxscores --league ncaab [--workers 4]
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.espn_api import espn_get  # noqa: E402
from src.leagues import league_path  # noqa: E402

SPORT_PATH = {"nba": "basketball/nba", "ncaab": "basketball/mens-college-basketball"}
COLUMNS = ["match_id", "event_id", "side", "team", "fga", "fta", "oreb", "tov", "pts"]
CHECKPOINT_EVERY = 500


def event_id(match_id: str) -> str:
    """ESPN event id embedded in this project's match ids, e.g.
    NBA2026_401810139_TorontoRaptors_ClevelandCavaliers -> 401810139."""
    return match_id.split("_")[1] if "2627_" not in match_id else match_id.split("_")[2]


def parse_summary(data: dict) -> list[dict] | None:
    teams = (data.get("boxscore") or {}).get("teams") or []
    scores = {}
    for comp in (data.get("header") or {}).get("competitions", [])[:1]:
        for c in comp.get("competitors", []):
            scores[c.get("homeAway")] = c.get("score")
    out = []
    for t in teams:
        s = {x["name"]: x.get("displayValue", "") for x in t.get("statistics", [])}
        try:
            fga = int(s["fieldGoalsMade-fieldGoalsAttempted"].split("-")[1])
            fta = int(s["freeThrowsMade-freeThrowsAttempted"].split("-")[1])
            oreb = int(s["offensiveRebounds"])
            tov = int(s.get("totalTurnovers") or s["turnovers"])
            pts = int(scores.get(t.get("homeAway")))
        except (KeyError, ValueError, TypeError, IndexError):
            return None
        out.append({"side": t.get("homeAway"), "team": t["team"]["displayName"], "fga": fga, "fta": fta, "oreb": oreb, "tov": tov, "pts": pts})
    return out if len(out) == 2 else None


def fetch(league_id: str, match_id: str) -> list[dict]:
    eid = event_id(match_id)
    url = f"https://site.api.espn.com/apis/site/v2/sports/{SPORT_PATH[league_id]}/summary"
    try:
        rows = parse_summary(espn_get(url, {"event": eid}).json())
    except Exception:  # noqa: BLE001 -- one bad game is recorded as missing, never fatal
        rows = None
    if rows is None:
        return [{"match_id": match_id, "event_id": eid, "side": "missing"}]
    return [{"match_id": match_id, "event_id": eid, **r} for r in rows]


def main(league_id: str, workers: int) -> None:
    out_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "team_boxscores.csv")
    hist = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv"), usecols=["match_id"])
    ids = list(hist["match_id"])
    results = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_results.csv")
    if results.exists():
        ids += list(pd.read_csv(results, usecols=["match_id"])["match_id"])
    existing = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame(columns=COLUMNS)
    todo = [m for m in dict.fromkeys(ids) if m not in set(existing["match_id"])]
    print(f"{league_id}: {len(todo)} games to fetch ({len(existing['match_id'].unique())} already collected)")
    rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, game_rows in enumerate(pool.map(lambda m: fetch(league_id, m), todo), 1):
            rows += game_rows
            if i % CHECKPOINT_EVERY == 0:
                existing = pd.concat([existing, pd.DataFrame(rows)], ignore_index=True)
                existing.to_csv(out_path, index=False)
                rows = []
                print(f"  {i}/{len(todo)}", flush=True)
    existing = pd.concat([existing, pd.DataFrame(rows)], ignore_index=True)
    existing.to_csv(out_path, index=False)
    missing = int((existing["side"] == "missing").sum())
    print(f"{league_id}: {existing['match_id'].nunique()} games in {out_path.name} ({missing} without a usable box score)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=sorted(SPORT_PATH))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    main(args.league, args.workers)
