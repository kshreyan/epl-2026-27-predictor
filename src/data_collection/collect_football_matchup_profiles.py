"""Per-team, per-game football matchup stats for the pick-reliability
engine's volatility features (src/meta/matchup.py).

NFL -- from the nflverse play-by-play already cached by
collect_nflverse_epa.py (data/external/nflverse_pbp/, re-downloaded for
the current season): offensive EPA/play and success rate, explosive-play
rate (pass >= 20 yards or run >= 10 yards, share of pass+run plays),
sack rate (sacks / dropbacks), turnovers (interceptions + lost fumbles)
and the starting quarterback (the passer with the most attempts).

NCAA football -- CollegeFootballData (CFBD_API_KEY): /stats/game/advanced
(offensive PPA = EPA/play, success rate, explosiveness, havoc) and
/games/players?category=passing (starting QB = most attempts), one call
per season-week (about 85 calls per endpoint for 2021-2025, within the
free tier's 1,000 calls a month). Team names are matched to this
project's names exactly as collect_cfbd_priors.py does (school + mascot);
an unmatched team is reported and skipped, never guessed.

The starting QB of a game is NOT used as a pregame input (it is only
certain after kickoff); the features use only whether a team's starter
changed in an EARLIER game.

Run: python -m src.data_collection.collect_football_matchup_profiles --league nfl
     python -m src.data_collection.collect_football_matchup_profiles --league ncaaf [--first-season 2021]
     (--first-season N re-collects seasons N.. and keeps earlier seasons already on disk)
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.collect_nflverse_epa import CACHE, current_season, download  # noqa: E402

OUT = {"nfl": REPO_ROOT / "data" / "raw" / "nfl_matchup_profiles.csv",
       "ncaaf": REPO_ROOT / "data" / "raw" / "ncaaf_matchup_profiles.csv"}
PBP_COLUMNS = ["game_id", "season", "week", "home_team", "away_team", "posteam", "play_type", "epa", "success", "yards_gained",
               "qb_dropback", "sack", "interception", "fumble_lost", "pass_attempt", "passer_player_id"]


def nfl_team_games(pbp: pd.DataFrame) -> pd.DataFrame:
    p = pbp[pbp["posteam"].notna()].copy()
    plays = p["play_type"].isin(["pass", "run"]) & p["epa"].notna()
    p["explosive"] = ((p["play_type"] == "pass") & (p["yards_gained"] >= 20)) | ((p["play_type"] == "run") & (p["yards_gained"] >= 10))
    keys = ["game_id", "season", "week", "home_team", "away_team", "posteam"]
    g = p[plays].groupby(keys).agg(off_epa=("epa", "mean"), off_success=("success", "mean"), explosive_rate=("explosive", "mean"),
                                   plays=("epa", "size")).reset_index()
    extra = p.groupby(keys).agg(dropbacks=("qb_dropback", "sum"), sacks=("sack", "sum"), ints=("interception", "sum"),
                                fumbles_lost=("fumble_lost", "sum")).reset_index()
    qb = (p[p["pass_attempt"] == 1].groupby(keys + ["passer_player_id"]).size().rename("att").reset_index()
          .sort_values("att", ascending=False).drop_duplicates(keys).rename(columns={"passer_player_id": "starting_qb"}))
    g = g.merge(extra, on=keys, how="left").merge(qb[keys + ["starting_qb"]], on=keys, how="left")
    g["sack_rate"] = g["sacks"] / g["dropbacks"].where(g["dropbacks"] > 0)
    g["turnovers"] = g["ints"] + g["fumbles_lost"]
    g["side"] = (g["posteam"] == g["home_team"]).map({True: "home", False: "away"})
    return g.rename(columns={"posteam": "team"})[["game_id", "season", "week", "side", "team", "off_epa", "off_success",
                                                   "explosive_rate", "sack_rate", "turnovers", "plays", "starting_qb"]]


def collect_nfl(first_season: int) -> pd.DataFrame:
    frames = []
    for year in range(first_season, current_season() + 1):
        path = download(year, force=(year == current_season()))
        if path is not None:
            frames.append(nfl_team_games(pd.read_parquet(path, columns=PBP_COLUMNS)))
    return pd.concat(frames, ignore_index=True)


# ------------------------------------------------------------ NCAAF (CFBD)
BASE = "https://api.collegefootballdata.com"


def _get(path: str, params: dict) -> list[dict]:
    import requests
    for attempt in range(3):
        resp = requests.get(f"{BASE}/{path}", params=params, headers={"Authorization": f"Bearer {os.environ['CFBD_API_KEY']}"}, timeout=60)
        if resp.status_code == 429 and attempt < 2:
            time.sleep(10 * (attempt + 1))
            continue
        resp.raise_for_status()
        return resp.json()
    return []


def name_map(year: int, known: set[str]) -> dict[str, str]:
    out = {}
    for t in _get("teams", {"year": year}):
        full = f"{t['school']} {t.get('mascot') or ''}".strip()
        if full in known:
            out[t["school"]] = full
    return out


def collect_ncaaf(first_season: int) -> tuple[pd.DataFrame, set[str]]:
    from src.data_collection.collect_cfbd_priors import our_team_names
    known = our_team_names()
    rows, unmatched = [], set()
    last = current_season()
    for year in range(first_season, last + 1):
        names = name_map(year, known)
        for season_type, weeks in (("regular", range(1, 17)), ("postseason", [1])):
            for week in weeks:
                adv = _get("stats/game/advanced", {"year": year, "week": week, "seasonType": season_type})
                qbs = {}
                for game in _get("games/players", {"year": year, "week": week, "seasonType": season_type, "category": "passing"}):
                    for team in game.get("teams", []):
                        best = (None, -1)
                        for cat in team.get("categories", []):
                            if cat.get("name") != "passing":
                                continue
                            att = {a["id"]: a["stat"] for t in cat.get("types", []) if t.get("name") == "C/ATT" for a in t.get("athletes", [])}
                            for pid, ca in att.items():
                                try:
                                    n = int(str(ca).split("/")[1])
                                except (IndexError, ValueError):
                                    continue
                                if n > best[1]:
                                    best = (pid, n)
                        qbs[(game.get("id"), team.get("team") or team.get("school"))] = best[0]
                for r in adv:
                    if r["team"] not in names:
                        unmatched.add(r["team"])
                        continue
                    o, d = r.get("offense") or {}, r.get("defense") or {}
                    rows.append({"cfbd_game_id": r.get("gameId"), "season": year, "season_type": season_type, "week": r.get("week", week),
                                 "team": names[r["team"]], "opponent": names.get(r.get("opponent")),
                                 "off_epa": o.get("ppa"), "off_success": o.get("successRate"), "off_explosiveness": o.get("explosiveness"),
                                 "def_epa": d.get("ppa"), "def_success": d.get("successRate"), "def_explosiveness": d.get("explosiveness"),
                                 "plays": o.get("plays"), "starting_qb": qbs.get((r.get("gameId"), r["team"]))})
        print(f"  {year}: {sum(1 for x in rows if x['season'] == year)} team-games", flush=True)
    return pd.DataFrame(rows), unmatched


def _merge(path: Path, new: pd.DataFrame, first_season: int) -> pd.DataFrame:
    """Keep earlier seasons already on disk; replace the re-collected ones."""
    if not path.exists():
        return new
    old = pd.read_csv(path)
    if new.empty:  # nothing fetched (e.g. API down): never replace data on disk with nothing
        return old
    return pd.concat([old[old["season"] < first_season], new], ignore_index=True)


def main(league: str, first_season: int) -> None:
    if league == "nfl":
        df = _merge(OUT["nfl"], collect_nfl(first_season), first_season)
        df.round(5).to_csv(OUT["nfl"], index=False)
        print(f"Wrote {len(df)} NFL team-games to {OUT['nfl']}")
    else:
        new, unmatched = collect_ncaaf(first_season)
        df = _merge(OUT["ncaaf"], new, first_season)
        df.round(5).to_csv(OUT["ncaaf"], index=False)
        print(f"Wrote {len(df)} NCAAF team-games to {OUT['ncaaf']}; {len(unmatched)} CFBD teams not in this project's list (non-FBS opponents etc.)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=["nfl", "ncaaf"])
    parser.add_argument("--first-season", type=int, default=2021)
    parser.add_argument("--current", action="store_true", help="re-collect only the current season (Aug-Jul)")
    a = parser.parse_args()
    main(a.league, current_season() if a.current else a.first_season)
