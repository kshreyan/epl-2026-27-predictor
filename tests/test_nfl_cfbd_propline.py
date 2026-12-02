"""NFL EPA ratings, NCAA football preseason priors and the PropLine market
source."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection import collect_propline_odds as pl  # noqa: E402
from src.evaluation import cfbd_prior_test, nfl_epa_test, propline_test  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402
from src.models import nfl_epa_rating as ep  # noqa: E402


def test_american_odds_conversion():
    assert pl.american_to_decimal(150) == pytest.approx(2.5)
    assert pl.american_to_decimal(-200) == pytest.approx(1.5)


def test_propline_names_match_with_and_without_mascot():
    assert pl.name_score("Army", "Army Black Knights") == pytest.approx(1.0)
    assert pl.name_score("Norfolk St.", "Norfolk State Spartans") == pytest.approx(1.0)
    assert pl.name_score("UMass", "Massachusetts Minutemen") == pytest.approx(1.0)
    assert pl.name_score("Army", "Navy Midshipmen") < 0.75


def _fixtures():
    f = pd.DataFrame({"match_id": ["M1", "M2"], "home_team": ["Army Black Knights", "Arizona Wildcats"],
                      "away_team": ["UMBC Retrievers", "St. John's Red Storm"],
                      "kickoff_utc": ["2026-12-02T16:00:00+00:00", "2026-12-06T20:00:00+00:00"]})
    return f.assign(kickoff=pd.to_datetime(f["kickoff_utc"], utc=True))


def test_event_matching_by_time_and_teams_including_reversed_listing():
    f = _fixtures()
    assert pl.match_event({"commence_time": "2026-12-02T16:00:00Z", "home_team": "Army", "away_team": "UMBC"}, f) == ("M1", False)
    # Neutral site listed the other way round -> matched, flagged swapped.
    assert pl.match_event({"commence_time": "2026-12-06T20:00:00Z", "home_team": "St. John's", "away_team": "Arizona"}, f) == ("M2", True)
    assert pl.match_event({"commence_time": "2026-12-20T16:00:00Z", "home_team": "Army", "away_team": "UMBC"}, f) is None
    assert pl.match_event({"commence_time": "2026-12-02T16:00:00Z", "home_team": "Bob Jones", "away_team": "Piedmont"}, f) is None


def test_consensus_devigs_each_book_and_keeps_pinnacle():
    event = {"home_team": "Army", "bookmakers": [
        {"key": "draftkings", "markets": [{"key": "h2h", "period": None, "outcomes": [{"name": "UMBC", "price": 120}, {"name": "Army", "price": -140}]}]},
        {"key": "pinnacle", "markets": [{"key": "h2h", "period": None, "outcomes": [{"name": "Army", "price": -150}, {"name": "UMBC", "price": 130}]}]},
    ]}
    p, books, pin = pl.consensus_home_prob(event)
    assert sorted(books) == ["draftkings", "pinnacle"]
    assert 0.55 < p < 0.6 and 0.57 < pin < 0.6


def test_propline_gate_defaults_off_and_needs_enough_games(tmp_path, monkeypatch):
    monkeypatch.setattr(propline_test, "COMPARISON", tmp_path / "c.csv")
    assert propline_test.propline_adopted() is False
    pd.DataFrame([{"adopted": True}]).to_csv(tmp_path / "c.csv", index=False)
    assert propline_test.propline_adopted() is True


def _nfl_games(days=60, seed=0):
    rng = np.random.default_rng(seed)
    off = {"A": 0.15, "B": 0.0, "C": -0.05, "D": -0.1}
    teams = list(off)
    rows, epa = [], []
    for d in range(days):
        day = pd.Timestamp("2025-09-01") + pd.Timedelta(days=7 * d)
        for i, h in enumerate(teams):
            a = teams[(i + 1 + d) % 4]
            if a == h:
                continue
            gid = f"2025_{d:02d}_{a}_{h}"
            eh, ea = off[h] + rng.normal(0, 0.1), off[a] + rng.normal(0, 0.1)
            rows.append((f"NFL2627_W01_{gid}", day, h, a))
            epa += [{"game_id": gid, "side": "home", "off_epa_per_play": eh}, {"game_id": gid, "side": "away", "off_epa_per_play": ea}]
    g = pd.DataFrame(rows, columns=["match_id", "date", "home_team", "away_team"]).assign(neutral=False)
    return g, pd.DataFrame(epa)


def test_epa_ratings_join_and_order_offences():
    g, epa = _nfl_games()
    games = ep.add_epa(g, epa)
    assert games["home_off_epa"].notna().all() and games["game_id"].iloc[0].startswith("2025_00_")
    e = ep.fit(games, pd.Timestamp("2027-01-01"))
    assert e.offence["A"] > e.offence["B"] > e.offence["D"]
    assert ep.epa_edge(e, "A", "D") > 0 > ep.epa_edge(e, "D", "A")


def test_composite_regression_recovers_coefficients():
    rng = np.random.default_rng(2)
    edge, mrm = rng.normal(0, 0.1, 5000), rng.normal(0, 6, 5000)
    margin = 1.5 + 40 * edge + 0.5 * mrm + rng.normal(0, 3, 5000)
    c = nfl_epa_test.fit_composite(edge, mrm, margin)
    assert c == pytest.approx([1.5, 40, 0.5], rel=0.15)


def test_prior_pulls_a_team_toward_its_preseason_estimate():
    rows = [(pd.Timestamp("2025-09-01") + pd.Timedelta(days=d), "A", "B", 20, 20) for d in range(3)]
    g = pd.DataFrame(rows, columns=["date", "home_team", "away_team", "home_score", "away_score"]).assign(neutral=False)
    g = pd.concat([g] * 4, ignore_index=True)
    plain = mr.fit(g, pd.Timestamp("2025-10-01"), "ncaaf")
    with_prior = mr.fit(g, pd.Timestamp("2025-10-01"), "ncaaf", prior={"A": 10.0}, prior_lambda=4.0)
    assert with_prior.ratings["A"] > plain.ratings["A"] + 1


def test_choice_switches_default_off(tmp_path, monkeypatch):
    monkeypatch.setattr(nfl_epa_test, "COMPARISON", tmp_path / "n.csv")
    monkeypatch.setattr(cfbd_prior_test, "COMPARISON", tmp_path / "c.csv")
    assert nfl_epa_test.nfl_choice() == {"epa_moneyline": False, "epa_margin": False, "rest": False}
    assert cfbd_prior_test.prior_adopted() is False


def test_devig_selector_honours_the_adoption_flag(tmp_path, monkeypatch):
    import src.features.market_devig as md
    out = tmp_path / "data" / "outputs"
    out.mkdir(parents=True)
    monkeypatch.setattr(md, "__file__", str(tmp_path / "src" / "features" / "market_devig.py"))
    # Lowest loss is "power", but only "multiplicative" is adopted -> multiplicative.
    pd.DataFrame([{"method": "multiplicative", "log_loss": 0.55, "adopted": True},
                  {"method": "power", "log_loss": 0.54, "adopted": False}]).to_csv(out / "ncaab_devig_method_comparison.csv", index=False)
    assert md.select_devig_method("ncaab") == "multiplicative"
    # Old files without the flag keep picking the lowest loss (NFL/NBA behaviour).
    pd.DataFrame([{"method": "multiplicative", "log_loss": 0.61}, {"method": "power", "log_loss": 0.60}]).to_csv(
        out / "nfl_devig_method_comparison.csv", index=False)
    assert md.select_devig_method("nfl") == "power"
    assert md.select_devig_method("ncaaf") == "multiplicative"  # no file -> default
