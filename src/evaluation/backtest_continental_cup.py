"""Rolling-origin backtest for a UEFA club competition (UCL, UEL or
UECL). UCL and UEL have real data back to 2017-18 (9 real cycles, mixing
the old group-stage format with the current 36-team Swiss-model league
phase; UEL's two oldest from ESPN); UECL back to its first season,
2021-22 (5 cycles, the three oldest from ESPN -- see
collect_continental_cup_historical.py).

Pooled-UEFA-history candidates (added 2026-12-10, UEL/UECL first):
the same club moves between the three competitions from season to
season -- 26 of UECL's 36 2026-27 clubs have UEFA history, but only 18
in UECL itself. "Dixon-Coles, pooled UEFA history" and "Elo-only,
pooled UEFA history" fit on every UCL+UEL+UECL match strictly before
each round (one shared team strength across competitions, one home
advantage), and score the same league-phase matches as every other
candidate. The pooled Dixon-Coles uses dixon_coles_fast.py (same model,
exact gradient -- ~225 clubs is too many parameters for the finite-
difference fitter). Scored as candidates like everything else here,
never assumed better. UCL got the same three candidates afterwards (same
definitions, same bar): the 50/50 pool won there too, 0.9013 vs Dixon-
Coles 0.9577, 9/9 seasons. Round 1 of each season after the first can be
fit on every real prior season's full real history (league phase +
knockout).

Walks forward through each competition's real LEAGUE-PHASE rounds only
(round_number <= league_phase_rounds, i.e. excluding the knockout
rounds that followed each historical season -- this backtest answers
"how good are our league-phase predictions," the only thing currently
being predicted for 2026-27): refits Dixon-Coles, Elo, and Simple
Poisson before each round using every real match strictly before it
(any stage, both competitions' real history), then scores that round's
league-phase matches. The real knockout matches are NOT scored (out of
scope) but DO feed every model's own continuous rating/fit, same as
any other real result.

Seeded from real domestic-league Elo where one exists (see
cross_competition_elo.py): even 7-9 real seasons is too thin to
estimate 36 teams' relative strength well from nothing, and a club
playing in one of the 5 domestic leagues this project tracks has a far
better-informed real prior than a flat 1500. Leak-free: the seed is
computed from domestic results strictly BEFORE this backtest's own
earliest real match, never "today." Only a partial fix -- a club from
an untracked domestic league (the majority of smaller-league entrants)
still starts flat.

Reuses domestic hyperparameters unchanged from config/model_config.yaml
-- there is nowhere near enough real data here to independently tune
them without overfitting to noise, same discipline as every other
thin-sample competition in this project.

Run: python -m src.evaluation.backtest_continental_cup --league ucl
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.backtest import brier_row, log_loss_row, rps, team_rolling_goal_avgs  # noqa: E402
from src.leagues import continental_cup_league_ids, league_path, load_league_config  # noqa: E402
from src.models.baselines import elo_only_probabilities, simple_poisson_baseline  # noqa: E402
from src.models.cross_competition_elo import cross_competition_seed_ratings  # noqa: E402
from src.models.dixon_coles_fast import fit_dixon_coles_model_fast  # noqa: E402
from src.models.elo_model import run_elo  # noqa: E402
from src.features.build_market_features import log_odds_average  # noqa: E402
from src.models.scoreline_models import fit_dixon_coles_model, outcome_probabilities, score_matrix  # noqa: E402

MODEL_CONFIG_PATH = REPO_ROOT / "config" / "model_config.yaml"
with open(MODEL_CONFIG_PATH) as _f:
    _MODEL_CFG = yaml.safe_load(_f)
HALF_LIFE_DAYS = _MODEL_CFG["dixon_coles"]["time_decay_half_life_days"]
L2_REG = _MODEL_CFG["dixon_coles"].get("l2_reg", 0.03)
ELO_K_FACTOR = _MODEL_CFG["elo"]["k_factor"]
ELO_HOME_ADVANTAGE = _MODEL_CFG["elo"]["home_advantage_elo_points"]

UEFA_CLUB_COMPETITIONS = ("ucl", "uel", "uecl")
# UCL added 2026-12-10, after the pooled candidates had been defined on
# UEL/UECL: a genuine out-of-sample test of them, which they passed.
POOLED_CANDIDATE_LEAGUES = ("ucl", "uel", "uecl")
MODEL_NAMES = {
    "dc": "Dixon-Coles (main model)", "elo": "Elo-only, flat start",
    "eloseeded": "Elo-only, domestic-Elo-seeded", "simplepoisson": "Simple Poisson baseline",
    "dcpooled": "Dixon-Coles, pooled UEFA history", "elopooled": "Elo-only, pooled UEFA history",
    "elodcpool": "Elo + pooled Dixon-Coles, 50/50 pool",
}
# The four candidates every UEFA competition has always had. A candidate
# added by the 2026-12-10 rebuild (the pooled ones and the 50/50 pool)
# is only SELECTED if it also clears this project's usual promotion bar
# against the best of these four: paired-bootstrap 95% CI on the
# log-loss gain excludes zero AND it wins a majority of seasons. Plain
# lowest-log-loss would let a 0.0003 edge (UEL's pooled Elo vs flat
# Elo) switch the live model on noise.
ORIGINAL_CANDIDATES = ("dc", "elo", "eloseeded", "simplepoisson")
COLUMN_PREFIX = {name: key for key, name in MODEL_NAMES.items()}


def select_model(comparison: pd.DataFrame, match_results: pd.DataFrame) -> tuple[str, dict | None]:
    """(selected model name, bootstrap result or None). `comparison` is
    sorted ascending by log loss."""
    from src.models.final_stacked_model import paired_bootstrap_significance
    best_original = next(m for m in comparison["model"] if COLUMN_PREFIX[m] in ORIGINAL_CANDIDATES)
    best = comparison.iloc[0]["model"]
    if best == best_original:
        return best, None
    sig = paired_bootstrap_significance(
        match_results[f"{COLUMN_PREFIX[best_original]}_log_loss"].to_numpy(),
        match_results[f"{COLUMN_PREFIX[best]}_log_loss"].to_numpy(),
        match_results["season"].to_numpy())
    sig["challenger"], sig["incumbent"] = best, best_original
    return (best if sig["ensemble_significant"] else best_original), sig
POOLED_COLUMNS = ["season", "match_id", "date", "home_team", "away_team", "home_goals", "away_goals", "competition"]


def load_pooled_uefa_history(include_current_season: bool = False) -> pd.DataFrame:
    """Every real UCL+UEL+UECL match on disk, one frame, oldest first.
    `include_current_season` adds each competition's real completed
    2026-27 league-phase results (live predictions only -- the backtest
    never needs them)."""
    frames = []
    for lid in UEFA_CLUB_COMPETITIONS:
        path = REPO_ROOT / "data" / "raw" / league_path(lid, "historical_matches.csv")
        if not path.exists():
            continue
        d = pd.read_csv(path, parse_dates=["date"])
        d["competition"] = lid
        frames.append(d[POOLED_COLUMNS])
        if include_current_season:
            fx_path = REPO_ROOT / "data" / "raw" / league_path(lid, "2026_27_fixtures.csv")
            rr_path = REPO_ROOT / "data" / "raw" / league_path(lid, "2026_27_real_results.csv")
            if fx_path.exists() and rr_path.exists():
                fx = pd.read_csv(fx_path)[["match_id", "date", "home_team", "away_team"]]
                rr = pd.read_csv(rr_path)[["match_id", "home_goals", "away_goals"]]
                cur = fx.merge(rr, on="match_id")
                cur["date"] = pd.to_datetime(cur["date"])
                cur["season"], cur["competition"] = "2026-27", lid
                frames.append(cur[POOLED_COLUMNS])
    return pd.concat(frames, ignore_index=True).sort_values("date", kind="stable").reset_index(drop=True)


def main(league_id: str) -> None:
    cfg = load_league_config(league_id)
    league_phase_rounds = (cfg.expected_fixture_count or 0) // (cfg.n_teams // 2)
    round_size = cfg.n_teams // 2

    historical_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv")
    out_match_results = REPO_ROOT / "data" / "outputs" / league_path(league_id, "backtest_match_results.csv")
    out_model_comparison = REPO_ROOT / "data" / "outputs" / league_path(league_id, "backtest_model_comparison.csv")
    out_report = REPO_ROOT / "reports" / f"{league_id}_model_selection_report.md"

    df = pd.read_csv(historical_path, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)
    teams = sorted(set(df["home_team"]) | set(df["away_team"]))

    # Flat-start Elo (no cross-competition prior) and domestic-seeded Elo
    # (see cross_competition_elo.py) are scored as TWO SEPARATE
    # candidates, not one assumed-better replacement -- the seed only
    # improved UCL's real backtest log loss (0.968 -> 0.946); it made
    # UEL/UECL's slightly WORSE (1.001 -> 1.010, 1.028 -> 1.034), almost
    # certainly because so few of their 36 teams (12 and 4, vs UCL's 21)
    # get a real domestic signal to seed from. Whichever wins each
    # competition's own real backtest is what predict_continental_cup_matches.py
    # and simulate_continental_cup_knockout.py actually use -- see
    # select_elo_variant() below.
    #
    # The seed, when used, is computed from domestic Elo AS OF the
    # EARLIEST real match in this backtest's own historical window, not
    # "today" -- using today's domestic form (which includes 2+ real
    # seasons after this backtest's data ends) to seed a 2024-25
    # continental prediction would be real data leakage and would make
    # this backtest's own reported numbers artificially optimistic. A
    # single static seed at the window's start is leak-free for every
    # round that follows it.
    domestic_seed = cross_competition_seed_ratings(as_of_date=df["date"].min())
    elo_run = run_elo(df, k_factor=ELO_K_FACTOR, home_advantage=ELO_HOME_ADVANTAGE)
    elo_pre = elo_run.history[["home_team", "away_team", "date", "home_elo_pre", "away_elo_pre"]]
    elo_seeded_run = run_elo(df, seed_ratings=domestic_seed, k_factor=ELO_K_FACTOR, home_advantage=ELO_HOME_ADVANTAGE)
    elo_seeded_pre = elo_seeded_run.history[["home_team", "away_team", "date", "home_elo_pre", "away_elo_pre"]]

    use_pooled = league_id in POOLED_CANDIDATE_LEAGUES
    if use_pooled:
        pooled = load_pooled_uefa_history()
        pooled_teams = sorted(set(pooled["home_team"]) | set(pooled["away_team"]))
        elo_pooled_pre = run_elo(pooled, k_factor=ELO_K_FACTOR, home_advantage=ELO_HOME_ADVANTAGE).history[
            ["home_team", "away_team", "date", "home_elo_pre", "away_elo_pre"]]

    league_phase = df[df["stage"] == "league_phase"].reset_index(drop=True)
    # (season, round_number) pairs in chronological order, league-phase only.
    round_keys = sorted(league_phase[["season", "round_number"]].drop_duplicates().itertuples(index=False, name=None))

    rows = []
    for season, round_number in round_keys:
        round_matches = league_phase[(league_phase["season"] == season) & (league_phase["round_number"] == round_number)]
        as_of_date = round_matches["date"].min()
        history_before = df[df["date"] < as_of_date]
        if history_before.empty or round_matches.empty:
            continue  # the very first round overall has no real prior data to fit on

        dc_fit = fit_dixon_coles_model(history_before, teams, as_of_date, half_life_days=HALF_LIFE_DAYS, l2_reg=L2_REG)
        league_avg_goals = float(pd.concat([history_before["home_goals"], history_before["away_goals"]]).mean())
        if use_pooled:
            # Cold start every round, never warm-started from the previous
            # round's fit: the very first rounds have only a handful of
            # pooled matches, rho runs to its -0.5 bound there, and tau's
            # clip leaves no gradient to climb back out -- a warm start
            # carried that degenerate fit through the whole backtest
            # (caught 2026-12-10: rho pinned at -0.5 for all 1,128 UEL rows).
            dcp_fit = fit_dixon_coles_model_fast(pooled[pooled["date"] < as_of_date], pooled_teams, as_of_date,
                                                 half_life_days=HALF_LIFE_DAYS, l2_reg=L2_REG)

        for _, m in round_matches.iterrows():
            home, away = m["home_team"], m["away_team"]
            actual = m["result"]

            lam = float(np.exp(dc_fit.home_advantage + dc_fit.attack[dc_fit.team_index[home]] - dc_fit.defense[dc_fit.team_index[away]]))
            mu = float(np.exp(dc_fit.attack[dc_fit.team_index[away]] - dc_fit.defense[dc_fit.team_index[home]]))
            matrix = score_matrix(lam, mu, dc_fit.rho)
            dc_h, dc_d, dc_a = outcome_probabilities(matrix)

            elo_row = elo_pre[(elo_pre["home_team"] == home) & (elo_pre["away_team"] == away) & (elo_pre["date"] == m["date"])]
            r_home, r_away = float(elo_row["home_elo_pre"].iloc[0]), float(elo_row["away_elo_pre"].iloc[0])
            elo_h, elo_d, elo_a = elo_only_probabilities(r_home, r_away, ELO_HOME_ADVANTAGE)

            elo_seeded_row = elo_seeded_pre[(elo_seeded_pre["home_team"] == home) & (elo_seeded_pre["away_team"] == away) & (elo_seeded_pre["date"] == m["date"])]
            rs_home, rs_away = float(elo_seeded_row["home_elo_pre"].iloc[0]), float(elo_seeded_row["away_elo_pre"].iloc[0])
            eloseeded_h, eloseeded_d, eloseeded_a = elo_only_probabilities(rs_home, rs_away, ELO_HOME_ADVANTAGE)

            h_gf, h_ga = team_rolling_goal_avgs(history_before, home)
            a_gf, a_ga = team_rolling_goal_avgs(history_before, away)
            sp_lam, sp_mu = simple_poisson_baseline(h_gf, h_ga, a_gf, a_ga, league_avg_goals)
            sp_matrix = score_matrix(sp_lam, sp_mu, rho=0.0)
            sp_h, sp_d, sp_a = outcome_probabilities(sp_matrix)

            dc_probs = {"home_win": dc_h, "draw": dc_d, "away_win": dc_a}
            elo_probs = {"home_win": elo_h, "draw": elo_d, "away_win": elo_a}
            eloseeded_probs = {"home_win": eloseeded_h, "draw": eloseeded_d, "away_win": eloseeded_a}
            sp_probs = {"home_win": sp_h, "draw": sp_d, "away_win": sp_a}

            pooled_cols = {}
            if use_pooled:
                hp, ap = dcp_fit.team_index[home], dcp_fit.team_index[away]
                p_lam = float(np.exp(dcp_fit.home_advantage + dcp_fit.attack[hp] - dcp_fit.defense[ap]))
                p_mu = float(np.exp(dcp_fit.attack[ap] - dcp_fit.defense[hp]))
                dcp = dict(zip(["home_win", "draw", "away_win"], outcome_probabilities(score_matrix(p_lam, p_mu, dcp_fit.rho))))
                ep_row = elo_pooled_pre[(elo_pooled_pre["home_team"] == home) & (elo_pooled_pre["away_team"] == away) & (elo_pooled_pre["date"] == m["date"])]
                elop = dict(zip(["home_win", "draw", "away_win"], elo_only_probabilities(
                    float(ep_row["home_elo_pre"].iloc[0]), float(ep_row["away_elo_pre"].iloc[0]), ELO_HOME_ADVANTAGE)))
                for key, probs in (("dcpooled", dcp), ("elopooled", elop)):
                    pooled_cols.update({
                        f"{key}_home_win": probs["home_win"], f"{key}_draw": probs["draw"], f"{key}_away_win": probs["away_win"],
                        f"{key}_log_loss": log_loss_row(probs, actual), f"{key}_brier": brier_row(probs, actual),
                        f"{key}_rps": rps(probs, actual),
                    })
                pooled_cols.update({"dcpooled_lambda": p_lam, "dcpooled_mu": p_mu, "dcpooled_rho": dcp_fit.rho})
                # Untuned 50/50 log-odds pool of flat-start Elo (this
                # competition's own history) and the pooled Dixon-Coles --
                # the same pooling rule the xG model and market blend use.
                mix = dict(zip(["home_win", "draw", "away_win"], log_odds_average([
                    (elo_h, elo_d, elo_a), (dcp["home_win"], dcp["draw"], dcp["away_win"])])))
                pooled_cols.update({
                    "elodcpool_home_win": mix["home_win"], "elodcpool_draw": mix["draw"], "elodcpool_away_win": mix["away_win"],
                    "elodcpool_log_loss": log_loss_row(mix, actual), "elodcpool_brier": brier_row(mix, actual),
                    "elodcpool_rps": rps(mix, actual),
                })

            rows.append({
                "season": season, "round_number": round_number, "date": m["date"].strftime("%Y-%m-%d"),
                "home_team": home, "away_team": away,
                "actual_home_goals": int(m["home_goals"]), "actual_away_goals": int(m["away_goals"]), "actual_result": actual,
                "dc_home_win": dc_h, "dc_draw": dc_d, "dc_away_win": dc_a,
                "dc_lambda": lam, "dc_mu": mu, "dc_rho": dc_fit.rho,
                "elo_home_win": elo_h, "elo_draw": elo_d, "elo_away_win": elo_a,
                "eloseeded_home_win": eloseeded_h, "eloseeded_draw": eloseeded_d, "eloseeded_away_win": eloseeded_a,
                "simplepoisson_home_win": sp_h, "simplepoisson_draw": sp_d, "simplepoisson_away_win": sp_a,
                "dc_log_loss": log_loss_row(dc_probs, actual), "dc_brier": brier_row(dc_probs, actual), "dc_rps": rps(dc_probs, actual),
                "elo_log_loss": log_loss_row(elo_probs, actual), "elo_brier": brier_row(elo_probs, actual), "elo_rps": rps(elo_probs, actual),
                "eloseeded_log_loss": log_loss_row(eloseeded_probs, actual), "eloseeded_brier": brier_row(eloseeded_probs, actual),
                "eloseeded_rps": rps(eloseeded_probs, actual),
                "simplepoisson_log_loss": log_loss_row(sp_probs, actual), "simplepoisson_brier": brier_row(sp_probs, actual),
                "simplepoisson_rps": rps(sp_probs, actual),
                **pooled_cols,
            })

    match_results = pd.DataFrame(rows)
    out_match_results.parent.mkdir(parents=True, exist_ok=True)
    match_results.to_csv(out_match_results, index=False)
    print(f"Wrote {len(match_results)} real scored backtest matches to {out_match_results}")

    comparison_rows = []
    for model in ["dc", "elo", "eloseeded", "simplepoisson"] + (["dcpooled", "elopooled", "elodcpool"] if use_pooled else []):
        comparison_rows.append({
            "model": MODEL_NAMES[model],
            "n_matches": len(match_results),
            "log_loss": match_results[f"{model}_log_loss"].mean(),
            "brier_score": match_results[f"{model}_brier"].mean(),
            "ranked_probability_score": match_results[f"{model}_rps"].mean(),
        })
    comparison = pd.DataFrame(comparison_rows).sort_values("log_loss").reset_index(drop=True)
    selected_model, selection_test = select_model(comparison, match_results)
    # `selected` is what predict_continental_cup_matches.select_primary_model
    # and the market-blend backtests read. The primary_* columns are the
    # selected model's own out-of-sample probabilities, for those
    # downstream backtests.
    comparison["selected"] = comparison["model"] == selected_model
    comparison.to_csv(out_model_comparison, index=False)
    sel_prefix = COLUMN_PREFIX[selected_model]
    for outcome in ("home_win", "draw", "away_win"):
        match_results[f"primary_{outcome}"] = match_results[f"{sel_prefix}_{outcome}"]
    match_results.to_csv(out_match_results, index=False)
    print(f"Wrote model comparison to {out_model_comparison}")

    best = comparison[comparison["selected"]].iloc[0]
    n_seeded = sum(1 for t in teams if t in domestic_seed)
    real_seasons = sorted(df["season"].unique())
    seasons_desc = (
        f"only {len(real_seasons)} real cycle{'s' if len(real_seasons) != 1 else ''} "
        f"({', '.join(real_seasons)}) to validate on"
    )
    format_desc = (
        f"the current {cfg.n_teams}-team Swiss-model league phase" if cfg.format == "swiss"
        else f"its real {cfg.n_teams}-team group-stage field"
    )
    out_report.parent.mkdir(parents=True, exist_ok=True)
    with open(out_report, "w") as f:
        f.write(f"# {cfg.display_name} Model Selection Report\n\n")
        f.write(
            f"**Genuinely thin backtest -- read with real caution.** {cfg.display_name} has {seasons_desc} "
            f"under {format_desc} -- versus 2,000+ real matches for each domestic league in this project. "
            f"This backtest scores {len(match_results)} real LEAGUE-PHASE matches (every league-phase round "
            f"after the very first, which has no real prior data to fit on); real knockout-round results "
            f"from the real historical cycle(s) feed every model's fit but are not themselves scored "
            f"(knockout-stage prediction is a separate, not-yet-built capability). Dixon-Coles/Elo/Simple-"
            f"Poisson hyperparameters are reused unchanged from the domestic config (config/model_config"
            f".yaml); there is not enough real data here to independently tune them without overfitting to "
            f"noise.\n\n"
        )
        f.write("## Model comparison (lower log loss / Brier / RPS is better)\n\n")
        f.write(comparison.to_markdown(index=False))
        if selection_test is None:
            f.write(f"\n\n## Selected model\n\n**{best['model']}** has the lowest backtest log loss "
                    f"({best['log_loss']:.4f}) and is used as the primary model for 2026-27 league-phase "
                    f"predictions.\n\n")
        else:
            t = selection_test
            verdict = ("clears the bar and is selected" if t["ensemble_significant"] else
                       f"does NOT clear the bar, so **{t['incumbent']}** stays selected")
            f.write(f"\n\n## Selected model\n\n**{best['model']}** is used as the primary model for 2026-27 "
                    f"league-phase predictions (log loss {best['log_loss']:.4f}).\n\n"
                    f"The lowest log loss belongs to **{t['challenger']}**, a candidate added in the 2026-12-10 "
                    f"rebuild, so it had to beat the best original candidate (**{t['incumbent']}**) on a paired "
                    f"bootstrap: gain {t['point_estimate']:+.4f}, 95% CI [{t['ci_low']:+.4f}, {t['ci_high']:+.4f}], "
                    f"better in {t['season_wins']}/{t['n_seasons']} seasons -- it {verdict}. The 50/50 pool's "
                    "weight is untuned (the same rule the xG model and market blend use), but the pool itself "
                    "was added after the single-model results above had been seen -- which is why a rebuild-era "
                    "candidate must clear the bootstrap bar rather than just post the lowest number.\n\n")
        f.write(
            "## Cross-competition Elo seed (src/models/cross_competition_elo.py)\n\n"
            f"{n_seeded} of this backtest's {len(teams)} real historical-window teams have a real domestic "
            f"Elo rating (EPL/La Liga/Serie A/Bundesliga/Ligue 1) to seed from; the rest start flat at 1500, "
            "same as before this existed. Scored as its own candidate (\"Elo-only, domestic-Elo-seeded\") "
            "above, not assumed better: the real backtest result is what decides whether this competition's "
            f"predictions actually use it -- {'it was selected here' if best['model'] == 'Elo-only, domestic-Elo-seeded' else 'it was NOT selected here, so no prediction uses the seed'}.\n\n"
        )
        if use_pooled:
            f.write(
                "## Pooled UEFA history (src/evaluation/backtest_continental_cup.py)\n\n"
                f"The two \"pooled UEFA history\" candidates fit on every UCL, UEL and UECL match before each round "
                f"({len(pooled):,} matches, {len(pooled_teams)} clubs in all), so a club's results in the other two "
                "competitions count toward its strength here. "
                + ("The selected model uses the pooled fit." if "pooled" in best["model"] else
                   "The selected model does not use the pooled fit, so live predictions use this competition's own history only.")
                + "\n\n"
            )
        f.write(
            "## Limitations\n\n"
            "- Sample size (see above) is far too small for isotonic calibration (this project's own "
            "500-match minimum) -- raw model probabilities are used uncalibrated.\n"
            "- No football-data.co.uk coverage exists for this competition, but a real model+market blend "
            "backtest does exist via ESPN's real pickcenter odds (collect_espn_continental_cup_odds.py, "
            f"backtest_continental_cup_market_blend.py) -- see reports/{league_id}_market_blend_report.md for "
            "whether that blend is actually significant for this competition; it is only applied in "
            "live predictions when it is.\n"
            f"- Time-decay half-life ({HALF_LIFE_DAYS:.0f} days) and all other hyperparameters are the "
            "domestic, club-football-tuned defaults, not independently validated for this competition's "
            "much sparser real match calendar.\n"
            "- The domestic-Elo seed only covers a club playing in one of the 5 domestic leagues this "
            "project tracks -- the majority of smaller-league entrants (and every non-European-covered "
            "country) get no real cross-competition signal at all.\n"
        )
    print(f"Wrote model selection report to {out_report}")


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", required=True, choices=continental_cup_league_ids(), dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
