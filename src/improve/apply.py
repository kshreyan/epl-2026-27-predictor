"""Apply each league's champion correction (model_registry/improve/{league}.json)
to every not-yet-kicked-off prediction, then re-blend with the market.

Idempotent: the raw model output behind each row is kept in
data/outputs/improve/{league}_prediction_log.csv. If a row's model-only
probabilities still equal the corrected values we last wrote, the raw
values come from the log; if the predictor has rewritten the row since,
the row's model-only values ARE the new raw output. So a correction is
never applied on top of itself, and a rollback to "identity" restores the
raw model output.

Only model-only probabilities (and, for soccer rows with no market price,
the pick/confidence derived from them) change here; scorelines and
derived markets still come from the league's own model. A changed row is
a new published prediction: generated_at / run_id are stamped now (before
kickoff). Kicked-off rows are never touched -- the log keeps what was
published for them, which is what next week's post-mortem scores.

Run: python -m src.improve.apply                 (every league)
     python -m src.improve.apply --league ncaaf
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.improve.corrections import Correction  # noqa: E402
from src.improve.data import IMPROVE_OUT, LEAGUES, RAW_COLS, TWO_WAY, _normalize  # noqa: E402
from src.improve.loop import REGISTRY  # noqa: E402
from src.leagues import league_path  # noqa: E402
from src.models.prediction_freeze import PRE_KICKOFF, has_kicked_off, write_csv_like_original  # noqa: E402
from src.models.scoreline_models import moneyline_pick  # noqa: E402
from src.utils.probability_guard import guard_row  # noqa: E402
from src.utils.versioning import MODEL_VERSION, make_run_metadata, now_utc_iso  # noqa: E402

OUT = REPO_ROOT / "data" / "outputs"
MODEL_COLS = ["home_win_prob_model_only", "draw_prob_model_only", "away_win_prob_model_only"]
CORR_COLS = ["corrected_home_win", "corrected_draw", "corrected_away_win"]
LOG_COLUMNS = ["match_id", "kickoff_utc", "home_team", "away_team"] + RAW_COLS + CORR_COLS + ["correction_spec", "correction_refit_at", "logged_at"]


def champion(league_id: str) -> tuple[Correction, str]:
    path = REGISTRY / f"{league_id}.json"
    if not path.exists():
        return Correction("identity", league_id in TWO_WAY), ""
    c = json.loads(path.read_text())["champion"]
    return Correction.from_dict(c["params"]), c.get("refit_at", "")


def _close(a: np.ndarray, b: np.ndarray) -> bool:
    """Equal up to publishing precision: the probability guard re-normalizes
    the 4-decimal values, which can move one of them by 0.0001."""
    return bool(np.all(np.abs(a - b) < 1.5e-4))


def apply_league(league_id: str, now: str | None = None) -> int:
    path = OUT / league_path(league_id, "2026_27_match_predictions.csv")
    if not path.exists():
        return 0
    now = now or now_utc_iso()
    two_way = league_id in TWO_WAY
    corr, refit_at = champion(league_id)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    log_path = IMPROVE_OUT / f"{league_id}_prediction_log.csv"
    log = pd.read_csv(log_path, dtype=str, keep_default_na=False) if log_path.exists() else pd.DataFrame(columns=LOG_COLUMNS)
    log_by_id = {r["match_id"]: r for r in log.to_dict("records")}
    meta = make_run_metadata(prefix=f"improve_{league_id}", season="2026-27")

    todo = [i for i, r in df.iterrows() if r["status"] == "scheduled" and not has_kicked_off(r["kickoff_utc"], now)]
    if not todo:
        print(f"{league_id}: no upcoming predictions")
        return 0
    current = df.loc[todo, MODEL_COLS].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    raw = current.copy()
    for j, i in enumerate(todo):
        prev = log_by_id.get(df.at[i, "match_id"])
        if prev and all(prev.get(c) not in ("", None) for c in CORR_COLS + RAW_COLS):
            last_written = np.array([float(prev[c]) for c in CORR_COLS])
            if _close(current[j], last_written):
                raw[j] = [float(prev[c]) for c in RAW_COLS]
    # Uncertainty-aware simulations (src/uncertainty/run.py): for a league
    # whose backtest adopted them, each raw probability is first moved by
    # that match's 100,000-simulation shift (log simulated - log point),
    # then the champion correction applies. The log keeps the unshifted raw
    # output, so the shift is recomputed from it every run, never stacked.
    from src.uncertainty.run import simulation_shift
    from src.uncertainty.simulate import N_SIMULATIONS
    shifts = simulation_shift(league_id)
    base = _normalize(raw.copy(), two_way)
    simulated = np.zeros(len(todo), dtype=bool)
    for j, i in enumerate(todo):
        sh = shifts.get(df.at[i, "match_id"])
        if sh is not None and not two_way:
            z = np.log(np.clip(base[j], 1e-9, 1)) + sh
            base[j] = np.exp(z - z.max()) / np.exp(z - z.max()).sum()
            simulated[j] = True
    if simulated.any() and "n_simulations" not in df.columns:
        df["n_simulations"] = ""
    new = corr.apply(base, df.loc[todo, "home_team"].to_numpy(), df.loc[todo, "away_team"].to_numpy())
    new = np.round(new, 4)

    changed = 0
    for j, i in enumerate(todo):
        row = df.loc[i].to_dict()
        mid = row["match_id"]
        if "n_simulations" in df.columns:
            df.at[i, "n_simulations"] = str(N_SIMULATIONS) if simulated[j] else ""
            row["n_simulations"] = df.at[i, "n_simulations"]
        if not _close(current[j], new[j]):
            for c, v in zip(MODEL_COLS, new[j]):
                row[c] = str(v)
            if league_id not in TWO_WAY and row.get("market_blend_applied", "").lower() != "true":
                conf = float(new[j].max())
                row["moneyline_pick"] = moneyline_pick(*new[j], row["home_team"], row["away_team"])
                row["confidence"], row["upset_risk"] = str(round(conf, 4)), str(round(1 - conf, 4))
            row = guard_row(row, two_way=two_way)
            row.update(generated_at=now, run_id=meta.run_id, model_version=MODEL_VERSION, prediction_source=PRE_KICKOFF)
            for c in df.columns:
                df.at[i, c] = row.get(c, "")
            changed += 1
        log_by_id[mid] = {"match_id": mid, "kickoff_utc": row["kickoff_utc"], "home_team": row["home_team"],
                          "away_team": row["away_team"], **{c: str(round(v, 6)) for c, v in zip(RAW_COLS, raw[j])},
                          "correction_spec": corr.spec, "correction_refit_at": refit_at, "logged_at": now}
    if changed:
        write_csv_like_original(df, path)

    # Market-integrated probabilities follow the corrected model.
    from src.models.reblend_with_latest_odds import reblend_league
    reblend_league(league_id, now=now)

    # Log the model-only values as they now stand on disk (after the guard
    # and re-blend), so the next run recognises them and never corrects twice.
    final = pd.read_csv(path, dtype=str, keep_default_na=False).set_index("match_id")
    for mid, entry in log_by_id.items():
        if mid in final.index and entry.get("logged_at") == now:
            entry.update({c: final.at[mid, m] for c, m in zip(CORR_COLS, MODEL_COLS)})
    IMPROVE_OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(list(log_by_id.values()), columns=LOG_COLUMNS).sort_values("kickoff_utc").to_csv(log_path, index=False)
    print(f"{league_id}: correction '{corr.spec}' -> {changed} of {len(todo)} upcoming predictions changed")
    return changed


def main(leagues: list[str]) -> None:
    for lg in leagues:
        try:
            apply_league(lg)
        except Exception as exc:  # one league's failure must not stop the others
            print(f"{lg}: FAILED -- {exc!r}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", default=None)
    a = ap.parse_args()
    main([a.league] if a.league else LEAGUES)
