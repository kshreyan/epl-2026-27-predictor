"""Self-improvement loop (src/improve/): corrections recover known
distortions, the gate rejects noise, and applying a correction is
idempotent and reversible."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.improve import corrections as C  # noqa: E402
from src.improve import loop as L  # noqa: E402


def _synthetic(n=4000, two_way=False, seed=0, true_temp=1.0, draw_shift=0.0, team_shift=None):
    """Truth = a calibrated 3-way (or 2-way) model; the 'model' we observe is
    a distorted version of it."""
    rng = np.random.default_rng(seed)
    teams = [f"T{i}" for i in range(12)]
    home = rng.choice(teams, n)
    away = np.array([rng.choice([t for t in teams if t != h]) for h in home])
    if two_way:
        z = rng.normal(0.3, 1.2, n)
        if team_shift:
            z = z + np.array([team_shift.get(h, 0) - team_shift.get(a, 0) for h, a in zip(home, away)])
        p_true = 1 / (1 + np.exp(-z))
        y = np.where(rng.random(n) < p_true, 0, 2)
        z_model = z / true_temp if not team_shift else rng.normal(0, 0, n) + (z - np.array([team_shift.get(h, 0) - team_shift.get(a, 0) for h, a in zip(home, away)]))
        pm = 1 / (1 + np.exp(-z_model))
        P = np.column_stack([pm, np.zeros(n), 1 - pm])
    else:
        logits = rng.normal(0, 0.8, (n, 3)) + np.array([0.3, 0.0, 0.0])
        Pt = np.exp(logits) / np.exp(logits).sum(1, keepdims=True)
        y = np.array([rng.choice(3, p=p) for p in Pt])
        lm = logits / true_temp + np.array([0, -draw_shift, 0])
        P = np.exp(lm) / np.exp(lm).sum(1, keepdims=True)
    dates = pd.Timestamp("2022-08-01") + pd.to_timedelta(np.arange(n) // 10, unit="D")
    return pd.DataFrame({"source": "history", "date": dates, "home_team": home, "away_team": away,
                         "p_home": P[:, 0], "p_draw": P[:, 1], "p_away": P[:, 2], "actual": y})


def _loss(corr, df, two_way):
    Q = corr.apply(df[["p_home", "p_draw", "p_away"]].to_numpy(), df["home_team"].to_numpy(), df["away_team"].to_numpy())
    return C.log_loss_rows(Q, df["actual"].to_numpy(), two_way).mean()


def test_temperature_recovers_an_overconfident_model():
    df = _synthetic(true_temp=0.6)  # model is 1/0.6x too sharp
    corr = C.fit("temperature", df, two_way=False)
    assert 0.5 < corr.a < 0.75
    assert _loss(corr, df, False) < _loss(C.Correction("identity", False), df, False) - 0.01


def test_bias_recovers_underpredicted_draws():
    df = _synthetic(draw_shift=0.4)
    corr = C.fit("bias", df, two_way=False)
    assert corr.b[1] > 0.25


def test_team_offsets_find_the_misjudged_team_in_a_two_way_sport():
    df = _synthetic(two_way=True, team_shift={"T3": 0.8, "T7": -0.8})
    corr = C.fit("team", df, two_way=True)
    assert corr.team["T3"] > 0.3 and corr.team["T7"] < -0.3
    tie = C.Correction("team", True, team={"T3": 1.0}).apply(np.array([[0.5, 0.0, 0.5]]), ["T3"], ["T1"])
    assert tie[0, 1] == 0.0 and abs(tie.sum() - 1) < 1e-9  # no tie probability invented


def test_identity_changes_nothing_and_round_trips():
    P = np.array([[0.5, 0.3, 0.2]])
    assert np.allclose(C.Correction("identity", False).apply(P, ["a"], ["b"]), P)
    c = C.fit("full", _synthetic(n=600), two_way=False)
    assert C.Correction.from_dict(c.to_dict()).to_dict() == c.to_dict()


def test_gate_promotes_a_real_gain_and_rejects_noise():
    rng = np.random.default_rng(1)
    n = 3000
    base = rng.uniform(0.3, 1.5, n)
    blocks = np.repeat(np.arange(30), n // 30).astype(str)
    def wf(gain):
        return pd.concat([pd.DataFrame({"block": blocks, "spec": "identity", "source": "history", "row": np.arange(n), "loss": base}),
                          pd.DataFrame({"block": blocks, "spec": "temperature", "source": "history", "row": np.arange(n),
                                        "loss": base - gain + rng.normal(0, 0.05, n)})])
    assert L.compare(wf(0.02), "identity", "temperature", 5, np.random.default_rng(0))["passes"]
    assert not L.compare(wf(0.0), "identity", "temperature", 5, np.random.default_rng(0))["passes"]


def test_apply_is_idempotent_and_rollback_restores_raw(tmp_path, monkeypatch):
    import src.improve.apply as A
    import src.models.reblend_with_latest_odds as R
    out, reg, imp = tmp_path / "out", tmp_path / "reg", tmp_path / "imp"
    out.mkdir(); reg.mkdir(); imp.mkdir()
    monkeypatch.setattr(A, "OUT", out)
    monkeypatch.setattr(A, "REGISTRY", reg)
    monkeypatch.setattr(A, "IMPROVE_OUT", imp)
    monkeypatch.setattr(R, "reblend_league", lambda league_id, now=None: 0)
    rows = pd.DataFrame({
        "match_id": ["M1", "M2"], "status": ["scheduled", "completed"], "kickoff_utc": ["2099-01-01T00:00:00+00:00", "2020-01-01T00:00:00+00:00"],
        "home_team": ["A", "B"], "away_team": ["B", "A"],
        "home_win_prob_model_only": ["0.6", "0.6"], "draw_prob_model_only": ["0.0", "0.0"], "away_win_prob_model_only": ["0.4", "0.4"],
        "home_win_prob_market_integrated": ["", ""], "draw_prob_market_integrated": ["", ""], "away_win_prob_market_integrated": ["", ""],
        "market_blend_applied": ["False", "False"], "generated_at": ["", ""], "run_id": ["", ""], "model_version": ["", ""],
        "prediction_source": ["pre_kickoff", "pre_kickoff"]})
    path = out / "nba_2026_27_match_predictions.csv"
    rows.to_csv(path, index=False)
    corr = C.Correction("temperature", True, a=2.0)
    (reg / "nba.json").write_text(json.dumps({"champion": {"params": corr.to_dict(), "refit_at": "t"}}))

    assert A.apply_league("nba", now="2026-12-13T00:00:00+00:00") == 1
    after1 = pd.read_csv(path)
    assert after1.loc[0, "home_win_prob_model_only"] > 0.65  # sharpened
    assert after1.loc[1, "home_win_prob_model_only"] == 0.6  # kicked off: untouched
    assert A.apply_league("nba", now="2026-12-13T01:00:00+00:00") == 0  # no double correction

    (reg / "nba.json").write_text(json.dumps({"champion": {"params": C.Correction("identity", True).to_dict(), "refit_at": "t2"}}))
    A.apply_league("nba", now="2026-12-13T02:00:00+00:00")
    assert abs(pd.read_csv(path).loc[0, "home_win_prob_model_only"] - 0.6) < 1e-4  # rollback restores the raw model
