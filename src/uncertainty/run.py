"""Backtest, adoption gate and live run for the uncertainty-aware
simulations (src/uncertainty/simulate.py). Soccer leagues only.

--backtest: walk-forward, refit every BLOCK_DAYS days on every match
  before the block (domestic: the league's own history; UEFA: pooled UCL/
  UEL/UECL history, which is what their live models use), then for each
  match in the block compare the single-fit ("point") probabilities with
  the 100,000-simulation ones (BACKTEST_SIMS here, to keep the run short --
  each simulation's probabilities are exact, so the Monte Carlo error is
  already negligible). Scored on 2019-20 onward (domestic, as the main
  backtest) / 2021-22 onward (UEFA) plus this season's finished matches.
  Adopted for a league when the simulations' log-loss gain has a one-sided
  paired-bootstrap p-value below 0.05 / 8 (Bonferroni across the 8 soccer
  leagues) AND they are better in a majority of seasons. Written to
  data/outputs/uncertainty/adoption.csv and reports/uncertainty_simulation_report.md.

--live: for every upcoming match, 100,000 simulations from a fit on all
  matches known now -> data/outputs/uncertainty/{league}_simulations.csv
  (point and simulated probabilities). src/improve/apply.py then, for an
  adopted league only, moves each published model probability by the
  simulations' own shift (log simulated - log point), so the live model
  keeps everything else it uses (calibration, xG, promoted-team
  adjustment) and gains the uncertainty softening.

Run: python -m src.uncertainty.run --backtest
     python -m src.uncertainty.run --live
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path  # noqa: E402
from src.models.dixon_coles_fast import fit_dixon_coles_model_fast  # noqa: E402
from src.uncertainty import simulate as S  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

DOMESTIC = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1"]
UEFA = ["ucl", "uel", "uecl"]
LEAGUES = DOMESTIC + UEFA
BLOCK_DAYS = 28
BACKTEST_SIMS = 20_000
ALPHA = 0.05
N_BOOT = 4000
SEED = 20261214
OUT = REPO_ROOT / "data" / "outputs" / "uncertainty"
REPORT = REPO_ROOT / "reports" / "uncertainty_simulation_report.md"
_CFG = yaml.safe_load(open(REPO_ROOT / "config" / "model_config.yaml"))["dixon_coles"]
HALF_LIFE, L2 = _CFG["time_decay_half_life_days"], _CFG.get("l2_reg", 0.03)
RESULT = {"home_win": 0, "draw": 1, "away_win": 2}


def _current_season(league_id: str) -> pd.DataFrame:
    p = pd.read_csv(REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv"))
    p = p[(p["status"] == "completed") & p["actual_home_goals"].notna()]
    return pd.DataFrame({"season": "2026-27", "date": pd.to_datetime(p["date"]), "home_team": p["home_team"],
                         "away_team": p["away_team"], "home_goals": p["actual_home_goals"].astype(int),
                         "away_goals": p["actual_away_goals"].astype(int)})


def history(league_id: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(fit pool, this league's own matches), both including this season's
    finished matches."""
    cols = ["season", "date", "home_team", "away_team", "home_goals", "away_goals"]
    if league_id in UEFA:
        from src.evaluation.backtest_continental_cup import load_pooled_uefa_history
        pool = load_pooled_uefa_history(include_current_season=True)
        own = pool[pool["competition"] == league_id][cols]
        return pool[cols], own
    h = pd.read_csv(REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv"), parse_dates=["date"])[cols]
    both = pd.concat([h, _current_season(league_id)], ignore_index=True).sort_values("date", kind="stable")
    return both, both


def backtest_league(league_id: str, rng: np.random.Generator) -> pd.DataFrame:
    pool, own = history(league_id)
    teams = sorted(set(pool["home_team"]) | set(pool["away_team"]))
    start = pd.Timestamp("2019-07-01" if league_id in DOMESTIC else "2021-07-01")
    evalset = own[own["date"] >= start].copy()
    evalset["result"] = np.select([evalset["home_goals"] > evalset["away_goals"], evalset["home_goals"] == evalset["away_goals"]], [0, 1], 2)
    rows = []
    t = start
    while t <= evalset["date"].max():
        block = evalset[(evalset["date"] >= t) & (evalset["date"] < t + pd.Timedelta(days=BLOCK_DAYS))]
        if len(block):
            fit = fit_dixon_coles_model_fast(pool[pool["date"] < t], teams, t, half_life_days=HALF_LIFE, l2_reg=L2)
            sds = S.strength_sd(fit)
            for m in block.itertuples(index=False):
                pt = S.point_probs(fit, m.home_team, m.away_team)
                sim = S.simulate(fit, m.home_team, m.away_team, rng, n=BACKTEST_SIMS, sds=sds)
                y = int(m.result)
                rows.append({"league": league_id, "season": m.season, "date": m.date, "home_team": m.home_team,
                             "away_team": m.away_team, "result": y,
                             "point_home_win": pt[0], "point_draw": pt[1], "point_away_win": pt[2],
                             "sim_home_win": sim[0], "sim_draw": sim[1], "sim_away_win": sim[2],
                             "point_log_loss": -np.log(max(pt[y], 1e-12)), "sim_log_loss": -np.log(max(sim[y], 1e-12))})
        t += pd.Timedelta(days=BLOCK_DAYS)
    return pd.DataFrame(rows)


def live_model_backtest(league_id: str) -> pd.DataFrame:
    """The PUBLISHED model's own walk-forward probabilities: UEFA -> the
    selected model (primary_*), domestic -> Dixon-Coles (dc_*, uncalibrated)."""
    b = pd.read_csv(REPO_ROOT / "data" / "outputs" / league_path(league_id, "backtest_match_results.csv"), parse_dates=["date"])
    col = "primary" if "primary_home_win" in b.columns else "dc"
    return b[["date", "home_team", "away_team", f"{col}_home_win", f"{col}_draw", f"{col}_away_win"]].rename(
        columns={f"{col}_home_win": "live_home_win", f"{col}_draw": "live_draw", f"{col}_away_win": "live_away_win"})


def transfer_test(league_id: str, d: pd.DataFrame, rng: np.random.Generator) -> dict:
    """Live model + the simulations' shift vs the live model alone, on the
    matches both backtests scored -- what publishing would actually change."""
    m = d.merge(live_model_backtest(league_id), on=["date", "home_team", "away_team"], how="inner")
    live = np.clip(m[["live_home_win", "live_draw", "live_away_win"]].to_numpy(float), 1e-9, 1)
    shift = (np.log(np.clip(m[["sim_home_win", "sim_draw", "sim_away_win"]].to_numpy(float), 1e-9, 1))
             - np.log(np.clip(m[["point_home_win", "point_draw", "point_away_win"]].to_numpy(float), 1e-9, 1)))
    z = np.log(live) + shift
    shifted = np.exp(z - z.max(axis=1, keepdims=True))
    shifted /= shifted.sum(axis=1, keepdims=True)
    y = m["result"].to_numpy(int)
    idx = np.arange(len(y))
    gain = -np.log(live[idx, y] / live[idx].sum(axis=1)) + np.log(shifted[idx, y])
    boot = gain[rng.integers(0, len(gain), size=(N_BOOT, len(gain)))].mean(axis=1) if len(gain) else np.array([0.0])
    seasons = pd.Series(gain).groupby(m["season"].to_numpy()).mean()
    p = float((boot <= 0).mean())
    return {"n_live": len(m), "live_gain": float(gain.mean()) if len(gain) else np.nan,
            "live_ci_low": float(np.percentile(boot, 2.5)), "live_ci_high": float(np.percentile(boot, 97.5)),
            "live_p": p, "live_seasons_better": f"{int((seasons > 0).sum())}/{len(seasons)}",
            "adopted": bool(len(gain) and gain.mean() > 0 and p < ALPHA / len(LEAGUES) and (seasons > 0).mean() > 0.5)}


def run_backtest() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    summary = []
    for lg in LEAGUES:
        d = backtest_league(lg, rng)
        d.to_csv(OUT / f"{lg}_backtest.csv", index=False)
        gain = (d["point_log_loss"] - d["sim_log_loss"]).to_numpy()
        boot = gain[rng.integers(0, len(gain), size=(N_BOOT, len(gain)))].mean(axis=1)
        p = float((boot <= 0).mean())
        seasons = d.assign(g=gain).groupby("season")["g"].mean()
        tt = transfer_test(lg, d, rng)
        summary.append({"league": lg, "n_matches": len(d), "point_log_loss": d["point_log_loss"].mean(),
                        "sim_log_loss": d["sim_log_loss"].mean(), "mean_gain": gain.mean(),
                        "ci_low": np.percentile(boot, 2.5), "ci_high": np.percentile(boot, 97.5), "p_one_sided": p,
                        "seasons_better": f"{int((seasons > 0).sum())}/{len(seasons)}", **tt,
                        "generated_at": now_utc_iso()})
        s = summary[-1]
        print(f"{lg:10} DC: gain {s['mean_gain']:+.4f} CI [{s['ci_low']:+.4f}, {s['ci_high']:+.4f}] seasons {s['seasons_better']} | "
              f"published model (n={tt['n_live']}): gain {tt['live_gain']:+.4f} CI [{tt['live_ci_low']:+.4f}, {tt['live_ci_high']:+.4f}] "
              f"p={tt['live_p']:.4f} seasons {tt['live_seasons_better']} adopted={tt['adopted']}")
    df = pd.DataFrame(summary)
    df.to_csv(OUT / "adoption.csv", index=False)
    lines = ["# Uncertainty-aware simulations: backtest", "",
             "Every soccer match since 2019-20 (UEFA: 2021-22) plus this season's finished ones, walk-forward (refit every "
             f"{BLOCK_DAYS} days on earlier matches only). 'Point' = one Dixon-Coles fit's exact probabilities; 'simulations' = "
             "the same fit with each team's strength drawn from its uncertainty in every simulation (src/uncertainty/simulate.py; "
             f"{BACKTEST_SIMS:,} simulations per match here, {S.N_SIMULATIONS:,} live). Log loss, lower is better. Adopted when "
             f"the gain is significant ON THE PUBLISHED MODEL (one-sided paired bootstrap, p < {ALPHA}/{len(LEAGUES)}, Bonferroni) "
             "and better in most seasons: the simulations' shift (log simulated - log point) applied to the league's own "
             "walk-forward published-model probabilities (UEFA: the selected model; domestic: Dixon-Coles) vs those "
             "probabilities alone. (Added after the first run showed a large Dixon-Coles gain for UECL turning a cautious "
             "Elo model even more cautious -- e.g. Lincoln Red Imps 12% -> 21% at Monaco.)", "",
             "| League | Matches | DC point | DC simulations | DC gain [95% CI] | Published-model matches | Published-model gain [95% CI] | p | Seasons better | Adopted |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    lines += [f"| {r.league} | {r.n_matches} | {r.point_log_loss:.4f} | {r.sim_log_loss:.4f} | {r.mean_gain:+.4f} [{r.ci_low:+.4f}, {r.ci_high:+.4f}] | "
              f"{r.n_live} | {r.live_gain:+.4f} [{r.live_ci_low:+.4f}, {r.live_ci_high:+.4f}] | {r.live_p:.4f} | {r.live_seasons_better} | "
              f"{'yes' if r.adopted else 'no'} |" for r in df.itertuples()]
    REPORT.write_text("\n".join(lines) + "\n")
    return df


def adopted(league_id: str) -> bool:
    path = OUT / "adoption.csv"
    if not path.exists():
        return False
    a = pd.read_csv(path).set_index("league")
    return league_id in a.index and bool(a.at[league_id, "adopted"])


def run_live() -> None:
    rng = np.random.default_rng()
    now = pd.Timestamp(now_utc_iso())
    OUT.mkdir(parents=True, exist_ok=True)
    for lg in LEAGUES:
        pool, _ = history(lg)
        p = pd.read_csv(REPO_ROOT / "data" / "outputs" / league_path(lg, "2026_27_match_predictions.csv"))
        up = p[(p["status"] == "scheduled") & (pd.to_datetime(p["kickoff_utc"], utc=True) > now)]
        teams = sorted(set(pool["home_team"]) | set(pool["away_team"]) | set(up["home_team"]) | set(up["away_team"]))
        fit = fit_dixon_coles_model_fast(pool, teams, now.tz_localize(None).normalize(), half_life_days=HALF_LIFE, l2_reg=L2)
        sds = S.strength_sd(fit)
        rows = []
        for m in up.itertuples(index=False):
            pt = S.point_probs(fit, m.home_team, m.away_team)
            sim = S.simulate(fit, m.home_team, m.away_team, rng, sds=sds)
            rows.append({"match_id": m.match_id, "n_simulations": S.N_SIMULATIONS,
                         "point_home_win": pt[0], "point_draw": pt[1], "point_away_win": pt[2],
                         "sim_home_win": sim[0], "sim_draw": sim[1], "sim_away_win": sim[2], "generated_at": now_utc_iso()})
        pd.DataFrame(rows).round(6).to_csv(OUT / f"{lg}_simulations.csv", index=False)
        print(f"{lg:10} {len(rows)} upcoming matches x {S.N_SIMULATIONS:,} simulations (adopted: {adopted(lg)})")


def simulation_shift(league_id: str) -> dict[str, np.ndarray]:
    """{match_id: log(simulated) - log(point)} for an adopted league, else {}."""
    path = OUT / f"{league_id}_simulations.csv"
    if not adopted(league_id) or not path.exists():
        return {}
    s = pd.read_csv(path)
    pt = np.log(np.clip(s[["point_home_win", "point_draw", "point_away_win"]].to_numpy(float), 1e-9, 1))
    sm = np.log(np.clip(s[["sim_home_win", "sim_draw", "sim_away_win"]].to_numpy(float), 1e-9, 1))
    return dict(zip(s["match_id"], sm - pt))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backtest", action="store_true")
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    if a.backtest:
        run_backtest()
    if a.live:
        run_live()
