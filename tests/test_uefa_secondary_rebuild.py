"""Europa League / Conference League rebuild (2026-12-10): the pieces that
are new rather than reused from the Champions League pipeline."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import approx_fprime

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection import collect_continental_cup_historical as hist  # noqa: E402
from src.evaluation.backtest_continental_cup import MODEL_NAMES, select_model  # noqa: E402
from src.leagues import continental_cup_league_ids, load_league_config  # noqa: E402
from src.models.dixon_coles_fast import fit_dixon_coles_model_fast  # noqa: E402
from src.models.scoreline_models import fit_dixon_coles_model  # noqa: E402
from src.utils.team_names import CANONICAL_TEAMS, normalize_team_name  # noqa: E402


# ---------------------------------------------------------------- registry
def test_all_three_uefa_competitions_are_registered_as_swiss():
    assert continental_cup_league_ids() == ["ucl", "uel", "uecl"]
    assert load_league_config("uel").expected_fixture_count == 144
    assert load_league_config("uecl").expected_fixture_count == 108


# ---------------------------------------------------------------- team names
@pytest.mark.parametrize("league_id", ["uel", "uecl"])
def test_secondary_tables_have_no_alias_pointing_at_two_clubs(league_id):
    seen: dict[str, str] = {}
    for canonical, aliases in CANONICAL_TEAMS[league_id].items():
        for name in [canonical] + aliases:
            assert seen.setdefault(name.lower(), canonical) == canonical, f"'{name}' -> {seen[name.lower()]} and {canonical}"


def test_every_ucl_club_keeps_its_ucl_spelling_in_uel_and_uecl():
    # The pooled-history models join a club's matches across competitions
    # by canonical name, so the three tables must agree.
    for canonical, aliases in CANONICAL_TEAMS["ucl"].items():
        for name in [canonical] + aliases:
            assert normalize_team_name(name, "uel") == canonical
            assert normalize_team_name(name, "uecl") == canonical


def test_old_uel_spellings_fold_onto_the_ucl_spelling():
    assert normalize_team_name("FC Basel", "uel") == "Basel"
    assert normalize_team_name("SC Braga", "uecl") == "Braga"
    assert normalize_team_name("Heart of Midlothian", "uecl") == "Hearts"


# ---------------------------------------------------------------- fast Dixon-Coles
def _synthetic_matches(n_teams=8, n_matches=400, seed=7):
    rng = np.random.default_rng(seed)
    att, dfn = rng.normal(0, 0.3, n_teams), rng.normal(0, 0.3, n_teams)
    teams = [f"T{i}" for i in range(n_teams)]
    rows = []
    for k in range(n_matches):
        h, a = rng.choice(n_teams, 2, replace=False)
        rows.append({"date": pd.Timestamp("2024-01-01") + pd.Timedelta(days=int(k)), "home_team": teams[h], "away_team": teams[a],
                     "home_goals": rng.poisson(np.exp(0.25 + att[h] - dfn[a])), "away_goals": rng.poisson(np.exp(att[a] - dfn[h]))})
    return pd.DataFrame(rows), teams


def test_fast_fit_matches_the_reference_fitter():
    df, teams = _synthetic_matches()
    as_of = df["date"].max() + pd.Timedelta(days=1)
    ref = fit_dixon_coles_model(df, teams, as_of, half_life_days=300, l2_reg=0.03)
    fast = fit_dixon_coles_model_fast(df, teams, as_of, half_life_days=300, l2_reg=0.03)
    assert fast.converged
    assert np.allclose(fast.attack, ref.attack, atol=2e-3)
    assert np.allclose(fast.defense, ref.defense, atol=2e-3)
    assert abs(fast.home_advantage - ref.home_advantage) < 2e-3
    assert abs(fast.rho - ref.rho) < 5e-3


def test_fast_fit_gradient_is_exact():
    # Re-derive the objective by calling the fitter's internals through a
    # zero-iteration fit is awkward; instead check the analytic gradient
    # against finite differences on the same objective, rebuilt here.
    import src.models.dixon_coles_fast as m
    df, teams = _synthetic_matches(n_teams=5, n_matches=120)
    captured = {}
    orig = m.minimize

    def spy(fun, x0, **kw):
        captured["fun"] = fun
        return orig(fun, x0, **kw)

    m.minimize = spy
    try:
        fit_dixon_coles_model_fast(df, teams, df["date"].max(), half_life_days=200)
    finally:
        m.minimize = orig
    theta = np.random.default_rng(1).normal(0, 0.2, 2 + 2 * len(teams))
    theta[1] = -0.05
    _, grad = captured["fun"](theta)
    numeric = approx_fprime(theta, lambda t: captured["fun"](t)[0], 1e-6)
    assert np.allclose(grad, numeric, rtol=1e-3, atol=1e-3)


# ---------------------------------------------------------------- ESPN backfill
def _event(eid, date, slug, home, away, hg, ag, status="STATUS_FULL_TIME"):
    return {"id": eid, "date": date, "season": {"year": 2023, "slug": slug},
            "status": {"type": {"name": status, "completed": True}},
            "competitions": [{"venue": {"fullName": "X"}, "competitors": [
                {"homeAway": "home", "score": str(hg), "team": {"displayName": home}},
                {"homeAway": "away", "score": str(ag), "team": {"displayName": away}}]}]}


def test_espn_rows_drop_qualifying_and_keep_postponed_match_in_earlier_round(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(hist, "REPO_ROOT", tmp_path)
    (tmp_path / "data" / "external").mkdir(parents=True)
    group_weeks = ["2023-09-21", "2023-10-05", "2023-10-26", "2023-11-09", "2023-11-30", "2023-12-14"]
    events = {"q1": _event("q1", "2023-08-24T18:00Z", "play-off-round", "Ajax", "Ludogorets", 4, 1)}
    k = 0
    for wk in group_weeks:
        for _ in range(16):  # a real 32-team group matchday
            k += 1
            events[f"g{k}"] = _event(f"g{k}", f"{wk}T19:00Z", "group-stage", "Ajax", "Brighton", 1, 1)
    # one matchday-2 game postponed to a free week between matchdays 3 and 4
    events["late"] = _event("late", "2023-11-01T17:00Z", "group-stage", "Benfica", "Porto", 2, 0)
    events["ko"] = _event("ko", "2024-02-15T20:00Z", "knockout-round-playoffs", "Porto", "Benfica", 0, 0, "STATUS_FINAL_PEN")
    (tmp_path / "data" / "external" / "espn_uecl_2023.json").write_text(json.dumps({"fetched_at": "t", "events": events}))
    rows = hist.espn_season_rows("uecl", 2023, load_league_config("uecl"))
    by_id = {r["match_id"].split("_")[2]: r for r in rows}
    assert "ESPNq1" not in by_id  # qualifying is dropped
    assert by_id["ESPNlate"]["round_number"] == 3 and by_id["ESPNlate"]["stage"] == "league_phase"
    assert by_id["ESPNko"]["round_number"] == 7 and by_id["ESPNko"]["stage"] == "knockout"
    assert (by_id["ESPNko"]["home_goals"], by_id["ESPNko"]["away_goals"]) == (0, 0)  # shoot-out not in the score


# ---------------------------------------------------------------- model selection
def _comparison(rows):
    return pd.DataFrame(rows, columns=["model", "log_loss"]).sort_values("log_loss").reset_index(drop=True)


def test_rebuild_candidate_needs_a_significant_edge_to_be_selected():
    rng = np.random.default_rng(0)
    n = 600
    seasons = np.repeat(["2021-22", "2022-23", "2023-24"], n // 3)
    base = rng.uniform(0.6, 1.4, n)
    results = pd.DataFrame({"season": seasons, "elo_log_loss": base, "elodcpool_log_loss": base - 0.0003 + rng.normal(0, 0.05, n)})
    comp = _comparison([[MODEL_NAMES["elodcpool"], results["elodcpool_log_loss"].mean()],
                        [MODEL_NAMES["elo"], results["elo_log_loss"].mean()]])
    if comp.iloc[0]["model"] != MODEL_NAMES["elodcpool"]:
        pytest.skip("noise put the incumbent ahead; nothing to gate")
    selected, sig = select_model(comp, results)
    assert selected == MODEL_NAMES["elo"] and sig is not None

    results["elodcpool_log_loss"] = base - 0.05
    comp = _comparison([[MODEL_NAMES["elodcpool"], results["elodcpool_log_loss"].mean()],
                        [MODEL_NAMES["elo"], results["elo_log_loss"].mean()]])
    selected, _ = select_model(comp, results)
    assert selected == MODEL_NAMES["elodcpool"]


def test_original_candidate_winning_needs_no_test():
    comp = _comparison([[MODEL_NAMES["dc"], 0.95], [MODEL_NAMES["elodcpool"], 0.97]])
    assert select_model(comp, pd.DataFrame()) == (MODEL_NAMES["dc"], None)


# ---------------------------------------------------------------- published predictions
@pytest.mark.parametrize("league_id", ["uel", "uecl"])
def test_no_pre_kickoff_label_on_a_row_generated_after_kickoff(league_id):
    path = REPO_ROOT / "data" / "outputs" / f"{league_id}_2026_27_match_predictions.csv"
    if not path.exists():
        pytest.skip("predictions not generated yet")
    d = pd.read_csv(path)
    pre = d[d["prediction_source"] == "pre_kickoff"]
    assert (pd.to_datetime(pre["generated_at"], utc=True) <= pd.to_datetime(pre["kickoff_utc"], utc=True)).all()
