"""One-off: give every row of every league's published predictions a
prediction_source (see src/models/prediction_freeze.py), from its own
generated_at vs kickoff_utc. Rows that already have one are relabeled
the same way (ledger-restored rows keep theirs while still pre-kickoff),
so running it twice changes nothing.

Domestic soccer leagues are also labeled by
src/data_collection/refresh_fixture_times.py and the US sports by
scripts/repair_team_sport_post_kickoff_predictions.py; this exists for
the UEFA Champions League, whose 90 finished matches were all
re-predicted after kickoff before its freeze (2026-12-01) and have no
pre-kickoff record to restore.

Run: python scripts/label_prediction_sources.py [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import all_league_ids, league_path  # noqa: E402
from src.models.prediction_freeze import relabel, write_csv_like_original  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    for league_id in all_league_ids():
        path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")
        if not path.exists():
            continue
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        before = df["prediction_source"].copy() if "prediction_source" in df.columns else pd.Series([""] * len(df))
        df["prediction_source"] = [relabel(s, g, k) for s, g, k in zip(before, df["generated_at"], df["kickoff_utc"])]
        changed = int((before.values != df["prediction_source"].values).sum())
        if changed and not args.dry_run:
            write_csv_like_original(df, path)
        print(f"{league_id}: {changed} label(s) {'would change' if args.dry_run else 'changed'}; {df['prediction_source'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
