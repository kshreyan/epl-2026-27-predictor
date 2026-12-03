"""Per-team shooting and possession stats for NBA and NCAA basketball games
from ESPN's free game-summary endpoint, for the matchup-volatility
features of the pick-reliability engine (src/meta/matchup.py).

Per team per game: field goals made/attempted, three-pointers
made/attempted, free throws made/attempted, offensive and defensive
rebounds, turnovers, steals, points. A game with no usable box score is
recorded as missing, never estimated. Incremental and checkpointed like
collect_espn_team_boxscores.py (same endpoint, same retry helper).

Run: python -m src.data_collection.collect_espn_shooting_profiles --league nba [--workers 4]
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.collect_espn_team_boxscores import SPORT_PATH, event_id  # noqa: E402
from src.data_collection.espn_api import espn_get  # noqa: E402
from src.leagues import league_path  # noqa: E402

COLUMNS = ["match_id", "event_id", "side", "team", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "tov", "stl", "pts"]
CHECKPOINT_EVERY = 500


def _pair(s: dict, key: str) -> tuple[int, int]:
    made, att = s[key].split("-")
    return int(made), int(att)


def parse_summary(data: dict) -> list[dict] | None:
    teams = (data.get("boxscore") or {}).get("teams") or []
    scores = {c.get("homeAway"): c.get("score") for comp in (data.get("header") or {}).get("competitions", [])[:1]
              for c in comp.get("competitors", [])}
    out = []
    for t in teams:
        s = {x["name"]: x.get("displayValue", "") for x in t.get("statistics", [])}
        try:
            fgm, fga = _pair(s, "fieldGoalsMade-fieldGoalsAttempted")
            fg3m, fg3a = _pair(s, "threePointFieldGoalsMade-threePointFieldGoalsAttempted")
            ftm, fta = _pair(s, "freeThrowsMade-freeThrowsAttempted")
            row = {"side": t.get("homeAway"), "team": t["team"]["displayName"], "fgm": fgm, "fga": fga, "fg3m": fg3m, "fg3a": fg3a,
                   "ftm": ftm, "fta": fta, "oreb": int(s["offensiveRebounds"]), "dreb": int(s["defensiveRebounds"]),
                   "tov": int(s.get("totalTurnovers") or s["turnovers"]), "stl": int(s["steals"]), "pts": int(scores.get(t.get("homeAway")))}
        except (KeyError, ValueError, TypeError, IndexError):
            return None
        out.append(row)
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
    out_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "shooting_profiles.csv")
    hist = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv"), usecols=["match_id"])
    ids = list(hist["match_id"])
    results = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_results.csv")
    if results.exists():
        ids += list(pd.read_csv(results, usecols=["match_id"])["match_id"])
    existing = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame(columns=COLUMNS)
    done = set(existing["match_id"])
    todo = [m for m in dict.fromkeys(ids) if m not in done]
    print(f"{league_id}: {len(todo)} games to fetch ({len(done)} already collected)", flush=True)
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
    print(f"{league_id}: {existing['match_id'].nunique()} games ({int((existing['side'] == 'missing').sum())} without a usable box score)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=sorted(SPORT_PATH))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    main(args.league, args.workers)
