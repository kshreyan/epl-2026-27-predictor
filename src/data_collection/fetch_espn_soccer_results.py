"""Final scores for the five domestic soccer leagues from ESPN's free
scoreboard (site.api.espn.com/.../soccer/{slug}/scoreboard?dates=YYYYMMDD),
used to fill results football-data.co.uk has not published yet.

Why: football-data.co.uk usually publishes a result 2-3 days after the
match, so ratings, league-table simulations and title / relegation odds
lagged real results by that long (e.g. Coventry v Ipswich on 2026-12-01).
ESPN posts final scores within hours; the US sports already use it.

Only matches ESPN marks completed at full time (incl. extra time /
penalties never occur in league play) are taken. Team names go through
the project's normalize_team_name; a name it does not know, or a match
with no fixture within 36 hours, is skipped and reported -- never
guessed. football-data.co.uk stays the primary source: see
fetch_live_results.fetch_all_live_results for how the two are combined.

Run: python -m src.data_collection.fetch_espn_soccer_results --league epl [--days 14]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.collect_odds import match_fixture  # noqa: E402
from src.data_collection.espn_api import espn_get  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

ESPN_SLUG = {"epl": "eng.1", "la_liga": "esp.1", "serie_a": "ita.1", "bundesliga": "ger.1", "ligue_1": "fra.1",
             "ucl": "uefa.champions",  # ucl added 2026-12-08 (results fallback for fixturedownload.com)
             "uel": "uefa.europa", "uecl": "uefa.europa.conf"}  # uel/uecl added 2026-12-10, same role
SOURCE_NAME = "site.api.espn.com (soccer scoreboard)"
URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard"
FINAL_STATES = {"STATUS_FULL_TIME", "STATUS_FINAL"}


def parse_scoreboard(data: dict, league_id: str) -> tuple[list[dict], set[str]]:
    """(finished matches as {home, away, home_goals, away_goals, commence_time}, unknown names)."""
    out, unknown = [], set()
    for event in data.get("events", []):
        comp = (event.get("competitions") or [{}])[0]
        status = (comp.get("status") or {}).get("type") or {}
        if not status.get("completed") or status.get("name") not in FINAL_STATES:
            continue
        sides = {c.get("homeAway"): c for c in comp.get("competitors", [])}
        if set(sides) != {"home", "away"}:
            continue
        names = {}
        for side, c in sides.items():
            raw = c["team"]["displayName"]
            try:
                names[side] = normalize_team_name(raw, league_id=league_id)
            except KeyError:
                unknown.add(raw)
        if len(names) != 2:
            continue
        try:
            hg, ag = int(sides["home"]["score"]), int(sides["away"]["score"])
        except (KeyError, TypeError, ValueError):
            continue
        out.append({"home": names["home"], "away": names["away"], "home_goals": hg, "away_goals": ag,
                    "commence_time": event.get("date") or comp.get("date")})
    return out, unknown


def fetch_espn_results(league_id: str, fixtures_df: pd.DataFrame, days: int = 14,
                       today: pd.Timestamp | None = None) -> tuple[pd.DataFrame, dict]:
    """Finished matches in the last `days` days, mapped to fixture match_ids.
    Returns (results with fetch_live_results.RESULTS_COLUMNS, report)."""
    from src.data_collection.fetch_live_results import RESULTS_COLUMNS
    today = (today or pd.Timestamp.now(tz="UTC")).normalize()
    fixtures = fixtures_df.to_dict("records")
    fetch_ts = now_utc_iso()
    rows, unknown, unmatched = [], set(), []
    for k in range(days + 1):
        day = (today - pd.Timedelta(days=k)).strftime("%Y%m%d")
        data = espn_get(URL.format(slug=ESPN_SLUG[league_id]), {"dates": day}).json()
        matches, unk = parse_scoreboard(data, league_id)
        unknown |= unk
        for m in matches:
            fx = match_fixture(fixtures, m["home"], m["away"], m["commence_time"])
            if fx is None:
                unmatched.append(f"{m['home']} v {m['away']} {m['commence_time']}")
                continue
            rows.append({"match_id": fx["match_id"], "home_goals": m["home_goals"], "away_goals": m["away_goals"],
                         "source_name": SOURCE_NAME, "source_timestamp": fetch_ts})
    df = pd.DataFrame(rows, columns=RESULTS_COLUMNS).drop_duplicates("match_id")
    return df, {"unknown_names": sorted(unknown), "unmatched": unmatched}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=sorted(ESPN_SLUG))
    parser.add_argument("--days", type=int, default=14)
    args = parser.parse_args()
    fx = pd.read_csv(REPO_ROOT / "data" / "raw" / f"{args.league}_2026_27_fixtures.csv")
    res, report = fetch_espn_results(args.league, fx, args.days)
    print(res.to_string(index=False))
    print(report)
