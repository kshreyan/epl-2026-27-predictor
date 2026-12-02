"""Does weather improve the NFL over/under? Design fixed before running
(2026-12-02).

nflverse fills temp/wind only AFTER a game (none of the upcoming outdoor
games has a value), so a live version would need a forecast feed. This
test uses each game's RECORDED weather -- the best case (a forecast is
less accurate) -- to decide whether building that is worth it at all:
if it fails here, forecasts cannot pass either.

- baseline: the live NFL total distribution (spread_total_test.py; all-
  time scoring averages with the point-margin sigma, out-of-sample);
- candidate: baseline mean + b1 * wind_mph + b2 * max(0, 40 - temp_F)
  + b3 * dome, where wind and cold are 0 under a dome / closed roof and
  dome = 1 for dome / closed; b fitted by least squares on earlier games'
  residuals (actual total - baseline mean), refit each game day, at least
  200 games; sigma from out-of-sample residuals; a game with missing
  outdoor weather uses wind 0 / cold 0 (its b-terms contribute nothing);
- score: negative log predictive density of the actual total;
- bar: paired-bootstrap 95% CI on the gain excludes zero AND at least 3
  of 4 seasons (2022-2025; 2021 warm-up).

Run: python -m src.evaluation.nfl_weather_test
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
MIN_TRAIN = 200


def weather_features(df: pd.DataFrame) -> np.ndarray:
    indoor = df["roof"].isin(["dome", "closed"]).to_numpy()
    wind = np.where(indoor, 0.0, pd.to_numeric(df["wind"], errors="coerce").fillna(0).to_numpy(float))
    cold = np.where(indoor, 0.0, np.maximum(0, 40 - pd.to_numeric(df["temp"], errors="coerce").fillna(40).to_numpy(float)))
    return np.column_stack([wind, cold, indoor.astype(float)])


def evaluate() -> dict:
    h = pd.read_csv(REPO_ROOT / "data" / "raw" / "nfl_historical_matches.csv", parse_dates=["date"])
    st = pd.read_csv(OUT / "nfl_spread_total_backtest.csv", parse_dates=["date"])
    keys = ["date", "home_team", "away_team"]
    d = st.merge(h[keys + ["temp", "wind", "roof"]], on=keys).sort_values("date", kind="stable").reset_index(drop=True)
    d = d.dropna(subset=["avg_total", "avg_sigma"])
    x = weather_features(d)
    total = d["total"].to_numpy(float)
    base_mu = d["avg_total"].to_numpy(float)
    resid_base = total - base_mu
    cand_mu, cand_sd = np.full(len(d), np.nan), np.full(len(d), np.nan)
    oos = np.full(len(d), np.nan)
    dates = d["date"].to_numpy()
    for day in np.unique(dates):
        idx = np.flatnonzero(dates == day)
        train = np.arange(len(d)) < idx.min()
        if train.sum() < MIN_TRAIN:
            continue
        X = np.column_stack([np.ones(train.sum()), x[train]])
        b = np.linalg.lstsq(X, resid_base[train], rcond=None)[0]
        cand_mu[idx] = base_mu[idx] + b[0] + x[idx] @ b[1:]
        fallback = float(np.std(resid_base[train] - X @ b, ddof=4))
        cand_sd[idx] = mr.oos_sigma(oos[train], fallback)
        oos[idx] = total[idx] - cand_mu[idx]
    s = (d["season"].astype(str) != str(d["season"].min())).to_numpy() & ~np.isnan(cand_mu)
    base = -norm.logpdf(total[s], base_mu[s], d["avg_sigma"].to_numpy(float)[s])
    cand = -norm.logpdf(total[s], cand_mu[s], cand_sd[s])
    dec = _decide(base, cand, d["season"].astype(str).to_numpy()[s])
    res = {"league_id": "nfl", "test": "weather_total", "n_games": int(s.sum()), "baseline_score": float(base.mean()),
           "candidate_score": float(cand.mean()), **dec, "generated_at": now_utc_iso()}
    pd.DataFrame([res]).to_csv(OUT / "nfl_weather_comparison.csv", index=False)
    return res


if __name__ == "__main__":
    r = evaluate()
    print(f"nfl weather total: base {r['baseline_score']:.4f} cand {r['candidate_score']:.4f} CI [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] "
          f"seasons {r['seasons_won']}/{r['n_seasons']} adopted={r['adopted']} (n={r['n_games']})")
