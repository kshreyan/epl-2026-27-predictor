"""Walk-forward tests of the US-sport spread and over/under predictions,
designs fixed before running (2026-12-02).

Before this test the live spread/total numbers came from:
- margin (spread, +margin survival, scorelines): the point-margin model
  -- Elo difference regressed on point margin, residual sigma;
- total (over/under): each team's ALL-TIME average points for/against,
  with the margin's sigma as the total's spread, priced at one fixed
  line per league (e.g. 228.5 for every NBA game).
Neither had been backtested.

Tests (2022/23-2025/26 scored, 2021/22 warm-up, every game day predicted
from earlier games only; bar: paired-bootstrap 95% CI on the gain
excludes zero AND at least 3 of 4 seasons won; each league decided on
its own):

A. margin distribution -- margin rating (src/models/margin_rating.py,
   out-of-sample sigma) vs the point-margin model (online Elo, slope /
   intercept / sigma refit on earlier games). Score: negative log of the
   Normal predictive density at the actual margin.
B. total distribution -- scoring ratings (margin_rating.fit_scoring: each
   team's attack and defence on points scored, same weighting/shrinkage,
   out-of-sample sigma of the total) vs the all-time averages with the
   margin sigma. Score: negative log density at the actual total.
C. NFL only (the one league with historical closing lines, from
   nflverse): do the selected margin/total models beat the market's
   50/50 at the closing spread and total? Log loss of P(home covers) and
   P(over) on non-push games vs 0.5. If not, live games with a market
   line publish the market's de-vigged cover/over probabilities.

Run: python -m src.evaluation.spread_total_test
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.team_rating_test import _decide, _elo_pre_ratings  # noqa: E402
from src.leagues import league_path  # noqa: E402
from src.models import margin_rating as mr  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

LEAGUES = ["nfl", "nba", "ncaaf", "ncaab"]
OUT = REPO_ROOT / "data" / "outputs"
COMPARISON = OUT / "spread_total_comparison.csv"


def choice(league_id: str) -> dict:
    """{"margin": "margin_rating"|"point_margin", "total": "scoring"|"average",
    "market_lines": bool} -- market_lines True means games with a market
    spread/total publish the market's probability."""
    out = {"margin": "point_margin", "total": "average", "market_lines": True}
    if COMPARISON.exists():
        c = pd.read_csv(COMPARISON)
        for _, r in c[c["league_id"] == league_id].iterrows():
            if r["test"] == "margin_distribution" and bool(r["adopted"]):
                out["margin"] = "margin_rating"
            if r["test"] == "total_distribution" and bool(r["adopted"]):
                out["total"] = "scoring"
        nfl_c = c[(c["league_id"] == "nfl") & c["test"].isin(["spread_vs_market", "total_vs_market"])]
        if len(nfl_c) and nfl_c["adopted"].astype(bool).all():
            out["market_lines"] = False
    return out


def _nlpd(x: np.ndarray, mu: np.ndarray, sigma: np.ndarray) -> np.ndarray:
    return -norm.logpdf(x, loc=mu, scale=sigma)


def walk_forward(league_id: str) -> pd.DataFrame:
    games = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv"), parse_dates=["date"])
    games = games.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True)
    venues = mr.home_venues(games)
    games["neutral"] = [mr.is_neutral(h, v, venues) for h, v in zip(games["home_team"], games["venue"])]
    games = _elo_pre_ratings(games, league_id)
    margin = (games["home_score"] - games["away_score"]).to_numpy(float)
    total = (games["home_score"] + games["away_score"]).to_numpy(float)
    elo_diff = (games["home_elo_pre"] - games["away_elo_pre"]).to_numpy(float)
    n = len(games)
    cols = {k: np.full(n, np.nan) for k in ("mr_mu", "mr_sigma", "pm_mu", "pm_sigma", "sc_total", "sc_sigma", "avg_total", "avg_sigma")}
    mr_resid, sc_resid = np.full(n, np.nan), np.full(n, np.nan)
    for d, idx in games.groupby("date").indices.items():
        before = np.arange(n) < idx.min()
        if before.sum() < 30:
            continue
        g = games.loc[idx]
        try:
            slope, intercept = np.polyfit(elo_diff[before], margin[before], 1)
        except np.linalg.LinAlgError:
            # Every team still at its starting Elo (NCAA basketball's first
            # days): the regression is degenerate -- skip the day, as
            # backtest_team_sport.py does. Never scored (warm-up season).
            continue
        # A. margin rating vs point-margin model
        fit = mr.fit(games, d, league_id)
        mu = np.array([mr.predicted_margin(fit, h, a, nt) for h, a, nt in zip(g["home_team"], g["away_team"], g["neutral"])])
        cols["mr_mu"][idx], cols["mr_sigma"][idx] = mu, mr.oos_sigma(mr_resid[before], fit.fit_sigma)
        pm_res = margin[before] - (slope * elo_diff[before] + intercept)
        cols["pm_mu"][idx] = slope * elo_diff[idx] + intercept
        cols["pm_sigma"][idx] = float(np.std(pm_res, ddof=2))
        mr_resid[idx] = margin[idx] - mu
        # B. scoring ratings vs all-time averages
        sfit = mr.fit_scoring(games, d, league_id)
        tot = np.array([mr.predicted_total(sfit, h, a, nt) for h, a, nt in zip(g["home_team"], g["away_team"], g["neutral"])])
        cols["sc_total"][idx], cols["sc_sigma"][idx] = tot, mr.oos_sigma(sc_resid[before], sfit.fit_sigma_total)
        sc_resid[idx] = total[idx] - tot
        past = games.loc[before]
        league_avg = float(pd.concat([past["home_score"], past["away_score"]]).mean())
        pf = pd.concat([past[["home_team", "home_score", "away_score"]].set_axis(["team", "pf", "pa"], axis=1),
                        past[["away_team", "away_score", "home_score"]].set_axis(["team", "pf", "pa"], axis=1)]).groupby("team").mean()
        get = lambda t, c: float(pf.at[t, c]) if t in pf.index else league_avg  # noqa: E731
        cols["avg_total"][idx] = [(get(h, "pf") + get(h, "pa") + get(a, "pf") + get(a, "pa")) / 2 for h, a in zip(g["home_team"], g["away_team"])]
        cols["avg_sigma"][idx] = cols["pm_sigma"][idx]
    out = games[["season", "date", "home_team", "away_team", "home_score", "away_score", "neutral"]].copy()
    for k, v in cols.items():
        out[k] = v
    out["margin"], out["total"] = margin, total
    if league_id == "nfl":
        out["spread_line"] = games["spread_line"].to_numpy(float)
        out["total_line"] = games["total_line"].to_numpy(float)
    return out


def evaluate(league_id: str) -> list[dict]:
    d = walk_forward(league_id)
    first = sorted(d["season"].astype(str).unique())[0]
    s = d[(d["season"].astype(str) != first) & d["mr_mu"].notna() & d["sc_total"].notna()]
    seasons = s["season"].astype(str).to_numpy()
    rows = []
    base_m, cand_m = _nlpd(s["margin"], s["pm_mu"], s["pm_sigma"]), _nlpd(s["margin"], s["mr_mu"], s["mr_sigma"])
    dec_m = _decide(np.asarray(base_m), np.asarray(cand_m), seasons)
    rows.append({"league_id": league_id, "test": "margin_distribution", "baseline": "point_margin", "n_games": len(s),
                 "baseline_score": base_m.mean(), "candidate_score": cand_m.mean(), **dec_m})
    base_t, cand_t = _nlpd(s["total"], s["avg_total"], s["avg_sigma"]), _nlpd(s["total"], s["sc_total"], s["sc_sigma"])
    dec_t = _decide(np.asarray(base_t), np.asarray(cand_t), seasons)
    rows.append({"league_id": league_id, "test": "total_distribution", "baseline": "all_time_average", "n_games": len(s),
                 "baseline_score": base_t.mean(), "candidate_score": cand_t.mean(), **dec_t})
    if league_id == "nfl":
        mu, sg = (s["mr_mu"], s["mr_sigma"]) if dec_m["adopted"] else (s["pm_mu"], s["pm_sigma"])
        tmu, tsg = (s["sc_total"], s["sc_sigma"]) if dec_t["adopted"] else (s["avg_total"], s["avg_sigma"])
        for test, line, value, m, sd in (("spread_vs_market", s["spread_line"], s["margin"], mu, sg),
                                         ("total_vs_market", s["total_line"], s["total"], tmu, tsg)):
            ok = (value != line).to_numpy()
            p = np.clip(1 - norm.cdf(np.asarray((line - m) / sd, float)), 1e-6, 1 - 1e-6)[ok]
            y = (value > line).to_numpy()[ok]
            model_loss = -(y * np.log(p) + (1 - y) * np.log(1 - p))
            market_loss = np.full(ok.sum(), np.log(2))
            dec = _decide(market_loss, model_loss, seasons[ok])
            rows.append({"league_id": league_id, "test": test, "baseline": "market 50/50", "n_games": int(ok.sum()),
                         "baseline_score": market_loss.mean(), "candidate_score": model_loss.mean(), **dec})
    d.to_csv(OUT / league_path(league_id, "spread_total_backtest.csv"), index=False)
    return rows


def main() -> None:
    rows = []
    for lg in LEAGUES:
        for r in evaluate(lg):
            print(f"{lg:6} {r['test']:20} base {r['baseline_score']:.4f} cand {r['candidate_score']:.4f} "
                  f"CI [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] seasons {r['seasons_won']}/{r['n_seasons']} adopted={r['adopted']}")
            rows.append(r)
    df = pd.DataFrame(rows).assign(generated_at=now_utc_iso())
    df.to_csv(COMPARISON, index=False)
    lines = ["# US-sport spread and over/under tests", "",
             "Walk-forward over 2022/23-2025/26 (2021/22 warm-up), each game day from earlier games only. Distribution tests "
             "score the negative log predictive density of the actual margin / total (lower is better); market tests score "
             "log loss of P(home covers) / P(over) at the NFL closing line vs the market's 50/50. Bar: 95% CI on the gain "
             "excludes zero AND at least 3 of 4 seasons. Design fixed before running; see src/evaluation/spread_total_test.py.", "",
             "| League | Test | Baseline | Games | Baseline | Candidate | 95% CI on gain | Seasons | Adopted |",
             "|---|---|---|---|---|---|---|---|---|"]
    for _, r in df.iterrows():
        lines.append(f"| {r.league_id} | {r.test} | {r.baseline} | {int(r.n_games)} | {r.baseline_score:.4f} | {r.candidate_score:.4f} | "
                     f"[{r.ci_low:+.4f}, {r.ci_high:+.4f}] | {int(r.seasons_won)}/{int(r.n_seasons)} | {'yes' if r.adopted else 'no'} |")
    (REPO_ROOT / "reports" / "spread_total_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
