"""Shared real-data fetch helpers for ESPN's public site API
(site.api.espn.com), the single real source this project uses for both
current-season fixtures AND historical results for NFL, NBA, and
NCAA Football -- no `fixturedownload.com` equivalent exists for
American team sports (see config/leagues.yaml). Verified directly
accessible this session, real schedule/score data, no auth required.

Uses the per-TEAM schedule endpoint
(sports/{sport}/{league}/teams/{id}/schedule?season=YYYY), not a
day-by-day scoreboard scan: one request per team returns that team's
entire real season (confirmed: 17 games for an NFL team, 82 for an
NBA team), versus ~20-170+ requests scanning every calendar date.
Each real game appears in two teams' schedules (home and away) --
deduplicated by ESPN's own real event id.

`season` follows ESPN's own convention (the LATER calendar year of a
split season, e.g. season=2026 is the real 2025-26 NBA season / the
real 2026 NFL season) -- not this project's "2026-27" label; callers
translate as needed.

Explicitly NOT Basketball-Reference (an alternative NBA historical
source): same Sports-Reference family as FBref, whose Terms of Use
this project already determined prohibit scraping/building a tool
from -- same reasoning applies, avoided for consistency.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.leagues import load_league_config  # noqa: E402

ESPN_SPORT_PATH = {
    "nfl": "football/nfl", "nba": "basketball/nba",
    "ncaaf": "football/college-football", "ncaab": "basketball/mens-college-basketball",
}
# The real ESPN "group" id that actually isolates the top real
# division for each college sport (confirmed directly per sport, not
# assumed to generalize: football's real FBS is group=80; basketball's
# real Division I is group=50 -- the generic /teams?groups=X endpoint
# does NOT reliably filter to either, confirmed directly for football,
# so this real /standings?group=X path is used for both).
COLLEGE_DIVISION_GROUP = {"ncaaf": "80", "ncaab": "50"}
HEADERS = {"User-Agent": "Mozilla/5.0"}

# ESPN's site API intermittently drops single requests (confirmed: the
# 2026-11-21 weekly run died on one TLSV1_ALERT_INTERNAL_ERROR out of
# ~130 per-team schedule calls for NCAAF, taking every later league's
# update down with it). Transient network/TLS failures and 429/5xx are
# retried with exponential backoff; a 4xx other than 429 is a real
# answer and is raised immediately, as is the last failure once
# retries run out -- never swallowed into an empty result.
RETRY_ATTEMPTS = 5
RETRY_BACKOFF_SECONDS = 2.0
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def espn_get(url: str, params: dict | None = None, *, _sleep=time.sleep) -> requests.Response:
    """requests.get against ESPN with retry; returns a 2xx response or raises."""
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=30)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:  # SSLError is a ConnectionError
            if attempt == RETRY_ATTEMPTS:
                raise
            reason = type(exc).__name__
        else:
            if resp.status_code not in RETRYABLE_STATUS or attempt == RETRY_ATTEMPTS:
                resp.raise_for_status()
                return resp
            reason = f"HTTP {resp.status_code}"
        delay = RETRY_BACKOFF_SECONDS * 2 ** (attempt - 1)
        print(f"ESPN request failed ({reason}), retry {attempt}/{RETRY_ATTEMPTS - 1} in {delay:.0f}s: {url}", file=sys.stderr)
        _sleep(delay)
    raise AssertionError("unreachable")


def fetch_real_college_conferences(league_id: str) -> dict[str, list[dict]]:
    """Real conference -> [{"id", "display_name"}] for every real team
    in it, straight from ESPN's own live standings -- confirmed
    directly this session as the only reliable real source for this
    (the generic /teams?groups=X endpoint does NOT actually filter to
    the real top division -- confirmed directly for football, it
    silently includes real Division III teams like Amherst; the same
    /standings?group=X path is used for both real college sports this
    project covers for consistency). Recurses through each conference's
    real sub-structure (most conferences list teams directly; some,
    e.g. football's real Sun Belt Conference this season, nest them one
    level deeper under real East/West divisions) rather than assuming a
    fixed depth, since that nesting is itself a real fact that varies
    by conference and season, not something to hardcode. Not hardcoded
    like NFL/NBA's stable divisions (see simulate_team_sport_season.py)
    because real conference realignment is a recurring event in college
    sports -- fetched fresh every call."""
    sport_path = ESPN_SPORT_PATH[league_id]
    group = COLLEGE_DIVISION_GROUP[league_id]
    resp = espn_get(
        f"https://site.api.espn.com/apis/v2/sports/{sport_path}/standings",
        params={"group": group},
    )
    root = resp.json()

    def _collect(node: dict) -> list[dict]:
        teams = []
        for entry in node.get("standings", {}).get("entries", []):
            teams.append({"id": entry["team"]["id"], "display_name": entry["team"]["displayName"]})
        for child in node.get("children", []):
            teams.extend(_collect(child))
        return teams

    return {conf["name"]: _collect(conf) for conf in root["children"]}


def fetch_real_teams(league_id: str) -> list[dict]:
    """Real team id -> displayName, straight from ESPN -- no hardcoded
    roster (unlike team_names.py's CANONICAL_TEAMS, which still owns
    the canonical spelling and alias resolution; this is just id
    discovery). The two real college sports use
    fetch_real_college_conferences() instead of the generic /teams
    endpoint -- see that function's docstring for why (the generic
    endpoint's groups filter doesn't reliably isolate the real top
    division)."""
    if league_id in COLLEGE_DIVISION_GROUP:
        teams = [t for roster in fetch_real_college_conferences(league_id).values() for t in roster]
        seen: dict[str, dict] = {t["id"]: t for t in teams}  # a handful of teams appear in more than one conference feed some seasons (e.g. independents); de-duplicate by real team id
        return list(seen.values())
    sport_path = ESPN_SPORT_PATH[league_id]
    resp = espn_get(
        f"https://site.api.espn.com/apis/site/v2/sports/{sport_path}/teams",
        params={"limit": 50},
    )
    teams = resp.json()["sports"][0]["leagues"][0]["teams"]
    return [{"id": t["team"]["id"], "display_name": t["team"]["displayName"]} for t in teams]


POSTSEASON_GROUP = {"ncaaf": "80"}  # FBS


def fetch_postseason_games(league_id: str, season: int) -> list[dict]:
    """Bowl and College Football Playoff games (ESPN season type 3) for an
    FBS season, from the scoreboard (`dates=<season>` with seasontype=3 --
    ESPN ignores `year`/`season` here and would silently return the
    current season). Same dict
    shape as fetch_real_season_games plus `stage` (ESPN's headline, e.g.
    "Myrtle Beach Bowl", "College Football Playoff First Round Game")
    and `neutral_site`. A game with an undecided side ("TBD") is left out
    until ESPN names both teams."""
    sport_path = ESPN_SPORT_PATH[league_id]
    games: dict[str, dict] = {}
    for extra in ({"week": "1"}, {}):  # `dates`+`week=1` works for every season; without week for 2024+; merged
        data = espn_get(f"https://site.api.espn.com/apis/site/v2/sports/{sport_path}/scoreboard",
                        params={"groups": POSTSEASON_GROUP[league_id], "seasontype": "3", "dates": str(season),
                                "limit": "300", **extra}).json()
        for ev in data.get("events", []):
            comp = ev["competitions"][0]
            sides = {c["homeAway"]: c for c in comp["competitors"]}
            if set(sides) != {"home", "away"}:
                continue
            names = {k: v["team"].get("displayName", "") for k, v in sides.items()}
            if any(n in ("", "TBD") for n in names.values()):
                continue
            status = comp.get("status", {}).get("type", {})
            done = bool(status.get("completed"))

            def _score(side: dict) -> int | None:
                s = side.get("score")
                if isinstance(s, dict):
                    s = s.get("value")
                return int(float(s)) if s not in (None, "") else None
            games[ev["id"]] = {
                "event_id": ev["id"], "date": ev["date"], "home_team": names["home"], "away_team": names["away"],
                "home_score": _score(sides["home"]) if done else None, "away_score": _score(sides["away"]) if done else None,
                "completed": done, "status_name": status.get("name", ""), "week_number": None,
                "venue": comp.get("venue", {}).get("fullName", ""),
                "stage": ((comp.get("notes") or [{}])[0].get("headline") or "Postseason").strip(),
                "neutral_site": bool(comp.get("neutralSite")),
            }
    # ESPN's `dates=<year>` is not consistent across seasons (2021 returned
    # January-September 2021 games); keep only this season's postseason
    # window, December through mid-February.
    lo, hi = f"{season}-12-01", f"{season + 1}-02-15"
    return sorted((g for g in games.values() if lo <= g["date"][:10] <= hi), key=lambda g: g["date"])


def fetch_real_season_games(league_id: str, season: int) -> list[dict]:
    """Every real regular-season game for `season` (ESPN's year
    convention -- see module docstring), deduplicated across all teams'
    schedules. Each returned dict: event_id, date (ISO UTC), home_team,
    away_team, home_score, away_score (None if not yet played),
    completed (bool), status_name (ESPN's own status, e.g.
    "STATUS_SCHEDULED", "STATUS_FINAL", "STATUS_POSTPONED"), week_number
    (NFL only, else None), venue."""
    cfg = load_league_config(league_id)
    sport_path = ESPN_SPORT_PATH[league_id]
    teams = fetch_real_teams(league_id)
    # NCAA Football's real FBS roster isn't a fixed closed set the way
    # NFL/NBA's is -- real transitioning programs join/leave the top
    # division mid-cycle, so cfg.n_teams is a real recent snapshot, not
    # an eternal constant; a wide sanity band catches a genuinely
    # broken fetch without false-alarming on normal roster drift.
    # NCAA Football real FBS is ~100-150 teams; NCAA Basketball real
    # Division I is ~350-375 (confirmed directly: 365 via the real
    # standings endpoint, 362 via the real /teams roster endpoint this
    # session -- the same small real discrepancy FBS already has).
    if league_id == "ncaaf":
        if not (100 <= len(teams) <= 150):
            raise ValueError(f"Expected roughly 100-150 real FBS teams from ESPN, got {len(teams)}. Refusing to proceed.")
    elif league_id == "ncaab":
        if not (350 <= len(teams) <= 375):
            raise ValueError(f"Expected roughly 350-375 real Division I teams from ESPN, got {len(teams)}. Refusing to proceed.")
    elif len(teams) != cfg.n_teams:
        raise ValueError(
            f"Expected {cfg.n_teams} real {league_id} teams from ESPN, got {len(teams)}. "
            f"Refusing to proceed with a team list that doesn't match the real league."
        )

    games: dict[str, dict] = {}
    for t in teams:
        resp = espn_get(
            f"https://site.api.espn.com/apis/site/v2/sports/{sport_path}/teams/{t['id']}/schedule",
            params={"season": season},
        )
        events = resp.json().get("events", [])
        for ev in events:
            if ev.get("seasonType", {}).get("type") != 2:
                continue  # real regular season only -- excludes real preseason/postseason games
            event_id = ev["id"]
            if event_id in games:
                continue
            comp = ev["competitions"][0]
            home = next(c for c in comp["competitors"] if c["homeAway"] == "home")
            away = next(c for c in comp["competitors"] if c["homeAway"] == "away")
            status = comp["status"]["type"]

            def _score(side: dict) -> int | None:
                # The team-schedule endpoint nests the real score as
                # {"value": N, "displayValue": "N"}, unlike the
                # scoreboard endpoint's plain number -- handle both
                # shapes defensively rather than assuming one.
                s = side.get("score")
                if s is None:
                    return None
                if isinstance(s, dict):
                    s = s.get("value")
                return int(s) if s is not None else None

            games[event_id] = {
                "event_id": event_id,
                "date": ev["date"],
                "home_team": home["team"]["displayName"],
                "away_team": away["team"]["displayName"],
                "home_score": _score(home) if status.get("completed") else None,
                "away_score": _score(away) if status.get("completed") else None,
                "completed": bool(status.get("completed")),
                "status_name": status.get("name", ""),
                "week_number": ev.get("week", {}).get("number"),
                "venue": comp.get("venue", {}).get("fullName", ""),
            }
    return sorted(games.values(), key=lambda g: g["date"])
