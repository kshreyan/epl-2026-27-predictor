"""US-sport predictions are frozen at kickoff. Before 2026-11-30 every run
re-predicted finished games with a model refit on their own results,
inflating their apparent accuracy (see predict_team_sport_matches.py's
"Frozen at kickoff"). Covers the freeze helpers, the one-off repair, the
pre-kickoff ledger reader, and the published files themselves."""
import csv
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from scripts.repair_team_sport_post_kickoff_predictions import repair_row  # noqa: E402
from src.evaluation import hash_chained_ledger  # noqa: E402
from src.models.predict_team_sport_matches import (  # noqa: E402
    AFTER_KICKOFF,
    LEDGER_PRE_KICKOFF,
    OUTPUT_COLUMNS,
    PRE_KICKOFF,
    frozen_row,
    has_kicked_off,
)

KICKOFF = "2026-11-20T00:00:00+00:00"


def _published_row(**overrides) -> dict:
    row = {col: "" for col in OUTPUT_COLUMNS}
    row.update(
        match_id="NBA_TEST", kickoff_utc=KICKOFF, home_team="Home", away_team="Away", status="scheduled",
        home_win_prob_model_only="0.6", draw_prob_model_only="0.0", away_win_prob_model_only="0.4",
        moneyline_pick="Home", confidence="0.6", upset_risk="0.4", predicted_score_model_only="110-104",
        generated_at="2026-11-19T06:00:00+00:00", run_id="run_pre",
    )
    row.update(overrides)
    return row


def _fixture(status: str = "scheduled") -> pd.Series:
    return pd.Series({"match_id": "NBA_TEST", "kickoff_utc": KICKOFF, "status": status})


def test_has_kicked_off_is_inclusive_of_kickoff_instant():
    assert not has_kicked_off(KICKOFF, "2026-11-19T23:59:59+00:00")
    assert has_kicked_off(KICKOFF, KICKOFF)
    assert has_kicked_off(KICKOFF, "2026-11-20T03:00:00+00:00")


def test_frozen_row_keeps_prediction_and_fills_only_the_result():
    existing = _published_row()
    row = frozen_row(existing, _fixture(), {"home_goals": 99, "away_goals": 101}, allows_ties=False)
    for col in ("home_win_prob_model_only", "away_win_prob_model_only", "moneyline_pick",
                "predicted_score_model_only", "generated_at", "run_id"):
        assert row[col] == existing[col]
    assert (row["status"], row["actual_home_goals"], row["actual_away_goals"], row["actual_result"]) == ("completed", 99, 101, "away_win")
    assert row["prediction_source"] == PRE_KICKOFF


def test_frozen_row_labels_a_row_written_after_kickoff_honestly():
    row = frozen_row(_published_row(generated_at="2026-11-21T06:00:00+00:00"), _fixture(), None, allows_ties=False)
    assert row["prediction_source"] == AFTER_KICKOFF


def test_frozen_row_carries_postponed_status_and_keeps_an_existing_label():
    row = frozen_row(_published_row(prediction_source=LEDGER_PRE_KICKOFF), _fixture("postponed"), None, allows_ties=False)
    assert row["status"] == "postponed"
    assert row["actual_result"] == ""
    assert row["prediction_source"] == LEDGER_PRE_KICKOFF


def _ledger_row(**overrides) -> dict:
    row = {
        "match_id": "NBA_TEST", "kickoff_utc": KICKOFF, "prediction_timestamp": "2026-11-19T06:00:00+00:00",
        "model_version": "0.1.0-phase1", "run_id": "run_ledger",
        "model_home_win_prob": "0.35", "model_draw_prob": "0.0", "model_away_win_prob": "0.65",
        "market_home_win_prob": "0.4", "blended_home_win_prob": "0.37", "blended_draw_prob": "0.0",
        "blended_away_win_prob": "0.63",
    }
    row.update(overrides)
    return row


def test_repair_restores_win_probabilities_from_the_pre_kickoff_ledger():
    row = _published_row(generated_at="2026-11-25T06:00:00+00:00", run_id="run_after",
                         home_win_prob_model_only="0.9", away_win_prob_model_only="0.1", market_home_odds="1.2")
    assert repair_row(row, _ledger_row()) == LEDGER_PRE_KICKOFF
    assert (row["home_win_prob_model_only"], row["away_win_prob_model_only"]) == ("0.35", "0.65")
    assert (row["home_win_prob_market_integrated"], row["away_win_prob_market_integrated"]) == ("0.37", "0.63")
    assert row["market_blend_applied"] == "True" and row["market_available"] == "True"
    assert row["market_home_odds"] == ""
    assert (row["moneyline_pick"], row["confidence"], row["upset_risk"]) == ("Away", "0.65", "0.35")
    assert (row["generated_at"], row["run_id"]) == ("2026-11-19T06:00:00+00:00", "run_ledger")


def test_repair_without_ledger_entry_labels_after_kickoff_and_changes_nothing_else():
    row = _published_row(generated_at="2026-11-25T06:00:00+00:00")
    before = dict(row)
    assert repair_row(row, None) == AFTER_KICKOFF
    assert {k: v for k, v in row.items() if k != "prediction_source"} == {k: v for k, v in before.items() if k != "prediction_source"}


def test_repair_leaves_pre_kickoff_rows_alone_and_is_idempotent():
    row = _published_row()
    assert repair_row(row, _ledger_row()) == PRE_KICKOFF
    assert row["home_win_prob_model_only"] == "0.6"
    labeled = _published_row(generated_at="2026-11-25T06:00:00+00:00", prediction_source=AFTER_KICKOFF)
    assert repair_row(labeled, _ledger_row()) == AFTER_KICKOFF
    assert labeled["home_win_prob_model_only"] == "0.6"


def test_latest_pre_kickoff_predictions_ignores_entries_after_kickoff(tmp_path, monkeypatch):
    monkeypatch.setattr(hash_chained_ledger, "REPO_ROOT", tmp_path)
    base = {"match_id": "G1", "kickoff_utc": KICKOFF, "model_version": "v", "model_away_win_prob": 0.5}
    hash_chained_ledger.append_prediction("nba", {**base, "prediction_timestamp": "2026-11-18T06:00:00+00:00", "model_home_win_prob": 0.51})
    hash_chained_ledger.append_prediction("nba", {**base, "prediction_timestamp": "2026-11-19T06:00:00+00:00", "model_home_win_prob": 0.52})
    hash_chained_ledger.append_prediction("nba", {**base, "prediction_timestamp": "2026-11-21T06:00:00+00:00", "model_home_win_prob": 0.99})
    latest = hash_chained_ledger.latest_pre_kickoff_predictions("nba")
    assert latest["G1"]["model_home_win_prob"] == "0.52"
    assert hash_chained_ledger.latest_pre_kickoff_predictions("nfl") == {}


PREDICTION_FILES = [REPO_ROOT / "data" / "outputs" / f"{lg}_2026_27_match_predictions.csv" for lg in ("nfl", "nba", "ncaaf", "ncaab")]


@pytest.mark.parametrize("path", [p for p in PREDICTION_FILES if p.exists()], ids=lambda p: p.name.split("_2026_27")[0])
def test_published_rows_never_claim_pre_kickoff_after_kickoff(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    sources = {r["prediction_source"] for r in rows}
    assert sources <= {PRE_KICKOFF, LEDGER_PRE_KICKOFF, AFTER_KICKOFF}, sources
    bad = [r["match_id"] for r in rows
           if r["prediction_source"] in (PRE_KICKOFF, LEDGER_PRE_KICKOFF)
           and pd.Timestamp(r["generated_at"]) > pd.Timestamp(r["kickoff_utc"])]
    assert not bad, f"labeled pre-kickoff but generated after kickoff: {bad[:5]}"
