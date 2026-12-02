"""Per-team, per-game offensive EPA from nflverse play-by-play, for the NFL
EPA ratings (src/models/nfl_epa_rating.py).

Source: github.com/nflverse/nflverse-data releases (pbp/play_by_play_{year}.parquet,
free, the same project the NFL schedule/lines already come from). Cached
under data/external/nflverse_pbp/ (gitignored, ~22 MB/season); the
current season is re-downloaded every run, past seasons once.

Per game and offence: mean EPA per play and success rate over pass and run
plays with an EPA value (kneels, spikes, penalties-only "no_play", special
teams excluded), and the play count. nflverse game ids (2021_01_DAL_TB =
season_week_away_home) are embedded in this project's NFL match ids.

Writes data/raw/nfl_team_epa.csv: game_id, season, week, side (home/away),
team_abbr, off_epa_per_play, off_success_rate, off_plays.

Run: python -m src.data_collection.collect_nflverse_epa [--first-season 2021]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

CACHE = REPO_ROOT / "data" / "external" / "nflverse_pbp"
OUT = REPO_ROOT / "data" / "raw" / "nfl_team_epa.csv"
URL = "https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{year}.parquet"
COLUMNS = ["game_id", "season", "week", "home_team", "away_team", "posteam", "play_type", "epa", "success"]


def current_season(today: pd.Timestamp | None = None) -> int:
    today = today or pd.Timestamp.now()
    return today.year if today.month >= 8 else today.year - 1


def download(year: int, force: bool) -> Path | None:
    path = CACHE / f"play_by_play_{year}.parquet"
    if path.exists() and not force:
        return path
    CACHE.mkdir(parents=True, exist_ok=True)
    resp = requests.get(URL.format(year=year), timeout=120)
    if resp.status_code == 404:
        return None  # season not published yet
    resp.raise_for_status()
    path.write_bytes(resp.content)
    return path


def team_game_epa(pbp: pd.DataFrame) -> pd.DataFrame:
    plays = pbp[pbp["play_type"].isin(["pass", "run"]) & pbp["epa"].notna() & pbp["posteam"].notna()]
    g = plays.groupby(["game_id", "season", "week", "home_team", "away_team", "posteam"]).agg(
        off_epa_per_play=("epa", "mean"), off_success_rate=("success", "mean"), off_plays=("epa", "size")).reset_index()
    g["side"] = (g["posteam"] == g["home_team"]).map({True: "home", False: "away"})
    return g.rename(columns={"posteam": "team_abbr"})[
        ["game_id", "season", "week", "side", "team_abbr", "off_epa_per_play", "off_success_rate", "off_plays"]]


def main(first_season: int) -> None:
    frames = []
    for year in range(first_season, current_season() + 1):
        path = download(year, force=(year == current_season()))
        if path is None:
            continue
        frames.append(team_game_epa(pd.read_parquet(path, columns=COLUMNS)))
    out = pd.concat(frames, ignore_index=True).round(5)
    out.to_csv(OUT, index=False)
    print(f"Wrote {len(out)} team-games ({out['game_id'].nunique()} games, seasons {out['season'].min()}-{out['season'].max()}) to {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--first-season", type=int, default=2021)
    main(parser.parse_args().first_season)
