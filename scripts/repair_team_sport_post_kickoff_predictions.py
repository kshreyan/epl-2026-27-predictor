"""One-off repair of NFL/NBA/NCAA Football/NCAA Basketball rows that were
re-predicted after kickoff, before predict_team_sport_matches.py froze
kicked-off games (2026-11-30).

Until then, every daily run re-predicted every game, finished ones
included, with a model already refit on those games' own results, so a
finished game's published win probabilities were in-sample: they had
effectively seen the result. Measured on games with a real pre-kickoff
ledger entry, published Brier was 0.273 vs 0.353 pre-kickoff (NCAAB),
0.358 vs 0.438 (NCAAF) and 0.358 vs 0.405 (NBA).

What this script does, per row, and nothing else:

1. A row whose generated_at is at or before its kickoff_utc was written
   before the game: labeled prediction_source="pre_kickoff", untouched.
2. A row written after kickoff, whose match has a hash-chained ledger
   entry made at or before kickoff: its win probabilities are restored
   from the LAST such entry (model-only from model_*, market-integrated
   from blended_*), with moneyline_pick, confidence and upset_risk
   recomputed from them exactly as the predictor computes them, and
   generated_at/run_id/model_version set to that ledger entry's own.
   market_available/market_blend_applied follow the ledger entry; the
   raw market odds columns are blanked, since the ledger stores only
   de-vigged probabilities and the odds on the row are from later.
   Labeled "ledger_pre_kickoff". The predicted score, scorelines,
   totals, spread and Elo columns are still from the after-kickoff
   rerun -- there is no pre-kickoff record of them.
3. A row written after kickoff with no pre-kickoff ledger entry (games
   before the ledger existed): left as is but labeled "after_kickoff",
   so nothing presents it as a real pre-game prediction.

Idempotent: a row that already has a prediction_source is skipped.

Run: python scripts/repair_team_sport_post_kickoff_predictions.py [--dry-run]
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.hash_chained_ledger import latest_pre_kickoff_predictions  # noqa: E402
from src.leagues import league_path  # noqa: E402
from src.models.predict_team_sport_matches import (  # noqa: E402
    AFTER_KICKOFF,
    LEDGER_PRE_KICKOFF,
    OUTPUT_COLUMNS,
    PRE_KICKOFF,
)
from src.models.scoreline_models import moneyline_pick  # noqa: E402

TEAM_SPORT_LEAGUE_IDS = ["nfl", "nba", "ncaaf", "ncaab"]


def _fmt(v: float) -> str:
    return str(round(v, 4))


def repair_row(row: dict, ledger_row: dict | None) -> str:
    """Repairs `row` in place and returns its prediction_source."""
    if row.get("prediction_source"):
        return row["prediction_source"]
    if pd.Timestamp(row["generated_at"]) <= pd.Timestamp(row["kickoff_utc"]):
        row["prediction_source"] = PRE_KICKOFF
        return PRE_KICKOFF
    if ledger_row is None:
        row["prediction_source"] = AFTER_KICKOFF
        return AFTER_KICKOFF

    home = float(ledger_row["model_home_win_prob"])
    draw = float(ledger_row["model_draw_prob"] or 0.0)
    away = float(ledger_row["model_away_win_prob"])
    row["home_win_prob_model_only"], row["draw_prob_model_only"], row["away_win_prob_model_only"] = _fmt(home), _fmt(draw), _fmt(away)

    blended = [ledger_row["blended_home_win_prob"], ledger_row["blended_draw_prob"], ledger_row["blended_away_win_prob"]]
    if blended[0] not in (None, ""):
        row["home_win_prob_market_integrated"] = _fmt(float(blended[0]))
        row["draw_prob_market_integrated"] = _fmt(float(blended[1] or 0.0))
        row["away_win_prob_market_integrated"] = _fmt(float(blended[2]))
        row["market_blend_applied"] = "True"
    else:
        row["home_win_prob_market_integrated"] = row["draw_prob_market_integrated"] = row["away_win_prob_market_integrated"] = ""
        row["market_blend_applied"] = "False"
    row["market_available"] = str(ledger_row["market_home_win_prob"] not in (None, ""))
    row["market_home_odds"] = row["market_draw_odds"] = row["market_away_odds"] = ""

    confidence = max(home, draw, away)
    row["moneyline_pick"] = moneyline_pick(home, draw, away, row["home_team"], row["away_team"])
    row["confidence"], row["upset_risk"] = _fmt(confidence), _fmt(1 - confidence)
    row["generated_at"] = ledger_row["prediction_timestamp"]
    row["run_id"] = ledger_row["run_id"] or ""
    row["model_version"] = ledger_row["model_version"] or ""
    row["prediction_source"] = LEDGER_PRE_KICKOFF
    return LEDGER_PRE_KICKOFF


def repair_league(league_id: str, dry_run: bool) -> Counter:
    path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ledger = latest_pre_kickoff_predictions(league_id)
    tally = Counter(repair_row(row, ledger.get(row["match_id"])) for row in rows)
    if not dry_run:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
            writer.writeheader()
            writer.writerows({col: row.get(col, "") for col in OUTPUT_COLUMNS} for row in rows)
    return tally


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    for league_id in TEAM_SPORT_LEAGUE_IDS:
        tally = repair_league(league_id, args.dry_run)
        print(f"{league_id}: {dict(tally)}{' (dry run, nothing written)' if args.dry_run else ''}")


if __name__ == "__main__":
    main()
