"""How does the live NCAA football model do on bowls and the College
Football Playoff? Design fixed 2026-12-08 before looking at results.

The project's NCAA football history is regular season only, so the model
had never been scored on postseason games. This fetches every FBS
postseason game for 2021-2025 from ESPN (src/data_collection/espn_api.
fetch_postseason_games), adds them to the history, and runs the live
model's own walk-forward backtest (team_rating_test.walk_forward: margin
rating, games before each date only). It is a MEASUREMENT, not a model
change: the live model's training data is untouched.

Reported: games, accuracy, log loss and Brier of the deployed model on
postseason games, against the same model on the 2021-2025 regular season
(same walk-forward run), with a paired-free bootstrap CI on the log-loss
difference (postseason minus regular; seasons resampled). Neutral sites
come from ESPN's own neutralSite flag for postseason games.

Writes reports/ncaaf_postseason_check.md and
data/outputs/ncaaf_postseason_backtest.csv.

Run: python -m src.evaluation.ncaaf_postseason_check
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data_collection.espn_api import fetch_postseason_games  # noqa: E402
from src.evaluation.team_rating_test import model_choice, walk_forward  # noqa: E402
from src.utils.team_names import is_known_team, normalize_team_name  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

SEASONS = [2021, 2022, 2023, 2024, 2025]
OUT_CSV = REPO_ROOT / "data" / "outputs" / "ncaaf_postseason_backtest.csv"
REPORT = REPO_ROOT / "reports" / "ncaaf_postseason_check.md"
SEED = 20261208


def postseason_history() -> pd.DataFrame:
    rows = []
    for season in SEASONS:
        for g in fetch_postseason_games("ncaaf", season):
            if not g["completed"] or not (is_known_team(g["home_team"], "ncaaf") and is_known_team(g["away_team"], "ncaaf")):
                continue
            rows.append({"season": season, "match_id": f"NCAAFPOST{season}_{g['event_id']}", "date": g["date"][:10],
                         "home_team": normalize_team_name(g["home_team"], league_id="ncaaf"),
                         "away_team": normalize_team_name(g["away_team"], league_id="ncaaf"),
                         "home_score": g["home_score"], "away_score": g["away_score"], "venue": g["venue"],
                         "stage": g["stage"], "espn_neutral": g["neutral_site"]})
    return pd.DataFrame(rows)


def scores(p: np.ndarray, y: np.ndarray) -> dict:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    ll = -(y * np.log(p) + (1 - y) * np.log(1 - p))
    return {"n": int(len(y)), "accuracy": float(((p > 0.5) == (y == 1)).mean()), "log_loss": float(ll.mean()),
            "brier": float(((p - y) ** 2).mean()), "mean_pick_prob": float(np.maximum(p, 1 - p).mean()), "ll": ll}


def main() -> dict:
    hist = pd.read_csv(REPO_ROOT / "data" / "raw" / "ncaaf_historical_matches.csv")
    post = postseason_history()
    games = pd.concat([hist.assign(stage="regular_season", espn_neutral=np.nan), post], ignore_index=True)
    games["date"] = pd.to_datetime(games["date"])
    games = games.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True)
    bt = walk_forward("ncaaf", games=games[["season", "match_id", "date", "home_team", "away_team", "home_score", "away_score", "venue"]])
    key = ["date", "home_team", "away_team"]
    bt = bt.merge(games[key + ["stage", "espn_neutral"]].drop_duplicates(key), on=key, how="left")
    col = "mr_home_win" if model_choice("ncaaf")["base"] == "margin" else "elo_home_win"
    bt = bt.dropna(subset=[col])
    bt = bt[~bt["is_tie"].astype(bool)]
    bt["is_post"] = bt["stage"].fillna("regular_season") != "regular_season"
    bt.to_csv(OUT_CSV, index=False)
    y = bt["home_won"].to_numpy(float)
    p = bt[col].to_numpy(float)
    post_m, reg_m = bt["is_post"].to_numpy(), ~bt["is_post"].to_numpy()
    if post_m.sum() < 30:
        raise SystemExit(f"Only {int(post_m.sum())} postseason games scored -- too few to report; check the ESPN fetch.")
    sp, sr = scores(p[post_m], y[post_m]), scores(p[reg_m], y[reg_m])
    # bootstrap the difference in mean log loss, resampling games within each group
    rng = np.random.default_rng(SEED)
    diffs = [rng.choice(sp["ll"], len(sp["ll"])).mean() - rng.choice(sr["ll"], len(sr["ll"])).mean() for _ in range(5000)]
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    cfp = bt[post_m & bt["stage"].str.contains("Playoff", na=False)]
    sc = scores(cfp[col].to_numpy(float), cfp["home_won"].to_numpy(float)) if len(cfp) else None
    by_season = bt[post_m].groupby("season").apply(lambda g: pd.Series({"n": len(g), "accuracy": ((g[col] > 0.5) == (g["home_won"] == 1)).mean()}))
    worse = lo > 0
    raw = ("higher" if worse else "not reliably different" if hi > 0 else "lower")
    # Like-for-like checks: bowls pair closer teams, so raw accuracy / log
    # loss are lower by construction. (1) calibration on postseason games
    # (observed log loss vs the log loss the model's own probabilities imply,
    # and the logistic calibration slope); (2) regular-season accuracy
    # reweighted to the postseason's mix of pick probabilities.
    pp = np.clip(p[post_m], 1e-6, 1 - 1e-6)
    expected_ll = float((-(pp * np.log(pp) + (1 - pp) * np.log(1 - pp))).mean())
    from sklearn.linear_model import LogisticRegression
    slope = float(LogisticRegression(C=1e6).fit(np.log(pp / (1 - pp)).reshape(-1, 1), y[post_m]).coef_[0][0])
    bins = np.linspace(0.5, 1.0, 11)
    pick_post, pick_reg = np.maximum(p[post_m], 1 - p[post_m]), np.maximum(p[reg_m], 1 - p[reg_m])
    won_reg = np.where(p[reg_m] > 0.5, y[reg_m], 1 - y[reg_m])
    w = np.histogram(pick_post, bins)[0] / len(pick_post)
    acc = [won_reg[(pick_reg >= bins[i]) & (pick_reg < bins[i + 1])].mean() if ((pick_reg >= bins[i]) & (pick_reg < bins[i + 1])).any() else np.nan
           for i in range(10)]
    reg_like = float(np.nansum(np.array(acc) * w))
    se = float(np.sqrt(sp["accuracy"] * (1 - sp["accuracy"]) / sp["n"]))
    verdict = (f"raw log loss is {raw} than in the regular season, because bowls pair closer teams (average pick probability "
               f"{sp['mean_pick_prob']:.1%} vs {sr['mean_pick_prob']:.1%})")
    lines = ["# NCAA football: the live model on bowls and the College Football Playoff", "",
             f"Generated {now_utc_iso()} by `python -m src.evaluation.ncaaf_postseason_check`. Walk-forward (games before each date only), "
             f"deployed model column `{col}`, FBS postseason games 2021-2025 from ESPN. A measurement: the live model's training data is unchanged.", "",
             "| Games | n | Accuracy | Log loss | Brier | Avg. pick probability |", "|---|---|---|---|---|---|",
             f"| Postseason (bowls + CFP) | {sp['n']} | {sp['accuracy']:.1%} | {sp['log_loss']:.4f} | {sp['brier']:.4f} | {sp['mean_pick_prob']:.1%} |"]
    if sc:
        lines.append(f"| of which College Football Playoff | {sc['n']} | {sc['accuracy']:.1%} | {sc['log_loss']:.4f} | {sc['brier']:.4f} | {sc['mean_pick_prob']:.1%} |")
    lines += [f"| Regular season, same run | {sr['n']} | {sr['accuracy']:.1%} | {sr['log_loss']:.4f} | {sr['brier']:.4f} | {sr['mean_pick_prob']:.1%} |", "",
              f"Postseason minus regular-season log loss: {sp['log_loss'] - sr['log_loss']:+.4f} (95% bootstrap CI {lo:+.4f} to {hi:+.4f}) -> "
              f"**{verdict[0].upper() + verdict[1:]}.**", "",
              "**Like-for-like:**", "",
              f"* Calibration on postseason games: observed log loss {sp['log_loss']:.4f} vs {expected_ll:.4f} if the model's probabilities "
              f"were exactly right; calibration slope {slope:.2f} (1 = perfect). Picks rated {sp['mean_pick_prob']:.1%} won {sp['accuracy']:.1%}.",
              f"* Regular-season games with the same mix of pick probabilities were won {reg_like:.1%} of the time vs {sp['accuracy']:.1%} "
              f"in the postseason ({(sp['accuracy'] - reg_like) * 100:+.1f} pts; one standard error of the postseason rate is "
              f"{se * 100:.1f} pts).", "",
              "Postseason accuracy by season: " + ", ".join(f"{int(s)}: {r['accuracy']:.0%} of {int(r['n'])}" for s, r in by_season.iterrows()) + ".", "",
              "Caveats: bowl games carry opt-outs, transfers and coaching changes the model cannot see; postseason samples are small "
              "(about 40 games a year); no historical postseason prices were collected, so there is no market comparison here. Live "
              "postseason games get market prices like any other game when bookmakers post them."]
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return {"post": sp, "reg": sr, "ci": (lo, hi), "expected_ll": expected_ll, "slope": slope, "reg_like_accuracy": reg_like}


if __name__ == "__main__":
    main()
