"""Fetches real, currently-completed 2026-27 match results from
football-data.co.uk's live-updating current-season CSV -- the same
real source (and same file format) `collect_historical_results.py`
uses for 2014/15-2025/26, whose current-season file gets new rows
appended within a day or two of matches being played.

This is the piece that makes `weekly_auto_update.py` real rather than
a design that needs a human to paste in a results CSV every week: it
turns real final scores into exactly the
match_id/home_goals/away_goals/source_name/source_timestamp schema
`update_after_matchweek.run_update()` already expects, by matching
each result to its real match_id in `epl_2026_27_fixtures.csv` via
team-name + date (raising, never guessing, on an unrecognized team
name -- same discipline as every other real collector in this
project).

Before the season's file exists on football-data.co.uk (it is created
once the season has kicked off and the first results come in, not
before), this returns an empty DataFrame -- not an error, since "no
results yet" is an expected, normal state early in the season.
"""
from __future__ import annotations

import csv
import io
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.leagues import league_path, load_league_config  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_PATH = REPO_ROOT / "data" / "raw" / "epl_2026_27_fixtures.csv"
SOURCE_NAME = "football-data.co.uk"

RESULTS_COLUMNS = ["match_id", "home_goals", "away_goals", "source_name", "source_timestamp"]


def _parse_date(date_raw: str) -> str:
    try:
        return datetime.strptime(date_raw, "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        return datetime.strptime(date_raw, "%d/%m/%y").strftime("%Y-%m-%d")


def fetch_live_results_csv(fd_code: str = "E0") -> str | None:
    """Returns the raw CSV text, or None if no real results are
    obtainable right now.

    None covers two genuinely different situations, and this function
    prints which one happened rather than staying silent -- otherwise
    both look identical to a caller (and to anyone reading the workflow
    log) as "no newly-concluded matchweek found", which cost real time
    to diagnose once (see below) and did again on 2026-09-08, when
    football-data.co.uk returned HTTP 503 site-wide ("the page you are
    looking for is temporarily unavailable") for a real, already-
    concluded matchweek 3 -- a genuine upstream outage, not a code bug,
    confirmed by checking their homepage and a prior-season file too.
    The normal case (season file genuinely doesn't exist yet, a 404
    early in the season) and this abnormal case (a non-404 failure
    while real results should exist) both still return None -- this
    project doesn't retry-until-success or guess at results, it fails
    safe and lets the next scheduled run try again -- but only the
    abnormal case is now printed as a WARNING, so it's visible without
    having to reproduce it by hand.

    Decodes `resp.content` explicitly as utf-8-sig rather than trusting
    `resp.text` -- this real endpoint doesn't declare a charset in its
    Content-Type header, so `requests` guesses an encoding that mangles
    the file's UTF-8 BOM into three garbage characters ("Div" becomes
    unrecognizable at the start of the string). Caught the hard way:
    this silently made the season-exists check fail for 5 straight days
    of real, successful results after kickoff -- the workflow ran
    clean every day and just never found anything, because the
    detection check below never matched. Checking for "HomeTeam"
    anywhere in the header (not exact-matching the first characters)
    is a second, independent layer of defense against the same class
    of encoding surprise recurring in a different form."""
    current_season_url = f"https://www.football-data.co.uk/mmz4281/2627/{fd_code}.csv"
    try:
        resp = requests.get(current_season_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30, allow_redirects=True)
    except requests.exceptions.RequestException as e:
        # Real incident, 2026-09-17: football-data.co.uk's own redirect
        # chain occasionally points this URL at http://127.0.0.1/... (a
        # transient anti-bot/rate-limit response, not a real 200/404/50x
        # from the real site) -- requests then raises a low-level
        # ConnectionError trying to reach localhost, which is not a
        # response object this function's status-code branch below can
        # even see. Uncaught, this crashed weekly_auto_update.py's
        # module-level call outright, which -- being a single `run:`
        # shell script in the daily workflow with GitHub Actions' default
        # -e -- aborted that entire day's job before it reached ANY
        # other league in the loop, not just this one. Same fail-safe
        # discipline as the non-200 branch below: warn and return None
        # (no lock, no fabricated result), and let the next scheduled
        # run retry, rather than taking down every league's update over
        # one source's transient bad response.
        print(
            f"WARNING: {current_season_url} could not be reached ({e.__class__.__name__}: {e}) -- treating as no "
            f"real results available this run, not as confirmation the season hasn't started. Will retry on the "
            f"next scheduled run."
        )
        return None
    if resp.status_code != 200:
        if resp.status_code != 404:
            print(
                f"WARNING: {current_season_url} returned HTTP {resp.status_code} (expected 200, or 404 if the "
                f"season's file genuinely doesn't exist yet) -- treating as no real results available this run, "
                f"not as confirmation the season hasn't started. Will retry on the next scheduled run."
            )
        return None
    text = resp.content.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    if not lines or "HomeTeam" not in lines[0]:
        print(
            f"WARNING: {current_season_url} returned HTTP 200 but its content doesn't look like the expected "
            f"results CSV (no 'HomeTeam' header found) -- treating as no real results available this run."
        )
        return None
    return text


def parse_live_results(csv_text: str, fixtures_df: pd.DataFrame, league_id: str = "epl") -> pd.DataFrame:
    """Maps every real, completed row in the live CSV to its match_id in
    the real fixtures file via (home_team, away_team), falling back to
    also matching on real date when that pair is genuinely ambiguous --
    confirmed directly this session: Ligue 1's real 2026-27 calendar has
    Stade Rennais FC hosting Paris Saint-Germain TWICE (round 1 and round
    23), a real team-pair collision a team-name-only lookup silently
    resolved to whichever fixture happened to win the dict, double-
    counting one real result under two different real match_ids. Team-
    name-only matching is kept as the default (not every real pair is
    unique only by both team names -- a real postponed/rescheduled
    fixture can genuinely drift from the date this project's own
    fixtures.csv snapshot still has, and requiring an exact date match
    for every row would make that real, already-handled case newly
    fail here); date is only consulted to break a real tie among
    multiple real fixtures sharing the same team pair. Raises on an
    unrecognized team name rather than silently dropping the row (the
    same discipline `normalize_team_name` already enforces), raises if
    a completed match in the live feed has no corresponding fixture at
    all (a real data-integrity problem worth seeing immediately, not
    swallowing), and raises if a team-pair collision can't be resolved
    by date either (never silently guesses which real fixture a result
    belongs to)."""
    fixture_lookup: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for _, row in fixtures_df.iterrows():
        key = (row["home_team"], row["away_team"])
        fixture_lookup.setdefault(key, []).append((row["match_id"], row["date"]))

    fetch_ts = now_utc_iso()
    rows = []
    reader = csv.DictReader(io.StringIO(csv_text))
    for row in reader:
        home_raw = (row.get("HomeTeam") or "").strip()
        away_raw = (row.get("AwayTeam") or "").strip()
        fthg = (row.get("FTHG") or "").strip()
        ftag = (row.get("FTAG") or "").strip()
        date_raw = (row.get("Date") or "").strip()
        if not home_raw or not away_raw or fthg == "" or ftag == "":
            continue  # not yet played, or a trailing blank row

        home_team = normalize_team_name(home_raw, league_id=league_id)
        away_team = normalize_team_name(away_raw, league_id=league_id)
        key = (home_team, away_team)
        candidates = fixture_lookup.get(key)
        if not candidates:
            raise ValueError(
                f"Live result for {home_team} vs {away_team} has no matching fixture in "
                f"the {league_id} fixtures file -- check for a postponement/rearrangement or a fixture-list bug."
            )

        if len(candidates) == 1:
            match_id = candidates[0][0]
        else:
            real_date = _parse_date(date_raw)
            date_matches = [c for c in candidates if c[1] == real_date]
            if len(date_matches) != 1:
                raise ValueError(
                    f"Live result for {home_team} vs {away_team} on {real_date} matches {len(candidates)} real "
                    f"fixtures in the {league_id} fixtures file by team name alone (a genuine real repeat "
                    f"fixture, e.g. a double round-robin quirk), and {len(date_matches)} of them also match this "
                    f"real date -- refusing to guess which real match_id this result belongs to."
                )
            match_id = date_matches[0][0]

        rows.append({
            "match_id": match_id,
            "home_goals": int(fthg),
            "away_goals": int(ftag),
            "source_name": SOURCE_NAME,
            "source_timestamp": fetch_ts,
        })

    return pd.DataFrame(rows, columns=RESULTS_COLUMNS)


def fetch_all_live_results(fixtures_path: Path = FIXTURES_PATH, league_id: str = "epl") -> pd.DataFrame:
    """Top-level entry point: real completed 2026-27 results available
    right now, or an empty DataFrame if the season's file doesn't exist
    yet on football-data.co.uk."""
    fd_code = load_league_config(league_id).football_data_code
    csv_text = fetch_live_results_csv(fd_code)
    fixtures_df = pd.read_csv(fixtures_path)
    fd = parse_live_results(csv_text, fixtures_df, league_id=league_id) if csv_text is not None else pd.DataFrame(columns=RESULTS_COLUMNS)
    return add_espn_results(fd, fixtures_df, league_id)


ESPN_LOOKBACK_DAYS = 14


def add_espn_results(fd: pd.DataFrame, fixtures_df: pd.DataFrame, league_id: str, primary: str = "football-data.co.uk") -> pd.DataFrame:
    """football-data.co.uk results plus ESPN's for matches football-data has
    not published yet (it lags 2-3 days; ESPN posts within hours -- added
    2026-12-02 after checking the two agree on all 596 results both had
    this season). Where both have a match, football-data's score is kept
    and any disagreement is printed as a warning. An ESPN failure just
    leaves football-data's results."""
    from src.data_collection.fetch_espn_soccer_results import ESPN_SLUG, fetch_espn_results
    if league_id not in ESPN_SLUG:
        return fd
    try:
        espn, report = fetch_espn_results(league_id, fixtures_df, days=ESPN_LOOKBACK_DAYS)
    except Exception as e:  # noqa: BLE001 -- a second source must never break the primary one
        print(f"WARNING: ESPN results unavailable for {league_id} ({e.__class__.__name__}: {e}) -- {primary} only this run.")
        return fd
    if report["unknown_names"] or report["unmatched"]:
        print(f"WARNING: ESPN {league_id}: skipped unknown team names {report['unknown_names']}, unmatched {report['unmatched']}")
    both = espn.merge(fd, on="match_id", suffixes=("_espn", "_fd"))
    disagree = both[(both["home_goals_espn"] != both["home_goals_fd"]) | (both["away_goals_espn"] != both["away_goals_fd"])]
    for _, r in disagree.iterrows():
        print(f"WARNING: {r['match_id']}: ESPN {r['home_goals_espn']}-{r['away_goals_espn']} vs {primary} "
              f"{r['home_goals_fd']}-{r['away_goals_fd']} -- keeping {primary}'s.")
    extra = espn[~espn["match_id"].isin(fd["match_id"])]
    if len(extra):
        print(f"{league_id}: {len(extra)} result(s) from ESPN not yet on {primary}: {list(extra['match_id'])}")
    return pd.concat([fd, extra], ignore_index=True)


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", default="epl", dest="league_id")
    _args = _parser.parse_args()
    _fixtures_path = REPO_ROOT / "data" / "raw" / league_path(_args.league_id, "2026_27_fixtures.csv")
    results = fetch_all_live_results(_fixtures_path, league_id=_args.league_id)
    print(f"{len(results)} real completed 2026-27 result(s) available from {SOURCE_NAME}.")
    if not results.empty:
        print(results.to_string(index=False))
