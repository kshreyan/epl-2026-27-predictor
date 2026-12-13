"""Uncertainty-aware match simulation: 100,000 simulations per match.

A single Dixon-Coles fit gives each team ONE attack and ONE defence
strength and turns them into exact result probabilities. That treats the
strengths as known. They are not -- least of all for promoted clubs,
new European entrants and early in a season. Here every simulation first
draws plausible strengths for both teams, then plays the match:

    attack_t  ~ Normal(fitted attack_t,  sd_t)      (defence likewise)
    lam = exp(home_adv + attack_home - defence_away),  mu = exp(attack_away - defence_home)
    match result probabilities given (lam, mu) -- exact Poisson + Dixon-Coles
    low-score correction, averaged over all simulations

sd_t is the fit's own Laplace standard error (scoreline_models / dixon_
coles_fast), capped at the spread of fitted strengths across the league's
well-observed teams: a team with no data would otherwise get the ridge
prior's sd (~2 on the log scale), i.e. "could be 7x stronger or weaker
than average", which no real club is. Each simulation's result
probabilities are computed exactly rather than sampled as one scoreline,
so 100,000 simulations leave almost no Monte Carlo error.

Fixed 2026-12-14, before the backtest was run: this single variant (cap
rule, independent normals, home advantage fixed) and the adoption bar in
backtest.py. Soccer only: the US-sports rating models have no strength
uncertainty estimate yet.
"""
from __future__ import annotations

import numpy as np

from src.models.scoreline_models import DixonColesFit

N_SIMULATIONS = 100_000
MAX_GOALS = 10
WELL_OBSERVED_SE = 0.25   # teams whose own SE is below this define the league's strength spread


def strength_sd(fit: DixonColesFit) -> tuple[np.ndarray, np.ndarray]:
    """Per-team sd of attack and defence: own SE, capped at the spread of
    the well-observed teams' fitted strengths."""
    a_se, d_se = np.asarray(fit.attack_se, float), np.asarray(fit.defense_se, float)
    ok_a, ok_d = a_se < WELL_OBSERVED_SE, d_se < WELL_OBSERVED_SE
    cap_a = float(np.std(fit.attack[ok_a])) if ok_a.sum() >= 5 else 0.3
    cap_d = float(np.std(fit.defense[ok_d])) if ok_d.sum() >= 5 else 0.3
    return np.minimum(a_se, cap_a), np.minimum(d_se, cap_d)


def _poisson_pmf(lam: np.ndarray) -> np.ndarray:
    """(n,) rates -> (n, MAX_GOALS + 1) pmf, last column absorbing the tail."""
    k = np.arange(MAX_GOALS + 1)
    logf = np.cumsum(np.log(np.maximum(k, 1)))
    pmf = np.exp(k[None, :] * np.log(lam[:, None]) - lam[:, None] - logf[None, :])
    pmf[:, -1] += np.clip(1 - pmf.sum(axis=1), 0, None)
    return pmf


def outcome_probs(lam: np.ndarray, mu: np.ndarray, rho: float) -> np.ndarray:
    """Exact (n, 3) home/draw/away probabilities for n (lam, mu) pairs,
    Dixon-Coles corrected, in chunks to bound memory."""
    out = np.empty((len(lam), 3))
    hi = np.tril(np.ones((MAX_GOALS + 1, MAX_GOALS + 1)), -1).astype(bool)
    for s in range(0, len(lam), 20_000):
        l, m = lam[s:s + 20_000], mu[s:s + 20_000]
        ph, pa = _poisson_pmf(l), _poisson_pmf(m)
        g = ph[:, :, None] * pa[:, None, :]
        g[:, 0, 0] *= np.clip(1 - l * m * rho, 1e-6, None)
        g[:, 0, 1] *= np.clip(1 + l * rho, 1e-6, None)
        g[:, 1, 0] *= np.clip(1 + m * rho, 1e-6, None)
        g[:, 1, 1] *= np.clip(1 - rho, 1e-6, None)
        g /= g.sum(axis=(1, 2), keepdims=True)
        out[s:s + 20_000] = np.column_stack([g[:, hi].sum(1), np.trace(g, axis1=1, axis2=2), g[:, hi.T].sum(1)])
    return out


def point_probs(fit: DixonColesFit, home: str, away: str) -> np.ndarray:
    hi, ai = fit.team_index[home], fit.team_index[away]
    lam = np.exp(fit.home_advantage + fit.attack[hi] - fit.defense[ai])
    mu = np.exp(fit.attack[ai] - fit.defense[hi])
    return outcome_probs(np.array([lam]), np.array([mu]), fit.rho)[0]


def simulate(fit: DixonColesFit, home: str, away: str, rng: np.random.Generator,
             n: int = N_SIMULATIONS, sds: tuple[np.ndarray, np.ndarray] | None = None) -> np.ndarray:
    """Posterior-predictive home/draw/away probabilities from n simulations."""
    a_sd, d_sd = sds if sds is not None else strength_sd(fit)
    hi, ai = fit.team_index[home], fit.team_index[away]
    z = rng.standard_normal((n, 4))
    att_h = fit.attack[hi] + a_sd[hi] * z[:, 0]
    def_h = fit.defense[hi] + d_sd[hi] * z[:, 1]
    att_a = fit.attack[ai] + a_sd[ai] * z[:, 2]
    def_a = fit.defense[ai] + d_sd[ai] * z[:, 3]
    lam = np.exp(np.clip(fit.home_advantage + att_h - def_a, -5, 3))
    mu = np.exp(np.clip(att_a - def_h, -5, 3))
    return outcome_probs(lam, mu, fit.rho).mean(axis=0)
