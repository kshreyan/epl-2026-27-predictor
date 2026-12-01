"""Daily re-sync of a domestic soccer league's kickoff times with
fixturedownload.com, the same feed collect_fixtures.py first collected
them from.

Why: collect_fixtures.py ran once per league, so its kickoff times never
changed afterwards -- but TV picks and reschedules move matches all
season, and many slots were published as 00:00 UTC placeholders. By
2026-12-01 hundreds of stored kickoffs were wrong, 67 of them later than
the real kickoff. Every leakage guard (the kickoff freeze, the ledger's
pre-kickoff filter, test_no_future_leakage) trusts kickoff_utc, so a
stale time let a match be re-predicted after it had really started (La
Liga Athletic Club v Espanyol: played 2026-11-20, stored 2026-11-22,
re-predicted 2026-11-21).

What it changes, and nothing else:
1. Fixtures file: kickoff_utc, kickoff_local and date for every match
   whose real time moved, stamping kickoff_synced_at. status (which
   update_after_matchweek.py sets to "completed" when it locks a match)
   and source_timestamp (the original collection time) are untouched --
   a full re-collect would reset every locked match to "scheduled".
2. Predictions file: the same kickoff_utc/date, then every row's
   prediction_source relabeled against its now-correct kickoff (see
   src/models/prediction_freeze.py) -- a row generated after the real
   kickoff becomes "after_kickoff" even if it predated the stale one.

Matches are keyed by match_id, built exactly as collect_fixtures.py
builds it (round number, the feed's match number, canonical team names),
NOT by (home, away): a real schedule can repeat a pairing -- Ligue 1
2026-27 has Stade Rennais FC v Paris Saint-Germain in rounds 1 and 23 --
and the results matcher (fetch_live_results.py) tells such repeats apart
by date, so giving both the same date breaks it. A fixture missing from
the feed is left alone and reported.

Run: python -m src.data_collection.refresh_fixture_times --league epl
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path, load_league_config  # noqa: E402
from src.models.prediction_freeze import relabel, write_csv_like_original  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

DOMESTIC_LEAGUE_IDS = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1"]


def fetch_feed_kickoffs(league_id: str) -> dict[str, dict]:
    """{match_id: {"kickoff_utc", "kickoff_local", "date"}} from the live
    feed, formatted exactly as collect_fixtures.py writes them."""
    cfg = load_league_config(league_id)
    local_tz = ZoneInfo(cfg.timezone)
    url = f"https://fixturedownload.com/feed/json/{cfg.fixturedownload_slug}-2026"
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    resp.raise_for_status()
    out = {}
    for fx in resp.json():
        home = normalize_team_name(fx["HomeTeam"], league_id=league_id)
        away = normalize_team_name(fx["AwayTeam"], league_id=league_id)
        dt_utc = datetime.strptime(fx["DateUtc"], "%Y-%m-%d %H:%M:%SZ").replace(tzinfo=timezone.utc)
        dt_local = dt_utc.astimezone(local_tz)
        match_id = f"{cfg.match_id_prefix}2627_MW{fx['RoundNumber']:02d}_{fx['MatchNumber']:03d}_{home.replace(' ', '')}_{away.replace(' ', '')}"
        if match_id in out:
            raise ValueError(f"Duplicate match_id {match_id} in the live {league_id} feed -- refusing to guess which time applies.")
        out[match_id] = {
            "kickoff_utc": dt_utc.isoformat(), "kickoff_local": dt_local.isoformat(), "date": dt_local.strftime("%Y-%m-%d"),
        }
    return out


def apply_kickoffs(fixtures: pd.DataFrame, kickoffs: dict[str, dict], synced_at: str) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Returns (updated fixtures, match_ids whose kickoff moved, match_ids
    missing from the feed). Only kickoff_utc/kickoff_local/date change."""
    fixtures = fixtures.copy()
    if "kickoff_synced_at" not in fixtures.columns:
        fixtures["kickoff_synced_at"] = ""
    moved, missing = [], []
    for idx, row in fixtures.iterrows():
        live = kickoffs.get(row["match_id"])
        if live is None:
            missing.append(row["match_id"])
            continue
        if pd.Timestamp(live["kickoff_utc"]) == pd.Timestamp(row["kickoff_utc"]):
            continue
        for col in ("kickoff_utc", "kickoff_local", "date"):
            if col in fixtures.columns:
                fixtures.at[idx, col] = live[col]
        fixtures.at[idx, "kickoff_synced_at"] = synced_at
        moved.append(row["match_id"])
    return fixtures, moved, missing


def sync_predictions(predictions: pd.DataFrame, fixtures: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Copies each match's kickoff_utc/date from fixtures and relabels
    prediction_source. Returns (predictions, number of rows changed)."""
    before = predictions.copy()
    predictions = predictions.copy()
    if "prediction_source" not in predictions.columns:
        predictions["prediction_source"] = ""
    by_id = fixtures.set_index("match_id")
    for idx, row in predictions.iterrows():
        if row["match_id"] in by_id.index:
            fx = by_id.loc[row["match_id"]]
            predictions.at[idx, "kickoff_utc"] = fx["kickoff_utc"]
            if "date" in predictions.columns:
                predictions.at[idx, "date"] = fx["date"]
        predictions.at[idx, "prediction_source"] = relabel(
            predictions.at[idx, "prediction_source"], predictions.at[idx, "generated_at"], predictions.at[idx, "kickoff_utc"],
        )
    changed = int((before.reindex(columns=predictions.columns).astype(object).fillna("") != predictions).any(axis=1).sum())
    return predictions, changed


def main(league_id: str) -> None:
    fixtures_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_fixtures.csv")
    predictions_path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")
    fixtures = pd.read_csv(fixtures_path, dtype=str, keep_default_na=False)
    fixtures, moved, missing = apply_kickoffs(fixtures, fetch_feed_kickoffs(league_id), now_utc_iso())
    if missing:
        print(f"WARNING: {len(missing)} {league_id} fixture(s) not in the live feed, left unchanged: {missing[:5]}")
    if moved:
        write_csv_like_original(fixtures, fixtures_path)
    print(f"{league_id}: {len(moved)} kickoff time(s) re-synced from fixturedownload.com")

    if predictions_path.exists():
        predictions = pd.read_csv(predictions_path, dtype=str, keep_default_na=False)
        predictions, changed = sync_predictions(predictions, fixtures)
        if changed:
            write_csv_like_original(predictions, predictions_path)
        n_after = int((predictions["prediction_source"] == "after_kickoff").sum())
        print(f"{league_id}: {changed} prediction row(s) updated; {n_after} labeled after_kickoff")


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", required=True, choices=DOMESTIC_LEAGUE_IDS, dest="league_id")
    _args = _parser.parse_args()
    main(_args.league_id)
