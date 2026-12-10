"""Collect real historical results for a UEFA club competition (UCL,
UEL or UECL) as far back as fixturedownload.com's feed actually goes for
each one -- confirmed live, not assumed: UCL back to 2017-18, UEL back
to 2019-20, UECL only back to 2024-25.

ESPN backfill (added 2026-12-10, when UEL/UECL were re-added): seasons
older than fixturedownload.com's floor come from ESPN's public
scoreboard (site.api.espn.com, one request per calendar day of the
season), for UEL 2017-18/2018-19 (matching UCL's depth) and UECL
2021-22..2023-24 (the competition's first three seasons -- its thin
history is why it was removed on 2026-11-14). Only finished main-
competition matches are kept (qualifying rounds are a separate ESPN
league). ESPN's own season slug labels the stage ("group-stage" ->
league_phase, anything else -> knockout); round numbers are the rank of
the match's ISO week within its stage, the same 1..6 group / 7.. knockout
numbering fixturedownload.com uses for old-format seasons. A season comes
from exactly one source, never both. The pre-2024-25 seasons used the old
32/48-team group-stage format rather than today's 36-team Swiss-model
league phase, but the real match data (teams, scores, dates) is
exactly as usable for Elo/Dixon-Coles fitting either way -- a goal is
a goal regardless of which stage structure produced the fixture list,
so this collector doesn't draw a line at the format change.

Source: fixturedownload.com's public JSON feed, the same source (and
shape) the current-season fixtures collector uses, one season-slug per
real season (e.g. https://fixturedownload.com/feed/json/champions-league-2024).
No football-data.co.uk coverage exists for any UEFA club competition
(football_data_code is intentionally None in config/leagues.yaml) --
this is a bespoke collector, not collect_historical_results.py.

Pulls EVERY real match each season's feed has, not just the league/
group phase -- the knockout rounds that followed it (confirmed real,
fully scored: playoff round through the Final) are real signal about
team strength too and are kept for fitting. `round_number` and `stage`
columns let a consumer separate the real round-robin phase from
knockout matches explicitly. `stage` is derived from the feed's own
real `Group` field (non-null for every real group/league-phase match,
null for every real knockout match, confirmed directly across both
the old group-stage era and the new Swiss-model era) rather than from
a round-number cutoff -- round-number cutoffs differ by era (old-
format group stage was rounds 1-6 for a group of 4; the new Swiss
league phase is rounds 1-8) and guessing one from current-season
config would silently mislabel every old season's knockout rounds 7-8
as league phase. Whether/how predict_continental_cup_matches.py and
backtest_continental_cup.py use the knockout rows is each of those
scripts' own, separate decision -- this collector's only job is making
the real data available, unfiltered.

Run: python -m src.data_collection.collect_continental_cup_historical --league uecl
"""
from __future__ import annotations

import csv
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.leagues import continental_cup_league_ids, league_path, load_league_config  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402
from src.utils.versioning import log_data_version, now_utc_iso  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_NAME = "fixturedownload.com"
# Earliest real season year fixturedownload.com's feed actually has for
# each competition -- confirmed live (HTTP 200 vs 404) across a wide
# range of candidate years before picking these, not assumed from when
# each competition itself started.
EARLIEST_SEASON_YEAR = {"ucl": 2017, "uel": 2019, "uecl": 2024}
# Seasons older than fixturedownload.com's floor, read from ESPN instead
# (see module docstring). UECL started in 2021-22, so this is all of it.
ESPN_BACKFILL_SEASON_YEARS = {"uel": [2017, 2018], "uecl": [2021, 2022, 2023]}
ESPN_SLUG = {"ucl": "uefa.champions", "uel": "uefa.europa", "uecl": "uefa.europa.conf"}
ESPN_SOURCE_NAME = "site.api.espn.com (scoreboard)"
LATEST_SEASON_YEAR = 2025  # -> real 2025-26, the current season's most recent prior cycle

# Confirmed real, individually-investigated exceptions to "every row in
# a concluded historical season has a real score" -- NOT a general
# escape hatch (an unexpected unscored row outside this set still
# raises below, exactly as before).
KNOWN_UNSCORED_MATCH_NUMBERS: dict[tuple[str, int, int], str] = {
    # (league_id, season_year, match_number): "Home v Away".
    # 2019-20 Europa League Round-of-16 first leg, scheduled 2020-03-12,
    # the day UEFA competitions shut down for COVID-19; the feed kept
    # these two never-played placeholder rows after UEFA replaced the
    # ties with single-leg matches in August 2020.
    ("uel", 2019, 179): "Sevilla v Roma",
    ("uel", 2019, 181): "Internazionale v Getafe",
    # 2021-22 Europa League Round-of-16, both legs: UEFA expelled every
    # Russian club in February 2022; RB Leipzig advanced by walkover.
    ("uel", 2021, 115): "Leipzig v Spartak Moskva",
    ("uel", 2021, 125): "Spartak Moskva v Leipzig",
}


def historical_season_years(league_id: str) -> list[int]:
    """Every season year collected, from either source, oldest first."""
    return sorted(ESPN_BACKFILL_SEASON_YEARS.get(league_id, []) + fixturedownload_season_years(league_id))


def fixturedownload_season_years(league_id: str) -> list[int]:
    return list(range(EARLIEST_SEASON_YEAR[league_id], LATEST_SEASON_YEAR + 1))

OUTPUT_COLUMNS = [
    "season", "match_id", "date", "home_team", "away_team",
    "round_number", "stage",
    "home_goals", "away_goals", "result",
    "home_xg", "away_xg",
    "home_shots", "away_shots", "home_shots_on_target", "away_shots_on_target",
    "home_possession", "away_possession",
    "home_ppda", "away_ppda",
    "home_big_chances", "away_big_chances",
    "home_set_piece_xg", "away_set_piece_xg",
    "home_red_cards", "away_red_cards",
    "referee", "stadium", "attendance",
    "source_name", "source_url_or_page_title", "source_timestamp",
    "is_real_data", "data_status", "notes",
]

UNAVAILABLE_NOTE = (
    "Advanced metrics (xG, possession, PPDA, big_chances, set_piece_xg), referee, and attendance are "
    "not published by fixturedownload.com and are intentionally left blank rather than estimated."
)


def stage_for_match(group: str | None, round_number: int, season_has_real_groups: bool, swiss_league_phase_rounds: int) -> str:
    """"league_phase" for every real group/round-robin-phase match,
    "knockout" otherwise.

    For an old-format season (real `Group` values present on SOME of
    its real rows -- the 32/48-team group-stage era), the feed's own
    real `Group` field is the signal: non-null exactly for group-phase
    matches, confirmed directly. A real round-number cutoff would be
    wrong here anyway (group stage is rounds 1-6, not today's 1-8).

    For a Swiss-model season (2024-25 onward), the feed's real `Group`
    field is null on EVERY row -- league phase and knockout alike
    (confirmed directly) -- so `Group` carries no signal there at all.
    Caught the hard way: trusting `group` alone here silently labeled
    every real 2024-25/2025-26 match "knockout", including the real
    144 real league-phase matches each season, which emptied those two
    seasons out of backtest_continental_cup.py's league-phase scoring
    entirely without ever raising an error. `season_has_real_groups`
    (computed once per season, from whether ANY of its real rows has a
    non-null Group) is what decides which signal applies -- round
    number is only ever trusted for a season already confirmed to be
    Swiss-model, never as a global default."""
    if season_has_real_groups:
        return "league_phase" if group else "knockout"
    return "league_phase" if round_number <= swiss_league_phase_rounds else "knockout"


def _espn_day_events(slug: str, day: str) -> list[dict]:
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={day}"
    for attempt in range(4):
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            resp.raise_for_status()
            return resp.json().get("events", [])
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    return []


def slim_espn_event(ev: dict) -> dict:
    """Only the ESPN event fields this collector reads (the full events
    are ~25x larger and would bloat the committed cache)."""
    comp = ev["competitions"][0]
    return {
        "id": ev["id"], "date": ev["date"],
        "season": {k: (ev.get("season") or {}).get(k) for k in ("year", "slug")},
        "status": {"type": {k: ev["status"]["type"].get(k) for k in ("name", "completed")}},
        "competitions": [{
            "venue": {"fullName": (comp.get("venue") or {}).get("fullName")},
            "competitors": [{"homeAway": c["homeAway"], "score": c.get("score"),
                             "team": {"displayName": c["team"]["displayName"]}} for c in comp["competitors"]],
        }],
    }


def espn_season_rows(league_id: str, year: int, cfg) -> list[dict]:
    """Every finished main-competition match of one season from ESPN's
    scoreboard, in this collector's OUTPUT_COLUMNS shape. ESPN dates
    each event in UTC; scheduled/postponed/abandoned events are skipped
    (only STATUS_FULL_TIME / _FINAL_AET / _FINAL_PEN count, scored at
    the end of extra time, which is what fixturedownload.com records
    too -- a shoot-out is not part of the score)."""
    slug = ESPN_SLUG[league_id]
    season_label = f"{year}-{str(year + 1)[2:]}"
    # A concluded season never changes, so its raw events are cached once
    # (data/external/espn_{league}_{year}.json, the same role the
    # fixturedownload_*.json caches play) and re-read on later runs.
    cache_path = REPO_ROOT / "data" / "external" / f"espn_{league_id}_{year}.json"
    if cache_path.exists():
        cached = json.loads(cache_path.read_text())
        fetch_ts, events = cached["fetched_at"], cached["events"]
    else:
        fetch_ts = now_utc_iso()
        events: dict[str, dict] = {}
        day = date(year, 8, 1)
        while day <= date(year + 1, 6, 15):
            for ev in _espn_day_events(slug, day.strftime("%Y%m%d")):
                events[ev["id"]] = ev
            day += timedelta(days=1)
            time.sleep(0.05)
        events = {eid: slim_espn_event(ev) for eid, ev in events.items()}
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({"fetched_at": fetch_ts, "events": events}, separators=(",", ":")))

    # ESPN's main-competition feed also carries the late qualifying and
    # qualifying play-off rounds (UEL 2017-18/2018-19); the first group-
    # stage kickoff is the line -- everything before it is qualifying,
    # which fixturedownload.com's feeds don't carry either.
    group_start = min(ev["date"] for ev in events.values() if (ev.get("season") or {}).get("slug") == "group-stage")
    raw = []
    for ev in events.values():
        if ev["date"] < group_start:
            continue
        comp = ev["competitions"][0]
        if not ev["status"]["type"].get("completed") or ev["status"]["type"]["name"] not in (
                "STATUS_FULL_TIME", "STATUS_FINAL_AET", "STATUS_FINAL_PEN", "STATUS_FINAL"):
            continue
        if (ev.get("season") or {}).get("year") != year:
            continue
        home_c = next(c for c in comp["competitors"] if c["homeAway"] == "home")
        away_c = next(c for c in comp["competitors"] if c["homeAway"] == "away")
        dt_utc = datetime.strptime(ev["date"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
        raw.append({
            "event_id": ev["id"], "dt": dt_utc,
            "stage": "league_phase" if (ev.get("season") or {}).get("slug") == "group-stage" else "knockout",
            "home": normalize_team_name(home_c["team"]["displayName"], league_id=league_id),
            "away": normalize_team_name(away_c["team"]["displayName"], league_id=league_id),
            "home_goals": int(home_c["score"]), "away_goals": int(away_c["score"]),
            "venue": (comp.get("venue") or {}).get("fullName") or "",
        })
    # Round number = rank of the match's ISO week within its stage
    # (group matchdays 1..6, knockout rounds numbered on after them). A
    # group match moved out of its matchday's week (UECL 2023-24: Israeli
    # clubs' October 2023 fixtures were postponed) belongs to the last
    # full matchday week at or before it -- never a later one, so the
    # backtest still only uses results from before the round it is in.
    from collections import Counter
    week_counts = {st: Counter(r["dt"].isocalendar()[:2] for r in raw if r["stage"] == st) for st in ("league_phase", "knockout")}
    busiest = max(week_counts["league_phase"].values())
    group_weeks = sorted(w for w, n in week_counts["league_phase"].items() if n >= busiest / 4)
    knockout_weeks = sorted(week_counts["knockout"])
    n_group_rounds = len(group_weeks)
    rows = []
    for r in raw:
        wk = r["dt"].isocalendar()[:2]
        if r["stage"] == "league_phase":
            round_number = max([i + 1 for i, w in enumerate(group_weeks) if w <= wk] or [1])
        else:
            round_number = knockout_weeks.index(wk) + 1 + n_group_rounds
        hg, ag = r["home_goals"], r["away_goals"]
        rows.append({
            "season": season_label,
            "match_id": (f"{cfg.match_id_prefix}{str(year)[2:]}{str(year + 1)[2:]}_R{round_number:02d}_"
                         f"ESPN{r['event_id']}_{r['home'].replace(' ', '')}_{r['away'].replace(' ', '')}"),
            "date": r["dt"].strftime("%Y-%m-%d"), "home_team": r["home"], "away_team": r["away"],
            "round_number": round_number, "stage": r["stage"],
            "home_goals": hg, "away_goals": ag,
            "result": "home_win" if hg > ag else ("away_win" if ag > hg else "draw"),
            **{c: "" for c in OUTPUT_COLUMNS if c.startswith(("home_", "away_")) and c not in ("home_team", "away_team", "home_goals", "away_goals")},
            "referee": "", "stadium": r["venue"], "attendance": "",
            "source_name": ESPN_SOURCE_NAME,
            "source_url_or_page_title": f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard (season {season_label}, one request per day)",
            "source_timestamp": fetch_ts,
            "is_real_data": True, "data_status": "completed", "notes": UNAVAILABLE_NOTE,
        })
    if n_group_rounds != 6:
        raise ValueError(f"{cfg.display_name} {season_label} from ESPN: expected 6 group matchdays, found {n_group_rounds} -- investigate")
    return rows


def main(league_id: str) -> None:
    cfg = load_league_config(league_id)
    output_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv")
    swiss_league_phase_rounds = (cfg.expected_fixture_count or 0) // (cfg.n_teams // 2)

    rows = []
    for year in ESPN_BACKFILL_SEASON_YEARS.get(league_id, []):
        rows.extend(espn_season_rows(league_id, year, cfg))
        print(f"{cfg.display_name} {year}-{str(year + 1)[2:]}: ESPN backfill done")

    for year in fixturedownload_season_years(league_id):
        season_label = f"{year}-{str(year + 1)[2:]}"
        source_url = f"https://fixturedownload.com/feed/json/{cfg.fixturedownload_slug}-{year}"
        raw_cache_path = REPO_ROOT / "data" / "external" / f"fixturedownload_{league_id}_{year}.json"

        fetch_ts = now_utc_iso()
        resp = requests.get(source_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        resp.raise_for_status()
        raw_cache_path.parent.mkdir(parents=True, exist_ok=True)
        raw_cache_path.write_bytes(resp.content)
        matches = resp.json()
        season_has_real_groups = any(m.get("Group") for m in matches)

        for m in matches:
            if m["HomeTeamScore"] is None or m["AwayTeamScore"] is None:
                if (league_id, year, m["MatchNumber"]) not in KNOWN_UNSCORED_MATCH_NUMBERS:
                    raise ValueError(
                        f"Unexpected unscored real match in {cfg.display_name} {season_label}: "
                        f"MatchNumber {m['MatchNumber']} ({m['HomeTeam']} v {m['AwayTeam']}). "
                        f"Investigate before silently dropping it."
                    )
                print(
                    f"Skipping known stale unscored row in {cfg.display_name} {season_label}: "
                    f"MatchNumber {m['MatchNumber']} ({m['HomeTeam']} v {m['AwayTeam']}) -- see "
                    f"KNOWN_UNSCORED_MATCH_NUMBERS."
                )
                continue

            home = normalize_team_name(m["HomeTeam"], league_id=league_id)
            away = normalize_team_name(m["AwayTeam"], league_id=league_id)
            dt_utc = datetime.strptime(m["DateUtc"], "%Y-%m-%d %H:%M:%SZ").replace(tzinfo=timezone.utc)
            home_goals, away_goals = int(m["HomeTeamScore"]), int(m["AwayTeamScore"])
            result = "home_win" if home_goals > away_goals else ("away_win" if away_goals > home_goals else "draw")
            round_number = int(m["RoundNumber"])

            match_id = (
                f"{cfg.match_id_prefix}{str(year)[2:]}{str(year + 1)[2:]}_R{round_number:02d}_"
                f"{m['MatchNumber']:03d}_{home.replace(' ', '')}_{away.replace(' ', '')}"
            )

            rows.append({
                "season": season_label, "match_id": match_id, "date": dt_utc.strftime("%Y-%m-%d"),
                "home_team": home, "away_team": away,
                "round_number": round_number,
                "stage": stage_for_match(m.get("Group"), round_number, season_has_real_groups, swiss_league_phase_rounds),
                "home_goals": home_goals, "away_goals": away_goals, "result": result,
                "home_xg": "", "away_xg": "",
                "home_shots": "", "away_shots": "", "home_shots_on_target": "", "away_shots_on_target": "",
                "home_possession": "", "away_possession": "",
                "home_ppda": "", "away_ppda": "",
                "home_big_chances": "", "away_big_chances": "",
                "home_set_piece_xg": "", "away_set_piece_xg": "",
                "home_red_cards": "", "away_red_cards": "",
                "referee": "", "stadium": m.get("Location") or "", "attendance": "",
                "source_name": SOURCE_NAME, "source_url_or_page_title": source_url, "source_timestamp": fetch_ts,
                "is_real_data": True, "data_status": "completed", "notes": UNAVAILABLE_NOTE,
            })

    rows.sort(key=lambda r: r["date"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    years = historical_season_years(league_id)
    n_league_phase = sum(1 for r in rows if r["stage"] == "league_phase")
    n_knockout = len(rows) - n_league_phase
    print(
        f"Wrote {len(rows)} real historical matches to {output_path} "
        f"({n_league_phase} league/group phase, {n_knockout} knockout, across real {years[0]}-{str(years[0]+1)[2:]} "
        f"through {years[-1]}-{str(years[-1]+1)[2:]})"
    )

    log_data_version(
        dataset_name=f"{league_id}_historical_matches",
        source_name=SOURCE_NAME,
        source_timestamp=now_utc_iso(),
        row_count=len(rows),
        is_real_data=True,
        notes=(
            f"{cfg.display_name}, real {years[0]}-{str(years[0]+1)[2:]} through {years[-1]}-{str(years[-1]+1)[2:]} "
            f"cycles ({len(years)} seasons: fixturedownload.com, plus ESPN's scoreboard for "
            f"{ESPN_BACKFILL_SEASON_YEARS.get(league_id) or 'no'} season years older than its feed) "
            f"-- mixes the old group-stage format with the current 36-team Swiss-model league phase; `stage` "
            f"distinguishes them per match via the feed's own real Group field, not a round-number guess."
        ),
    )


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", required=True, choices=continental_cup_league_ids(), dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
