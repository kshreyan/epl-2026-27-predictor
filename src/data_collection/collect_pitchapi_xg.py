"""Collect match-level expected goals (xG) from PitchAPI (pitchapi.dev)
for the five domestic leagues and the three UEFA club competitions.

UEL/UECL (added 2026-12-10): their PitchAPI league ids were not known
when they were re-added (the key lives only in GitHub Actions), so they
are looked up by name in GET /v1/leagues at run time -- exactly one
league must match, otherwise the run stops and prints the candidates
rather than guessing.

PitchAPI publishes shot-level xG (`expected_goals` per shot in
GET /v1/matches/{id}/shots); a team's match xG is the sum over its shots.
Auth: X-API-KEY header (PITCH_API_KEY repo secret / .env). Its terms
allow storing and republishing the data.

The account is on PitchAPI Pro (upgraded 2026-12-01): the archive back
to 2021/2022, no daily cap, 1,200 requests/minute. (On the free plan
only 2025/2026 onward is readable -- older seasons return 403
PLAN_UPGRADE_REQUIRED.)

Team names are mapped to this project's canonical names (team_names.py)
first exactly, then by an unambiguous fuzzy match against the league's
own known teams; an unmapped team drops the match (counted, never
guessed). Incremental: matches already in the output are not re-fetched.

Run: python -m src.data_collection.collect_pitchapi_xg --league epl
"""
from __future__ import annotations

import argparse
import difflib
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path  # noqa: E402
from src.utils.team_names import CANONICAL_TEAMS, normalize_team_name  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

try:
    from dotenv import load_dotenv
    load_dotenv(REPO_ROOT / ".env")
except ImportError:
    pass

BASE = "https://api.pitchapi.dev/v1"
PITCHAPI_LEAGUE_ID = {  # from GET /v1/leagues (names are not unique -- matched on country too)
    "epl": "l_4WFCIZ", "la_liga": "l_0ErfuF", "serie_a": "l_0ALvwF",
    "bundesliga": "l_1Isor4", "ligue_1": "l_3FJFUl", "ucl": "l_0bfbkO",
}
# Exact league names accepted for the run-time lookup (lower-cased).
PITCHAPI_LEAGUE_NAMES = {
    "uel": {"uefa europa league", "europa league"},
    "uecl": {"uefa conference league", "uefa europa conference league", "conference league", "europa conference league"},
}
SEASONS = ["2021/2022", "2022/2023", "2023/2024", "2024/2025", "2025/2026", "2026/2027"]  # Pro archive
MIN_INTERVAL_S = 0.3  # per process; six leagues in parallel stay well under 1,200 requests/minute
FUZZY_MIN_RATIO = 0.75
COLUMNS = ["pitch_match_id", "season", "date", "kickoff_utc", "home_team", "away_team", "home_goals", "away_goals",
           "home_xg", "away_xg", "home_shots", "away_shots", "source_name", "source_timestamp"]

_last_call = 0.0


def _get(path: str, params: dict | None = None) -> dict:
    global _last_call
    wait = MIN_INTERVAL_S - (time.monotonic() - _last_call)
    if wait > 0:
        time.sleep(wait)
    for attempt in range(4):
        resp = requests.get(f"{BASE}{path}", params=params, headers={"X-API-KEY": os.environ["PITCH_API_KEY"]}, timeout=30)
        _last_call = time.monotonic()
        if resp.status_code == 429:
            time.sleep(float(resp.headers.get("Retry-After", 5)) + 1)
            continue
        if resp.status_code >= 500 and attempt < 3:
            time.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
        return resp.json()["data"]
    resp.raise_for_status()
    return {}


def resolve_league_id(league_id: str) -> str:
    if league_id in PITCHAPI_LEAGUE_ID:
        return PITCHAPI_LEAGUE_ID[league_id]
    data = _get("/leagues")
    leagues = data.get("leagues", data) if isinstance(data, dict) else data
    wanted = PITCHAPI_LEAGUE_NAMES[league_id]
    hits = [lg for lg in leagues if str(lg.get("name", "")).strip().lower() in wanted]
    if len(hits) != 1:
        names = sorted({str(lg.get("name")) for lg in leagues if any(w in str(lg.get("name", "")).lower() for w in ("europa", "conference"))})
        raise SystemExit(f"{league_id}: expected exactly one PitchAPI league named {sorted(wanted)}, found {len(hits)}. "
                         f"Europa/Conference-like names on PitchAPI: {names}")
    print(f"{league_id}: PitchAPI league '{hits[0].get('name')}' -> {hits[0]['id']}")
    return hits[0]["id"]


def canonical_team(name: str, league_id: str) -> str | None:
    try:
        return normalize_team_name(name, league_id=league_id)
    except KeyError:
        pass
    known = list(CANONICAL_TEAMS[league_id])
    scored = sorted(((difflib.SequenceMatcher(None, name.lower(), k.lower()).ratio(), k) for k in known), reverse=True)
    if scored and scored[0][0] >= FUZZY_MIN_RATIO and (len(scored) == 1 or scored[0][0] - scored[1][0] > 0.1):
        return scored[0][1]
    return None


def match_xg(match_id: str, home_id: str, away_id: str) -> tuple[float, float, int, int]:
    data = _get(f"/matches/{match_id}/shots")
    xg = {home_id: 0.0, away_id: 0.0}
    n = {home_id: 0, away_id: 0}
    for period in (data or {}).get("periods") or []:  # null for matches with no shot data
        for shot in period.get("shots") or []:
            team = shot.get("team_id")
            if team in xg and shot.get("expected_goals") is not None:
                xg[team] += float(shot["expected_goals"])
                n[team] += 1
    return xg[home_id], xg[away_id], n[home_id], n[away_id]


def _write(out_path: Path, existing: pd.DataFrame, rows: list[dict]) -> pd.DataFrame:
    combined = pd.concat([existing, pd.DataFrame(rows, columns=COLUMNS)], ignore_index=True).sort_values(["date", "pitch_match_id"])
    combined.to_csv(out_path, index=False)
    return combined


def main(league_id: str) -> None:
    out_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "xg_pitchapi.csv")
    existing = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame(columns=COLUMNS)
    have = set(existing["pitch_match_id"])
    rows, unmapped = [], set()
    pitch_league = resolve_league_id(league_id)
    for season in SEASONS:
        listing = _get(f"/leagues/{pitch_league}/matches", {"season": season, "status": "played"})
        for m in listing.get("matches", []):
            if m.get("status") != "finished" or m["id"] in have:
                continue
            home, away = canonical_team(m["home_team"]["name"], league_id), canonical_team(m["away_team"]["name"], league_id)
            if home is None or away is None:
                unmapped.update(n for n, c in ((m["home_team"]["name"], home), (m["away_team"]["name"], away)) if c is None)
                continue
            hx, ax, hn, an = match_xg(m["id"], m["home_team"]["id"], m["away_team"]["id"])
            if hn + an == 0:
                continue  # no shot data published for this match -- skipped, not zero-filled
            if len(rows) % 200 == 199:  # checkpoint, so a failure mid-backfill keeps what was fetched
                _write(out_path, existing, rows)
            rows.append({
                "pitch_match_id": m["id"], "season": season, "date": m["date"], "kickoff_utc": m.get("time_utc", ""),
                "home_team": home, "away_team": away, "home_goals": m.get("score_home"), "away_goals": m.get("score_away"),
                "home_xg": round(hx, 4), "away_xg": round(ax, 4), "home_shots": hn, "away_shots": an,
                "source_name": "pitchapi.dev (sum of shot-level expected_goals)", "source_timestamp": now_utc_iso(),
            })
    combined = _write(out_path, existing, rows)
    print(f"{league_id}: +{len(rows)} matches with xG ({len(combined)} total) -> {out_path}"
          + (f"; UNMAPPED team names (matches skipped): {sorted(unmapped)}" if unmapped else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=sorted(PITCHAPI_LEAGUE_ID) + sorted(PITCHAPI_LEAGUE_NAMES), dest="league_id")
    main(parser.parse_args().league_id)
