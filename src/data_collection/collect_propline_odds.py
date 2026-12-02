"""Moneyline prices from PropLine (api.prop-line.com; PROPLINE_API_KEY secret /
.env) for NBA, NCAA football and NCAA basketball -- a second market source.

Why: The Odds API prices only some college games (often under half of the
next two days' NCAA basketball slate), so many published predictions are
model-only. PropLine also carries prediction exchanges (Kalshi,
Polymarket, Novig) and more sportsbooks, and prices most of the slate.

Free plan: 1,000 requests/day, current prices only (history and closing
lines are paid), so this keeps its own record: for each game, the LAST
snapshot taken before kickoff (de-vigged per bookmaker, averaged in logit
space -- the same treatment as the live Odds API market). One request per
league per run.

Events are matched to this project's fixtures by kickoff (within 36 h)
and team names (normalized; compared with and without the mascot); an
event without one unambiguous match is skipped, never guessed.

Whether these prices are used is decided by src/evaluation/propline_test.py
on finished games.

Writes data/raw/{league}_propline_market.csv.
Run: python -m src.data_collection.collect_propline_odds --league ncaab
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.features.build_market_features import log_odds_average_binary  # noqa: E402
from src.leagues import league_path  # noqa: E402

try:
    from dotenv import load_dotenv
    load_dotenv(REPO_ROOT / ".env")
except ImportError:
    pass

BASE = "https://api.prop-line.com/v1"
SPORT = {"nba": "basketball_nba", "ncaab": "basketball_ncaab", "ncaaf": "football_ncaaf"}
COLUMNS = ["match_id", "kickoff_utc", "fetched_at", "n_books", "books", "home_prob", "pinnacle_home_prob"]
MIN_NAME_SCORE = 0.75
MAX_KICKOFF_GAP = pd.Timedelta(hours=36)


def american_to_decimal(price: float) -> float:
    return 1 + (price / 100 if price > 0 else 100 / -price)


ALIASES = {  # PropLine short names -> the start of this project's (ESPN) names
    "umass": "massachusetts", "usc upstate": "south carolina upstate", "iu indy": "iu indianapolis",
    "tennessee martin": "ut martin", "louisiana monroe": "ul monroe", "nicholls state": "nicholls",
    "uconn": "uconn", "ole miss": "ole miss", "miami fl": "miami", "miami oh": "miami oh",
}


def _norm(name: str) -> str:
    s = name.lower().replace("&", " and ").replace("-", " ")
    s = re.sub(r"\bst\.?(?=\s|$)", "state", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return ALIASES.get(s, s)


def name_score(theirs: str, ours: str) -> float:
    """Similarity of a PropLine team name to one of ours, allowing for our
    name carrying a mascot (e.g. "Army" vs "Army Black Knights")."""
    t, o = _norm(theirs), _norm(ours)
    words = o.split()
    candidates = [o] + [" ".join(words[:k]) for k in range(1, len(words))]
    return max(difflib.SequenceMatcher(None, t, c).ratio() for c in candidates)


def match_event(event: dict, fixtures: pd.DataFrame) -> tuple[str, bool] | None:
    """(match_id, swapped): swapped is True when PropLine lists the game the
    other way round (neutral sites), so its home probability must be flipped."""
    t = pd.Timestamp(event["commence_time"])
    near = fixtures[(fixtures["kickoff"] - t).abs() <= MAX_KICKOFF_GAP]
    if near.empty:
        return None
    eh, ea = event["home_team"], event["away_team"]
    cands = []
    for mid, h, a in zip(near["match_id"], near["home_team"], near["away_team"]):
        cands.append((min(name_score(eh, h), name_score(ea, a)), mid, False))
        cands.append((min(name_score(eh, a), name_score(ea, h)), mid, True))
    cands.sort(key=lambda c: -c[0])
    best = cands[0]
    runner_up = next((c[0] for c in cands[1:] if c[1] != best[1]), 0.0)
    if best[0] < MIN_NAME_SCORE or runner_up >= best[0] - 0.05:
        return None
    return best[1], best[2]


def consensus_home_prob(event: dict) -> tuple[float, list[str], float | None] | None:
    """Logit-average of each bookmaker's de-vigged home probability, the
    books used, and Pinnacle's own de-vigged probability (None if it has
    no price) -- kept for the sharp-bookmaker test."""
    from src.features.market_devig import DEVIG_METHODS
    devig = DEVIG_METHODS["multiplicative"] if "multiplicative" in DEVIG_METHODS else next(iter(DEVIG_METHODS.values()))
    probs, books = [], []
    for b in event.get("bookmakers", []):
        for m in b.get("markets", []):
            if m.get("key") != "h2h" or m.get("period") or len(m.get("outcomes", [])) != 2:
                continue
            o = m["outcomes"]
            if any(x.get("price") in (None, 0) for x in o):
                continue
            # PropLine lists outcomes by name; the home side is the one whose
            # name is closer to the event's home team.
            home_first = name_score(event["home_team"], o[0]["name"]) >= name_score(event["home_team"], o[1]["name"])
            h, a = (o[0], o[1]) if home_first else (o[1], o[0])
            dh, da = american_to_decimal(float(h["price"])), american_to_decimal(float(a["price"]))
            if dh <= 1 or da <= 1:
                continue
            probs.append(devig((dh, da))[0])
            books.append(b["key"])
    if not probs:
        return None
    pinnacle = probs[books.index("pinnacle")] if "pinnacle" in books else None
    return log_odds_average_binary(probs), books, pinnacle


def main(league_id: str) -> None:
    out_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "propline_market.csv")
    fixtures = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_fixtures.csv"))
    fixtures["kickoff"] = pd.to_datetime(fixtures["kickoff_utc"], utc=True, format="ISO8601")
    resp = requests.get(f"{BASE}/sports/{SPORT[league_id]}/odds", params={"markets": "h2h"},
                        headers={"X-API-Key": os.environ["PROPLINE_API_KEY"]}, timeout=60)
    resp.raise_for_status()
    events = resp.json()
    now = pd.Timestamp.now(tz="UTC")
    rows, unmatched = [], 0
    for event in events:
        if pd.Timestamp(event["commence_time"]) <= now or event.get("live"):
            continue  # only pre-kickoff prices are kept
        matched = match_event(event, fixtures)
        cp = consensus_home_prob(event)
        if matched is None:
            unmatched += 1
            continue
        if cp is None:
            continue
        match_id, swapped = matched
        if swapped:
            cp = (1 - cp[0], cp[1], None if cp[2] is None else 1 - cp[2])
        kickoff = fixtures.loc[fixtures["match_id"] == match_id, "kickoff_utc"].iloc[0]
        rows.append({"match_id": match_id, "kickoff_utc": kickoff, "fetched_at": now.isoformat(timespec="seconds"),
                     "n_books": len(cp[1]), "books": ";".join(sorted(cp[1])), "home_prob": round(cp[0], 5),
                     "pinnacle_home_prob": None if cp[2] is None else round(cp[2], 5)})
    existing = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame(columns=COLUMNS)
    new = pd.DataFrame(rows, columns=COLUMNS)
    # The newest pre-kickoff snapshot replaces an older one for the same game.
    combined = pd.concat([existing[~existing["match_id"].isin(new["match_id"])], new], ignore_index=True).sort_values("kickoff_utc")
    combined.to_csv(out_path, index=False)
    remaining = resp.headers.get("x-daily-remaining", "?")
    print(f"{league_id}: {len(new)} games priced ({unmatched} PropLine events not matched to a fixture); "
          f"{len(combined)} games on file; {remaining} PropLine requests left today")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=sorted(SPORT))
    main(parser.parse_args().league)
