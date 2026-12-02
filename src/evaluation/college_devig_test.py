"""Which bookmaker-margin (de-vig) method should NCAA basketball and NCAA
football use? Design fixed before running (2026-12-02).

NFL and NBA picked the power method by lowest closing-line log loss
(backtest_market_devig.py / backtest_nba_market.py); the college leagues
were never tested and use the default proportional ("multiplicative")
method.

- candidate: power (the method that won both NFL and NBA); baseline:
  multiplicative;
- data: NCAA basketball -- ESPN closing moneylines, 2025-26
  (ncaab_historical_closing_odds.csv); NCAA football -- The Odds API's
  pre-match bookmaker-average prices, 2023-2025
  (ncaaf_historical_odds_api.csv);
- score: log loss of the de-vigged home-win probability (ties excluded);
- bar: paired-bootstrap 95% CI on the gain excludes zero AND the candidate
  wins most groups (seasons; 5 chronological blocks when there is one).

Writes {league}_devig_method_comparison.csv with an `adopted` column;
market_devig.select_devig_method uses the candidate only if adopted.

Run: python -m src.evaluation.college_devig_test
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.backtest_market_devig import american_to_decimal  # noqa: E402
from src.features.market_devig import DEVIG_METHODS  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

OUT = REPO_ROOT / "data" / "outputs"
CANDIDATE, BASELINE = "power", "multiplicative"


def ncaab_rows() -> pd.DataFrame:
    c = pd.read_csv(REPO_ROOT / "data" / "raw" / "ncaab_historical_closing_odds.csv")
    h = pd.read_csv(REPO_ROOT / "data" / "raw" / "ncaab_historical_matches.csv")
    d = c.merge(h[["match_id", "season", "date", "home_score", "away_score"]], on="match_id").dropna(
        subset=["home_moneyline_close", "away_moneyline_close"])
    d["home_dec"] = d["home_moneyline_close"].map(american_to_decimal)
    d["away_dec"] = d["away_moneyline_close"].map(american_to_decimal)
    return d


def ncaaf_rows() -> pd.DataFrame:
    o = pd.read_csv(REPO_ROOT / "data" / "raw" / "ncaaf_historical_odds_api.csv").dropna(subset=["home_odds", "away_odds"])
    h = pd.read_csv(REPO_ROOT / "data" / "raw" / "ncaaf_historical_matches.csv")
    d = o.drop(columns=["season", "date"]).merge(h[["match_id", "season", "date", "home_score", "away_score"]], on="match_id")
    return d.rename(columns={"home_odds": "home_dec", "away_odds": "away_dec"})


def evaluate(league_id: str) -> dict:
    from src.models.final_stacked_model import paired_bootstrap_significance
    d = (ncaab_rows() if league_id == "ncaab" else ncaaf_rows())
    d = d[(d["home_score"] != d["away_score"]) & (d["home_dec"] > 1) & (d["away_dec"] > 1)].sort_values("date").reset_index(drop=True)
    y = (d["home_score"] > d["away_score"]).to_numpy(float)
    loss = {}
    for m in (BASELINE, CANDIDATE):
        p = np.array([DEVIG_METHODS[m]((h, a))[0] for h, a in zip(d["home_dec"], d["away_dec"])])
        p = np.clip(p, 1e-6, 1 - 1e-6)
        loss[m] = -(y * np.log(p) + (1 - y) * np.log(1 - p))
    seasons = d["season"].astype(str).to_numpy()
    if len(set(seasons)) < 3:
        groups = np.empty(len(d), dtype=object)
        for k, part in enumerate(np.array_split(np.arange(len(d)), 5)):
            groups[part] = f"block{k + 1}"
    else:
        groups = seasons
    sig = paired_bootstrap_significance(loss[BASELINE], loss[CANDIDATE], groups)
    adopted = bool(sig["ci_low"] > 0 and sig["season_majority"])
    rows = [{"method": m, "log_loss": float(loss[m].mean()), "n_matches": len(d),
             "adopted": (m == CANDIDATE and adopted) or (m == BASELINE and not adopted)} for m in (BASELINE, CANDIDATE)]
    pd.DataFrame(rows).assign(ci_low=sig["ci_low"], ci_high=sig["ci_high"], groups_won=sig["season_wins"], n_groups=sig["n_seasons"],
                              generated_at=now_utc_iso()).to_csv(OUT / f"{league_id}_devig_method_comparison.csv", index=False)
    return {"league_id": league_id, "n": len(d), "baseline": loss[BASELINE].mean(), "candidate": loss[CANDIDATE].mean(),
            "ci_low": sig["ci_low"], "ci_high": sig["ci_high"], "won": sig["season_wins"], "groups": sig["n_seasons"], "adopted": adopted}


if __name__ == "__main__":
    for lg in ("ncaab", "ncaaf"):
        r = evaluate(lg)
        print(f"{lg}: n={r['n']} multiplicative {r['baseline']:.5f} power {r['candidate']:.5f} CI [{r['ci_low']:+.5f}, {r['ci_high']:+.5f}] "
              f"groups {r['won']}/{r['groups']} -> power adopted={r['adopted']}")
