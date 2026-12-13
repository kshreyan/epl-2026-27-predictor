"""Candidate corrections applied on top of a league's raw model probabilities.

Every correction is a penalized multinomial-logit refit of the model's own
output:

    logit_k = a * log(p_k) + b_k + team terms          k in {home, draw, away}

- a (temperature): a < 1 softens an over-confident model, a > 1 sharpens
  an under-confident one.
- b_k (outcome bias): e.g. a model that keeps under-predicting draws gets a
  positive b_draw (b_away is the reference, fixed at 0).
- team terms: one offset d_t per team, added to the home logit and
  subtracted from the away logit when t plays at home (and the mirror when
  it plays away) -- "the model keeps rating this team too low/high". Ridge
  penalised (TEAM_L2) and fitted with recency weights (TEAM_HALF_LIFE_DAYS)
  so a team's offset reflects its recent misses and fades when they stop.

Two-way sports (NFL/NBA/NCAA) use the same form on the home-win logit; any
tiny tie probability the model gave is kept as is.

SPECS lists the candidates the loop tests. All settings were fixed before
any of them was evaluated (2026-12-13); the loop never tunes them.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import minimize

EPS = 1e-4
CORE_L2 = 1.0          # weak ridge pulling a toward 1 and b toward 0 (absolute, vs. a likelihood summed over all rows)
TEAM_L2 = 25.0         # ridge on team offsets: ~25 matches of evidence to move an offset halfway
TEAM_HALF_LIFE_DAYS = 120.0
CORE_HALF_LIFE_DAYS = 365.0

SPECS: dict[str, dict] = {
    "identity": {},
    "temperature": {"temp": True},
    "bias": {"bias": True},
    "temperature_bias": {"temp": True, "bias": True},
    "team": {"team": True},
    "full": {"temp": True, "bias": True, "team": True},
}


@dataclass
class Correction:
    spec: str
    two_way: bool
    a: float = 1.0
    b: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    team: dict[str, float] = field(default_factory=dict)
    n_train: int = 0

    def to_dict(self) -> dict:
        return {"spec": self.spec, "two_way": self.two_way, "a": round(self.a, 6), "b": [round(x, 6) for x in self.b],
                "team": {k: round(v, 6) for k, v in sorted(self.team.items()) if abs(v) > 1e-6}, "n_train": self.n_train}

    @staticmethod
    def from_dict(d: dict) -> "Correction":
        return Correction(spec=d["spec"], two_way=d["two_way"], a=d["a"], b=list(d["b"]), team=dict(d["team"]),
                          n_train=d.get("n_train", 0))

    def apply(self, probs: np.ndarray, home: list[str] | np.ndarray, away: list[str] | np.ndarray) -> np.ndarray:
        """probs: (n, 3) home/draw/away. Returns corrected (n, 3)."""
        probs = np.asarray(probs, dtype=float)
        if self.spec == "identity":
            return probs.copy()
        dh = np.array([self.team.get(t, 0.0) for t in home])
        da = np.array([self.team.get(t, 0.0) for t in away])
        if self.two_way:
            tie = probs[:, 1]
            ph = probs[:, 0] / np.clip(probs[:, 0] + probs[:, 2], EPS, None)
            z = self.a * _logit(ph) + self.b[0] + dh - da
            q = 1 / (1 + np.exp(-z))
            return np.column_stack([q * (1 - tie), tie, (1 - q) * (1 - tie)])
        logits = self.a * np.log(np.clip(probs, EPS, 1)) + np.array(self.b)
        logits[:, 0] += dh - da
        logits[:, 2] += da - dh
        logits -= logits.max(axis=1, keepdims=True)
        e = np.exp(logits)
        return e / e.sum(axis=1, keepdims=True)


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def fit(spec: str, df: pd.DataFrame, two_way: bool, as_of: pd.Timestamp | None = None) -> Correction:
    """df columns: p_home, p_draw, p_away, actual (0/1/2), home_team,
    away_team, date. Rows dated on/after `as_of` must already be excluded
    by the caller; `as_of` only sets the recency weights."""
    opts = SPECS[spec]
    corr = Correction(spec=spec, two_way=two_way, n_train=len(df))
    if spec == "identity" or df.empty:
        return corr
    as_of = as_of if as_of is not None else df["date"].max() + pd.Timedelta(days=1)
    age = (as_of - df["date"]).dt.days.clip(lower=0).to_numpy(float)
    w_core = 0.5 ** (age / CORE_HALF_LIFE_DAYS)
    w_team = 0.5 ** (age / TEAM_HALF_LIFE_DAYS)
    P = df[["p_home", "p_draw", "p_away"]].to_numpy(float)
    y = df["actual"].to_numpy(int)
    teams = sorted(set(df["home_team"]) | set(df["away_team"])) if opts.get("team") else []
    idx = {t: i for i, t in enumerate(teams)}
    hi = df["home_team"].map(idx).to_numpy() if teams else None
    ai = df["away_team"].map(idx).to_numpy() if teams else None
    n_b = (1 if two_way else 2) if opts.get("bias") else 0
    n_t = len(teams)

    if two_way:
        keep = y != 1  # ties carry no home/away information
        x = _logit(P[keep, 0] / np.clip(P[keep, 0] + P[keep, 2], EPS, None))
        yy = (y[keep] == 0).astype(float)
        wc, wt = w_core[keep], w_team[keep]
        hk, ak = (hi[keep], ai[keep]) if teams else (None, None)
    else:
        L = np.log(np.clip(P, EPS, 1))
        wc, wt = w_core, w_team
    # Team offsets are fitted on the recency-weighted likelihood; temperature
    # and bias on the (slower) core weights. Using the team weights for the
    # whole likelihood when team terms are on keeps one coherent objective.
    w = wt if teams else wc
    w = w / w.mean()

    def unpack(theta):
        a = theta[0] if opts.get("temp") else 1.0
        k = 1 if opts.get("temp") else 0
        b = theta[k:k + n_b]
        d = theta[k + n_b:]
        return a, b, d

    def objective(theta):
        a, b, d = unpack(theta)
        reg = CORE_L2 * ((a - 1.0) ** 2 + float(np.sum(b ** 2))) + TEAM_L2 * float(np.sum(d ** 2))
        if two_way:
            z = a * x + (b[0] if n_b else 0.0)
            if n_t:
                z = z + d[hk] - d[ak]
            q = 1 / (1 + np.exp(-z))
            nll = -np.sum(w * (yy * np.log(np.clip(q, 1e-12, 1)) + (1 - yy) * np.log(np.clip(1 - q, 1e-12, 1))))
            g = w * (q - yy)
            grad = []
            if opts.get("temp"):
                grad.append(np.sum(g * x) + 2 * CORE_L2 * (a - 1.0))
            if n_b:
                grad.append(np.sum(g) + 2 * CORE_L2 * b[0])
            if n_t:
                gd = np.zeros(n_t)
                np.add.at(gd, hk, g)
                np.add.at(gd, ak, -g)
                grad.extend(gd + 2 * TEAM_L2 * d)
            return nll + reg, np.array(grad)
        logits = a * L
        if n_b:
            logits = logits + np.array([b[0], b[1], 0.0])
        if n_t:
            off = d[hi] - d[ai]
            logits = logits + np.column_stack([off, np.zeros_like(off), -off])
        logits = logits - logits.max(axis=1, keepdims=True)
        e = np.exp(logits)
        q = e / e.sum(axis=1, keepdims=True)
        nll = -np.sum(w * np.log(np.clip(q[np.arange(len(y)), y], 1e-12, 1)))
        R = q.copy()
        R[np.arange(len(y)), y] -= 1  # d nll / d logits (per row, before weights)
        R *= w[:, None]
        grad = []
        if opts.get("temp"):
            grad.append(np.sum(R * L) + 2 * CORE_L2 * (a - 1.0))
        if n_b:
            grad.extend([np.sum(R[:, 0]) + 2 * CORE_L2 * b[0], np.sum(R[:, 1]) + 2 * CORE_L2 * b[1]])
        if n_t:
            gt = R[:, 0] - R[:, 2]
            gd = np.zeros(n_t)
            np.add.at(gd, hi, gt)
            np.add.at(gd, ai, -gt)
            grad.extend(gd + 2 * TEAM_L2 * d)
        return nll + reg, np.array(grad)

    theta0 = np.concatenate([[1.0] if opts.get("temp") else [], np.zeros(n_b), np.zeros(n_t)])
    res = minimize(objective, theta0, jac=True, method="L-BFGS-B", options={"maxiter": 500})
    a, b, d = unpack(res.x)
    corr.a = float(a)
    if n_b:
        corr.b = [float(b[0]), 0.0, 0.0] if two_way else [float(b[0]), float(b[1]), 0.0]
    corr.team = {t: float(d[i]) for t, i in idx.items()}
    return corr


def log_loss_rows(probs: np.ndarray, actual: np.ndarray, two_way: bool) -> np.ndarray:
    """Per-row log loss. Two-way sports: ties are scored on the tie
    probability like any other outcome (they are rare and every candidate
    keeps the model's own tie probability)."""
    p = np.clip(probs[np.arange(len(actual)), actual], 1e-12, 1)
    return -np.log(p)
