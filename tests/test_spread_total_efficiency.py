"""Scoring ratings and market lines (spread / over-under) and the
possession-based efficiency ratings."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation import efficiency_test, spread_total_test  # noqa: E402
from src.models import efficiency_rating as er  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402


def _league(seed=0, days=50, with_pace=True):
    """A has the best attack (and plays fast unless with_pace=False);
    D concedes the most per possession."""
    rng = np.random.default_rng(seed)
    attack = {"A": 8, "B": 0, "C": -2, "D": -4}
    defence = {"A": -3, "B": 0, "C": 1, "D": 6}
    pace = {"A": 6, "B": 0, "C": -2, "D": 0} if with_pace else dict.fromkeys(attack, 0)
    rows, box = [], []
    teams = list(attack)
    for d in range(days):
        day = pd.Timestamp("2025-11-01") + pd.Timedelta(days=d)
        for i, h in enumerate(teams):
            a = teams[(i + 1 + d) % 4]
            if a == h:
                continue
            poss = 70 + pace[h] + pace[a] + rng.normal(0, 2)
            eh = 105 + 2 + attack[h] + defence[a] + rng.normal(0, 6)
            ea = 105 + attack[a] + defence[h] + rng.normal(0, 6)
            hs, as_ = round(eh * poss / 100), round(ea * poss / 100)
            mid = f"G_{d}_{h}_{a}"
            rows.append((mid, day, h, a, hs, as_))
            for side, team, pts in (("home", h, hs), ("away", a, as_)):
                box.append({"match_id": mid, "side": side, "team": team, "fga": round(poss * 0.85), "fta": 20, "oreb": 10,
                            "tov": round(poss - poss * 0.85 + 10 - 0.475 * 20), "pts": pts})
    g = pd.DataFrame(rows, columns=["match_id", "date", "home_team", "away_team", "home_score", "away_score"]).assign(neutral=False)
    return g, pd.DataFrame(box)


def test_scoring_ratings_find_strong_attack_and_weak_defence():
    g, _ = _league(with_pace=False)  # raw points: a fast team concedes more, so test without pace
    s = mr.fit_scoring(g, pd.Timestamp("2026-01-01"), "nba")
    assert max(s.attack, key=s.attack.get) == "A"
    assert max(s.defence, key=s.defence.get) == "D"  # concedes most
    h, a = mr.predicted_points(s, "A", "D", neutral=False)
    assert h > a and mr.predicted_total(s, "A", "D", False) == pytest.approx(h + a)


def test_efficiency_ratings_recover_offence_and_pace():
    g, box = _league()
    games = er.add_possessions(g, box)
    assert games["possessions"].notna().all()
    e = er.fit(games, pd.Timestamp("2026-01-01"), "nba")
    assert max(e.offence, key=e.offence.get) == "A"
    assert max(e.pace, key=e.pace.get) == "A"
    margin, total = er.predict(e, "A", "D", neutral=False)
    assert margin > 0 and 100 < total < 200


def test_efficiency_skips_games_without_box_scores_and_uses_only_the_past():
    g, box = _league(days=30)
    box = box[box["match_id"] != g["match_id"].iloc[0]]
    games = er.add_possessions(g, box)
    assert games["possessions"].isna().sum() == 1
    e1 = er.fit(games, pd.Timestamp("2025-11-20"), "nba")
    late = games.assign(home_score=np.where(games["date"] >= "2025-11-20", 0, games["home_score"]))
    e2 = er.fit(er.add_possessions(late.drop(columns=["possessions", "home_eff", "away_eff", "home_poss_raw", "away_poss_raw"]), box),
                pd.Timestamp("2025-11-20"), "nba")
    assert e1.offence == pytest.approx(e2.offence)


def test_market_lines_median_line_and_devig(tmp_path):
    from src.models.predict_team_sport_matches import load_market_lines
    rows = []
    for bm, line, ho, ao in (("a", -3.5, 1.91, 1.91), ("b", -3.5, 1.95, 1.87), ("c", -4.5, 2.10, 1.75)):
        rows.append({"match_id": "M", "market_type": "spreads", "is_real_data": True, "bookmaker": bm, "spread_line": line,
                     "home_spread_odds": ho, "away_spread_odds": ao, "total_line": None, "over_odds": None, "under_odds": None})
    rows.append({"match_id": "M", "market_type": "totals", "is_real_data": True, "bookmaker": "a", "spread_line": None,
                 "home_spread_odds": None, "away_spread_odds": None, "total_line": 221.5, "over_odds": 1.8, "under_odds": 2.0})
    path = tmp_path / "odds.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    lines = load_market_lines(path, "nba")["M"]
    assert lines["spread_line"] == -3.5  # median of -3.5, -3.5, -4.5; only books at that line are averaged
    assert 0.48 < lines["home_cover_prob"] < 0.51
    assert lines["total_line"] == 221.5 and lines["over_prob"] > 0.5


def test_choice_functions_default_and_read_results(tmp_path, monkeypatch):
    monkeypatch.setattr(spread_total_test, "COMPARISON", tmp_path / "st.csv")
    monkeypatch.setattr(efficiency_test, "COMPARISON", tmp_path / "ef.csv")
    assert spread_total_test.choice("nba") == {"margin": "point_margin", "total": "average", "market_lines": True}
    assert efficiency_test.efficiency_choice("nba") == {"moneyline": False, "margin": False, "total": False}
    pd.DataFrame([
        {"league_id": "ncaab", "test": "margin_distribution", "adopted": True},
        {"league_id": "ncaab", "test": "total_distribution", "adopted": True},
        {"league_id": "nfl", "test": "spread_vs_market", "adopted": False},
        {"league_id": "nfl", "test": "total_vs_market", "adopted": False},
    ]).to_csv(tmp_path / "st.csv", index=False)
    assert spread_total_test.choice("ncaab") == {"margin": "margin_rating", "total": "scoring", "market_lines": True}
    pd.DataFrame([{"league_id": "ncaab", "test": "moneyline", "adopted": True},
                  {"league_id": "ncaab", "test": "total_distribution", "adopted": False}]).to_csv(tmp_path / "ef.csv", index=False)
    assert efficiency_test.efficiency_choice("ncaab") == {"moneyline": True, "margin": False, "total": False}
    assert efficiency_test.efficiency_choice("nfl") == {"moneyline": False, "margin": False, "total": False}


def test_margin_survival_ignores_alternate_spread_lines():
    from src.models.compute_margin_survival_team_sport import representative_spread_row
    g = pd.DataFrame({"bookmaker": ["coral", "ladbrokes_uk", "draftkings", "fanduel", "betmgm"],
                      "spread_line": [13.0, 13.0, 2.5, 2.5, 3.0]})
    assert representative_spread_row(g)["spread_line"] == 2.5  # not the first-listed alternate line
    with_pin = pd.concat([g, pd.DataFrame({"bookmaker": ["pinnacle"], "spread_line": [3.0]})], ignore_index=True)
    assert representative_spread_row(with_pin)["bookmaker"] == "pinnacle"
    tie = pd.DataFrame({"bookmaker": ["a", "b", "c", "d"], "spread_line": [13.0, 13.0, 2.5, 2.5]})
    assert representative_spread_row(tie)["spread_line"] in (2.5, 13.0)
    assert representative_spread_row(pd.DataFrame({"bookmaker": ["a"], "spread_line": [None]})) is None
