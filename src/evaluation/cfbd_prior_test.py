"""Walk-forward test of preseason priors for NCAA football margin ratings,
design fixed before running (2026-12-02).

Live: margin rating shrunk toward 0 (league average). Candidate: teams are
shrunk toward a preseason estimate (strength PRIOR_LAMBDA = 4 full-weight
games) built from CollegeFootballData (collect_cfbd_priors.py):

    prior = c0 + c1 * z(talent) + c2 * (returning_ppa - 0.5) + c3 * rating at season start

c is fitted by least squares on EARLIER seasons only: target = each team's
margin rating at the end of that season, features = that season's
talent / returning production / rating at its start. A season with no
earlier fitted season (2022, the first scored) gets no prior, i.e. is
identical to the live model.

Scored: 2022-2025 (2021 warm-up), each game day from earlier games only;
moneyline log loss and margin negative log density vs the live margin
rating. Bar: paired-bootstrap 95% CI on the gain excludes zero AND at
least 3 of 4 seasons won.

Run: python -m src.evaluation.cfbd_prior_test
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.team_rating_test import _decide  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "cfbd_prior_comparison.csv"
PRIOR_LAMBDA = 4.0
FEATURES = ["talent_z", "returning_c", "start_rating"]


def prior_adopted() -> bool:
    return COMPARISON.exists() and bool(pd.read_csv(COMPARISON)["adopted"].all())


def season_features(priors: pd.DataFrame, season: int, start_ratings: dict[str, float]) -> pd.DataFrame:
    p = priors[priors["season"] == season].copy()
    p["talent_z"] = (p["talent"] - p["talent"].mean()) / p["talent"].std()
    p["returning_c"] = p["returning_ppa"].fillna(p["returning_ppa"].mean()) - 0.5
    p["start_rating"] = p["team"].map(start_ratings)
    return p.dropna(subset=["talent_z", "start_rating"])


def fit_prior_coefficients(training: pd.DataFrame) -> np.ndarray:
    X = np.column_stack([np.ones(len(training))] + [training[f].to_numpy(float) for f in FEATURES])
    return np.linalg.lstsq(X, training["end_rating"].to_numpy(float), rcond=None)[0]


def prior_for_season(priors: pd.DataFrame, season: int, coef: np.ndarray, start_ratings: dict[str, float]) -> dict[str, float]:
    f = season_features(priors, season, start_ratings)
    X = np.column_stack([np.ones(len(f))] + [f[c].to_numpy(float) for c in FEATURES])
    return dict(zip(f["team"], X @ coef))


def walk_forward() -> pd.DataFrame:
    games = pd.read_csv(REPO_ROOT / "data" / "raw" / "ncaaf_historical_matches.csv", parse_dates=["date"])
    games = games.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True)
    venues = mr.home_venues(games)
    games["neutral"] = [mr.is_neutral(h, v, venues) for h, v in zip(games["home_team"], games["venue"])]
    priors = pd.read_csv(REPO_ROOT / "data" / "raw" / "ncaaf_preseason_priors.csv")
    games["season"] = games["season"].astype(int)
    seasons = sorted(games["season"].unique())
    bounds = {s: (games.loc[games["season"] == s, "date"].min(), games.loc[games["season"] == s, "date"].max()) for s in seasons}
    margin = (games["home_score"] - games["away_score"]).to_numpy(float)
    n = len(games)
    base_mu, cand_mu, base_sd, cand_sd = (np.full(n, np.nan) for _ in range(4))
    base_res, cand_res = np.full(n, np.nan), np.full(n, np.nan)
    training_rows: list[pd.DataFrame] = []
    for s in seasons:
        start, end = bounds[s]
        start_ratings = mr.fit(games, start, "ncaaf").ratings
        prior = None
        if training_rows:
            coef = fit_prior_coefficients(pd.concat(training_rows, ignore_index=True))
            prior = prior_for_season(priors, s, coef, start_ratings)
        season_idx = games.index[games["season"] == s]
        for d, idx in games.loc[season_idx].groupby("date").indices.items():
            idx = season_idx[idx]
            before = np.arange(n) < idx.min()
            if before.sum() < 30:
                continue
            g = games.loc[idx]
            fb = mr.fit(games, d, "ncaaf")
            fc = mr.fit(games, d, "ncaaf", prior=prior, prior_lambda=PRIOR_LAMBDA) if prior else fb
            for fit_, mu, sd, res in ((fb, base_mu, base_sd, base_res), (fc, cand_mu, cand_sd, cand_res)):
                mu[idx] = [mr.predicted_margin(fit_, h, a, nt) for h, a, nt in zip(g["home_team"], g["away_team"], g["neutral"])]
                sd[idx] = mr.oos_sigma(res[before], fit_.fit_sigma)
                res[idx] = margin[idx] - mu[idx]
        # This season becomes training data for later seasons' priors.
        end_ratings = mr.fit(games, end + pd.Timedelta(days=1), "ncaaf").ratings
        f = season_features(priors, s, start_ratings)
        f["end_rating"] = f["team"].map(end_ratings)
        training_rows.append(f.dropna(subset=["end_rating"]))
    out = games[["season", "date", "home_team", "away_team", "home_score", "away_score"]].copy()
    out["base_mu"], out["base_sigma"], out["prior_mu"], out["prior_sigma"] = base_mu, base_sd, cand_mu, cand_sd
    return out


def evaluate() -> list[dict]:
    d = walk_forward()
    s = d[d["season"] != d["season"].min()].dropna(subset=["base_mu", "prior_mu"])
    margin = (s["home_score"] - s["away_score"]).to_numpy(float)
    seasons = s["season"].astype(str).to_numpy()
    ok = margin != 0
    y = (margin > 0).astype(float)

    def ll(p):
        p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p))

    base_ml, cand_ml = ll(norm.cdf(s["base_mu"] / s["base_sigma"])), ll(norm.cdf(s["prior_mu"] / s["prior_sigma"]))
    base_m = -norm.logpdf(margin, s["base_mu"], s["base_sigma"])
    cand_m = -norm.logpdf(margin, s["prior_mu"], s["prior_sigma"])
    d.to_csv(OUT / "ncaaf_cfbd_prior_backtest.csv", index=False)
    return [
        {"test": "prior_moneyline", "n_games": int(ok.sum()), "baseline_score": base_ml[ok].mean(), "candidate_score": cand_ml[ok].mean(),
         **_decide(base_ml[ok], cand_ml[ok], seasons[ok])},
        {"test": "prior_margin_distribution", "n_games": len(s), "baseline_score": base_m.mean(), "candidate_score": cand_m.mean(),
         **_decide(np.asarray(base_m), np.asarray(cand_m), seasons)},
    ]


def main() -> None:
    rows = evaluate()
    for r in rows:
        print(f"ncaaf {r['test']:26} base {r['baseline_score']:.4f} cand {r['candidate_score']:.4f} CI [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] "
              f"seasons {r['seasons_won']}/{r['n_seasons']} adopted={r['adopted']}")
    df = pd.DataFrame(rows).assign(league_id="ncaaf", baseline="margin rating", generated_at=now_utc_iso())
    df.to_csv(COMPARISON, index=False)
    lines = ["# NCAA football preseason prior test (CollegeFootballData)", "",
             "Walk-forward 2022-2025 (2021 warm-up), margin rating shrunk toward a preseason estimate (talent, returning "
             "production, rating at season start; coefficients from earlier seasons only) vs toward average. Lower is better. "
             "Bar: 95% CI on the gain excludes zero AND at least 3 of 4 seasons. See src/evaluation/cfbd_prior_test.py.", "",
             "| Test | Games | Live | With prior | 95% CI on gain | Seasons | Adopted |", "|---|---|---|---|---|---|---|"]
    for _, r in df.iterrows():
        lines.append(f"| {r.test} | {int(r.n_games)} | {r.baseline_score:.4f} | {r.candidate_score:.4f} | [{r.ci_low:+.4f}, {r.ci_high:+.4f}] | "
                     f"{int(r.seasons_won)}/{int(r.n_seasons)} | {'yes' if r.adopted else 'no'} |")
    (REPO_ROOT / "reports" / "cfbd_prior_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
