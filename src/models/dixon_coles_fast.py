"""Dixon-Coles fit with an analytic gradient, for large team universes.

Same model and objective as scoreline_models.fit_dixon_coles (time-
decayed Poisson log-likelihood, Dixon-Coles low-score correction, L2
ridge on attack/defense, rho bounded to (-0.5, 0.5)), but L-BFGS-B gets
the exact gradient instead of finite differences. The finite-difference
fit evaluates the objective ~2x(number of parameters) times per step:
fine for a 20-team league (42 parameters), but the pooled UEFA club-
history fit (src/evaluation/backtest_continental_cup.py, ~225 clubs ->
452 parameters) took ~15 s per fit and stopped at the 300-iteration cap
without converging. tests/test_dixon_coles_fast.py checks that both
fitters reach the same optimum on the same data.

Added 2026-12-10 with the Europa League / Conference League rebuild.
Nothing that already used scoreline_models.fit_dixon_coles_model was
switched to this, so every existing league's numbers are unchanged.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

from src.models.scoreline_models import L2_REG, RHO_INIT, DixonColesFit, _time_weights

MAX_ITER = 2000


def fit_dixon_coles_model_fast(
    matches_df: pd.DataFrame,
    teams_universe: list[str],
    as_of_date,
    half_life_days: float = 425.0,
    warm_start: DixonColesFit | None = None,
    l2_reg: float = L2_REG,
    rho_init: float = RHO_INIT,
) -> DixonColesFit:
    team_index = {t: i for i, t in enumerate(teams_universe)}
    df = matches_df[matches_df["home_team"].isin(team_index) & matches_df["away_team"].isin(team_index)]
    df = df.dropna(subset=["home_goals", "away_goals"])
    n = len(teams_universe)

    as_of = pd.Timestamp(as_of_date)
    days_before = ((as_of - pd.to_datetime(df["date"])).dt.days).to_numpy(dtype=float)
    w = _time_weights(days_before, half_life_days)
    hi = df["home_team"].map(team_index).to_numpy()
    ai = df["away_team"].map(team_index).to_numpy()
    hg = df["home_goals"].to_numpy(dtype=float)
    ag = df["away_goals"].to_numpy(dtype=float)
    const = gammaln(hg + 1) + gammaln(ag + 1)
    m00, m01 = (hg == 0) & (ag == 0), (hg == 0) & (ag == 1)
    m10, m11 = (hg == 1) & (ag == 0), (hg == 1) & (ag == 1)

    def objective(theta: np.ndarray) -> tuple[float, np.ndarray]:
        ha, rho = theta[0], theta[1]
        att, dfn = theta[2:2 + n], theta[2 + n:]
        zl = np.clip(ha + att[hi] - dfn[ai], np.log(1e-6), np.log(30))
        zm = np.clip(att[ai] - dfn[hi], np.log(1e-6), np.log(30))
        lam, mu = np.exp(zl), np.exp(zm)

        tau = np.ones_like(lam)
        tau = np.where(m00, 1 - lam * mu * rho, tau)
        tau = np.where(m01, 1 + lam * rho, tau)
        tau = np.where(m10, 1 + mu * rho, tau)
        tau = np.where(m11, 1 - rho, tau)
        tau = np.clip(tau, 1e-6, None)

        ll = w * (hg * zl - lam + ag * zm - mu - const + np.log(tau))
        nll = -ll.sum() + l2_reg * (att @ att + dfn @ dfn)

        # d log(tau) / d zl, d zm, d rho
        t_l = np.where(m00, -lam * mu * rho / tau, np.where(m01, lam * rho / tau, 0.0))
        t_m = np.where(m00, -lam * mu * rho / tau, np.where(m10, mu * rho / tau, 0.0))
        t_r = np.where(m00, -lam * mu / tau, np.where(m01, lam / tau, np.where(m10, mu / tau, np.where(m11, -1 / tau, 0.0))))
        gl = w * (hg - lam + t_l)
        gm = w * (ag - mu + t_m)

        grad = np.zeros_like(theta)
        grad[0] = -gl.sum()
        grad[1] = -(w * t_r).sum()
        g_att, g_def = 2 * l2_reg * att, 2 * l2_reg * dfn
        np.add.at(g_att, hi, -gl)
        np.add.at(g_def, ai, gl)
        np.add.at(g_att, ai, -gm)
        np.add.at(g_def, hi, gm)
        grad[2:2 + n], grad[2 + n:] = g_att, g_def
        return float(nll), grad

    if warm_start is not None and warm_start.teams == teams_universe and warm_start.theta_vector is not None:
        theta0 = warm_start.theta_vector.copy()
    else:
        theta0 = np.zeros(2 + 2 * n)
        theta0[0], theta0[1] = 0.3, rho_init
    bounds = [(None, None), (-0.5, 0.5)] + [(None, None)] * (2 * n)
    res = minimize(objective, theta0, jac=True, method="L-BFGS-B", bounds=bounds, options={"maxiter": MAX_ITER})

    theta = res.x
    ha, rho, att, dfn = float(theta[0]), float(theta[1]), theta[2:2 + n].copy(), theta[2 + n:].copy()
    # Laplace standard errors, the same closed-form diagonal
    # approximation scoreline_models.fit_dixon_coles uses.
    lam = np.clip(np.exp(ha + att[hi] - dfn[ai]), 1e-6, 30)
    mu = np.clip(np.exp(att[ai] - dfn[hi]), 1e-6, 30)
    d_att, d_def = np.full(n, 2 * l2_reg), np.full(n, 2 * l2_reg)
    np.add.at(d_att, hi, w * lam)
    np.add.at(d_att, ai, w * mu)
    np.add.at(d_def, ai, w * lam)
    np.add.at(d_def, hi, w * mu)
    return DixonColesFit(
        teams=teams_universe, team_index=team_index, attack=att, defense=dfn,
        home_advantage=ha, rho=rho, converged=bool(res.success),
        n_matches_used=len(df), effective_sample_size=float(w.sum()), theta_vector=theta,
        attack_se=np.sqrt(1 / d_att), defense_se=np.sqrt(1 / d_def),
    )
