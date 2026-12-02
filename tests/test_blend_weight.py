"""Cross-validated market blend weight (src/models/blend_weight.py)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.features.build_market_features import log_odds_average  # noqa: E402
from src.models import blend_weight  # noqa: E402
from src.models.blend_weight import DEFAULT_WEIGHT, load_market_weight, pool_one, weighted_pool  # noqa: E402

MODEL = (0.5, 0.3, 0.2)
MARKET = (0.35, 0.3, 0.35)


def test_pool_endpoints_and_midpoint():
    assert pool_one(MODEL, MARKET, 0.0) == pytest.approx(MODEL)
    assert pool_one(MODEL, MARKET, 1.0) == pytest.approx(MARKET)
    assert pool_one(MODEL, MARKET, 0.5) == pytest.approx(log_odds_average([MODEL, MARKET]))
    assert sum(pool_one(MODEL, MARKET, 0.3)) == pytest.approx(1.0)


def test_binary_pool_matches_scalar_logit_mix():
    m, k, w = 0.7, 0.55, 0.8
    logit = lambda p: np.log(p / (1 - p))  # noqa: E731
    expected = 1 / (1 + np.exp(-((1 - w) * logit(m) + w * logit(k))))
    assert pool_one((m, 1 - m), (k, 1 - k), w)[0] == pytest.approx(expected)


def _synthetic(n: int, seasons: int, seed: int = 0) -> pd.DataFrame:
    """Outcomes drawn from the market's probabilities; the model is the
    market plus noise -- so the honest answer is w close to 1."""
    rng = np.random.default_rng(seed)
    true_home = rng.uniform(0.2, 0.8, n)
    noisy = np.clip(true_home + rng.normal(0, 0.15, n), 0.02, 0.98)
    return pd.DataFrame({
        "season": np.repeat(np.arange(seasons), n // seasons)[:n],
        "date": pd.date_range("2020-01-01", periods=n, freq="D").strftime("%Y-%m-%d"),
        "model_home_win": noisy, "market_home_win": true_home,
        "home_won": rng.uniform(size=n) < true_home,
    })


def test_cross_validation_adopts_a_market_heavy_weight_when_market_is_better(tmp_path, monkeypatch):
    monkeypatch.setattr(blend_weight, "OUT_DIR", tmp_path)
    _synthetic(4000, 4).to_csv(tmp_path / "nba_market_blend_backtest.csv", index=False)
    result = blend_weight.evaluate("nba")
    assert result["adopted"] is True
    assert result["weight"] >= 0.8
    assert result["cv_log_loss"] < result["blend_50_log_loss"]
    assert len(result["cv_folds"].split("; ")) == 4  # leave-one-season-out


def test_single_season_uses_chronological_blocks(tmp_path, monkeypatch):
    monkeypatch.setattr(blend_weight, "OUT_DIR", tmp_path)
    _synthetic(2000, 1).to_csv(tmp_path / "nba_market_blend_backtest.csv", index=False)
    result = blend_weight.evaluate("nba")
    assert [f.split(":")[0] for f in result["cv_folds"].split("; ")] == [f"block{i}" for i in range(1, 6)]


def test_too_few_matches_keeps_the_default(tmp_path, monkeypatch):
    monkeypatch.setattr(blend_weight, "OUT_DIR", tmp_path)
    _synthetic(50, 1).to_csv(tmp_path / "ncaaf_market_blend_backtest.csv", index=False)
    result = blend_weight.evaluate("ncaaf")
    assert (result["adopted"], result["weight"]) == (False, DEFAULT_WEIGHT)


def test_load_market_weight_defaults_without_a_file(tmp_path, monkeypatch):
    monkeypatch.setattr(blend_weight, "OUT_DIR", tmp_path)
    assert load_market_weight("epl") == DEFAULT_WEIGHT
    pd.DataFrame([{"weight": 1.0}]).to_csv(tmp_path / "epl_market_blend_weight.csv", index=False)
    assert load_market_weight("epl") == 1.0


def test_weighted_pool_rows_sum_to_one():
    rng = np.random.default_rng(1)
    a = rng.dirichlet([1, 1, 1], 50)
    b = rng.dirichlet([1, 1, 1], 50)
    assert np.allclose(weighted_pool(a, b, 0.37).sum(axis=1), 1.0)


def test_market_only_when_the_cross_validated_blend_does_not_beat_the_market(tmp_path, monkeypatch):
    """Outcomes drawn from the market: any model share is noise, so even a
    fitted weight just under 1 must give way to the market alone."""
    monkeypatch.setattr(blend_weight, "OUT_DIR", tmp_path)
    monkeypatch.setattr(blend_weight, "_fit", lambda model, market, y: 0.9)
    _synthetic(4000, 4).to_csv(tmp_path / "nba_market_blend_backtest.csv", index=False)
    result = blend_weight.evaluate("nba")
    assert result["fitted_weight"] == 0.9
    assert result["cv_log_loss"] >= result["market_log_loss"]
    assert result["weight"] == 1.0 and "market only" in result["reason"]


def test_model_keeps_its_share_when_the_blend_beats_the_market(tmp_path, monkeypatch):
    """Outcomes drawn from the average of model and market: the model
    carries real information, so a fitted share survives."""
    monkeypatch.setattr(blend_weight, "OUT_DIR", tmp_path)
    df = _synthetic(4000, 4, seed=3)
    rng = np.random.default_rng(7)
    df["model_home_win"] = np.clip(rng.uniform(0.2, 0.8, len(df)), 0.02, 0.98)
    truth = 1 / (1 + np.exp(-0.5 * (np.log(df.model_home_win / (1 - df.model_home_win))
                                     + np.log(df.market_home_win / (1 - df.market_home_win)))))
    df["home_won"] = rng.uniform(size=len(df)) < truth
    df.to_csv(tmp_path / "nba_market_blend_backtest.csv", index=False)
    result = blend_weight.evaluate("nba")
    assert result["cv_log_loss"] < result["market_log_loss"]
    assert result["weight"] < 1.0
