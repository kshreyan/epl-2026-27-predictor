import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.models.prediction_freeze import AFTER_KICKOFF, PREDICTION_SOURCES  # noqa: E402

HISTORICAL_PATH = REPO_ROOT / "data" / "raw" / "epl_historical_matches.csv"
FIXTURES_PATH = REPO_ROOT / "data" / "raw" / "epl_2026_27_fixtures.csv"
PREDICTIONS_PATH = REPO_ROOT / "data" / "outputs" / "epl_2026_27_match_predictions.csv"


def test_historical_matches_are_not_in_the_future():
    df = pd.read_csv(HISTORICAL_PATH, parse_dates=["date"])
    assert (df["date"] < pd.Timestamp.now(tz=None).normalize() + pd.Timedelta(days=1)).all()


def test_fixture_source_timestamp_precedes_kickoff():
    df = pd.read_csv(FIXTURES_PATH, parse_dates=["source_timestamp", "kickoff_utc"], date_format="ISO8601")
    assert (df["source_timestamp"] <= df["kickoff_utc"]).all()


# Every league, not just EPL (extended 2026-12-01): a published row is
# either an honest pre-kickoff prediction or explicitly labeled
# "after_kickoff" (see src/models/prediction_freeze.py) -- never an
# unlabeled post-kickoff row passed off as a forecast. kickoff_utc is
# the real, daily re-synced time (refresh_fixture_times.py), so a match
# moved earlier than its prediction fails here instead of slipping by.
ALL_PREDICTION_PATHS = sorted((REPO_ROOT / "data" / "outputs").glob("*_2026_27_match_predictions.csv"))


@pytest.mark.skipif(not ALL_PREDICTION_PATHS, reason="run the prediction pipeline first")
@pytest.mark.parametrize("path", ALL_PREDICTION_PATHS, ids=lambda p: p.name.split("_2026_27")[0])
def test_predictions_generated_before_kickoff_unless_labeled(path):
    df = pd.read_csv(path, low_memory=False)
    assert "prediction_source" in df.columns, f"{path.name} has no prediction_source column"
    assert df["prediction_source"].isin(PREDICTION_SOURCES).all(), df["prediction_source"].unique()
    generated = pd.to_datetime(df["generated_at"], utc=True, format="ISO8601")
    kickoff = pd.to_datetime(df["kickoff_utc"], utc=True, format="ISO8601")
    unlabeled_after = df.loc[(generated > kickoff) & (df["prediction_source"] != AFTER_KICKOFF), "match_id"]
    assert unlabeled_after.empty, (
        "A prediction generated after its match's kickoff must be labeled after_kickoff -- this is the core "
        f"leakage-safety check: {list(unlabeled_after)[:5]}"
    )


@pytest.mark.skipif(not PREDICTIONS_PATH.exists(), reason="run the prediction pipeline first")
def test_scheduled_matches_have_no_actual_result():
    df = pd.read_csv(PREDICTIONS_PATH)
    scheduled = df[df["status"] == "scheduled"]
    assert scheduled["actual_home_goals"].isna().all()
    assert scheduled["actual_away_goals"].isna().all()
