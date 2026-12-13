"""Model+market blend backtest on The Odds API's historical pre-match odds
(src/data_collection/collect_historical_odds_api.py), for leagues whose
earlier market history was too thin to validate a blend: the UEFA
Champions League (54 matches from one ESPN season -> 863 since 2020-21)
and NCAA Football (22 games -> 1,708 over 2023-2025).

Pairs each real game's walk-forward model probability (the league's own
{league}_backtest_match_results.csv, primary model only) with the
de-vigged bookmaker-median pre-match price, then:
- scores model-only vs the 50/50 blend with the same paired-bootstrap +
  season-majority bar every other blend in this project clears, writing
  {league}_market_blend_comparison.csv (the predictor's blend gate);
- writes the per-game {league}_market_blend_backtest.csv that
  src/models/blend_weight.py cross-validates a market weight on.

Run: python -m src.evaluation.backtest_historical_odds_blend --league ucl
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.features.build_market_features import log_odds_average, log_odds_average_binary, remove_overround  # noqa: E402
from src.features.market_devig import DEVIG_METHODS, select_devig_method  # noqa: E402
from src.leagues import league_path, load_league_config  # noqa: E402
from src.models.final_stacked_model import paired_bootstrap_significance  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

OUT = REPO_ROOT / "data" / "outputs"
SOURCE = "The Odds API historical endpoint (bookmaker median, pre-match snapshot)"


def _merged(league_id: str) -> pd.DataFrame:
    model = pd.read_csv(OUT / league_path(league_id, "backtest_match_results.csv"))
    odds = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_odds_api.csv"))
    model = model.drop(columns=[c for c in ("season",) if c in model.columns and league_id not in ("ucl", "uel", "uecl")])
    keys = ["date", "home_team", "away_team"]
    model = model.drop_duplicates(subset=keys, keep=False)
    merged = odds.merge(model, on=keys, how="inner", suffixes=("", "_model"))
    print(f"{league_id}: {len(merged)}/{len(odds)} odds rows matched a walk-forward backtest game")
    return merged


def run_continental(league_id: str) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """UCL: Dixon-Coles or Elo, whichever is selected (unchanged). UEL/UECL
    (added 2026-12-10): the selected model's primary_* columns."""
    from src.models.predict_continental_cup_matches import select_primary_model
    df = _merged(league_id).dropna(subset=["draw_odds"])
    if "primary_home_win" in df.columns:  # every UEFA backtest since 2026-12-10
        prefix = "primary"
    else:
        prefix = "dc" if select_primary_model(league_id).startswith("Dixon-Coles") else "elo"
    market = np.array([remove_overround((h, d, a)) for h, d, a in zip(df["home_odds"], df["draw_odds"], df["away_odds"])])
    df["market_home_win"], df["market_draw"], df["market_away_win"] = market[:, 0], market[:, 1], market[:, 2]
    model = df[[f"{prefix}_home_win", f"{prefix}_draw", f"{prefix}_away_win"]].to_numpy(float)
    y = df["actual_result"].map({"home_win": 0, "draw": 1, "away_win": 2}).to_numpy()
    blend = np.array([log_odds_average([tuple(m), tuple(k)]) for m, k in zip(model, market)])
    idx = np.arange(len(y))
    model_loss = -np.log(np.clip(model[idx, y], 1e-12, 1))
    blend_loss = -np.log(np.clip(blend[idx, y], 1e-12, 1))
    # blend_weight.py reads dc_* for UCL via PRIMARY_MODEL_COLUMNS and
    # primary_* for UEL/UECL; keep every model column it might need.
    cols = ["season", "date", "home_team", "away_team", "actual_result", "dc_home_win", "dc_draw", "dc_away_win",
            "elo_home_win", "elo_draw", "elo_away_win"]
    if prefix == "primary":
        cols += ["primary_home_win", "primary_draw", "primary_away_win"]
    detail = df[cols + ["market_home_win", "market_draw", "market_away_win"]]
    return detail, model_loss, blend_loss


def run_ncaaf() -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    from src.evaluation.team_rating_test import primary_prefix
    col = f"{primary_prefix('ncaaf')}home_win"  # the live moneyline model
    devig = DEVIG_METHODS[select_devig_method("ncaaf")]
    df = _merged("ncaaf")
    df = df[(df["actual_result"] != "draw") & df[col].notna()]
    market_home = np.array([devig((h, a))[0] for h, a in zip(df["home_odds"], df["away_odds"])])
    model_home = df[col].to_numpy(float)
    home_won = (df["actual_result"] == "home_win").to_numpy()
    blend_home = np.array([log_odds_average_binary([m, k]) for m, k in zip(model_home, market_home)])
    p = lambda q: np.clip(np.where(home_won, q, 1 - q), 1e-12, 1)  # noqa: E731
    detail = pd.DataFrame({"season": df["season"].to_numpy(), "date": df["date"].to_numpy(), "model_home_win": model_home,
                           "market_home_win": market_home, "home_won": home_won})
    return detail, -np.log(p(model_home)), -np.log(p(blend_home))


def main(league_id: str) -> None:
    detail, model_loss, blend_loss = run_continental(league_id) if league_id in ("ucl", "uel", "uecl") else run_ncaaf()
    sig = paired_bootstrap_significance(model_loss, blend_loss, detail["season"].astype(str).to_numpy())
    significant = bool(sig["ensemble_significant"])
    detail.to_csv(OUT / league_path(league_id, "market_blend_backtest.csv"), index=False)
    pd.DataFrame([{
        "league_id": league_id, "source": SOURCE, "n_matches": len(detail),
        "model_log_loss": round(float(model_loss.mean()), 5), "blend_log_loss": round(float(blend_loss.mean()), 5),
        "ci_low": round(sig["ci_low"], 5), "ci_high": round(sig["ci_high"], 5),
        "season_wins": sig["season_wins"], "n_seasons": sig["n_seasons"], "blend_significant": significant,
        "generated_at": now_utc_iso(),
    }]).to_csv(OUT / league_path(league_id, "market_blend_comparison.csv"), index=False)
    report = REPO_ROOT / "reports" / f"{league_id}_market_blend_report.md"
    report.write_text(
        f"# {load_league_config(league_id).display_name} Model+Market Blend Report\n\n"
        f"Real backtest on {len(detail)} real historical games with pre-match odds from {SOURCE} "
        f"(see src/data_collection/collect_historical_odds_api.py), each paired with the walk-forward model "
        f"probability from {league_id}_backtest_match_results.csv.\n\n"
        f"- Model-only mean log loss: {model_loss.mean():.5f}\n"
        f"- 50/50 blend mean log loss: {blend_loss.mean():.5f}\n"
        f"- Bootstrap 95% CI on the edge (positive favors the blend): [{sig['ci_low']:+.5f}, {sig['ci_high']:+.5f}]\n"
        f"- Seasons won by the blend: {sig['season_wins']}/{sig['n_seasons']}\n\n"
        + ("The blend's edge is statistically significant -- blending real market odds in for fixtures with real "
           "current market data. The market's share is cross-validated separately (reports/market_blend_weights_report.md).\n"
           if significant else
           "**No significant edge found** -- model-only predictions remain primary.\n")
    )
    print(f"{league_id}: model {model_loss.mean():.5f} vs blend {blend_loss.mean():.5f}, CI [{sig['ci_low']:+.5f}, "
          f"{sig['ci_high']:+.5f}], {sig['season_wins']}/{sig['n_seasons']} seasons -> blend significant: {significant}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, choices=["ucl", "uel", "uecl", "ncaaf"], dest="league_id")
    main(parser.parse_args().league_id)
