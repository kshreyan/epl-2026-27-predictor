"""Should PropLine prices be published as the market for games The Odds API
does not price? Prospective test, design fixed before any data existed
(2026-12-02) -- PropLine's free plan has no price history, so the
evidence is this project's own pre-kickoff snapshots
(collect_propline_odds.py), accumulating from 2026-12-02.

- games: finished NBA / NCAA football / NCAA basketball games with a
  PropLine snapshot taken before kickoff whose PUBLISHED prediction was
  model-only (no Odds API market when it froze);
- baseline: that published model-only home-win probability;
- candidate: PropLine's de-vigged bookmaker-average probability;
- score: log loss (ties excluded);
- bar: at least MIN_GAMES games, paired-bootstrap 95% CI on the gain
  excludes zero AND PropLine wins most of the league-blocks (each league's
  games split into 5 chronological blocks). One decision for all three.

Re-run weekly; if adopted, src/models/predict_team_sport_matches.py uses
PropLine's price as the market where The Odds API has none.

A check of agreement where both sources price a game is also reported
(on 2026-12-02: 44 NCAA basketball games, mean absolute difference 0.004).

Run: python -m src.evaluation.propline_test
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

LEAGUES = ["nba", "ncaab", "ncaaf"]
OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "propline_comparison.csv"
MIN_GAMES = 200
N_BLOCKS = 5


def propline_adopted() -> bool:
    return COMPARISON.exists() and bool(pd.read_csv(COMPARISON).iloc[0]["adopted"])


def league_rows(league_id: str) -> pd.DataFrame:
    mkt_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "propline_market.csv")
    pred_path = OUT / league_path(league_id, "2026_27_match_predictions.csv")
    if not mkt_path.exists() or not pred_path.exists():
        return pd.DataFrame()
    mkt = pd.read_csv(mkt_path)
    pred = pd.read_csv(pred_path, low_memory=False)
    pred = pred[(pred["status"] == "completed") & (pred["prediction_source"] != "after_kickoff")]
    j = mkt.merge(pred[["match_id", "actual_result", "market_available", "home_win_prob_model_only", "home_win_prob_market_integrated"]],
                  on="match_id")
    j = j[(pd.to_datetime(j["fetched_at"], utc=True, format="ISO8601") < pd.to_datetime(j["kickoff_utc"], utc=True, format="ISO8601"))
          & j["actual_result"].isin(["home_win", "away_win"])]
    return j.assign(league_id=league_id)


def evaluate() -> dict:
    from src.models.final_stacked_model import paired_bootstrap_significance
    frames = [f for f in (league_rows(lg) for lg in LEAGUES) if not f.empty]
    allg = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    result = {"n_games": 0, "n_overlap": 0, "mean_abs_diff_overlap": np.nan, "model_log_loss": np.nan, "propline_log_loss": np.nan,
              "ci_low": np.nan, "ci_high": np.nan, "blocks_won": 0, "n_blocks": 0, "adopted": False, "generated_at": now_utc_iso()}
    if allg.empty:
        pd.DataFrame([result]).to_csv(COMPARISON, index=False)
        return result
    overlap = allg[allg["market_available"].astype(bool) & allg["home_win_prob_market_integrated"].notna()]
    result["n_overlap"] = len(overlap)
    if len(overlap):
        result["mean_abs_diff_overlap"] = float((overlap["home_prob"] - overlap["home_win_prob_market_integrated"].astype(float)).abs().mean())
    t = allg[~allg["market_available"].astype(bool)].sort_values("kickoff_utc").reset_index(drop=True)
    result["n_games"] = len(t)
    if len(t):
        y = (t["actual_result"] == "home_win").to_numpy(float)
        lossf = lambda p: -(y * np.log(np.clip(p, 1e-6, 1 - 1e-6)) + (1 - y) * np.log(np.clip(1 - p, 1e-6, 1)))  # noqa: E731
        base, cand = lossf(t["home_win_prob_model_only"].to_numpy(float)), lossf(t["home_prob"].to_numpy(float))
        result["model_log_loss"], result["propline_log_loss"] = float(base.mean()), float(cand.mean())
        if len(t) >= MIN_GAMES:
            blocks = np.empty(len(t), dtype=object)
            for lg, idx in t.groupby("league_id").indices.items():
                for k, part in enumerate(np.array_split(np.sort(idx), N_BLOCKS)):
                    blocks[part] = f"{lg} block{k + 1}"
            sig = paired_bootstrap_significance(base, cand, blocks)
            result.update(ci_low=sig["ci_low"], ci_high=sig["ci_high"], blocks_won=sig["season_wins"], n_blocks=sig["n_seasons"],
                          adopted=bool(sig["ci_low"] > 0 and sig["season_majority"]))
    pd.DataFrame([result]).to_csv(COMPARISON, index=False)
    t.to_csv(OUT / "propline_backtest.csv", index=False)
    return result


if __name__ == "__main__":
    r = evaluate()
    print(f"PropLine-only games scored: {r['n_games']} (need {MIN_GAMES}); model {r['model_log_loss']:.4f} vs PropLine "
          f"{r['propline_log_loss']:.4f}; CI [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}]; blocks {r['blocks_won']}/{r['n_blocks']}; "
          f"adopted={r['adopted']} | overlap with Odds API: {r['n_overlap']} games, mean abs diff {r['mean_abs_diff_overlap']:.4f}")
