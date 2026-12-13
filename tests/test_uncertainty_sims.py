"""Uncertainty-aware simulations (src/uncertainty/simulate.py)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.models.scoreline_models import DixonColesFit, outcome_probabilities, score_matrix  # noqa: E402
from src.uncertainty import simulate as S  # noqa: E402


def _fit(se):
    return DixonColesFit(teams=["A", "B"], team_index={"A": 0, "B": 1}, attack=np.array([0.4, -0.2]),
                         defense=np.array([0.1, -0.1]), home_advantage=0.25, rho=-0.08, converged=True, n_matches_used=100,
                         effective_sample_size=100.0, attack_se=np.array([se, se]), defense_se=np.array([se, se]))


def test_exact_probabilities_match_the_scoreline_model():
    f = _fit(0.1)
    lam, mu = np.exp(0.25 + 0.4 + 0.1), np.exp(-0.2 - 0.1)
    assert np.allclose(S.point_probs(f, "A", "B"), outcome_probabilities(score_matrix(lam, mu, -0.08)), atol=2e-3)


def test_no_uncertainty_means_simulations_equal_the_point_estimate():
    f = _fit(0.0)
    sim = S.simulate(f, "A", "B", np.random.default_rng(0), n=2000, sds=(np.zeros(2), np.zeros(2)))
    assert np.allclose(sim, S.point_probs(f, "A", "B"), atol=1e-9)


def test_uncertainty_softens_the_favourite_and_caps_unknown_teams():
    f = _fit(5.0)  # a zero-history team's ridge-prior SE
    a_sd, d_sd = S.strength_sd(f)
    assert a_sd.max() <= 0.3 and d_sd.max() <= 0.3  # capped, not 5
    sim = S.simulate(f, "A", "B", np.random.default_rng(0), n=100_000)
    assert sim[0] < S.point_probs(f, "A", "B")[0] and abs(sim.sum() - 1) < 1e-9
