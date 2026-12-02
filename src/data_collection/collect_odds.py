"""Match-odds (1X2, spreads/Asian handicap, totals) collector for the
2026-27 season.

Uses The Odds API (https://the-odds-api.com/) when a real API key is
configured -- read from the `ODDS_API_KEY` environment variable (via a
local, gitignored `.env` file; see `.env.example`), never hardcoded,
never committed. Their terms permit using this data inside a broader
analytical dashboard (not reselling it as a standalone data product),
which is what this project does.

**Without a configured key, this script does exactly what it did
before**: writes one `data_status=unavailable` sentinel row per
(fixture, market_type) (spec section 5.6 / 17 "If market odds are
unavailable, use model-only mode"). `market_available` must be derived
as False from those rows.

**With a configured key**: fetches the current EPL h2h, spreads, and
totals markets (confirmed available via a real API call, 2026-08-26 --
`markets=h2h,spreads,totals`), writes one real row per (fixture,
bookmaker, market_type) actually returned, and leaves every
(fixture, market_type) combination the API doesn't cover yet
(bookmakers post different markets at different times before kickoff)
as the same honest sentinel row as before. Raw per-bookmaker decimal
odds/lines are written as returned; overround removal and cross-
bookmaker averaging happen downstream (`src/features/build_market_features.py`
for h2h; `src/models/market_blend_model.py` for the validated blends).

**BTTS (both teams to score) is not available from this or any other
connected source**, confirmed directly rather than assumed: The Odds
API's `/odds` endpoint returns `INVALID_MARKET` for `btts` on this
sport (tested 2026-08-26), and football-data.co.uk's historical files
(the source behind `data/external/football_data_co_uk/`) have no BTTS
column either (checked directly: no `BTS`/`BTTS`/`both` column exists
in any cached season file, only Asian Handicap and Over/Under 2.5
columns). The `btts_yes_odds`/`btts_no_odds` schema columns remain as
an honest, permanently-empty placeholder, not removed, so downstream
code has a stable column to check `market_available` against if a
BTTS-capable source is ever connected. The model's own BTTS prediction
(`src/models/scoreline_models.btts_probability`) is unaffected --
it never depended on a real market baseline existing.

Only `current_*_odds` / the single `_line` per market are ever
populated by this collector -- The Odds API's free tier does not
provide historical opening/closing snapshots, so `opening_*_odds` and
`closing_*_odds` stay blank + flagged, not estimated.

Run: python -m src.data_collection.collect_odds
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.leagues import league_path, load_league_config  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402
from src.utils.versioning import log_data_version, now_utc_iso  # noqa: E402

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed -- ODDS_API_KEY can still come from a real env var

REPO_ROOT = Path(__file__).resolve().parents[2]
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()
ODDS_API_MARKETS = "h2h,spreads,totals"  # btts is INVALID_MARKET on this endpoint for this sport -- confirmed, not guessed
SOURCE_NAME = "the-odds-api.com"
MARKET_TYPES = ["h2h", "spreads", "totals"]

OUTPUT_COLUMNS = [
    "match_id", "season", "matchweek", "date", "kickoff_utc", "home_team", "away_team",
    "bookmaker", "market_type",
    "opening_home_odds", "opening_draw_odds", "opening_away_odds",
    "current_home_odds", "current_draw_odds", "current_away_odds",
    "closing_home_odds", "closing_draw_odds", "closing_away_odds",
    "spread_line", "home_spread_odds", "away_spread_odds",
    "total_line", "over_odds", "under_odds",
    "btts_yes_odds", "btts_no_odds",
    "odds_snapshot_type", "time_to_kickoff_hours", "odds_format", "odds_timestamp",
    "source_name", "source_url_or_page_title", "is_example", "is_real_data",
    "data_status", "collection_date", "notes",
]

SENTINEL_NOTE = (
    "No live odds-API subscription is connected to this pipeline (ODDS_API_KEY not set). Row exists "
    "only to preserve a match_id join for downstream code; market_available must be derived as False. "
    "Model predictions run in model-only mode until a real key is provided -- see .env.example."
)
UNCOVERED_NOTE = (
    "The Odds API is configured and reachable, but has not yet posted this market for this fixture "
    "(bookmakers open different markets at different times before kickoff) -- genuinely unavailable, "
    "not a collector failure."
)

_BLANK_ODDS_FIELDS = {
    "opening_home_odds": "", "opening_draw_odds": "", "opening_away_odds": "",
    "current_home_odds": "", "current_draw_odds": "", "current_away_odds": "",
    "closing_home_odds": "", "closing_draw_odds": "", "closing_away_odds": "",
    "spread_line": "", "home_spread_odds": "", "away_spread_odds": "",
    "total_line": "", "over_odds": "", "under_odds": "",
    "btts_yes_odds": "", "btts_no_odds": "",
}


def sentinel_row(fx: dict, market_type: str, fetch_ts: str, note: str) -> dict:
    return {
        "match_id": fx["match_id"], "season": fx["season"], "matchweek": fx["matchweek"],
        "date": fx["date"], "kickoff_utc": fx["kickoff_utc"], "home_team": fx["home_team"], "away_team": fx["away_team"],
        "bookmaker": "", "market_type": market_type,
        **_BLANK_ODDS_FIELDS,
        "odds_snapshot_type": "unknown", "time_to_kickoff_hours": "", "odds_format": "decimal",
        # source_name is ALWAYS "none_available" here, regardless of whether
        # ODDS_API_KEY is configured: is_real_data=False on every sentinel
        # row, and a populated source_name next to is_real_data=False would
        # misleadingly suggest a real fetch happened for this specific row.
        "odds_timestamp": fetch_ts, "source_name": "none_available",
        "source_url_or_page_title": "", "is_example": False, "is_real_data": False,
        "data_status": "unavailable", "collection_date": fetch_ts[:10], "notes": note,
    }


MAX_KICKOFF_GAP = pd.Timedelta(hours=36)


def match_fixture(fixtures: list[dict], home: str, away: str, commence_time: str | None) -> dict | None:
    """The fixture an Odds API event prices: same home and away team AND
    the scheduled kickoff closest to the event's commence_time, within
    MAX_KICKOFF_GAP (36h covers a late kickoff-time change; teams that
    meet again are days or weeks apart). No time, or no meeting close
    enough -> None (skipped, never guessed).

    Fixed 2026-12-02: this used to be a lookup on (home, away) alone, so
    when a pair meets more than once (NBA and college basketball
    routinely; Ligue 1's Rennes v PSG twice) the odds were attached to
    the pair's LAST meeting in the fixture list -- e.g. tonight's
    Celtics v Hornets odds published on their 24 January game."""
    if not commence_time:
        return None
    t = pd.Timestamp(commence_time)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    best, best_gap = None, None
    for fx in fixtures:
        if fx["home_team"] != home or fx["away_team"] != away or not fx.get("kickoff_utc"):
            continue
        k = pd.Timestamp(fx["kickoff_utc"])
        k = k.tz_localize("UTC") if k.tzinfo is None else k.tz_convert("UTC")
        gap = abs(k - t)
        if gap <= MAX_KICKOFF_GAP and (best_gap is None or gap < best_gap):
            best, best_gap = fx, gap
    return best


def fetch_real_odds(fetch_ts: str, league_id: str, odds_api_url: str, fixtures_path: Path) -> tuple[dict[tuple[str, str], list[dict]], str | None]:
    """Returns ((match_id, market_type) -> list of real per-bookmaker row
    dicts, error_message_or_None)."""
    resp = requests.get(odds_api_url, params={
        "apiKey": ODDS_API_KEY, "regions": "uk,us,eu", "markets": ODDS_API_MARKETS, "oddsFormat": "decimal",
    }, timeout=30)
    if resp.status_code != 200:
        try:
            err = resp.json().get("message", resp.text)
        except Exception:
            err = resp.text
        return {}, f"HTTP {resp.status_code}: {err}"

    events = resp.json()
    with open(fixtures_path, newline="", encoding="utf-8") as f:
        fixtures = list(csv.DictReader(f))

    rows_by_key: dict[tuple[str, str], list[dict]] = {}
    unknown_names: set[str] = set()
    for event in events:
        try:
            home = normalize_team_name(event["home_team"], league_id=league_id)
            away = normalize_team_name(event["away_team"], league_id=league_id)
        except KeyError:
            # Skip rather than guess -- but loudly: seven soccer clubs went a
            # whole season without odds because this used to be silent.
            for n in (event["home_team"], event["away_team"]):
                try:
                    normalize_team_name(n, league_id=league_id)
                except KeyError:
                    unknown_names.add(n)
            continue
        fx = match_fixture(fixtures, home, away, event.get("commence_time"))
        if fx is None:
            continue

        for bm in event.get("bookmakers", []):
            for market in bm.get("markets", []):
                market_type = market.get("key")
                if market_type not in MARKET_TYPES:
                    continue
                outcomes = market.get("outcomes", [])
                row = {
                    "match_id": fx["match_id"], "season": fx["season"], "matchweek": fx["matchweek"],
                    "date": fx["date"], "kickoff_utc": fx["kickoff_utc"], "home_team": home, "away_team": away,
                    # bm["key"] (e.g. "betfair_ex_uk" vs "betfair_ex_eu") is the
                    # real unique identifier -- two distinct bookmaker keys can
                    # share the same display title ("Betfair"), which produced
                    # genuine (match_id, bookmaker, market_type) duplicates when
                    # this used title alone (caught via validate_raw_data.py).
                    "bookmaker": bm.get("key", bm.get("title", "")), "market_type": market_type,
                    **_BLANK_ODDS_FIELDS,
                    "odds_snapshot_type": "current", "time_to_kickoff_hours": "", "odds_format": "decimal",
                    "odds_timestamp": bm.get("last_update", fetch_ts), "source_name": SOURCE_NAME,
                    "source_url_or_page_title": odds_api_url, "is_example": False, "is_real_data": True,
                    "data_status": "live", "collection_date": fetch_ts[:10],
                    "notes": "Real current decimal odds from The Odds API. Opening/closing snapshots are not "
                             "available on the free tier and are intentionally left blank.",
                }

                if market_type == "h2h":
                    # draw_odds is intentionally NOT required: a sport with
                    # no real draw outcome (NFL/NBA moneylines only ever
                    # list the two teams, never a "Draw" option -- real,
                    # not a gap in the data) must still get its real
                    # home/away odds recorded; current_draw_odds just stays
                    # blank (the default in _BLANK_ODDS_FIELDS) rather than
                    # the whole row being silently dropped, which is what
                    # happened here before this was caught (confirmed
                    # directly: 0/272 real NFL h2h rows despite the API
                    # actually returning real prices for every one).
                    by_name = {o["name"]: o["price"] for o in outcomes}
                    home_odds, away_odds, draw_odds = by_name.get(event["home_team"]), by_name.get(event["away_team"]), by_name.get("Draw")
                    if home_odds is None or away_odds is None:
                        continue
                    row["current_home_odds"], row["current_away_odds"] = home_odds, away_odds
                    if draw_odds is not None:
                        row["current_draw_odds"] = draw_odds

                elif market_type == "spreads":
                    by_name = {o["name"]: o for o in outcomes}
                    home_o, away_o = by_name.get(event["home_team"]), by_name.get(event["away_team"])
                    if home_o is None or away_o is None:
                        continue
                    row["spread_line"], row["home_spread_odds"], row["away_spread_odds"] = home_o.get("point"), home_o.get("price"), away_o.get("price")

                elif market_type == "totals":
                    by_name = {o["name"]: o for o in outcomes}
                    over_o, under_o = by_name.get("Over"), by_name.get("Under")
                    if over_o is None or under_o is None:
                        continue
                    row["total_line"], row["over_odds"], row["under_odds"] = over_o.get("point"), over_o.get("price"), under_o.get("price")

                rows_by_key.setdefault((fx["match_id"], market_type), []).append(row)
    if unknown_names:
        print(f"::warning::{league_id}: The Odds API team name(s) not in src/utils/team_names.py, their games got NO odds: "
              f"{sorted(unknown_names)}")
    return rows_by_key, None


ODDS_FETCH_FAILED_EXIT_CODE = 3


def _count_existing_real_rows(path: Path) -> int:
    if not path.exists():
        return 0
    with open(path, newline="", encoding="utf-8") as f:
        return sum(1 for r in csv.DictReader(f) if r.get("is_real_data") == "True")


def _write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main(league_id: str = "epl") -> None:
    cfg = load_league_config(league_id)
    fixtures_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_fixtures.csv")
    output_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_odds.csv")
    odds_api_url = f"https://api.the-odds-api.com/v4/sports/{cfg.odds_api_sport_key}/odds/"

    fetch_ts = now_utc_iso()
    with open(fixtures_path, newline="", encoding="utf-8") as f:
        fixtures = list(csv.DictReader(f))

    if not ODDS_API_KEY:
        print("ODDS_API_KEY not set (see .env.example) -- writing honest unavailable sentinel rows for all fixtures.")
        rows = [sentinel_row(fx, mt, fetch_ts, SENTINEL_NOTE) for fx in fixtures for mt in MARKET_TYPES]
        real_count = 0
    else:
        print(f"ODDS_API_KEY configured -- fetching live {cfg.display_name} {ODDS_API_MARKETS} odds from {odds_api_url} ...")
        rows_by_key, error = fetch_real_odds(fetch_ts, league_id, odds_api_url, fixtures_path)
        if error:
            # Keep the last real snapshot rather than blanking it: on
            # 2026-11-22 a deactivated key turned every league's real
            # odds into sentinels in one run. Each kept row still carries
            # its own real odds_timestamp, so its age stays visible
            # downstream. Exit non-zero so the workflow records the
            # failure (REFRESH_FAILURES) instead of it passing silently.
            existing_real = _count_existing_real_rows(output_path)
            if existing_real:
                print(f"WARNING: The Odds API request failed ({error}) -- keeping the existing "
                      f"{existing_real} real odds rows in {output_path.name} untouched (not overwriting real odds on failure).")
                sys.exit(ODDS_FETCH_FAILED_EXIT_CODE)
            print(f"WARNING: The Odds API request failed ({error}) and no earlier real odds exist -- "
                  f"writing unavailable sentinel rows.")
            rows = [sentinel_row(fx, mt, fetch_ts, f"API request failed: {error}") for fx in fixtures for mt in MARKET_TYPES]
            _write_rows(output_path, rows)
            print(f"Wrote {len(rows)} rows (0 real) to {output_path}")
            sys.exit(ODDS_FETCH_FAILED_EXIT_CODE)
        else:
            rows = []
            real_count = 0
            covered_fixtures = set()
            for fx in fixtures:
                for mt in MARKET_TYPES:
                    match_rows = rows_by_key.get((fx["match_id"], mt))
                    if match_rows:
                        rows.extend(match_rows)
                        real_count += len(match_rows)
                        covered_fixtures.add(fx["match_id"])
                    else:
                        rows.append(sentinel_row(fx, mt, fetch_ts, UNCOVERED_NOTE))
            print(f"Got real odds for {len(covered_fixtures)} fixtures ({real_count} bookmaker/market rows across "
                  f"{ODDS_API_MARKETS}); {len(fixtures) - len(covered_fixtures)} fixtures have no market posted yet.")

    _write_rows(output_path, rows)
    print(f"Wrote {len(rows)} rows ({real_count} real) to {output_path}")

    log_data_version(
        dataset_name=f"{league_id}_2026_27_real_odds",
        # Same rule as sentinel_row(): only claim the real source name if
        # real rows were actually obtained, not just because a key was set.
        source_name=SOURCE_NAME if real_count > 0 else "none_available",
        source_timestamp=fetch_ts,
        row_count=len(rows),
        is_real_data=real_count > 0,
        notes=f"{real_count} real bookmaker/market rows; rest are honest unavailable sentinels.",
    )


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", default="epl", dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
