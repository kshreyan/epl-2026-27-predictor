"""Re-predict every upcoming domestic fixture now, without locking a
gameweek.

Domestic predictions are normally refit and re-predicted only when a
gameweek locks (weekly_auto_update.py), so a newly adopted model feature
-- e.g. the expected-goals pool (src/models/xg_model.py, adopted
2026-12-01) -- would otherwise wait up to a week to reach them. This
runs the SAME refit/re-predict/merge code as a lock
(update_after_matchweek.refit_and_repredict): completed rows keep their
original pre-kickoff prediction, kicked-off rows stay frozen, only
not-yet-started fixtures get new predictions, and only pre-kickoff rows
reach the ledger. It does NOT lock results, score, recalibrate, run the
season simulation (which reads the Dixon-Coles fit directly, not these
probabilities) or write per-gameweek snapshots.

Run: python -m src.repredict_upcoming --league epl
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from src.update_after_matchweek import WeeklyUpdatePaths, refit_and_repredict  # noqa: E402


def main(league_id: str) -> None:
    paths = WeeklyUpdatePaths.for_league(league_id)
    with open(paths.model_config) as f:
        model_cfg = yaml.safe_load(f)
    fixtures_df = pd.read_csv(paths.fixtures)
    completed = pd.read_csv(paths.completed_2627) if paths.completed_2627.exists() else pd.DataFrame()
    latest = str(completed["source_timestamp"].max()) if "source_timestamp" in completed else ""
    r = refit_and_repredict(fixtures_df, paths, model_cfg, latest, run_prefix="repredict")
    n_new = int((r["final_predictions"]["run_id"] == r["meta"].run_id).sum())
    print(f"{league_id}: re-predicted {n_new} upcoming fixture(s) (run {r['meta'].run_id}); "
          f"completed and kicked-off rows unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=["epl", "la_liga", "serie_a", "bundesliga", "ligue_1"], dest="league_id")
    main(parser.parse_args().league_id)
