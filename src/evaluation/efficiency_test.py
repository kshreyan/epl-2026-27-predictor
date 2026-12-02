"""Walk-forward test of possession-based efficiency ratings
(src/models/efficiency_rating.py) for NBA and NCAA basketball, design
fixed before running (2026-12-02).

Each candidate output is compared with what is live for it:
- moneyline: Phi(efficiency margin / out-of-sample sigma) vs the margin
  rating (team_rating_test's choice) -- log loss;
- margin distribution: vs spread_total_test's choice (point-margin model
  for the NBA, margin rating for NCAA basketball) -- negative log
  predictive density of the actual margin;
- total distribution: vs the scoring ratings -- negative log density of
  the actual total.
Same protocol and bar as the other tests: 2022/23-2025/26 scored
(2021/22 warm-up), every game day predicted from earlier games only;
paired-bootstrap 95% CI on the gain excludes zero AND at least 3 of 4
seasons won; each league and output decided on its own. Games are scored
only where both the candidate and the live model have a prediction.

Run: python -m src.evaluation.efficiency_test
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
from src.leagues import league_path  # noqa: E402
from src.models import efficiency_rating as er  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

LEAGUES = ["nba", "ncaab"]
OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "efficiency_comparison.csv"


def efficiency_choice(league_id: str) -> dict:
    """{"moneyline": bool, "margin": bool, "total": bool} -- which outputs
    the efficiency rating replaces."""
    out = {"moneyline": False, "margin": False, "total": False}
    if league_id in LEAGUES and COMPARISON.exists():
        c = pd.read_csv(COMPARISON)
        for _, r in c[c["league_id"] == league_id].iterrows():
            key = {"moneyline": "moneyline", "margin_distribution": "margin", "total_distribution": "total"}[r["test"]]
            out[key] = bool(r["adopted"])
    return out


def load_games(league_id: str) -> pd.DataFrame:
    games = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv"), parse_dates=["date"])
    games = games.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True)
    venues = mr.home_venues(games)
    games["neutral"] = [mr.is_neutral(h, v, venues) for h, v in zip(games["home_team"], games["venue"])]
    box = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "team_boxscores.csv"))
    return er.add_possessions(games, box)


def walk_forward(league_id: str) -> pd.DataFrame:
    games = load_games(league_id)
    margin = (games["home_score"] - games["away_score"]).to_numpy(float)
    total = (games["home_score"] + games["away_score"]).to_numpy(float)
    n = len(games)
    mu, tot, msd, tsd = (np.full(n, np.nan) for _ in range(4))
    m_res, t_res = np.full(n, np.nan), np.full(n, np.nan)
    for d, idx in games.groupby("date").indices.items():
        before = np.arange(n) < idx.min()
        if before.sum() < 30:
            continue
        fit = er.fit(games, d, league_id)
        if not fit.offence:
            continue
        g = games.loc[idx]
        pred = np.array([er.predict(fit, h, a, nt) for h, a, nt in zip(g["home_team"], g["away_team"], g["neutral"])])
        mu[idx], tot[idx] = pred[:, 0], pred[:, 1]
        msd[idx] = mr.oos_sigma(m_res[before], fit.fit_sigma_margin)
        tsd[idx] = mr.oos_sigma(t_res[before], fit.fit_sigma_total)
        m_res[idx], t_res[idx] = margin[idx] - mu[idx], total[idx] - tot[idx]
    out = games[["season", "date", "home_team", "away_team", "home_score", "away_score", "neutral", "possessions"]].copy()
    out["ef_mu"], out["ef_sigma"], out["ef_total"], out["ef_total_sigma"] = mu, msd, tot, tsd
    return out


def evaluate(league_id: str) -> list[dict]:
    from src.evaluation.spread_total_test import choice as st_choice
    d = walk_forward(league_id)
    d["date"] = pd.to_datetime(d["date"])
    keys = ["date", "home_team", "away_team"]
    tr = pd.read_csv(OUT / league_path(league_id, "team_rating_backtest.csv"), parse_dates=["date"])
    st = pd.read_csv(OUT / league_path(league_id, "spread_total_backtest.csv"), parse_dates=["date"])
    tr = tr.drop_duplicates(keys, keep=False)[keys + ["mr_home_win"]]
    st = st.drop_duplicates(keys, keep=False)[keys + ["mr_mu", "mr_sigma", "pm_mu", "pm_sigma", "sc_total", "sc_sigma"]]
    m = d.drop_duplicates(keys, keep=False).merge(tr, on=keys).merge(st, on=keys)
    first = sorted(m["season"].astype(str).unique())[0]
    m = m[(m["season"].astype(str) != first)].dropna(subset=["ef_mu", "ef_sigma", "ef_total", "mr_home_win", "mr_mu", "pm_mu", "sc_total"])
    margin, total = (m["home_score"] - m["away_score"]).to_numpy(float), (m["home_score"] + m["away_score"]).to_numpy(float)
    seasons = m["season"].astype(str).to_numpy()
    ok = margin != 0
    y = (margin > 0).astype(float)

    def ll(p):
        p = np.clip(p, 1e-6, 1 - 1e-6)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p))

    rows = []
    base_ml, cand_ml = ll(m["mr_home_win"].to_numpy()), ll(norm.cdf(m["ef_mu"] / m["ef_sigma"]))
    rows.append({"test": "moneyline", "baseline": "margin rating", "n_games": int(ok.sum()),
                 "baseline_score": base_ml[ok].mean(), "candidate_score": cand_ml[ok].mean(), **_decide(base_ml[ok], cand_ml[ok], seasons[ok])})
    live_margin = "mr" if st_choice(league_id)["margin"] == "margin_rating" else "pm"
    base_m = -norm.logpdf(margin, m[f"{live_margin}_mu"], m[f"{live_margin}_sigma"])
    cand_m = -norm.logpdf(margin, m["ef_mu"], m["ef_sigma"])
    rows.append({"test": "margin_distribution", "baseline": {"mr": "margin rating", "pm": "point-margin model"}[live_margin], "n_games": len(m),
                 "baseline_score": base_m.mean(), "candidate_score": cand_m.mean(), **_decide(base_m, cand_m, seasons)})
    base_t = -norm.logpdf(total, m["sc_total"], m["sc_sigma"])
    cand_t = -norm.logpdf(total, m["ef_total"], m["ef_total_sigma"])
    rows.append({"test": "total_distribution", "baseline": "scoring ratings", "n_games": len(m),
                 "baseline_score": base_t.mean(), "candidate_score": cand_t.mean(), **_decide(base_t, cand_t, seasons)})
    d.to_csv(OUT / league_path(league_id, "efficiency_backtest.csv"), index=False)
    return [{"league_id": league_id, **r} for r in rows]


def main() -> None:
    rows = []
    for lg in LEAGUES:
        for r in evaluate(lg):
            print(f"{lg:6} {r['test']:20} base {r['baseline_score']:.4f} cand {r['candidate_score']:.4f} "
                  f"CI [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] seasons {r['seasons_won']}/{r['n_seasons']} adopted={r['adopted']} (n={r['n_games']})")
            rows.append(r)
    df = pd.DataFrame(rows).assign(generated_at=now_utc_iso())
    df.to_csv(COMPARISON, index=False)
    lines = ["# Possession-based efficiency ratings test (NBA, NCAA basketball)", "",
             "Walk-forward over 2022/23-2025/26 (2021/22 warm-up), each game day from earlier games only, each output compared "
             "with what is live for it. Lower is better (log loss for the moneyline, negative log density for the margin and "
             "total). Bar: 95% CI on the gain excludes zero AND at least 3 of 4 seasons. See src/evaluation/efficiency_test.py.", "",
             "| League | Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons | Adopted |",
             "|---|---|---|---|---|---|---|---|---|"]
    for _, r in df.iterrows():
        lines.append(f"| {r.league_id} | {r.test} | {r.baseline} | {int(r.n_games)} | {r.baseline_score:.4f} | {r.candidate_score:.4f} | "
                     f"[{r.ci_low:+.4f}, {r.ci_high:+.4f}] | {int(r.seasons_won)}/{int(r.n_seasons)} | {'yes' if r.adopted else 'no'} |")
    (REPO_ROOT / "reports" / "efficiency_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
