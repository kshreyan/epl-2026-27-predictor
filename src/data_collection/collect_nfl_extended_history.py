"""Extended NFL regular-season history (2006 onward) for the pick-
reliability engine's validation ONLY -- the live NFL model keeps training
on nfl_historical_matches.csv (2021+) unchanged.

Why: with 2021-2025 alone the meta-engine had 815 NFL test games and its
risk filter could not be validated either way (gain +6.7 pts, 95% CI
-1.2 to +14.4). nflverse's games.csv (the same free source as
collect_nflverse.py) carries results and closing moneylines from 2006
(about 95% of games), roughly four times the history.

Relocated franchises map to their current team (OAK -> Las Vegas
Raiders, SD -> Los Angeles Chargers, STL -> Los Angeles Rams) so Elo
carries through a move. Same columns as nfl_historical_matches.csv; a
game without a final score is skipped, never estimated.

Run: python -m src.data_collection.collect_nfl_extended_history [--first-season 2006]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.collect_nflverse import (NFLVERSE_TEAM_CODE_TO_CANONICAL, SOURCE_NAME, SOURCE_URL,  # noqa: E402
                                                  _fetch_games_csv)
from src.utils.versioning import now_utc_iso  # noqa: E402

OUT = REPO_ROOT / "data" / "raw" / "nfl_extended_history.csv"
RELOCATED = {"OAK": "LV", "SD": "LAC", "STL": "LA"}


def build(first_season: int, last_season: int) -> pd.DataFrame:
    ts = now_utc_iso()
    rows = []
    for g in _fetch_games_csv():
        if g["game_type"] != "REG" or not (first_season <= int(g["season"]) <= last_season):
            continue
        if not g.get("home_score") or not g.get("away_score"):
            continue
        hs, as_ = int(g["home_score"]), int(g["away_score"])
        home = NFLVERSE_TEAM_CODE_TO_CANONICAL[RELOCATED.get(g["home_team"], g["home_team"])]
        away = NFLVERSE_TEAM_CODE_TO_CANONICAL[RELOCATED.get(g["away_team"], g["away_team"])]
        rows.append({"season": int(g["season"]), "match_id": f"NFL2627_W{int(g['week']):02d}_{g['game_id']}", "date": g["gameday"],
                     "home_team": home, "away_team": away, "week_number": int(g["week"]), "home_score": hs, "away_score": as_,
                     "result": "home_win" if hs > as_ else "away_win" if as_ > hs else "draw",
                     "venue": g.get("stadium", ""), "location": g.get("location", ""),
                     "home_moneyline": g.get("home_moneyline") or None, "away_moneyline": g.get("away_moneyline") or None,
                     "source_name": SOURCE_NAME, "source_url_or_page_title": SOURCE_URL, "source_timestamp": ts})
    return pd.DataFrame(rows).sort_values(["date", "match_id"]).reset_index(drop=True)


def main(first_season: int) -> None:
    from src.data_collection.collect_nflverse_epa import current_season
    df = build(first_season, current_season() - 1)  # completed seasons only
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df)} NFL games ({df['season'].min()}-{df['season'].max()}, "
          f"{df['home_moneyline'].notna().mean():.0%} with a closing moneyline) to {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--first-season", type=int, default=2006)
    main(parser.parse_args().first_season)
