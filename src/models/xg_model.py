"""Expected-goals (xG) team ratings and match probabilities, and the
walk-forward test that decides whether they improve the domestic
model-only prediction.

Data: PitchAPI shot-level xG (src/data_collection/collect_pitchapi_xg.py),
2021/22 onward (PitchAPI Pro).

Ratings (all choices fixed before testing, none tuned on the test):
- each team's attack = exponentially weighted xG for, defence = xG
  against, per match, relative to the league average (90-day half-life);
- shrunk toward the league average as if every team had also played
  SHRINK_MATCHES average matches, so early-season ratings stay sane;
- expected goals for a fixture: league home/away xG average x home attack
  x away defence (and the mirror), then an independent Poisson score grid.

Candidate: an untuned 50/50 log-odds pool of the existing Dixon-Coles
probability and the xG probability. Promotion bar, the same one every
model change in this project clears: paired-bootstrap 95% CI on the
log-loss gain excludes zero AND the candidate wins a majority of the
league-seasons tested.

Test history: first run 2026-12-01 on the free plan (2025/26 only, 1,425
matches): not adopted, CI [-0.0046, +0.0091], 3/5 leagues. Re-run the
same day after the Pro upgrade with the design fixed BEFORE collecting
the data: 2021/22 warm-up only, every 2022/23-2025/26 match scored,
model and pool unchanged, majority counted over the 20 league-seasons.

UEFA Champions League (tested separately, design fixed before running,
2026-12-01): the same model and settings rated on UCL matches ONLY, the
same untuned 50/50 pool with UCL's own Dixon-Coles, every 2022/23-2025/26
league-phase match scored (2021/22 warm-up), bar = CI excludes zero AND
the pool wins at least 3 of the 4 seasons. Only this one variant is
tested. Written to ucl_xg_model_comparison.csv; the UCL predictor reads
xg_adopted("ucl").

Europa League / Conference League (design fixed 2026-12-10, BEFORE any
UEL/UECL xG was collected): the same model, settings and untuned 50/50
pool, but pooled with each competition's own SELECTED backtest model
(the primary_* columns backtest_continental_cup.py writes), and the xG
ratings built from all three UEFA club competitions' xG together (the
same pooled-history idea as the pooled Dixon-Coles -- a UECL club's
UEL/UCL matches count). Same bar as UCL. Written to
{league}_xg_model_comparison.csv; the predictor reads xg_adopted(league).

Run: python -m src.models.xg_model                 (domestic leagues)
     python -m src.models.xg_model --league ucl    (or uel / uecl; --ucl still works)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import poisson

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.features.build_market_features import log_odds_average  # noqa: E402
from src.leagues import league_path  # noqa: E402
from src.models.final_stacked_model import paired_bootstrap_significance  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

HALF_LIFE_DAYS = 90.0
SHRINK_MATCHES = 4.0
MAX_GOALS = 10
TEST_FROM = "2022-07-01"  # 2021/22 only builds ratings; every 2022/23-2025/26 match is scored
DOMESTIC = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1"]
OUT = REPO_ROOT / "data" / "outputs"


POOLED_XG_LEAGUES = {"uel": ("ucl", "uel", "uecl"), "uecl": ("ucl", "uel", "uecl")}


def load_xg(league_id: str) -> pd.DataFrame:
    """This competition's PitchAPI xG -- for UEL/UECL, all three UEFA
    club competitions' xG together (see module docstring)."""
    frames = []
    for lid in POOLED_XG_LEAGUES.get(league_id, (league_id,)):
        path = REPO_ROOT / "data" / "raw" / league_path(lid, "xg_pitchapi.csv")
        if path.exists():
            frames.append(pd.read_csv(path, parse_dates=["date"]))
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["pitch_match_id"])
    return df.dropna(subset=["home_xg", "away_xg"]).sort_values("date").reset_index(drop=True)


def team_ratings(xg: pd.DataFrame, as_of: pd.Timestamp) -> dict:
    """{"teams": {team: (attack, defence)}, "home_avg", "away_avg"} from
    matches strictly before `as_of`."""
    past = xg[xg["date"] < as_of]
    if past.empty:
        return {"teams": {}, "home_avg": 1.45, "away_avg": 1.2}
    w = 0.5 ** ((as_of - past["date"]).dt.days / HALF_LIFE_DAYS)
    home_avg = max(float(np.average(past["home_xg"], weights=w)), 0.05)  # floor: guards a degenerate (all-zero) sample
    away_avg = max(float(np.average(past["away_xg"], weights=w)), 0.05)
    league_avg = (home_avg + away_avg) / 2
    acc: dict[str, list[float]] = {}
    for (h, a, hx, ax), wi in zip(past[["home_team", "away_team", "home_xg", "away_xg"]].itertuples(index=False), w):
        # Attack/defence measured relative to what an average side would
        # produce/concede at that venue.
        for team, xg_for, xg_against, exp_for, exp_against in ((h, hx, ax, home_avg, away_avg), (a, ax, hx, away_avg, home_avg)):
            s = acc.setdefault(team, [0.0, 0.0, 0.0])
            s[0] += wi * xg_for / exp_for
            s[1] += wi * xg_against / exp_against
            s[2] += wi
    teams = {t: ((s[0] + SHRINK_MATCHES) / (s[2] + SHRINK_MATCHES), (s[1] + SHRINK_MATCHES) / (s[2] + SHRINK_MATCHES))
             for t, s in acc.items()}
    return {"teams": teams, "home_avg": home_avg, "away_avg": away_avg, "league_avg": league_avg}


def match_probabilities(ratings: dict, home: str, away: str) -> tuple[tuple[float, float, float], float, float]:
    ha, hd = ratings["teams"].get(home, (1.0, 1.0))
    aa, ad = ratings["teams"].get(away, (1.0, 1.0))
    lam = ratings["home_avg"] * ha * ad
    mu = ratings["away_avg"] * aa * hd
    goals = np.arange(MAX_GOALS + 1)
    grid = np.outer(poisson.pmf(goals, lam), poisson.pmf(goals, mu))
    grid /= grid.sum()
    home_win, draw, away_win = float(np.tril(grid, -1).sum()), float(np.trace(grid)), float(np.triu(grid, 1).sum())
    return (home_win, draw, away_win), lam, mu


def backtest_league(league_id: str) -> pd.DataFrame:
    xg = load_xg(league_id)
    bt = pd.read_csv(OUT / league_path(league_id, "backtest_match_results.csv"), parse_dates=["date"])
    test = bt[(bt["date"] >= TEST_FROM) & (bt["date"] < "2026-07-01")].copy()
    if xg.empty or test.empty:
        return pd.DataFrame()
    rows = []
    for date, day in test.groupby("date"):
        ratings = team_ratings(xg, date)
        for _, m in day.iterrows():
            if m["home_team"] not in ratings["teams"] or m["away_team"] not in ratings["teams"]:
                continue
            xg_probs, _, _ = match_probabilities(ratings, m["home_team"], m["away_team"])
            # The competition's selected model where the backtest records
            # one (primary_*, UEL/UECL); Dixon-Coles otherwise (domestic, UCL).
            base = "primary" if "primary_home_win" in m.index else "dc"
            dc = (m[f"{base}_home_win"], m[f"{base}_draw"], m[f"{base}_away_win"])
            pooled = log_odds_average([dc, xg_probs])
            y = {"home_win": 0, "draw": 1, "away_win": 2}[m["actual_result"]]
            rows.append({"league_id": league_id, "season": m["season"], "date": date.strftime("%Y-%m-%d"), "home_team": m["home_team"],
                         "away_team": m["away_team"], "actual_result": m["actual_result"],
                         "dc_loss": -np.log(max(dc[y], 1e-12)), "xg_loss": -np.log(max(xg_probs[y], 1e-12)),
                         "pool_loss": -np.log(max(pooled[y], 1e-12))})
    return pd.DataFrame(rows)


def evaluate(scope: str = "domestic") -> dict:
    leagues = DOMESTIC if scope == "domestic" else [scope]
    prefix = "" if scope == "domestic" else f"{scope}_"
    detail = pd.concat([backtest_league(lg) for lg in leagues], ignore_index=True)
    if detail.empty:
        raise RuntimeError("no xG backtest rows -- collect xG first (collect_pitchapi_xg.py)")
    groups = (detail["league_id"] + " " + detail["season"].astype(str)).to_numpy()
    sig = paired_bootstrap_significance(detail["dc_loss"].to_numpy(), detail["pool_loss"].to_numpy(), groups)
    per_league = detail.groupby("league_id")[["dc_loss", "xg_loss", "pool_loss"]].mean()
    adopted = bool(sig["ensemble_significant"])
    if scope != "domestic":
        # 4 seasons: "majority" means at least 3 (paired_bootstrap_significance's
        # season_majority is > half, which 3/4 satisfies and 2/4 does not).
        adopted = bool(sig["ci_low"] > 0 and sig["season_wins"] >= 3)
    detail.to_csv(OUT / f"{prefix}xg_model_backtest.csv", index=False)
    pd.DataFrame([{"n_matches": len(detail), "dc_log_loss": detail["dc_loss"].mean(), "xg_log_loss": detail["xg_loss"].mean(),
                   "pool_log_loss": detail["pool_loss"].mean(), "ci_low": sig["ci_low"], "ci_high": sig["ci_high"],
                   "league_seasons_won": sig["season_wins"], "n_league_seasons": sig["n_seasons"], "adopted": adopted,
                   "generated_at": now_utc_iso()}]).to_csv(OUT / f"{prefix}xg_model_comparison.csv", index=False)
    lines = ["# Expected-goals model test", "",
             f"Walk-forward on every 2022/23-2025/26 domestic match (ratings use only earlier matches; 2021/22, PitchAPI's "
             "first season, only builds ratings). Candidate: untuned 50/50 log-odds pool of Dixon-Coles and the xG model "
             "(src/models/xg_model.py). Log loss, lower is better.", "",
             "| League | Matches | Dixon-Coles | xG model | 50/50 pool |", "|---|---|---|---|---|"]
    for lg, r in per_league.iterrows():
        lines.append(f"| {lg} | {int((detail.league_id == lg).sum())} | {r.dc_loss:.4f} | {r.xg_loss:.4f} | {r.pool_loss:.4f} |")
    lines += ["", f"All leagues: Dixon-Coles {detail.dc_loss.mean():.4f}, xG {detail.xg_loss.mean():.4f}, pool "
              f"{detail.pool_loss.mean():.4f}; paired-bootstrap 95% CI on the pool's gain [{sig['ci_low']:+.4f}, "
              f"{sig['ci_high']:+.4f}], pool better in {sig['season_wins']}/{sig['n_seasons']} league-seasons.", "",
              ("**Adopted**: live domestic model-only probabilities are pooled with the xG model." if adopted else
               "**Not adopted**: the pool does not clear the bar; Dixon-Coles alone stays.")]
    if scope == "ucl":
        lines[0] = "# Expected-goals model test -- UEFA Champions League"
        lines[2] = ("Walk-forward on every 2022/23-2025/26 UCL league-phase match, ratings from UCL matches only (2021/22 "
                    "warm-up); same model, settings and untuned 50/50 pool with UCL's selected backtest model (shown in "
                    "the 'Selected model' column; Dixon-Coles until 2026-12-10) as the domestic test. "
                    "Bar: CI excludes zero AND the pool wins at least 3 of 4 seasons. Log loss, lower is better.")
        lines[4] = "| League | Matches | Selected model | xG model | 50/50 pool |"
        lines[-3] = lines[-3].replace("All leagues: Dixon-Coles", "UCL: selected model")
        lines[-1] = ("**Adopted**: live UCL model-only probabilities are pooled with the xG model." if adopted else
                     "**Not adopted**: the pool does not clear the bar; UCL's selected model alone stays.")
    elif scope != "domestic":
        from src.leagues import load_league_config
        name = load_league_config(scope).display_name
        lines[0] = f"# Expected-goals model test -- {name}"
        lines[2] = (f"Walk-forward on every 2022/23-2025/26 {name} league-phase match, xG ratings from all three UEFA club "
                    "competitions' matches strictly before each match date (2021/22 warm-up); untuned 50/50 pool with "
                    f"{name}'s selected backtest model (shown in the 'Dixon-Coles' column below). Bar: CI excludes zero "
                    "AND the pool wins at least 3 of 4 seasons. Log loss, lower is better.")
        lines[4] = "| League | Matches | Selected model | xG model | 50/50 pool |"
        lines[-3] = lines[-3].replace("All leagues: Dixon-Coles", f"{name}: selected model")
        lines[-1] = (f"**Adopted**: live {name} model-only probabilities are pooled with the xG model." if adopted else
                     f"**Not adopted**: the pool does not clear the bar; {name}'s selected model alone stays.")
    (REPO_ROOT / "reports" / f"{prefix}xg_model_report.md").write_text("\n".join(lines) + "\n")
    return {"adopted": adopted, "sig": sig, "per_league": per_league, "n": len(detail)}


def xg_adopted(scope: str = "domestic") -> bool:
    path = OUT / ("xg_model_comparison.csv" if scope == "domestic" else f"{scope}_xg_model_comparison.csv")
    return path.exists() and bool(pd.read_csv(path).iloc[0]["adopted"])


if __name__ == "__main__":
    scope = "ucl" if "--ucl" in sys.argv else (sys.argv[sys.argv.index("--league") + 1] if "--league" in sys.argv else "domestic")
    r = evaluate(scope)
    print(r["per_league"].round(4).to_string())
    s = r["sig"]
    print(f"n={r['n']}  CI [{s['ci_low']:+.4f}, {s['ci_high']:+.4f}]  league-seasons won {s['season_wins']}/{s['n_seasons']}  adopted={r['adopted']}")
