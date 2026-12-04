"""Meta-prediction engine: labels, leakage guards, metrics, logging.
Synthetic fixtures here test software behaviour only -- never evidence
of predictive performance."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.meta import evaluate as ev  # noqa: E402
from src.meta import features as F  # noqa: E402
from src.meta import live  # noqa: E402
from src.meta.models import Platt  # noqa: E402


def _rows(**kw):
    base = {"season": "2025-26", "date": pd.Timestamp("2026-01-10"), "home_team": "A", "away_team": "B",
            "p_home": 0.5, "p_draw": 0.25, "p_away": 0.25, "m_home": np.nan, "m_draw": np.nan, "m_away": np.nan}
    base.update(kw)
    return pd.DataFrame([base])


EMPTY_GAMES = pd.DataFrame(columns=["season", "date", "home_team", "away_team"]).astype({"date": "datetime64[ns]"})


def test_soccer_draw_is_a_miss_for_a_home_pick():
    d = F.add_features(_rows(actual_result="draw"), "epl", EMPTY_GAMES)
    assert d.loc[0, "selected"] == "home_win" and d.loc[0, "model_error"] == 1


def test_nfl_tie_is_void_not_a_miss():
    r = _rows(p_home=0.7, p_draw=0.0, p_away=0.3, actual_result="tie", neutral=False, home_rest=7, away_rest=7)
    d = F.add_features(r, "nfl", EMPTY_GAMES)
    assert bool(d.loc[0, "void"]) and np.isnan(d.loc[0, "model_error"])


def test_probabilities_are_renormalised_and_bounded():
    d = F.add_features(_rows(p_home=0.6, p_draw=0.3, p_away=0.3, actual_result="home_win"), "epl", EMPTY_GAMES)
    assert d.loc[0, "p_sel"] == pytest.approx(0.5) and 0 <= d.loc[0, "p_gap"] <= 1


def test_disagreement_only_when_a_model_price_exists():
    d = F.add_features(_rows(m_home=0.4, m_draw=0.3, m_away=0.3, actual_result="home_win"), "epl", EMPTY_GAMES)
    assert d.loc[0, "model_minus_published"] == pytest.approx(-0.1) and d.loc[0, "model_agrees"] == 1
    d2 = F.add_features(_rows(actual_result="home_win"), "epl", EMPTY_GAMES)
    assert d2.loc[0, "model_minus_published"] == 0 and d2.loc[0, "model_agrees"] == 1


def test_team_games_counts_only_strictly_earlier_games():
    games = pd.DataFrame({"season": ["2025-26"] * 3, "date": pd.to_datetime(["2026-01-01", "2026-01-05", "2026-01-10"]),
                          "home_team": ["A", "B", "A"], "away_team": ["C", "A", "B"]})
    rows = _rows()  # dated 2026-01-10: the same-day game must not count
    assert F.team_games_before(rows, games)[0] == 1  # B played once before (A twice); min is 1


def test_periods_are_chronological_and_never_split_a_date():
    dates = pd.to_datetime(["2026-01-01"] * 150 + ["2026-02-01"] * 150 + ["2026-03-01"] * 150 + ["2026-04-01"] * 150 + ["2026-05-01"] * 150)
    df = pd.DataFrame({"season": "2025-26", "date": dates})
    per, labels = ev.assign_periods(df)
    assert per.is_monotonic_increasing and df.groupby("date").apply(lambda g: per[g.index].nunique()).max() == 1


def test_walk_forward_trains_only_on_earlier_dates(monkeypatch):
    seen = []

    class Spy(Platt):
        def fit(self, df, y):
            seen.append(df["date"].max())
            return super().fit(df, y)

        def predict(self, df):
            seen.append(("test", df["date"].min()))
            return super().predict(df)

    rng = np.random.default_rng(0)
    n = 2000
    dates = pd.Timestamp("2021-08-01") + pd.to_timedelta(np.sort(rng.integers(0, 1500, n)), unit="D")
    season = np.where(dates < "2022-07-01", "2021-22", np.where(dates < "2023-07-01", "2022-23", np.where(dates < "2024-07-01", "2023-24", "2024-25")))
    p = rng.uniform(0.5, 0.9, n)
    d = F.add_features(pd.DataFrame({"season": season, "date": dates, "home_team": "A", "away_team": "B", "p_home": p, "p_draw": 0.0,
                                     "p_away": 1 - p, "m_home": np.nan, "m_draw": np.nan, "m_away": np.nan, "neutral": False,
                                     "home_rest": 2, "away_rest": 2,
                                     "actual_result": np.where(rng.uniform(size=n) < p, "home_win", "away_win")}), "nba", EMPTY_GAMES)
    d["league"], d["regime"] = "nba", "model"
    monkeypatch.setattr(ev, "make_candidates", lambda lg, rg: {"raw": ev.Raw, "platt": Spy, "bucket": ev.Bucket})
    ev.walk_forward({"nba": d, "ncaab": d.iloc[:0]}, "nba", "model")
    fits = [x for x in seen if not isinstance(x, tuple)]
    tests = [x[1] for x in seen if isinstance(x, tuple)]
    assert len(fits) == len(tests) and all(f < t for f, t in zip(fits, tests))


def test_selective_curve_arithmetic():
    risk = np.array([0.9, 0.8, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.05])
    y = np.array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0], float)
    row = ev.selective_curve(risk, y, np.arange(10))[1]  # 10% rejection = 1 pick
    assert row["rejected"] == 1 and row["incorrect_rejected"] == 1 and row["error_capture"] == 0.5 and row["rejection_precision"] == 1.0
    assert row["retained_accuracy"] == pytest.approx(8 / 9)


def test_group_eval_counts_all_correct_groups():
    df = pd.DataFrame({"date": pd.to_datetime(["2026-01-0%d" % i for i in range(1, 7)]), "home_team": list("ABCDEF"),
                       "model_error": [0, 0, 0, 1, 0, 0]})
    g = {x["group_size"]: x for x in ev.group_eval(df, np.full(6, 0.2))}
    assert g[2]["n_groups"] == 3 and g[2]["observed_all_correct"] == pytest.approx(2 / 3)
    assert g[2]["predicted_all_correct"] == pytest.approx(0.64)


def test_risk_classes_follow_thresholds():
    assert list(ev.risk_class(np.array([0.1, 0.25, 0.9]), [0.2, 0.3, 0.4, 0.5])) == ["Very Low Risk", "Low Risk", "Very High Risk"]


def test_bootstrap_is_reproducible():
    rng = np.random.default_rng(1)
    diff, dates = rng.normal(size=300), np.repeat(np.arange(100), 3)
    assert ev.date_bootstrap(diff, dates) == ev.date_bootstrap(diff, dates)


def _assessment(q=0.3, kickoff="2099-01-01T00:00:00+00:00"):
    return {"match_id": "M1", "kickoff_utc": kickoff, "home_team": "A", "away_team": "B", "regime": "market", "original_outcome": "home_win",
            "base_win_probability": 0.7, "meta_failure_probability": q, "risk_level": "Low Risk", "filter_status": "x",
            "policy": "platt", "artifact_version": "v1"}


def test_prospective_log_is_append_only(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path)
    soon = (pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=1)).isoformat()
    assert live.append_log("nba", [_assessment(kickoff=soon)]) == 1
    first = (tmp_path / "nba_meta_prospective_log.csv").read_text()
    assert live.append_log("nba", [_assessment(kickoff=soon)]) == 0          # unchanged -> nothing added
    assert live.append_log("nba", [_assessment(q=0.4, kickoff=soon)]) == 1   # changed -> new row
    assert (tmp_path / "nba_meta_prospective_log.csv").read_text().startswith(first)  # earlier rows untouched
    assert live.append_log("nba", [_assessment(kickoff="2099-01-01T00:00:00+00:00")]) == 0  # beyond the 7-day horizon


def test_live_frame_uses_published_probabilities():
    rows = pd.DataFrame([
        {"match_id": "1", "season": "2026-27", "date": "2026-12-05", "home_team": "A", "away_team": "B", "market_blend_applied": True,
         "home_win_prob_market_integrated": 0.8, "draw_prob_market_integrated": 0.0, "away_win_prob_market_integrated": 0.2,
         "home_win_prob_model_only": 0.6, "draw_prob_model_only": 0.0, "away_win_prob_model_only": 0.4, "stadium": "X"},
        {"match_id": "2", "season": "2026-27", "date": "2026-12-06", "home_team": "B", "away_team": "A", "market_blend_applied": False,
         "home_win_prob_market_integrated": None, "draw_prob_market_integrated": None, "away_win_prob_market_integrated": None,
         "home_win_prob_model_only": 0.55, "draw_prob_model_only": 0.0, "away_win_prob_model_only": 0.45, "stadium": "Y"}])
    f = live.live_frame("nba", rows)
    assert list(f["regime"]) == ["market", "model"] and f.loc[0, "p_home"] == 0.8 and f.loc[1, "p_home"] == 0.55
    assert f.loc[0, "m_home"] == 0.6 and np.isnan(f.loc[1, "m_home"])


def test_a_failing_league_never_stops_the_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(live, "DASHBOARD", tmp_path)
    monkeypatch.setattr(live, "assess_league", lambda lg: (_ for _ in ()).throw(RuntimeError("boom")))
    live.main(None)
    assert "meta assessment failed for nba" in capsys.readouterr().out and (tmp_path / "meta_performance.json").exists()


def test_a_partial_run_leaves_the_cross_league_summary_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "DASHBOARD", tmp_path)
    monkeypatch.setattr(live, "assess_league", lambda lg: (_ for _ in ()).throw(RuntimeError("boom")))
    live.main(["nba", "ncaab"])
    assert not (tmp_path / "meta_performance.json").exists()


# ---------------------------------------------------------------- v2
from src.meta import matchup  # noqa: E402
from src.meta.models import Standardized  # noqa: E402


def test_profiles_use_only_strictly_earlier_games():
    g = pd.DataFrame({"team": ["A"] * 4, "date": pd.to_datetime(["2026-01-01", "2026-01-03", "2026-01-05", "2026-01-07"]),
                      "xgf": [1.0, 1.0, 1.0, 9.0], "xga": [1.0] * 4, "finishing": [0.0] * 4})
    prof = matchup.rolling_profiles(g, 10)
    at = matchup.asof(prof, pd.Series(["A", "A"]), pd.Series(pd.to_datetime(["2026-01-07", "2026-01-08"])))
    assert at.loc[0, "xgf"] == pytest.approx(1.0) and at.loc[0, "n_games"] == 3   # the 9.0 on the same day is excluded
    assert at.loc[1, "xgf"] > 1.0 and at.loc[1, "n_games"] == 4


def test_qb_change_flags_only_a_new_starter():
    t = pd.DataFrame({"team": ["A"] * 3, "date": pd.to_datetime(["2026-01-01", "2026-01-08", "2026-01-15"]),
                      "starting_qb": ["x", "x", "y"]})
    assert list(matchup._qb_changes(t)["qb_change"]) == [0.0, 0.0, 1.0]


def test_missing_values_are_filled_with_the_training_median():
    from sklearn.linear_model import LogisticRegression
    train = pd.DataFrame({"a": [1.0, 2.0, 3.0, np.nan] * 25})
    y = np.array([0, 1] * 50)
    m = Standardized(["a"], LogisticRegression()).fit(train, y)
    assert m.fill[0] == 2.0
    assert m.predict(pd.DataFrame({"a": [np.nan]}))[0] == pytest.approx(m.predict(pd.DataFrame({"a": [2.0]}))[0])


def test_first_seen_market_is_append_only(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path)
    f = pd.DataFrame({"match_id": ["M1"], "regime": ["market"], "p_home": [0.6], "p_draw": [0.0], "p_away": [0.4]})
    live.first_seen_market("nba", f)
    e = live.first_seen_market("nba", f.assign(p_home=0.7, p_away=0.3))
    assert e.loc[0, "e_home"] == 0.6 and len(pd.read_csv(tmp_path / "nba_first_market_seen.csv")) == 1


def test_betting_strategy_arithmetic():
    d = pd.DataFrame({"date": pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-02", "2026-01-02"]),
                      "model_error": [0.0, 1.0, 0.0, 0.0], "odds_sel": [2.0, 2.0, 1.5, 3.0], "p_sel": [0.5, 0.5, 0.6, 0.3]})
    s = ev._strategy_stats(d, np.ones(4, bool), np.full(4, 0.4), all_losers=1)
    assert s["single_roi"] == pytest.approx((1 - 1 + 0.5 + 2) / 4)
    two = [p for p in s["parlays"] if p["legs"] == 2][0]
    assert two["n_parlays"] == 2 and two["hit_rate"] == 0.5 and two["avg_payout_when_hit"] == pytest.approx(4.5)


def test_football_profile_merge_never_replaces_data_with_nothing(tmp_path):
    from src.data_collection.collect_football_matchup_profiles import _merge
    path = tmp_path / "p.csv"
    pd.DataFrame({"season": [2025, 2026], "x": [1, 2]}).to_csv(path, index=False)
    assert len(_merge(path, pd.DataFrame(), 2027)) == 2
    merged = _merge(path, pd.DataFrame({"season": [2026], "x": [3]}), 2026)
    assert list(merged["x"]) == [1, 3]


def test_nfl_extended_neutral_comes_from_nflverse_location(tmp_path, monkeypatch):
    from src.meta import history
    games = pd.DataFrame({"season": [2010] * 40, "match_id": [f"M{i}" for i in range(40)],
                          "date": pd.date_range("2010-09-01", periods=40, freq="D").strftime("%Y-%m-%d"),
                          "home_team": ["A", "B"] * 20, "away_team": ["B", "A"] * 20, "home_score": [20, 17] * 20,
                          "away_score": [10, 24] * 20, "venue": [f"Stadium {i}" for i in range(40)],  # every venue differs
                          "location": ["Home"] * 39 + ["Neutral"], "home_moneyline": -150, "away_moneyline": 130})
    games.to_csv(tmp_path / "g.csv", index=False)
    monkeypatch.setattr(history, "NFL_EXTENDED_GAMES", tmp_path / "g.csv")
    monkeypatch.setattr(history, "NFL_EXTENDED_BACKTEST", tmp_path / "b.csv")
    out = history.build_nfl_extended_backtest()
    assert int(out["neutral"].sum()) == 1  # not 39 from venue-name inference
