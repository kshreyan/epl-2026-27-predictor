"""Walk-forward tests of NFL EPA ratings and an NFL rest adjustment,
designs fixed before running (2026-12-02).

1. EPA composite vs the live Elo (moneyline) and vs the live margin
   distribution (spread; the point-margin model). Candidate margin:
       mu = c0 + c1 * EPA edge + c2 * margin-rating margin
   with c fitted by least squares on earlier games' out-of-sample values
   only (needs 100 games; until then the margin rating alone), sigma from
   out-of-sample residuals; P(home win) = Phi(mu / sigma) with the
   training tie rate given to the tie.
2. Rest: on top of whichever model test 1 leaves live, a logistic
   adjustment with the base logit as an offset and one feature,
   (home rest days - away rest days) clipped to +/-7 then /7 (nflverse's
   home_rest / away_rest; a bye week is ~13 days), refit each game day on
   earlier games (needs 300).

Protocol and bar as the other tests: 2022-2025 seasons scored, 2021
warm-up; paired-bootstrap 95% CI on the gain excludes zero AND at least 3
of 4 seasons won.

Run: python -m src.evaluation.nfl_epa_test
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.team_rating_test import _decide, _logit, fit_offset_logistic  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402
from src.models import nfl_epa_rating as ep  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "nfl_epa_comparison.csv"
MIN_REGRESSION_GAMES = 100
MIN_REST_TRAIN = 300


def nfl_choice() -> dict:
    """{"epa_moneyline", "epa_margin", "rest"} booleans from the last run."""
    out = {"epa_moneyline": False, "epa_margin": False, "rest": False}
    if COMPARISON.exists():
        for _, r in pd.read_csv(COMPARISON).iterrows():
            key = {"epa_moneyline": "epa_moneyline", "epa_margin_distribution": "epa_margin", "rest": "rest"}[r["test"]]
            out[key] = bool(r["adopted"])
    return out


def fit_composite(edge: np.ndarray, mr_mu: np.ndarray, margin: np.ndarray) -> np.ndarray:
    X = np.column_stack([np.ones(len(edge)), edge, mr_mu])
    return np.linalg.lstsq(X, margin, rcond=None)[0]


def walk_forward() -> pd.DataFrame:
    games = pd.read_csv(REPO_ROOT / "data" / "raw" / "nfl_historical_matches.csv", parse_dates=["date"])
    games = games.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True)
    venues = mr.home_venues(games)
    games["neutral"] = [mr.is_neutral(h, v, venues) for h, v in zip(games["home_team"], games["venue"])]
    games = ep.add_epa(games, pd.read_csv(REPO_ROOT / "data" / "raw" / "nfl_team_epa.csv"))
    margin = (games["home_score"] - games["away_score"]).to_numpy(float)
    n = len(games)
    edge, mrm, mu, sig = (np.full(n, np.nan) for _ in range(4))
    resid = np.full(n, np.nan)
    for d, idx in games.groupby("date").indices.items():
        before = np.arange(n) < idx.min()
        if before.sum() < 30:
            continue
        g = games.loc[idx]
        e = ep.fit(games, d)
        m = mr.fit(games, d, "nfl")
        edge[idx] = [ep.epa_edge(e, h, a, nt) for h, a, nt in zip(g["home_team"], g["away_team"], g["neutral"])]
        mrm[idx] = [mr.predicted_margin(m, h, a, nt) for h, a, nt in zip(g["home_team"], g["away_team"], g["neutral"])]
        prior = before & ~np.isnan(edge) & ~np.isnan(mrm)
        if prior.sum() >= MIN_REGRESSION_GAMES:
            c = fit_composite(edge[prior], mrm[prior], margin[prior])
            mu[idx] = c[0] + c[1] * edge[idx] + c[2] * mrm[idx]
            fallback = float(np.std(margin[prior] - (c[0] + c[1] * edge[prior] + c[2] * mrm[prior]), ddof=3))
        else:
            mu[idx] = mrm[idx]
            fallback = m.fit_sigma
        sig[idx] = mr.oos_sigma(resid[before], fallback)
        resid[idx] = margin[idx] - mu[idx]
    out = games[["season", "date", "match_id", "home_team", "away_team", "home_score", "away_score", "home_rest", "away_rest"]].copy()
    out["epa_edge"], out["mr_mu"], out["ep_mu"], out["ep_sigma"] = edge, mrm, mu, sig
    return out


def evaluate() -> list[dict]:
    d = walk_forward()
    d["date"] = pd.to_datetime(d["date"])
    keys = ["date", "home_team", "away_team"]
    tr = pd.read_csv(OUT / "nfl_team_rating_backtest.csv", parse_dates=["date"])[keys + ["elo_home_win", "tie_rate"]]
    st = pd.read_csv(OUT / "nfl_spread_total_backtest.csv", parse_dates=["date"])[keys + ["pm_mu", "pm_sigma"]]
    m = d.merge(tr, on=keys).merge(st, on=keys)
    m = m[m["season"].astype(str) != str(m["season"].min())].dropna(subset=["ep_mu", "ep_sigma", "elo_home_win", "pm_mu"])
    margin = (m["home_score"] - m["away_score"]).to_numpy(float)
    seasons = m["season"].astype(str).to_numpy()
    tie = m["tie_rate"].to_numpy()

    def ml_loss(p_home):
        p = np.where(margin == 0, tie, np.where(margin > 0, p_home * (1 - tie), (1 - p_home) * (1 - tie)))
        return -np.log(np.clip(p, 1e-12, 1))

    p_ep = np.asarray(norm.cdf(m["ep_mu"] / m["ep_sigma"]), float)
    rows = []
    base, cand = ml_loss(m["elo_home_win"].to_numpy()), ml_loss(p_ep)
    dec = _decide(base, cand, seasons)
    rows.append({"test": "epa_moneyline", "baseline": "Elo", "n_games": len(m), "baseline_score": base.mean(), "candidate_score": cand.mean(), **dec})
    base_m = -norm.logpdf(margin, m["pm_mu"], m["pm_sigma"])
    cand_m = -norm.logpdf(margin, m["ep_mu"], m["ep_sigma"])
    rows.append({"test": "epa_margin_distribution", "baseline": "point-margin model", "n_games": len(m),
                 "baseline_score": base_m.mean(), "candidate_score": cand_m.mean(), **_decide(base_m, cand_m, seasons)})

    # Rest on top of the moneyline that is live after test 1 (all games incl.
    # the warm-up season provide training data for the coefficient).
    live_p = p_ep if dec["adopted"] else m["elo_home_win"].to_numpy()
    x = (np.clip((m["home_rest"] - m["away_rest"]).to_numpy(float), -7, 7) / 7)[:, None]
    y = (margin > 0).astype(float)
    ok = (margin != 0) & ~np.isnan(x[:, 0])
    rest_p = np.full(len(m), np.nan)
    dates = m["date"].to_numpy()
    for day in np.unique(dates):
        train = ok & (dates < day)
        if train.sum() < MIN_REST_TRAIN:
            continue
        b = fit_offset_logistic(x[train], _logit(live_p[train]), y[train])
        idx = dates == day
        rest_p[idx] = 1 / (1 + np.exp(-(_logit(live_p[idx]) + x[idx] @ b)))
    s = ~np.isnan(rest_p)
    base_r, cand_r = ml_loss(live_p)[s], ml_loss(rest_p)[s]
    rows.append({"test": "rest", "baseline": "EPA composite" if dec["adopted"] else "Elo", "n_games": int(s.sum()),
                 "baseline_score": base_r.mean(), "candidate_score": cand_r.mean(), **_decide(base_r, cand_r, seasons[s])})
    d.to_csv(OUT / "nfl_epa_backtest.csv", index=False)
    return rows


def main() -> None:
    rows = evaluate()
    for r in rows:
        print(f"nfl {r['test']:24} base {r['baseline_score']:.4f} cand {r['candidate_score']:.4f} CI [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] "
              f"seasons {r['seasons_won']}/{r['n_seasons']} adopted={r['adopted']} (n={r['n_games']})")
    df = pd.DataFrame(rows).assign(league_id="nfl", generated_at=now_utc_iso())
    df.to_csv(COMPARISON, index=False)
    lines = ["# NFL EPA ratings and rest tests", "",
             "Walk-forward 2022-2025 (2021 warm-up), each game day from earlier games only. Moneyline/rest: log loss; margin: "
             "negative log predictive density. Lower is better. Bar: 95% CI on the gain excludes zero AND at least 3 of 4 "
             "seasons. Design fixed before running; see src/evaluation/nfl_epa_test.py.", "",
             "| Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons | Adopted |", "|---|---|---|---|---|---|---|---|"]
    for _, r in df.iterrows():
        lines.append(f"| {r.test} | {r.baseline} | {int(r.n_games)} | {r.baseline_score:.4f} | {r.candidate_score:.4f} | "
                     f"[{r.ci_low:+.4f}, {r.ci_high:+.4f}] | {int(r.seasons_won)}/{int(r.n_seasons)} | {'yes' if r.adopted else 'no'} |")
    (REPO_ROOT / "reports" / "nfl_epa_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
