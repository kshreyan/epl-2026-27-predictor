"""Walk-forward tests of two US-sport model upgrades, designs fixed
before running (2026-12-02):

1. Margin ratings (src/models/margin_rating.py) vs the live Elo, all
   four leagues. Why: about 75% of NCAA basketball games (and many NBA,
   NFL, NCAA football games) have no bookmaker odds, so the published
   number for them is the model alone.
2. NBA rest: back-to-back and days-of-rest effects on top of whichever
   model test 1 selects for the NBA.
3. Calibration: whether isotonic calibration of the selected model,
   fitted on earlier seasons only, beats its raw probability. Before
   this test the live predictor calibrated every league; checked
   season-forward, that made Elo worse in three of four leagues.

Protocol (same for both):
- every game day d of 2021/22-2025/26 (the repo's historical data) is
  predicted with information from games strictly before d; the first
  season only builds ratings, so 2022/23-2025/26 (4 seasons) are scored;
- the Elo baseline is the live model's Elo (elo_model.run_elo, K=20, no
  home advantage inside the update, conference-aware reversion for NCAA
  football) with the home advantage implied by earlier games' home-win
  rate -- the raw probability the live predictor calibrates;
- bar, unchanged across this project: paired-bootstrap 95% CI on the
  log-loss gain excludes zero AND the candidate wins at least 3 of the
  4 scored seasons. Each league is decided on its own.

Rest candidate (NBA): logistic adjustment with the base model's logit as
an offset, features home back-to-back, away back-to-back and the
difference in days of rest (each capped at 1-4 days; a season opener
counts as 4), refit each game day on earlier games' out-of-sample base
predictions (needs 500).

Outputs: data/outputs/{league}_team_rating_backtest.csv (per game,
including the candidate's out-of-sample probabilities that the live
calibration is refit on), data/outputs/team_rating_comparison.csv,
reports/team_rating_report.md. The live predictor reads
`model_choice(league)`.

Run: python -m src.evaluation.team_rating_test [--league nba]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.backtest_team_sport import ALLOWS_TIES, ELO_K_FACTOR  # noqa: E402
from src.leagues import league_path  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

LEAGUES = ["nfl", "nba", "ncaaf", "ncaab"]
OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "team_rating_comparison.csv"
REST_LEAGUES = {"nba"}
REST_CAP = 4
MIN_REST_TRAIN = 500


def model_choice(league_id: str) -> dict:
    """{"base": "margin" | "elo", "rest": bool, "calibrate": bool} from the
    last test run. Before any run: Elo, no rest adjustment, calibrated
    (the pipeline's behaviour before these tests)."""
    choice = {"base": "elo", "rest": False, "calibrate": True}
    if COMPARISON.exists():
        c = pd.read_csv(COMPARISON)
        r = c[c["league_id"] == league_id]
        for _, row in r.iterrows():
            if row["test"] == "margin_rating" and bool(row["adopted"]):
                choice["base"] = "margin"
            if row["test"] == "rest" and bool(row["adopted"]):
                choice["rest"] = True
            if row["test"] == "calibration":
                choice["calibrate"] = bool(row["adopted"])
    return choice


def primary_prefix(league_id: str) -> str:
    """Column prefix of the league's live moneyline model in
    {league}_backtest_match_results.csv: "mr_" (margin rating), else the
    older point-margin ("pm_") / Elo ("elo_") choice."""
    if model_choice(league_id)["base"] == "margin":
        return "mr_"
    from src.models.point_margin_model import should_use_point_margin_model
    return "pm_" if should_use_point_margin_model(league_id) else "elo_"


def attach_margin_columns(league_id: str, detail: pd.DataFrame) -> None:
    """Writes the margin rating's out-of-sample probabilities into the
    league's backtest results (mr_home_win/mr_draw/mr_away_win, matched
    on date + teams), so calibration and the market-blend backtests can
    use whichever model is live."""
    path = OUT / league_path(league_id, "backtest_match_results.csv")
    if not path.exists():
        return
    bt = pd.read_csv(path)
    bt = bt.drop(columns=[c for c in bt.columns if c.startswith("mr_")])
    d = detail.assign(date=pd.to_datetime(detail["date"]).dt.strftime("%Y-%m-%d"))
    p, t = d["mr_home_win"], d["tie_rate"]
    d = d.assign(mr_home_win=p * (1 - t), mr_draw=t, mr_away_win=(1 - p) * (1 - t))
    bt = bt.merge(d[["date", "home_team", "away_team", "mr_home_win", "mr_draw", "mr_away_win"]],
                  on=["date", "home_team", "away_team"], how="left")
    bt.to_csv(path, index=False)


def calibration_test(detail: pd.DataFrame, base: str, scored: pd.Series) -> dict:
    """Season-forward isotonic calibration of the base model vs its raw
    probability: each scored season is calibrated on all earlier
    seasons only. Same bar as every other test."""
    from sklearn.isotonic import IsotonicRegression
    d = detail[detail[f"{base}_home_win"].notna() & ~detail["is_tie"]]
    seasons = sorted(d["season"].astype(str).unique())
    scored_seasons = set(detail.loc[scored, "season"].astype(str))
    raw_l, cal_l, grp = [], [], []
    for i, s in enumerate(seasons):
        if s not in scored_seasons or i == 0:
            continue
        tr, te = d[d["season"].astype(str).isin(seasons[:i])], d[d["season"].astype(str) == s]
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(tr[f"{base}_home_win"], tr["home_won"])
        y = te["home_won"].to_numpy()
        for p, out in ((te[f"{base}_home_win"].to_numpy(), raw_l), (iso.predict(te[f"{base}_home_win"]), cal_l)):
            p = np.clip(p, 0.005, 0.995)  # the live probability floor (calibrate_probabilities.PROBABILITY_FLOOR)
            out.append(-(y * np.log(p) + (1 - y) * np.log(1 - p)))
        grp.append(np.full(len(te), s))
    raw, cal, g = np.concatenate(raw_l), np.concatenate(cal_l), np.concatenate(grp)
    return {"n_games": len(raw), "baseline_log_loss": raw.mean(), "candidate_log_loss": cal.mean(), **_decide(raw, cal, g)}


def rest_days(games: pd.DataFrame) -> pd.DataFrame:
    """Days since each side's previous game (capped at REST_CAP; first
    game seen counts as REST_CAP). `games` sorted by date."""
    last: dict[str, pd.Timestamp] = {}
    home_rest, away_rest = [], []
    for d, h, a in games[["date", "home_team", "away_team"]].itertuples(index=False):
        for team, out in ((h, home_rest), (a, away_rest)):
            prev = last.get(team)
            out.append(REST_CAP if prev is None else int(min(max((d - prev).days, 1), REST_CAP)))
        last[h] = last[a] = d
    return games.assign(home_rest=home_rest, away_rest=away_rest)


def rest_features(df: pd.DataFrame) -> np.ndarray:
    return np.column_stack([(df["home_rest"] == 1).astype(float), (df["away_rest"] == 1).astype(float),
                            (df["home_rest"] - df["away_rest"]).astype(float)])


def fit_offset_logistic(x: np.ndarray, offset: np.ndarray, y: np.ndarray, l2: float = 1.0) -> np.ndarray:
    """Coefficients b of P(y=1) = sigmoid(offset + x @ b), Newton steps."""
    b = np.zeros(x.shape[1])
    for _ in range(25):
        p = 1 / (1 + np.exp(-(offset + x @ b)))
        grad = x.T @ (p - y) + l2 * b
        hess = (x * (p * (1 - p))[:, None]).T @ x + l2 * np.eye(len(b))
        step = np.linalg.solve(hess, grad)
        b -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return b


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def _elo_pre_ratings(games: pd.DataFrame, league_id: str) -> pd.DataFrame:
    from src.models.elo_model import run_elo
    team_group = None
    if league_id == "ncaaf":
        from src.data_collection.espn_api import fetch_real_college_conferences
        conferences = fetch_real_college_conferences("ncaaf")
        team_group = {t["display_name"]: conf for conf, roster in conferences.items() for t in roster}
    run = run_elo(games.rename(columns={"home_score": "home_goals", "away_score": "away_goals"}),
                  k_factor=ELO_K_FACTOR, home_advantage=0.0, team_group=team_group)
    h = run.history[["date", "home_team", "away_team", "home_elo_pre", "away_elo_pre"]]
    return games.merge(h, on=["date", "home_team", "away_team"], how="left")


def walk_forward(league_id: str, games: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per historical game with both models' out-of-sample
    probabilities (and the NBA rest candidate's). `games` (optional)
    replaces {league}_historical_matches.csv, e.g. the extended NFL
    history used only by the pick-reliability engine."""
    if games is None:
        games = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv"), parse_dates=["date"])
    else:
        games = games.assign(date=pd.to_datetime(games["date"]))
    games = games.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True)
    venues = mr.home_venues(games)
    games["neutral"] = [mr.is_neutral(h, v, venues) for h, v in zip(games["home_team"], games["venue"])]
    games = rest_days(games)
    games = _elo_pre_ratings(games, league_id)
    allows_ties = ALLOWS_TIES[league_id]
    margin = (games["home_score"] - games["away_score"]).to_numpy(float)
    home_won = (margin > 0).astype(float)

    out = games[["season", "date", "home_team", "away_team", "home_score", "away_score", "neutral", "home_rest", "away_rest"]].copy()
    n = len(games)
    elo_p = np.full(n, np.nan)
    mr_p = np.full(n, np.nan)
    mr_mu = np.full(n, np.nan)
    tie = np.zeros(n)
    resid = np.full(n, np.nan)
    for d, idx in games.groupby("date").indices.items():
        before = games["date"] < d
        n_before = int(before.sum())
        if n_before < 30:
            continue
        hist = games.loc[before]
        decided = hist[hist["home_score"] != hist["away_score"]]
        p_home = min(max(float((decided["home_score"] > decided["away_score"]).mean()), 0.01), 0.99)
        hfa = 400.0 * np.log10(p_home / (1 - p_home))
        tie_rate = float((hist["home_score"] == hist["away_score"]).mean()) if allows_ties else 0.0
        g = games.loc[idx]
        e = 1 / (1 + 10 ** (-(g["home_elo_pre"].to_numpy() + hfa - g["away_elo_pre"].to_numpy()) / 400))
        elo_p[idx] = e
        fit = mr.fit(games, d, league_id)
        sigma = mr.oos_sigma(resid[:idx.min()], fit.fit_sigma)
        mu = np.array([mr.predicted_margin(fit, h, a, nt) for h, a, nt in zip(g["home_team"], g["away_team"], g["neutral"])])
        mr_mu[idx] = mu
        mr_p[idx] = [mr.win_probabilities(m, sigma)[0] for m in mu]
        tie[idx] = tie_rate
        resid[idx] = margin[idx] - mu
    out["tie_rate"] = tie
    out["elo_home_win"] = elo_p
    out["mr_home_win"] = mr_p
    out["mr_mean_margin"] = mr_mu
    out["home_won"] = home_won
    out["is_tie"] = (margin == 0)
    return out


def add_rest_candidate(detail: pd.DataFrame, base: str) -> pd.DataFrame:
    """Out-of-sample rest-adjusted probability on top of `base`
    ("elo" or "mr")."""
    base_p = detail[f"{base}_home_win"].to_numpy()
    x = rest_features(detail)
    y = detail["home_won"].to_numpy()
    ok = ~np.isnan(base_p) & ~detail["is_tie"].to_numpy()
    rest_p = np.full(len(detail), np.nan)
    coefs = []
    for d, idx in detail.groupby("date").indices.items():
        train = ok & (detail["date"] < d).to_numpy()
        if train.sum() < MIN_REST_TRAIN or np.isnan(base_p[idx]).all():
            continue
        b = fit_offset_logistic(x[train], _logit(base_p[train]), y[train])
        rest_p[idx] = 1 / (1 + np.exp(-(_logit(base_p[idx]) + x[idx] @ b)))
        coefs.append(b)
    detail = detail.copy()
    detail["rest_home_win"] = rest_p
    detail.attrs["rest_coefficients_last"] = coefs[-1].tolist() if coefs else []
    return detail


def _loss(p_home: np.ndarray, tie_rate: np.ndarray, detail: pd.DataFrame) -> np.ndarray:
    """Log loss of (home, tie, away) = (p(1-t), t, (1-p)(1-t))."""
    p = np.where(detail["is_tie"], tie_rate, np.where(detail["home_won"] == 1, p_home * (1 - tie_rate), (1 - p_home) * (1 - tie_rate)))
    return -np.log(np.clip(p, 1e-12, 1))


def _decide(base_loss: np.ndarray, cand_loss: np.ndarray, seasons: np.ndarray) -> dict:
    from src.models.final_stacked_model import paired_bootstrap_significance
    sig = paired_bootstrap_significance(base_loss, cand_loss, seasons)
    return {"ci_low": sig["ci_low"], "ci_high": sig["ci_high"], "seasons_won": sig["season_wins"], "n_seasons": sig["n_seasons"],
            "adopted": bool(sig["ci_low"] > 0 and sig["season_wins"] >= 3)}


def evaluate(league_id: str) -> list[dict]:
    detail = walk_forward(league_id)
    first_season = sorted(detail["season"].astype(str).unique())[0]
    rows = []
    scored = (detail["season"].astype(str) != first_season) & detail["elo_home_win"].notna() & detail["mr_home_win"].notna()
    s = detail[scored]
    elo_loss, mr_loss = _loss(s["elo_home_win"].to_numpy(), s["tie_rate"].to_numpy(), s), _loss(s["mr_home_win"].to_numpy(), s["tie_rate"].to_numpy(), s)
    dec = _decide(elo_loss, mr_loss, s["season"].astype(str).to_numpy())
    rows.append({"league_id": league_id, "test": "margin_rating", "baseline": "elo", "n_games": len(s),
                 "baseline_log_loss": elo_loss.mean(), "candidate_log_loss": mr_loss.mean(), **dec})
    base = "mr" if dec["adopted"] else "elo"
    if league_id in REST_LEAGUES:
        detail = add_rest_candidate(detail, base)
        s2 = detail[scored & detail["rest_home_win"].notna()]
        b_loss = _loss(s2[f"{base}_home_win"].to_numpy(), s2["tie_rate"].to_numpy(), s2)
        r_loss = _loss(s2["rest_home_win"].to_numpy(), s2["tie_rate"].to_numpy(), s2)
        dec2 = _decide(b_loss, r_loss, s2["season"].astype(str).to_numpy())
        rows.append({"league_id": league_id, "test": "rest", "baseline": base, "n_games": len(s2),
                     "baseline_log_loss": b_loss.mean(), "candidate_log_loss": r_loss.mean(), **dec2,
                     "coefficients": ";".join(f"{c:.4f}" for c in detail.attrs.get("rest_coefficients_last", []))})
    cal = calibration_test(detail, base, scored)
    rows.append({"league_id": league_id, "test": "calibration", "baseline": f"{base} raw", **cal})
    detail.to_csv(OUT / league_path(league_id, "team_rating_backtest.csv"), index=False)
    attach_margin_columns(league_id, detail)
    return rows


def _write(rows: list[dict]) -> None:
    new = pd.DataFrame(rows).assign(generated_at=now_utc_iso())
    if COMPARISON.exists():
        old = pd.read_csv(COMPARISON)
        old = old[~old["league_id"].isin(new["league_id"])]
        new = pd.concat([old, new], ignore_index=True)
    new.to_csv(COMPARISON, index=False)
    lines = ["# US-sport model tests: margin ratings and NBA rest", "",
             "Walk-forward over 2022/23-2025/26 (2021/22 only builds ratings); each game day predicted from earlier games "
             "only. Bar: paired-bootstrap 95% CI on the log-loss gain excludes zero AND at least 3 of 4 seasons won. "
             "Design fixed before running; see src/evaluation/team_rating_test.py. Log loss, lower is better.", "",
             "| League | Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons won | Adopted |",
             "|---|---|---|---|---|---|---|---|---|"]
    for _, r in new.iterrows():
        lines.append(f"| {r.league_id} | {r.test} | {r.baseline} | {int(r.n_games)} | {r.baseline_log_loss:.4f} | "
                     f"{r.candidate_log_loss:.4f} | [{r.ci_low:+.4f}, {r.ci_high:+.4f}] | {int(r.seasons_won)}/{int(r.n_seasons)} | "
                     f"{'yes' if r.adopted else 'no'} |")
    (REPO_ROOT / "reports" / "team_rating_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", choices=LEAGUES)
    args = parser.parse_args()
    all_rows = []
    for lg in ([args.league] if args.league else LEAGUES):
        res = evaluate(lg)
        for r in res:
            print(f"{lg:6} {r['test']:13} base {r['baseline_log_loss']:.4f} cand {r['candidate_log_loss']:.4f} "
                  f"CI [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] seasons {r['seasons_won']}/{r['n_seasons']} adopted={r['adopted']}"
                  + (f" coefs={r.get('coefficients')}" if r.get("coefficients") else ""))
        all_rows += res
    _write(all_rows)
