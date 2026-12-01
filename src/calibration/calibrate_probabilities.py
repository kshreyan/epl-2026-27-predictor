"""Isotonic probability calibration, fit on real backtest predictions.

Raw Dixon-Coles win/draw/loss probabilities are not guaranteed to be
well-calibrated (e.g. the model may be systematically over- or
under-confident on favorites). We fit one isotonic regressor per
outcome class (home_win/draw/away_win) mapping raw predicted
probability -> empirical frequency of that outcome in the real
backtest, using `data/outputs/epl_backtest_match_results.csv`
(src/evaluation/backtest.py output). Calibrated probabilities are then
renormalized to sum to 1 across the three classes.

Run: python -m src.calibration.calibrate_probabilities
(requires backtest to have been run first)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.leagues import league_path, load_league_config  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]


def _paths(league_id: str) -> dict:
    out = REPO_ROOT / "data" / "outputs"
    return {
        "backtest": out / league_path(league_id, "backtest_match_results.csv"),
        "out_report": out / league_path(league_id, "2026_27_calibration_report.md"),
        "out_reliability": out / league_path(league_id, "2026_27_reliability_tables.csv"),
        "out_curves": out / league_path(league_id, "2026_27_calibration_curves.csv"),
        "out_summary": out / league_path(league_id, "2026_27_calibration_summary.csv"),
    }


CLASSES = ["home_win", "draw", "away_win"]
N_BINS = 10
MIN_SAMPLES_FOR_ISOTONIC = 500


def fit_calibrators(backtest_df: pd.DataFrame, classes: list[str] = CLASSES, raw_col_prefix: str = "dc_") -> dict[str, IsotonicRegression | None]:
    """`raw_col_prefix` lets a non-soccer caller (e.g. NFL's real
    point-margin-model columns, prefixed `pm_` in
    nfl_backtest_match_results.csv, not Dixon-Coles' `dc_`) reuse this
    same isotonic-calibration machinery without duplicating it --
    `classes` likewise lets a 2-outcome sport (no real draw) skip the
    draw class entirely rather than calibrating a column that doesn't
    exist for it."""
    calibrators = {}
    for cls in classes:
        raw = backtest_df[f"{raw_col_prefix}{_col_suffix(cls)}"]
        target = (backtest_df["actual_result"] == cls).astype(int)
        if len(backtest_df) < MIN_SAMPLES_FOR_ISOTONIC:
            calibrators[cls] = None  # not enough data: fall back to raw probabilities
            continue
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        iso.fit(raw, target)
        calibrators[cls] = iso
    return calibrators


def _col_suffix(cls: str) -> str:
    return {"home_win": "home_win", "draw": "draw", "away_win": "away_win"}[cls]


# Isotonic regression outputs exactly 0 or 1 in a bin with no (or only)
# successes, publishing outcomes as impossible/certain -- e.g. an EPL
# away win at 0.0 -- and making any such upset an infinite log loss.
# Applied here, at prediction time, so already-pickled calibrators are
# covered too. 0.5% either side is a floor real upsets justify.
PROBABILITY_FLOOR = 0.005


def apply_calibration(calibrators: dict, raw_probs: dict[str, float], classes: list[str] = CLASSES) -> dict[str, float]:
    calibrated = {}
    for cls in classes:
        cal = calibrators.get(cls)
        raw = raw_probs[cls]
        value = float(cal.predict([raw])[0]) if cal is not None else raw
        calibrated[cls] = min(max(value, PROBABILITY_FLOOR), 1 - PROBABILITY_FLOOR)
    total = sum(calibrated.values())
    if total <= 0:
        return {cls: 1 / len(classes) for cls in classes}
    return {cls: v / total for cls, v in calibrated.items()}


def _reliability_table(backtest_df: pd.DataFrame, cls: str, raw_col_prefix: str = "dc_") -> pd.DataFrame:
    raw = backtest_df[f"{raw_col_prefix}{_col_suffix(cls)}"]
    target = (backtest_df["actual_result"] == cls).astype(int)
    bins = np.linspace(0, 1, N_BINS + 1)
    bin_idx = np.clip(np.digitize(raw, bins) - 1, 0, N_BINS - 1)
    rows = []
    for b in range(N_BINS):
        mask = bin_idx == b
        n = int(mask.sum())
        rows.append({
            "outcome_class": cls,
            "bin_lower": round(bins[b], 2),
            "bin_upper": round(bins[b + 1], 2),
            "n_matches": n,
            "mean_predicted_probability": round(float(raw[mask].mean()), 4) if n else "",
            "empirical_frequency": round(float(target[mask].mean()), 4) if n else "",
        })
    return pd.DataFrame(rows)


def expected_calibration_error(backtest_df: pd.DataFrame, calibrators: dict, classes: list[str] = CLASSES, raw_col_prefix: str = "dc_") -> float:
    """ECE on the top predicted class, using calibrated probabilities."""
    errors, weights = [], []
    for _, row in backtest_df.iterrows():
        raw_probs = {cls: row[f"{raw_col_prefix}{_col_suffix(cls)}"] for cls in classes}
        cal_probs = apply_calibration(calibrators, raw_probs, classes=classes)
        top_cls = max(cal_probs, key=cal_probs.get)
        confidence = cal_probs[top_cls]
        correct = 1.0 if row["actual_result"] == top_cls else 0.0
        errors.append((confidence, correct))
    df = pd.DataFrame(errors, columns=["confidence", "correct"])
    bins = np.linspace(0, 1, N_BINS + 1)
    bin_idx = np.clip(np.digitize(df["confidence"], bins) - 1, 0, N_BINS - 1)
    ece = 0.0
    n_total = len(df)
    for b in range(N_BINS):
        mask = bin_idx == b
        n = mask.sum()
        if n == 0:
            continue
        avg_conf = df.loc[mask, "confidence"].mean()
        avg_acc = df.loc[mask, "correct"].mean()
        ece += (n / n_total) * abs(avg_conf - avg_acc)
    return float(ece)


def main(league_id: str = "epl") -> None:
    paths = _paths(league_id)
    if not paths["backtest"].exists():
        raise FileNotFoundError(f"{paths['backtest']} not found -- run src/evaluation/backtest.py first")
    backtest_df = pd.read_csv(paths["backtest"])

    calibrators = fit_calibrators(backtest_df)
    method_used = "isotonic" if all(c is not None for c in calibrators.values()) else "raw_fallback_insufficient_samples"

    reliability_tables = pd.concat([_reliability_table(backtest_df, cls) for cls in CLASSES], ignore_index=True)
    paths["out_reliability"].parent.mkdir(parents=True, exist_ok=True)
    reliability_tables.to_csv(paths["out_reliability"], index=False)

    curve_rows = []
    for cls in CLASSES:
        cal = calibrators.get(cls)
        grid = np.linspace(0, 1, 21)
        calibrated_grid = cal.predict(grid) if cal is not None else grid
        for raw_p, cal_p in zip(grid, calibrated_grid):
            curve_rows.append({"outcome_class": cls, "raw_probability": round(float(raw_p), 3), "calibrated_probability": round(float(cal_p), 4)})
    pd.DataFrame(curve_rows).to_csv(paths["out_curves"], index=False)

    ece = expected_calibration_error(backtest_df, calibrators)
    raw_log_loss = backtest_df["dc_log_loss"].mean()

    calibrated_losses = []
    for _, row in backtest_df.iterrows():
        raw_probs = {cls: row[f"dc_{_col_suffix(cls)}"] for cls in CLASSES}
        cal_probs = apply_calibration(calibrators, raw_probs)
        p = max(cal_probs[row["actual_result"]], 1e-12)
        calibrated_losses.append(-np.log(p))
    calibrated_log_loss = float(np.mean(calibrated_losses))

    # A small structured artifact for downstream consumers (the dashboard
    # JSON builder) that don't want to regex the markdown report for the
    # ECE number.
    pd.DataFrame([{
        "method": method_used, "ece": round(ece, 4),
        "raw_log_loss": round(float(raw_log_loss), 4), "calibrated_log_loss": round(calibrated_log_loss, 4),
        "n_matches": len(backtest_df), "generated_at": now_utc_iso(),
    }]).to_csv(paths["out_summary"], index=False)

    with open(paths["out_report"], "w") as f:
        f.write(f"# {load_league_config(league_id).display_name} 2026-27 Calibration Report (Phase 1)\n\n")
        f.write(f"Generated: {now_utc_iso()}\n\n")
        f.write(f"Calibration method: **{method_used}** (isotonic regression per outcome class, "
                f"fit on {len(backtest_df)} real backtest matches; minimum {MIN_SAMPLES_FOR_ISOTONIC} "
                f"samples required per class).\n\n")
        f.write("## Headline numbers\n\n")
        f.write(f"- Raw Dixon-Coles mean log loss: {raw_log_loss:.4f}\n")
        f.write(f"- Calibrated mean log loss: {calibrated_log_loss:.4f}\n")
        f.write(f"- Expected Calibration Error (top-class, 10 bins): {ece:.4f}\n\n")
        f.write(f"## Reliability tables\n\nSee `{paths['out_reliability'].name}` for the full per-bin breakdown "
                "(predicted probability vs. real empirical frequency) for each outcome class.\n\n")
        f.write("## Limitations\n\n"
                "- Backtest sample size (see above) is modest for 3-way isotonic calibration; bins with very "
                "few matches should be read with caution (see `n_matches` column in the reliability table).\n"
                "- Calibration is fit once on the full backtest window rather than with a separate held-out "
                "calibration fold, which can slightly overstate calibration quality; a proper train/calibrate/"
                "test split is a planned improvement.\n")
    print(f"Wrote calibration report ({method_used}, ECE={ece:.4f}) to {paths['out_report']}")


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", default="epl", dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
