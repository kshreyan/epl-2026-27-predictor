"""Re-blending upcoming predictions with the latest odds
(src/models/reblend_with_latest_odds.py) and picking leagues about to
kick off (src/data_collection/leagues_kicking_off_soon.py)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection import leagues_kicking_off_soon  # noqa: E402
from src.models import reblend_with_latest_odds as rb  # noqa: E402

NOW = "2026-12-05T12:00:00+00:00"


def _row(**kw) -> dict:
    row = {
        "match_id": "M1", "home_team": "Home FC", "away_team": "Away FC", "status": "scheduled",
        "kickoff_utc": "2026-12-06T15:00:00+00:00", "generated_at": "2026-12-01T06:00:00+00:00", "run_id": "old",
        "model_version": "v", "prediction_source": "pre_kickoff",
        "home_win_prob_model_only": "0.5", "draw_prob_model_only": "0.3", "away_win_prob_model_only": "0.2",
        "home_win_prob_market_integrated": "", "draw_prob_market_integrated": "", "away_win_prob_market_integrated": "",
        "market_available": "False", "market_blend_applied": "False",
        "moneyline_pick": "Home FC", "confidence": "0.5", "upset_risk": "0.5",
    }
    row.update(kw)
    return row


MARKET = {"probs": (0.2, 0.3, 0.5), "odds": None}


def test_soccer_market_weight_one_publishes_the_market_and_moves_the_pick():
    out = rb.reblend_row(_row(), MARKET, apply_blend=True, weight=1.0, league_id="la_liga")
    assert [out[f"{k}_market_integrated"] for k in ("home_win_prob", "draw_prob", "away_win_prob")] == ["0.2", "0.3", "0.5"]
    assert (out["market_available"], out["market_blend_applied"]) == ("True", "True")
    assert (out["moneyline_pick"], out["confidence"], out["upset_risk"]) == ("Away FC", "0.5", "0.5")
    assert out["home_win_prob_model_only"] == "0.5"


def test_gate_off_records_the_market_but_does_not_blend():
    out = rb.reblend_row(_row(), MARKET, apply_blend=False, weight=1.0, league_id="ucl")
    assert out["market_available"] == "True" and out["market_blend_applied"] == "False"
    assert out["home_win_prob_market_integrated"] == ""
    assert out["moneyline_pick"] == "Home FC"


def test_team_sport_keeps_model_draw_share_and_model_pick():
    row = _row(home_win_prob_model_only="0.6", draw_prob_model_only="0.0", away_win_prob_model_only="0.4",
               market_home_odds="", market_draw_odds="", market_away_odds="")
    market = {"probs": (0.3, 0.0, 0.7), "odds": (3.2, None, 1.45)}
    out = rb.reblend_row(row, market, apply_blend=True, weight=1.0, league_id="nba")
    assert (out["home_win_prob_market_integrated"], out["away_win_prob_market_integrated"]) == ("0.3", "0.7")
    assert (out["market_home_odds"], out["market_draw_odds"], out["market_away_odds"]) == ("3.2", "", "1.45")
    assert out["moneyline_pick"] == "Home FC"  # US-sport picks stay model-only, as in the predictor


@pytest.fixture
def league_files(tmp_path, monkeypatch):
    monkeypatch.setattr(rb, "OUT", tmp_path)
    monkeypatch.setattr(rb, "load_market_weight", lambda league_id: 1.0)
    ledger = []
    monkeypatch.setattr(rb, "_append_ledger", lambda league_id, changed: ledger.extend(r["match_id"] for r, _ in changed))
    rows = [
        _row(match_id="UPCOMING"),
        _row(match_id="KICKED_OFF", kickoff_utc="2026-12-05T11:00:00+00:00"),
        _row(match_id="DONE", status="completed", kickoff_utc="2026-12-01T15:00:00+00:00"),
        _row(match_id="NO_ODDS"),
        _row(match_id="ALREADY_CURRENT", market_available="True", market_blend_applied="True",
             home_win_prob_market_integrated="0.2", draw_prob_market_integrated="0.3", away_win_prob_market_integrated="0.5",
             moneyline_pick="Away FC", confidence="0.5", upset_risk="0.5"),
    ]
    path = tmp_path / "la_liga_2026_27_match_predictions.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    market = {mid: MARKET for mid in ("UPCOMING", "KICKED_OFF", "DONE", "ALREADY_CURRENT")}
    monkeypatch.setattr(rb, "latest_market", lambda league_id: (market, True))
    return path, ledger


def test_reblend_league_only_touches_upcoming_rows_whose_odds_changed(league_files):
    path, ledger = league_files
    assert rb.reblend_league("la_liga", now=NOW) == 1
    df = pd.read_csv(path, dtype=str, keep_default_na=False).set_index("match_id")
    assert ledger == ["UPCOMING"]
    assert df.loc["UPCOMING", "generated_at"] == NOW
    assert df.loc["UPCOMING", "run_id"].startswith("reblend_la_liga")
    assert df.loc["UPCOMING", "away_win_prob_market_integrated"] == "0.5"
    for untouched in ("KICKED_OFF", "DONE", "NO_ODDS", "ALREADY_CURRENT"):
        assert df.loc[untouched, "generated_at"] == "2026-12-01T06:00:00+00:00", untouched
    assert rb.reblend_league("la_liga", now=NOW) == 0  # idempotent


def test_leagues_kicking_off_within_window(tmp_path, monkeypatch):
    monkeypatch.setattr(leagues_kicking_off_soon, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(leagues_kicking_off_soon, "all_league_ids", lambda: ["epl", "nba", "ucl"])
    # Isolate from the real odds-fetch log: once real odds were fetched after
    # NOW (2026-12-05 12:00) the real log made EPL look fetched "in the
    # future" and this test failed every daily run from then on.
    monkeypatch.setattr(leagues_kicking_off_soon, "MANIFEST", tmp_path / "no_manifest.csv")
    out = tmp_path / "data" / "outputs"
    out.mkdir(parents=True)
    pd.DataFrame({"kickoff_utc": ["2026-12-05T14:00:00+00:00"], "status": ["scheduled"]}).to_csv(out / "epl_2026_27_match_predictions.csv", index=False)
    pd.DataFrame({"kickoff_utc": ["2026-12-05T20:00:00+00:00"], "status": ["scheduled"]}).to_csv(out / "nba_2026_27_match_predictions.csv", index=False)
    pd.DataFrame({"kickoff_utc": ["2026-12-05T13:00:00+00:00"], "status": ["completed"]}).to_csv(out / "ucl_2026_27_match_predictions.csv", index=False)
    assert leagues_kicking_off_soon.leagues_kicking_off_within(3, now=pd.Timestamp(NOW)) == ["epl"]


def test_recently_fetched_leagues_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(leagues_kicking_off_soon, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(leagues_kicking_off_soon, "all_league_ids", lambda: ["epl", "nba"])
    out = tmp_path / "data" / "outputs"
    out.mkdir(parents=True)
    for lg in ("epl", "nba"):
        pd.DataFrame({"kickoff_utc": ["2026-12-05T14:00:00+00:00"], "status": ["scheduled"]}).to_csv(out / f"{lg}_2026_27_match_predictions.csv", index=False)
    manifest = tmp_path / "manifest.csv"
    pd.DataFrame([
        {"dataset_name": "epl_2026_27_real_odds", "source_name": "the-odds-api.com", "source_timestamp": "2026-12-05T11:30:00+00:00"},
        {"dataset_name": "nba_2026_27_real_odds", "source_name": "the-odds-api.com", "source_timestamp": "2026-12-05T09:00:00+00:00"},
        {"dataset_name": "nba_2026_27_real_odds", "source_name": "none_available", "source_timestamp": "2026-12-05T11:55:00+00:00"},
    ]).to_csv(manifest, index=False)
    monkeypatch.setattr(leagues_kicking_off_soon, "MANIFEST", manifest)
    # EPL fetched 30 min ago -> skipped; NBA's last REAL fetch was 3h ago
    # (a failed fetch doesn't count) -> refreshed.
    assert leagues_kicking_off_soon.leagues_kicking_off_within(3, now=pd.Timestamp(NOW), min_odds_age_minutes=100) == ["nba"]
    assert leagues_kicking_off_soon.leagues_kicking_off_within(3, now=pd.Timestamp(NOW)) == ["epl", "nba"]


def test_final_call_refreshes_just_before_kickoff(tmp_path, monkeypatch):
    monkeypatch.setattr(leagues_kicking_off_soon, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(leagues_kicking_off_soon, "all_league_ids", lambda: ["epl", "la_liga", "nba"])
    out = tmp_path / "data" / "outputs"
    out.mkdir(parents=True)
    now = pd.Timestamp("2026-12-05T12:00:00+00:00")
    kickoffs = {"epl": "2026-12-05T12:30:00+00:00", "la_liga": "2026-12-05T12:40:00+00:00", "nba": "2026-12-05T13:30:00+00:00"}
    for lg, k in kickoffs.items():
        pd.DataFrame({"kickoff_utc": [k], "status": ["scheduled"]}).to_csv(out / f"{lg}_2026_27_match_predictions.csv", index=False)
    manifest = tmp_path / "manifest.csv"
    pd.DataFrame([
        {"dataset_name": "epl_2026_27_real_odds", "source_name": "the-odds-api.com", "source_timestamp": "2026-12-05T11:30:00+00:00"},
        {"dataset_name": "la_liga_2026_27_real_odds", "source_name": "the-odds-api.com", "source_timestamp": "2026-12-05T11:50:00+00:00"},
        {"dataset_name": "nba_2026_27_real_odds", "source_name": "the-odds-api.com", "source_timestamp": "2026-12-05T11:30:00+00:00"},
    ]).to_csv(manifest, index=False)
    monkeypatch.setattr(leagues_kicking_off_soon, "MANIFEST", manifest)
    pick = lambda **kw: leagues_kicking_off_soon.leagues_kicking_off_within(3, now=now, min_odds_age_minutes=100, **kw)  # noqa: E731
    assert pick() == []  # every league's odds are under 100 minutes old
    # EPL kicks off in 30 min with 30-min-old odds -> final call. La Liga's
    # odds are only 10 min old; NBA's kickoff is 90 min away.
    assert pick(final_minutes=45, final_min_odds_age_minutes=25) == ["epl"]
