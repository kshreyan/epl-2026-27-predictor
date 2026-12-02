"""Is Pinnacle's price a better market probability than the all-bookmaker
average for NFL/NBA/NCAA football/NCAA basketball?

The domestic-soccer version (sharp_market_test.py) uses football-data.co.uk
history; the US sports have no per-bookmaker history on disk except the
live odds files themselves, which are rewritten on every fetch -- but
every version is in git. This test rebuilds, for each finished 2026/27
game, the last committed per-bookmaker snapshot fetched BEFORE its start.

Design, fixed before running (2026-12-02), one candidate:
- baseline: the live market probability -- every bookmaker's h2h price
  de-vigged with the league's selected method, averaged in logit space
  (predict_team_sport_matches.load_market_odds);
- candidate: Pinnacle's de-vigged price where Pinnacle quoted the game
  in that snapshot, else the same average;
- scored: every finished game with a pre-kickoff snapshot, the four
  leagues pooled (one decision for all four);
- bar: paired-bootstrap 95% CI on the log-loss gain excludes zero AND
  the candidate wins at least 3 of 5 chronological blocks per league
  (most of the league-blocks), the convention this project uses when
  there is less than 3 seasons of data.

Where the Odds API snapshot has no Pinnacle price, Pinnacle's pre-kickoff
price recorded from PropLine is used (added 2026-12-02, before scoring).

Re-run weekly (team_sport_model_refresh.yml): the sample grows through
the season. If adopted, `us_market_source(league)` returns "pinnacle"
and the live predictor uses Pinnacle's price where it has one.

Run: python -m src.evaluation.us_sharp_market_test
"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

LEAGUES = ["nfl", "nba", "ncaaf", "ncaab"]
SHARP = "pinnacle"
OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "us_sharp_market_comparison.csv"
N_BLOCKS = 5


def us_market_source(league_id: str) -> str:
    if league_id not in LEAGUES or not COMPARISON.exists():
        return "average"
    return "pinnacle" if bool(pd.read_csv(COMPARISON).iloc[0]["adopted"]) else "average"


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout


def odds_snapshots(league_id: str) -> pd.DataFrame:
    """Every committed version's real h2h rows (match_id, bookmaker,
    odds, odds_timestamp, kickoff_utc)."""
    rel = f"data/raw/{league_path(league_id, '2026_27_real_odds.csv')}"
    frames = []
    for sha in _git("log", "--format=%H", "--", rel).split():
        try:
            text = _git("show", f"{sha}:{rel}")
        except subprocess.CalledProcessError:
            continue
        df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
        df = df[(df["market_type"] == "h2h") & (df["is_real_data"] == "True") & (df["current_home_odds"] != "") & (df["current_away_odds"] != "")]
        frames.append(df[["match_id", "bookmaker", "current_home_odds", "current_away_odds", "odds_timestamp", "kickoff_utc"]])
    if not frames:
        return pd.DataFrame()
    snaps = pd.concat(frames, ignore_index=True).drop_duplicates()
    snaps["fetched"] = pd.to_datetime(snaps["odds_timestamp"], utc=True, format="ISO8601", errors="coerce")
    snaps["kickoff"] = pd.to_datetime(snaps["kickoff_utc"], utc=True, format="ISO8601", errors="coerce")
    snaps["home_odds"] = pd.to_numeric(snaps["current_home_odds"], errors="coerce")
    snaps["away_odds"] = pd.to_numeric(snaps["current_away_odds"], errors="coerce")
    return snaps[(snaps["fetched"] < snaps["kickoff"]) & (snaps["home_odds"] > 1) & (snaps["away_odds"] > 1)]


def market_pair(rows: pd.DataFrame, devig_fn) -> tuple[float, float | None]:
    """(all-bookmaker average, Pinnacle or None) home probability from one
    snapshot's rows."""
    from src.features.build_market_features import log_odds_average_binary
    fair = [devig_fn((h, a))[0] for h, a in zip(rows["home_odds"], rows["away_odds"])]
    avg = log_odds_average_binary(fair)
    sharp = rows[rows["bookmaker"] == SHARP]
    return avg, (devig_fn((float(sharp["home_odds"].iloc[0]), float(sharp["away_odds"].iloc[0])))[0] if len(sharp) else None)


def league_detail(league_id: str) -> pd.DataFrame:
    from src.features.market_devig import DEVIG_METHODS, select_devig_method
    from src.models.predict_team_sport_matches import load_real_results
    devig_fn = DEVIG_METHODS[select_devig_method(league_id)]
    results = load_real_results(REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_results.csv"))
    snaps = odds_snapshots(league_id)
    rows = []
    for match_id, g in snaps.groupby("match_id"):
        rr = results.get(match_id)
        if rr is None or rr["home_goals"] == rr["away_goals"]:
            continue
        last = g[g["fetched"] == g["fetched"].max()]
        avg, sharp = market_pair(last, devig_fn)
        rows.append({"league_id": league_id, "match_id": match_id, "kickoff": g["kickoff"].iloc[0], "fetched": last["fetched"].iloc[0],
                     "home_won": int(rr["home_goals"] > rr["away_goals"]), "avg_home": avg,
                     "pin_home": sharp if sharp is not None else avg, "has_pinnacle": sharp is not None})
    detail = pd.DataFrame(rows)
    # Added 2026-12-02 (before any of it was scored): where the Odds API
    # snapshot had no Pinnacle price, use Pinnacle's pre-kickoff price
    # recorded from PropLine (collect_propline_odds.py), if any.
    pl_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "propline_market.csv")
    if not detail.empty and pl_path.exists():
        pl = pd.read_csv(pl_path)
        pl = pl[pl["pinnacle_home_prob"].notna()
                & (pd.to_datetime(pl["fetched_at"], utc=True, format="ISO8601") < pd.to_datetime(pl["kickoff_utc"], utc=True, format="ISO8601"))]
        pin = pl.set_index("match_id")["pinnacle_home_prob"]
        fill = ~detail["has_pinnacle"].astype(bool) & detail["match_id"].isin(pin.index)
        if fill.any():
            detail.loc[fill, "pin_home"] = detail.loc[fill, "match_id"].map(pin).astype(float).to_numpy()
            detail.loc[fill, "has_pinnacle"] = True
    return detail


def evaluate() -> dict:
    from src.models.final_stacked_model import paired_bootstrap_significance
    detail = pd.concat([league_detail(lg) for lg in LEAGUES], ignore_index=True).sort_values("kickoff").reset_index(drop=True)
    y = detail["home_won"].to_numpy()
    for tag in ("avg", "pin"):
        p = np.clip(detail[f"{tag}_home"].to_numpy(float), 1e-6, 1 - 1e-6)
        detail[f"{tag}_loss"] = -(y * np.log(p) + (1 - y) * np.log(1 - p))
    blocks = np.empty(len(detail), dtype=object)
    for lg, idx in detail.groupby("league_id").indices.items():
        for k, part in enumerate(np.array_split(np.sort(idx), N_BLOCKS)):
            blocks[part] = f"{lg} block{k + 1}"
    sig = paired_bootstrap_significance(detail["avg_loss"].to_numpy(), detail["pin_loss"].to_numpy(), blocks)
    adopted = bool(sig["ci_low"] > 0 and sig["season_majority"])
    detail.to_csv(OUT / "us_sharp_market_backtest.csv", index=False)
    per = detail.groupby("league_id").agg(games=("match_id", "size"), with_pinnacle=("has_pinnacle", "sum"),
                                          average=("avg_loss", "mean"), pinnacle=("pin_loss", "mean"))
    pd.DataFrame([{"n_games": len(detail), "n_with_pinnacle": int(detail["has_pinnacle"].sum()),
                   "average_log_loss": detail["avg_loss"].mean(), "pinnacle_log_loss": detail["pin_loss"].mean(),
                   "ci_low": sig["ci_low"], "ci_high": sig["ci_high"], "blocks_won": sig["season_wins"], "n_blocks": sig["n_seasons"],
                   "adopted": adopted, "generated_at": now_utc_iso()}]).to_csv(COMPARISON, index=False)
    lines = ["# Sharp-bookmaker market test -- US sports", "",
             "Every finished 2026/27 game with a pre-kickoff odds snapshot in git history: the live all-bookmaker average "
             "vs Pinnacle's price where Pinnacle quoted it (else the same average). Design fixed before running; see "
             "src/evaluation/us_sharp_market_test.py. Log loss, lower is better.", "",
             "| League | Games | With Pinnacle | Average | Pinnacle-where-quoted |", "|---|---|---|---|---|"]
    for lg, r in per.iterrows():
        lines.append(f"| {lg} | {int(r.games)} | {int(r.with_pinnacle)} | {r.average:.4f} | {r.pinnacle:.4f} |")
    lines += ["", f"All: CI on the gain [{sig['ci_low']:+.4f}, {sig['ci_high']:+.4f}], better in {sig['season_wins']}/{sig['n_seasons']} "
              f"league-blocks. **{'Adopted' if adopted else 'Not adopted'}**."]
    (REPO_ROOT / "reports" / "us_sharp_market_report.md").write_text("\n".join(lines) + "\n")
    return {"adopted": adopted, "sig": sig, "per": per, "n": len(detail)}


if __name__ == "__main__":
    r = evaluate()
    print(r["per"].round(4).to_string())
    s = r["sig"]
    print(f"n={r['n']} CI [{s['ci_low']:+.4f}, {s['ci_high']:+.4f}] blocks {s['season_wins']}/{s['n_seasons']} adopted={r['adopted']}")
