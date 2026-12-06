"""No published outcome below the 0.5% floor; frozen predictions untouched."""
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.probability_guard import FLOOR, floor_probabilities, guard_row  # noqa: E402

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)
FUTURE, PAST = "2026-12-10T15:00:00+00:00", "2026-09-19T16:30:00+00:00"


def _soccer(kickoff, h, d, a):
    return {"kickoff_utc": kickoff, "home_win_prob_model_only": h, "draw_prob_model_only": d, "away_win_prob_model_only": a,
            "home_win_prob_market_integrated": h, "draw_prob_market_integrated": d, "away_win_prob_market_integrated": a,
            "confidence": max(h, d, a), "upset_risk": round(1 - max(h, d, a), 4)}


def test_soccer_zero_is_floored_and_sums_to_one():
    p = floor_probabilities({"home_win": 0.8184, "draw": 0.1816, "away_win": 0.0}, two_way=False)
    assert min(p.values()) >= FLOOR - 1e-12 and sum(p.values()) == pytest.approx(1)


def test_two_way_floors_winners_and_keeps_the_tie_rate():
    p = floor_probabilities({"home_win": 1.0, "draw": 0.004, "away_win": 0.0}, two_way=True)
    assert p["away_win"] == pytest.approx(FLOOR) and p["draw"] == 0.004 and sum(p.values()) == pytest.approx(1)


def test_upcoming_row_is_guarded_with_confidence_kept_consistent():
    r = guard_row(_soccer(FUTURE, 0.8184, 0.1816, 0.0), two_way=False, now=NOW)
    assert r["away_win_prob_market_integrated"] >= FLOOR and r["away_win_prob_model_only"] >= FLOOR
    assert r["confidence"] == r["home_win_prob_market_integrated"] and r["confidence"] + r["upset_risk"] == pytest.approx(1)


def test_frozen_row_after_kickoff_is_never_changed():
    row = _soccer(PAST, 0.8184, 0.1816, 0.0)
    assert guard_row(row, two_way=False, now=NOW) == row


def test_ordinary_probabilities_pass_through_unchanged():
    row = _soccer(FUTURE, 0.45, 0.28, 0.27)
    assert guard_row(row, two_way=False, now=NOW) == row


def test_us_row_without_market_keeps_blank_blend():
    row = {"kickoff_utc": FUTURE, "home_win_prob_model_only": 1.0, "draw_prob_model_only": 0.0, "away_win_prob_model_only": 0.0,
           "home_win_prob_market_integrated": "", "draw_prob_market_integrated": "", "away_win_prob_market_integrated": ""}
    r = guard_row(row, two_way=True, now=NOW)
    assert r["away_win_prob_model_only"] == FLOOR and r["home_win_prob_market_integrated"] == ""


def test_health_check_flags_an_upcoming_zero(monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import prediction_health_check as hc
    flags = []
    monkeypatch.setattr(hc, "flag", lambda *a: flags.append(a))
    rows = [{"match_id": "M", "status": "scheduled", "kickoff_utc": FUTURE, "market_blend_applied": True,
             "home_win_prob_market_integrated": 0.82, "draw_prob_market_integrated": 0.18, "away_win_prob_market_integrated": 0.0}]
    hc.check_probability_floor("epl", rows, NOW)
    assert flags and flags[0][1] == "FAIL"


def test_text_rows_stay_text_so_a_string_dataframe_accepts_them():
    import pandas as pd
    row = {k: str(v) for k, v in _soccer(FUTURE, 0.8184, 0.1816, 0.0).items()}
    r = guard_row(row, two_way=False, now=NOW)
    assert all(isinstance(r[k], str) for k in row) and float(r["away_win_prob_model_only"]) >= FLOOR
    import io
    df = pd.read_csv(io.StringIO(pd.DataFrame([row]).to_csv(index=False)), dtype=str, keep_default_na=False)
    for c in df.columns:
        df.at[0, c] = r[c]  # the exact write reblend_with_latest_odds.py does
    assert float(df.at[0, "away_win_prob_market_integrated"]) >= FLOOR
