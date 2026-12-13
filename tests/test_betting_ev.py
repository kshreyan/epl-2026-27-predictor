"""+EV leg rules and parlay maths (src/betting/ev.py)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.betting import ev as EV  # noqa: E402


def _snap(rows):
    return pd.DataFrame(rows, columns=["bookmaker", "home", "draw", "away"])


def test_devig_removes_the_margin():
    p = EV.devig(np.array([[2.0, 3.4, 3.8]]))
    assert abs(p.sum() - 1) < 1e-12 and p[0, 0] > p[0, 2]


def test_a_soft_price_above_pinnacle_fair_is_a_pinnacle_leg_and_exchanges_are_ignored():
    snap = _snap([["pinnacle", 2.00, 3.60, 4.00], ["softbook", 2.30, 3.40, 3.70],
                  ["betfair_ex_uk", 9.0, 9.0, 9.0], ["b3", 1.95, 3.5, 3.9], ["b4", 1.97, 3.5, 3.9], ["b5", 1.96, 3.5, 3.9]])
    legs = EV.candidate_legs(snap, model=None, two_way=False)
    pin = [l for l in legs if l["reference"] == "pinnacle"]
    assert [(l["outcome"], l["bookmaker"]) for l in pin] == [("home", "softbook")]
    assert all(l["bookmaker"] != "betfair_ex_uk" for l in legs)
    assert abs(pin[0]["ev"] - (EV.devig(np.array([[2.0, 3.6, 4.0]]))[0, 0] * 2.30 - 1)) < 1e-9


def test_model_leg_needs_the_model_to_beat_the_price():
    snap = _snap([["a", 3.0, np.nan, 1.4], ["b", 3.1, np.nan, 1.38]])
    legs = EV.candidate_legs(snap, model={"home": 0.40, "away": 0.60}, two_way=True)
    assert [(l["outcome"], l["reference"]) for l in legs] == [("home", "model")]  # 0.40 x 3.1 = 1.24
    assert EV.candidate_legs(snap, model={"home": 0.30, "away": 0.70}, two_way=True) == []


def test_parlay_and_round_robin_maths():
    legs = [{"match_id": m, "odds": 2.0, "p_true": 0.55} for m in ("A", "B", "C")] + [{"match_id": "A", "odds": 3.0, "p_true": 0.4}]
    p = EV.parlay(legs[:3])
    assert p["odds"] == 8.0 and abs(p["p_hit"] - 0.55 ** 3) < 1e-5 and abs(p["ev"] - (0.55 ** 3 * 8 - 1)) < 1e-4
    combos = EV.round_robin(legs, sizes=(2,))
    assert all(len({l["match_id"] for l in c}) == 2 for c in combos) and len(combos) == 5  # never two legs from one match


def test_kelly_is_zero_without_an_edge():
    assert EV.kelly_fraction(0.5, 1.9) == 0.0
    assert 0 < EV.kelly_fraction(0.55, 2.0) < 0.1
