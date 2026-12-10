"""Restore genuinely pre-kickoff predictions for UEL/UECL matches played
while those competitions were out of the project.

The Europa League (removed 2026-11-26) and Conference League (removed
2026-11-14) were re-added on 2026-12-10, after a large part of their
2026-27 league phase had been played. A fresh prediction for a finished
match is computed with ratings that already include its result, so the
predictor labels it "after_kickoff" and nothing scores it. But while
both competitions were live, their predictions CSVs were committed many
times -- and git still has every version.

For each match this script walks every committed version of
data/outputs/{league}_2026_27_match_predictions.csv and keeps the LATEST
row whose `generated_at` is at or before the match's real kickoff (the
current fixture file's kickoff_utc, which is re-synced from the source).
That row is written back unchanged except for:
- match_id / home_team / away_team / kickoff_utc / date: the current
  fixture's values (club spellings changed when the three competitions'
  name tables were unified, so matching is by round + match number,
  which fixturedownload.com never reuses within a season);
- prediction_source = "pre_kickoff";
- result columns, which the predictor fills from real results.
Columns the old schema did not have stay blank. A match with no pre-
kickoff version stays "after_kickoff". The predictor then keeps every
restored row frozen (src/models/prediction_freeze.py).

These are the predictions of the model as it was then (before the
2026-12-10 rebuild), not of today's model -- the honest record of what
was actually published before each match.

Run: python scripts/restore_continental_pre_kickoff_predictions.py --league uel
"""
from __future__ import annotations

import argparse
import csv
import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.models.predict_continental_cup_matches import OUTPUT_COLUMNS  # noqa: E402
from src.models.prediction_freeze import PRE_KICKOFF  # noqa: E402


def match_key(match_id: str) -> str:
    """'UEL2627_MW01_073_Basel_Lyon' -> 'UEL2627_MW01_073'."""
    return "_".join(match_id.split("_")[:3])


def historical_versions(rel_path: str) -> list[tuple[str, list[dict]]]:
    commits = subprocess.run(["git", "log", "--format=%H", "--", rel_path], cwd=REPO_ROOT,
                             capture_output=True, text=True, check=True).stdout.split()
    out = []
    for sha in commits:
        blob = subprocess.run(["git", "show", f"{sha}:{rel_path}"], cwd=REPO_ROOT, capture_output=True, text=True)
        if blob.returncode == 0 and blob.stdout.strip():
            out.append((sha, list(csv.DictReader(io.StringIO(blob.stdout)))))
    return out


def main(league_id: str) -> None:
    rel = f"data/outputs/{league_id}_2026_27_match_predictions.csv"
    fixtures = pd.read_csv(REPO_ROOT / "data" / "raw" / f"{league_id}_2026_27_fixtures.csv")
    current = {match_key(r["match_id"]): r for r in fixtures.to_dict("records")}

    best: dict[str, dict] = {}
    versions = historical_versions(rel)
    for _sha, rows in versions:
        for row in rows:
            key = match_key(row["match_id"])
            fx = current.get(key)
            gen = row.get("generated_at")
            if fx is None or not gen:
                continue
            if pd.Timestamp(gen) > pd.Timestamp(fx["kickoff_utc"]):
                continue
            if key not in best or pd.Timestamp(gen) > pd.Timestamp(best[key]["generated_at"]):
                best[key] = row

    out_path = REPO_ROOT / rel
    published = pd.read_csv(out_path, dtype=str, keep_default_na=False)
    restored = 0
    for i, row in published.iterrows():
        old = best.get(match_key(row["match_id"]))
        if old is None or not pd.Timestamp(row["kickoff_utc"]) <= pd.Timestamp.now(tz="UTC"):
            continue
        fx = current[match_key(row["match_id"])]
        new = {col: old.get(col, "") for col in OUTPUT_COLUMNS}
        new.update({
            "match_id": fx["match_id"], "home_team": fx["home_team"], "away_team": fx["away_team"],
            "kickoff_utc": fx["kickoff_utc"], "date": fx["date"], "matchweek": str(fx["matchweek"]),
            "status": row["status"], "actual_home_goals": row["actual_home_goals"],
            "actual_away_goals": row["actual_away_goals"], "actual_result": row["actual_result"],
            "prediction_source": PRE_KICKOFF,
        })
        published.loc[i, OUTPUT_COLUMNS] = [new[c] for c in OUTPUT_COLUMNS]
        restored += 1
    published.to_csv(out_path, index=False)
    kicked = (pd.to_datetime(published["kickoff_utc"], utc=True) <= pd.Timestamp.now(tz="UTC")).sum()
    print(f"{league_id}: scanned {len(versions)} committed versions; restored {restored} of {kicked} kicked-off "
          f"matches to their last pre-kickoff published prediction ({kicked - restored} stay after_kickoff)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=["uel", "uecl"], dest="league_id")
    main(parser.parse_args().league_id)
