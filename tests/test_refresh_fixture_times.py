"""Soccer kickoff re-sync (refresh_fixture_times.py) and the shared freeze
labels (prediction_freeze.py). Stale kickoffs let La Liga's Athletic Club
v Espanyol (played 2026-11-20, stored 2026-11-22) be re-predicted on
2026-11-21 without any leakage check noticing."""
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.refresh_fixture_times import apply_kickoffs, sync_predictions  # noqa: E402
from src.models.prediction_freeze import (  # noqa: E402
    AFTER_KICKOFF,
    LEDGER_PRE_KICKOFF,
    PRE_KICKOFF,
    frozen_row,
    relabel,
    source_from_timestamps,
)

STORED = "2026-11-22T00:00:00+00:00"
REAL = "2026-11-20T20:00:00+00:00"


def _fixtures() -> pd.DataFrame:
    return pd.DataFrame([
        {"match_id": "M1", "home_team": "Athletic Club", "away_team": "Espanyol", "kickoff_utc": STORED,
         "kickoff_local": "2026-11-22T01:00:00+01:00", "date": "2026-11-22", "status": "completed",
         "source_timestamp": "2026-08-01T00:00:00+00:00"},
        {"match_id": "M2", "home_team": "Getafe", "away_team": "Sevilla", "kickoff_utc": "2026-12-06T15:00:00+00:00",
         "kickoff_local": "2026-12-06T16:00:00+01:00", "date": "2026-12-06", "status": "scheduled",
         "source_timestamp": "2026-08-01T00:00:00+00:00"},
    ])


FEED = {
    "M1": {"kickoff_utc": REAL, "kickoff_local": "2026-11-20T21:00:00+01:00", "date": "2026-11-20"},
    "M2": {"kickoff_utc": "2026-12-06T15:00:00+00:00", "kickoff_local": "2026-12-06T16:00:00+01:00", "date": "2026-12-06"},
}


def test_apply_kickoffs_moves_only_times_and_keeps_locked_status():
    fixtures, moved, missing = apply_kickoffs(_fixtures(), FEED, "2026-12-01T18:00:00+00:00")
    assert (moved, missing) == (["M1"], [])
    m1 = fixtures.set_index("match_id").loc["M1"]
    assert (m1["kickoff_utc"], m1["date"], m1["kickoff_local"]) == (REAL, "2026-11-20", "2026-11-20T21:00:00+01:00")
    assert m1["status"] == "completed"
    assert m1["source_timestamp"] == "2026-08-01T00:00:00+00:00"
    assert m1["kickoff_synced_at"] == "2026-12-01T18:00:00+00:00"
    assert fixtures.set_index("match_id").loc["M2", "kickoff_synced_at"] == ""


def test_apply_kickoffs_reports_and_leaves_fixtures_missing_from_feed():
    fixtures, moved, missing = apply_kickoffs(_fixtures(), {}, "2026-12-01T18:00:00+00:00")
    assert (moved, missing) == ([], ["M1", "M2"])
    assert fixtures["kickoff_utc"].tolist() == _fixtures()["kickoff_utc"].tolist()


def test_sync_predictions_relabels_a_prediction_made_after_the_real_kickoff():
    fixtures, _, _ = apply_kickoffs(_fixtures(), FEED, "2026-12-01T18:00:00+00:00")
    predictions = pd.DataFrame([
        {"match_id": "M1", "kickoff_utc": STORED, "date": "2026-11-22", "generated_at": "2026-11-21T08:03:45+00:00", "prediction_source": PRE_KICKOFF},
        {"match_id": "M2", "kickoff_utc": "2026-12-06T15:00:00+00:00", "date": "2026-12-06", "generated_at": "2026-12-01T06:00:00+00:00", "prediction_source": ""},
    ])
    synced, changed = sync_predictions(predictions, fixtures)
    by_id = synced.set_index("match_id")
    assert changed == 2
    assert (by_id.loc["M1", "kickoff_utc"], by_id.loc["M1", "prediction_source"]) == (REAL, AFTER_KICKOFF)
    assert by_id.loc["M2", "prediction_source"] == PRE_KICKOFF


def test_labels_from_timestamps():
    assert source_from_timestamps("2026-11-19T06:00:00+00:00", REAL) == PRE_KICKOFF
    assert source_from_timestamps(REAL, REAL) == PRE_KICKOFF
    assert source_from_timestamps("2026-11-21T06:00:00+00:00", REAL) == AFTER_KICKOFF
    assert source_from_timestamps("", REAL) == AFTER_KICKOFF
    assert relabel(LEDGER_PRE_KICKOFF, "2026-11-19T06:00:00+00:00", REAL) == LEDGER_PRE_KICKOFF
    assert relabel(LEDGER_PRE_KICKOFF, "2026-11-21T06:00:00+00:00", REAL) == AFTER_KICKOFF
    assert relabel(AFTER_KICKOFF, "2026-11-19T06:00:00+00:00", "2026-11-20T00:00:00+00:00") == PRE_KICKOFF


def test_shared_frozen_row_keeps_prediction_and_labels_it():
    existing = {"match_id": "UCL1", "kickoff_utc": REAL, "generated_at": "2026-11-25T06:00:00+00:00",
                "home_win_prob_model_only": "0.7", "status": "scheduled"}
    columns = ["match_id", "kickoff_utc", "generated_at", "home_win_prob_model_only", "status",
               "actual_home_goals", "actual_away_goals", "actual_result", "prediction_source"]
    row = frozen_row(existing, columns, status="completed", actual_home_goals=2, actual_away_goals=1, actual_result="home_win")
    assert row["home_win_prob_model_only"] == "0.7"
    assert (row["status"], row["actual_result"]) == ("completed", "home_win")
    assert row["prediction_source"] == AFTER_KICKOFF


def test_apply_kickoffs_keeps_a_repeated_pairing_apart():
    """Ligue 1 2026-27 plays Stade Rennais FC v Paris Saint-Germain in
    rounds 1 and 23; keying by team pair gave both the same date and
    broke the results matcher's date tie-break."""
    fixtures = pd.DataFrame([
        {"match_id": "L1_MW01", "home_team": "Rennes", "away_team": "PSG", "kickoff_utc": "2026-08-23T18:45:00+00:00", "date": "2026-08-23"},
        {"match_id": "L1_MW23", "home_team": "Rennes", "away_team": "PSG", "kickoff_utc": "2027-03-05T23:00:00+00:00", "date": "2027-03-06"},
    ])
    feed = {"L1_MW23": {"kickoff_utc": "2027-03-06T20:00:00+00:00", "kickoff_local": "2027-03-06T21:00:00+01:00", "date": "2027-03-06"},
            "L1_MW01": {"kickoff_utc": "2026-08-23T18:45:00+00:00", "kickoff_local": "2026-08-23T20:45:00+02:00", "date": "2026-08-23"}}
    out, moved, _ = apply_kickoffs(fixtures, feed, "2026-12-01T18:00:00+00:00")
    assert moved == ["L1_MW23"]
    assert out["date"].tolist() == ["2026-08-23", "2027-03-06"]
    assert out["kickoff_utc"].tolist() == ["2026-08-23T18:45:00+00:00", "2027-03-06T20:00:00+00:00"]
