"""Shared +EV rules, fixed 2026-12-13 before the backtest was run.

A leg = one outcome of one match (home / draw / away) at one bookmaker's
price. Its expected value is  p_true * decimal_odds - 1.

p_true comes from one of three references:
- "model":     our published model-only probability (before kickoff);
- "pinnacle":  Pinnacle's price with its margin removed (multiplicative);
- "consensus": every other bookmaker's price, margins removed, averaged in
               logit space -- excluding the bookmaker offering the price.

The price is the best one at any sportsbook in that snapshot. Betting
exchanges are excluded (they charge commission on winnings, which these
prices do not include).
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd

EXCHANGES = {"betfair_ex_eu", "betfair_ex_uk", "betfair_ex_au", "matchbook", "smarkets"}
SHARP = "pinnacle"
OUTCOMES = ["home", "draw", "away"]
MIN_EV = 0.02
MAX_ODDS = 15.0      # longer prices are excluded: thin samples, the most stale/erroneous quotes
MIN_BOOKS = 4        # a consensus needs at least this many other bookmakers


def devig(odds: np.ndarray) -> np.ndarray:
    """Rows of decimal odds (NaN = outcome not offered) -> fair probabilities."""
    inv = np.where(odds > 1, 1.0 / odds, np.nan)
    with np.errstate(invalid="ignore"):
        return inv / np.nansum(inv, axis=1, keepdims=True)


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def references(snap: pd.DataFrame, two_way: bool) -> dict[str, dict]:
    """snap: one match's rows from ONE snapshot (bookmaker, home, draw, away
    odds). Returns {"pinnacle": probs or None, "consensus_excl": {book: probs},
    "best": {outcome: (odds, book)}}."""
    cols = ["home", "away"] if two_way else ["home", "draw", "away"]
    books = snap[~snap["bookmaker"].isin(EXCHANGES)].dropna(subset=cols)
    out: dict = {"pinnacle": None, "consensus_excl": {}, "best": {}}
    if books.empty:
        return out
    O = books[cols].to_numpy(float)
    F = devig(O)
    pin = books["bookmaker"].to_numpy() == SHARP
    if pin.any():
        out["pinnacle"] = dict(zip(cols, F[pin][0]))
    L = _logit(F)
    for i, book in enumerate(books["bookmaker"]):
        others = np.delete(np.arange(len(books)), i)
        if len(others) >= MIN_BOOKS:
            p = 1 / (1 + np.exp(-L[others].mean(axis=0)))
            out["consensus_excl"][book] = dict(zip(cols, p / p.sum()))
    for j, c in enumerate(cols):
        k = int(np.nanargmax(O[:, j]))
        out["best"][c] = (float(O[k, j]), str(books["bookmaker"].iloc[k]))
    return out


def candidate_legs(snap: pd.DataFrame, model: dict | None, two_way: bool, min_ev: float = MIN_EV) -> list[dict]:
    """Every (outcome, reference) whose best price has EV >= min_ev."""
    ref = references(snap, two_way)
    legs = []
    for outcome, (odds, book) in ref["best"].items():
        if odds > MAX_ODDS:
            continue
        probs = {"pinnacle": ref["pinnacle"], "consensus": ref["consensus_excl"].get(book), "model": model}
        for name, p in probs.items():
            if not p or p.get(outcome) is None or np.isnan(p[outcome]):
                continue
            ev = p[outcome] * odds - 1
            if ev >= min_ev:
                legs.append({"outcome": outcome, "reference": name, "p_true": float(p[outcome]), "odds": odds,
                             "bookmaker": book, "ev": float(ev)})
    return legs


def parlay(legs: list[dict]) -> dict:
    """Independent legs only (caller ensures different matches)."""
    odds = float(np.prod([l["odds"] for l in legs]))
    p = float(np.prod([l["p_true"] for l in legs]))
    return {"n_legs": len(legs), "odds": round(odds, 3), "p_hit": round(p, 5), "ev": round(p * odds - 1, 4)}


def round_robin(legs: list[dict], sizes=(2, 3)) -> list[list[dict]]:
    """Every combination of `sizes` legs from different matches."""
    out = []
    for k in sizes:
        for combo in combinations(legs, k):
            if len({l["match_id"] for l in combo}) == k:
                out.append(list(combo))
    return out


def kelly_fraction(p: float, odds: float, scale: float = 0.25) -> float:
    """Fractional Kelly stake as a share of bankroll (0 if no edge)."""
    b = odds - 1
    f = (p * b - (1 - p)) / b if b > 0 else 0.0
    return max(0.0, f * scale)
