"""Meta-model estimators (kept in their own module so saved artifacts
load from any entry point)."""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

EPS = 1e-6


def logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))



def _matrix(df, cols, fill):
    X = df.reindex(columns=cols).to_numpy(float)
    return np.where(np.isnan(X), fill, X)


class Standardized:
    """Standardize, fill missing values with the TRAINING median (stored,
    so live rows are filled identically), then fit."""

    def __init__(self, cols, model):
        self.cols, self.model = cols, model

    def fit(self, df, y):
        raw = df.reindex(columns=self.cols).to_numpy(float)
        with np.errstate(all="ignore"):
            med = np.nanmedian(raw, axis=0) if len(raw) else np.zeros(len(self.cols))
        self.fill = np.where(np.isnan(med), 0.0, med)
        X = np.where(np.isnan(raw), self.fill, raw)
        self.mu, self.sd = X.mean(axis=0), X.std(axis=0)
        self.sd[self.sd == 0] = 1.0
        self.model.fit((X - self.mu) / self.sd, y)
        return self

    def _z(self, df):
        return (_matrix(df, self.cols, getattr(self, "fill", 0.0)) - self.mu) / self.sd

    def predict(self, df):
        return self.model.predict_proba(self._z(df))[:, 1]

    def contributions(self, df):
        """Per-row additive log-odds contributions (linear models only)."""
        return self._z(df) * self.model.coef_[0]


class Raw:
    cols = ["p_sel"]

    def fit(self, df, y):
        return self

    def predict(self, df):
        return 1 - df["p_sel"].to_numpy(float)


class Platt:
    cols = ["p_sel"]

    def fit(self, df, y):
        self.m = LogisticRegression(C=1e4, max_iter=1000).fit(logit(1 - df["p_sel"]).reshape(-1, 1), y)
        return self

    def predict(self, df):
        return self.m.predict_proba(logit(1 - df["p_sel"]).reshape(-1, 1))[:, 1]


class Bucket:
    cols = ["p_sel"]
    PRIOR = 10.0

    def fit(self, df, y):
        self.edges = np.unique(np.quantile(df["p_sel"], np.linspace(0, 1, 11)[1:-1]))
        b = np.searchsorted(self.edges, df["p_sel"].to_numpy(), side="right")
        g = y.mean()
        self.rate = {k: (y[b == k].sum() + self.PRIOR * g) / ((b == k).sum() + self.PRIOR) for k in range(len(self.edges) + 1)}
        self.counts = {k: int((b == k).sum()) for k in range(len(self.edges) + 1)}
        return self

    def predict(self, df):
        b = np.searchsorted(self.edges, df["p_sel"].to_numpy(), side="right")
        return np.array([self.rate[k] for k in b])


class Family:
    """Architecture B: one logistic on a sport family, league dummies added."""

    def __init__(self, cols, leagues):
        self.cols, self.leagues = cols, leagues

    def _X(self, df):
        if not hasattr(self, "fill"):
            with np.errstate(all="ignore"):
                med = np.nanmedian(df.reindex(columns=self.cols).to_numpy(float), axis=0)
            self.fill = np.where(np.isnan(med), 0.0, med)
        X = _matrix(df, self.cols, self.fill)
        D = np.column_stack([(df["league"] == lg).to_numpy(float) for lg in self.leagues[1:]]) if len(self.leagues) > 1 else np.zeros((len(df), 0))
        return np.hstack([X, D])

    def fit(self, df, y):
        X = self._X(df)
        self.mu, self.sd = X.mean(axis=0), X.std(axis=0)
        self.sd[self.sd == 0] = 1.0
        self.m = LogisticRegression(C=0.5, max_iter=2000).fit((X - self.mu) / self.sd, y)
        return self

    def predict(self, df):
        return self.m.predict_proba((self._X(df) - self.mu) / self.sd)[:, 1]


class Hybrid:
    """Architecture C: family score, recalibrated per league."""

    def __init__(self, family: Family, league):
        self.family, self.league = family, league

    def fit(self, fam_df, y_fam):
        self.family.fit(fam_df, y_fam)
        own = (fam_df["league"] == self.league).to_numpy()
        z = logit(self.family.predict(fam_df[own])).reshape(-1, 1)
        self.m = LogisticRegression(C=1e4, max_iter=1000).fit(z, y_fam[own])
        return self

    def predict(self, df):
        return self.m.predict_proba(logit(self.family.predict(df)).reshape(-1, 1))[:, 1]
