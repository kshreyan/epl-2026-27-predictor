"""Is Pinnacle's price a better market probability than the all-bookmaker
average? (domestic soccer)

Why: the market probability fed to every blend is an equal-weight
log-odds average of every bookmaker The Odds API returns (~40, many of
them recreational books with wide, slow-moving prices). Pinnacle is
widely regarded as the sharpest bookmaker (high limits, low margin,
prices moved by professional money), so its price alone may be more
accurate than an average that dilutes it.

Design, fixed before running (2026-12-02) -- ONE candidate, one test:
- data: football-data.co.uk's pre-match prices for every 2019/20-2025/26
  match in the five domestic leagues. Its "Avg" columns (the current
  backtest's market) and Pinnacle's "PS" columns are captured at the
  same time, so the comparison is like-for-like.
- candidate: Pinnacle's de-vigged price (proportional overround
  removal, the same as the average); a match without Pinnacle prices
  falls back to the average.
- baseline: the all-bookmaker average, as now.
- score: log loss of the market probability alone (no model).
- bar, the same as every change in this project: paired-bootstrap 95%
  CI on the log-loss gain excludes zero AND Pinnacle wins a majority of
  the league-seasons tested.

Only domestic soccer can be tested: the Champions League and US-sport
historical odds in this repo are a single source (ESPN) or a pre-averaged
consensus with no per-bookmaker breakdown. Live markets for those
leagues keep the all-bookmaker average.

If adopted, `adopted_market_source()` returns "pinnacle" and the domestic
historical market odds (market_blend_model.load_historical_market_odds)
switch to Pinnacle. The live market probability would also need switching
-- not wired, because the first run (2026-12-02) did not adopt it:
12,458 matches, average 0.9729 vs Pinnacle 0.9727 log loss, CI
[-0.0000, +0.0005], Pinnacle better in 24/35 league-seasons.

Run: python -m src.evaluation.sharp_market_test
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

DOMESTIC = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1"]
OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "sharp_market_comparison.csv"
SHARP_BOOKMAKER = "pinnacle"  # The Odds API bookmaker key
APPLIES_TO = set(DOMESTIC)


def adopted_market_source(league_id: str | None = None) -> str:
    """"pinnacle" if the test adopted it (and the league is one it was
    tested on), else "average"."""
    if league_id is not None and league_id not in APPLIES_TO:
        return "average"
    if not COMPARISON.exists():
        return "average"
    return "pinnacle" if bool(pd.read_csv(COMPARISON).iloc[0]["adopted"]) else "average"


def _league_detail(league_id: str) -> pd.DataFrame:
    from src.models.market_blend_model import load_historical_market_odds
    bt = pd.read_csv(OUT / league_path(league_id, "backtest_match_results.csv"))
    bt["key"] = bt["date"] + "_" + bt["home_team"] + "_" + bt["away_team"]
    seasons = sorted(bt["season"].unique())
    avg = load_historical_market_odds(seasons, league_id, source="average")
    pin = load_historical_market_odds(seasons, league_id, source="pinnacle")
    cols = ["key", "market_home_win", "market_draw", "market_away_win"]
    m = (bt[["key", "season", "date", "home_team", "away_team", "actual_result"]]
         .merge(avg[cols], on="key").merge(pin[cols + ["market_source"]], on="key", suffixes=("_avg", "_pin")))
    y = m["actual_result"].map({"home_win": 0, "draw": 1, "away_win": 2}).to_numpy()
    for tag in ("avg", "pin"):
        p = m[[f"market_home_win_{tag}", f"market_draw_{tag}", f"market_away_win_{tag}"]].to_numpy(float)
        m[f"{tag}_loss"] = -np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1))
    m.insert(0, "league_id", league_id)
    return m


def evaluate() -> dict:
    from src.models.final_stacked_model import paired_bootstrap_significance
    detail = pd.concat([_league_detail(lg) for lg in DOMESTIC], ignore_index=True)
    groups = (detail["league_id"] + " " + detail["season"].astype(str)).to_numpy()
    sig = paired_bootstrap_significance(detail["avg_loss"].to_numpy(), detail["pin_loss"].to_numpy(), groups)
    adopted = bool(sig["ci_low"] > 0 and sig["season_majority"])
    pinnacle_share = float((detail["market_source"] == "pinnacle").mean())
    detail.to_csv(OUT / "sharp_market_backtest.csv", index=False)
    pd.DataFrame([{"n_matches": len(detail), "pinnacle_coverage": pinnacle_share,
                   "average_log_loss": detail["avg_loss"].mean(), "pinnacle_log_loss": detail["pin_loss"].mean(),
                   "ci_low": sig["ci_low"], "ci_high": sig["ci_high"], "league_seasons_won": sig["season_wins"],
                   "n_league_seasons": sig["n_seasons"], "adopted": adopted, "generated_at": now_utc_iso()}]).to_csv(COMPARISON, index=False)
    per = detail.groupby("league_id")[["avg_loss", "pin_loss"]].mean()
    lines = ["# Sharp-bookmaker market test", "",
             "Market probability alone, every 2019/20-2025/26 domestic match: the all-bookmaker average (current) vs "
             "Pinnacle's price (falls back to the average when missing), both de-vigged, captured at the same time by "
             "football-data.co.uk. Design fixed before running; see src/evaluation/sharp_market_test.py. Log loss, lower is better.", "",
             "| League | Matches | Average | Pinnacle |", "|---|---|---|---|"]
    for lg, r in per.iterrows():
        lines.append(f"| {lg} | {int((detail.league_id == lg).sum())} | {r.avg_loss:.4f} | {r.pin_loss:.4f} |")
    lines += ["", f"All: average {detail.avg_loss.mean():.4f}, Pinnacle {detail.pin_loss.mean():.4f} (Pinnacle price on "
              f"{pinnacle_share:.1%} of matches); paired-bootstrap 95% CI on Pinnacle's gain [{sig['ci_low']:+.4f}, "
              f"{sig['ci_high']:+.4f}], Pinnacle better in {sig['season_wins']}/{sig['n_seasons']} league-seasons.", "",
              ("**Adopted**: domestic market probabilities use Pinnacle's price when it has one." if adopted else
               "**Not adopted**: the all-bookmaker average stays.")]
    (REPO_ROOT / "reports" / "sharp_market_report.md").write_text("\n".join(lines) + "\n")
    return {"adopted": adopted, "sig": sig, "per_league": per, "n": len(detail), "coverage": pinnacle_share}


if __name__ == "__main__":
    r = evaluate()
    print(r["per_league"].round(4).to_string())
    s = r["sig"]
    print(f"n={r['n']} Pinnacle coverage {r['coverage']:.1%}  CI [{s['ci_low']:+.4f}, {s['ci_high']:+.4f}]  "
          f"league-seasons won {s['season_wins']}/{s['n_seasons']}  adopted={r['adopted']}")
