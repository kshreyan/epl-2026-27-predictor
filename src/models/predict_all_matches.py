"""Generate model-only predictions for real 2026-27 fixtures.

Mode: `preseason_mode` when run as a script (today, 2026-08-18, is
before kickoff on 2026-08-21 -- see spec section 6). Market odds,
injury reports, and lineup data are all genuinely unavailable for this
season (see config/data_sources.yaml), so `market_available`,
`injury_data_available`, and `lineup_data_available` are False on
every row and the `*_market_integrated_*` columns are left blank
rather than duplicating the model-only numbers under a misleading
label.

1X2 win/draw/loss probabilities come from the stacked ensemble
(src/models/final_stacked_model.py) only when its edge over Dixon-Coles
alone is statistically significant -- a paired-bootstrap 95% CI on the
log-loss difference that excludes zero AND a majority-of-seasons win,
checked fresh on every run, not hardcoded. On the real backtest this
is currently NOT the case (95% CI [-0.0021, +0.0087], wins 3/7
seasons -- see reports/epl_2026_27_ensemble_report.md), so predictions
fall back to isotonic-calibrated Dixon-Coles alone. An earlier version
of this pipeline used a raw point-estimate comparison and briefly
declared the ensemble primary on a 0.003 log-loss gap that turned out
to be within bootstrap noise -- fixed by requiring the stronger
criterion above. The predicted scoreline, top-10 scorelines, and
expected goals always come from Dixon-Coles' own joint distribution
regardless of which model wins the 1X2 comparison, because the
ensemble has no scoreline model of its own -- only a win/draw/loss
classifier. The full-season Monte Carlo simulation
(src/simulation/simulate_full_season.py) also always uses Dixon-Coles'
joint scoreline distribution for the same reason.

`build_model_context()` and `predict_fixtures()` are the reusable
pieces src/update_after_matchweek.py calls to re-predict the remaining
fixtures after a real matchweek's results are locked in, so the
weekly-update engine is not a second, drifting copy of this logic.

Run: python -m src.models.predict_all_matches
(requires backtest + calibration to have been run first)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.calibration.calibrate_probabilities import apply_calibration, fit_calibrators  # noqa: E402
from src.evaluation.backtest import team_rolling_goal_avgs  # noqa: E402
from src.utils.probability_guard import guard_rows  # noqa: E402
from src.evaluation.prediction_ledger import (  # noqa: E402
    append_to_ledger,
    load_combined_match_odds,
    load_live_spread_totals_odds,
)
from src.evaluation.recalibration_gate import apply_challenger, load_active_calibrators  # noqa: E402
from src.features.build_market_features import log_odds_average_binary  # noqa: E402
from src.features.build_schedule_congestion_features import build_schedule_congestion_features  # noqa: E402
from src.models.baselines import (  # noqa: E402
    elo_only_probabilities,
    previous_season_table_baseline,
    simple_poisson_baseline,
)
from src.models.elo_model import compute_promoted_team_elo_offset, run_elo  # noqa: E402
from src.models.final_stacked_model import BASE_MODELS, CLASSES, fit_final_meta_learner  # noqa: E402
from src.models.market_blend_model import evaluate_market_blend  # noqa: E402
from src.models.spread_totals_blend_model import evaluate_spread_totals_blends  # noqa: E402
from src.models.promoted_team_adjustment import (  # noqa: E402
    compute_promoted_team_history,
    compute_promoted_team_rating_distribution,
    summarize_promoted_team_baseline,
)
from src.models.scoreline_models import (  # noqa: E402
    apply_promoted_team_adjustment,
    asian_handicap_home_cover_probability,
    btts_pick,
    btts_probability,
    fit_dixon_coles_model,
    match_lambdas,
    model_fair_handicap_line,
    moneyline_pick,
    outcome_probabilities,
    score_matrix,
    scoreline_entropy,
    spread_pick,
    top_n_scorelines,
    total_goals_probabilities,
    totals_pick,
)
from src.leagues import league_path, load_league_config  # noqa: E402
from src.models.blend_weight import load_market_weight, pool_one  # noqa: E402
from src.models.prediction_freeze import source_from_timestamps  # noqa: E402
from src.models.xg_model import load_xg, team_ratings, xg_adopted  # noqa: E402
from src.models.xg_model import match_probabilities as xg_match_probabilities  # noqa: E402
from src.models.promoted_team_adjustment import derive_promoted_teams  # noqa: E402
from src.utils.versioning import (  # noqa: E402
    DATA_VERSION,
    FEATURE_VERSION,
    MODEL_VERSION,
    log_experiment,
    make_run_metadata,
    now_utc_iso,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TOTAL_GOALS_LINE = 2.5  # the standard real-market line when no real total-goals line is available


def _paths(league_id: str) -> dict:
    """All file paths this module reads/writes, for a given league.
    `league_id="epl"` reproduces this project's exact original file
    paths -- no migration for already-live data."""
    raw = REPO_ROOT / "data" / "raw"
    out = REPO_ROOT / "data" / "outputs"
    return {
        "historical": raw / f"{league_id}_historical_matches.csv",
        "fixtures": raw / league_path(league_id, "2026_27_fixtures.csv"),
        "backtest": out / league_path(league_id, "backtest_match_results.csv"),
        "model_config": REPO_ROOT / "config" / "model_config.yaml",
        "out_predictions": out / league_path(league_id, "2026_27_match_predictions.csv"),
        "ledger": out / league_path(league_id, "2026_27_prediction_ledger.csv"),
        "match_odds": raw / league_path(league_id, "2026_27_match_odds.csv"),
        "real_odds": raw / league_path(league_id, "2026_27_real_odds.csv"),
        "active_calibrators": REPO_ROOT / "model_registry" / (
            "active_calibrators.pkl" if league_id == "epl" else f"{league_id}_active_calibrators.pkl"
        ),
        "out_explanations": out / league_path(league_id, "2026_27_match_explanations.csv"),
    }

PREDICTION_COLUMNS = [
    "match_id", "season", "matchweek", "date", "kickoff_utc", "home_team", "away_team", "stadium", "status",
    "prediction_mode", "actual_home_goals", "actual_away_goals", "actual_result",
    "home_expected_goals_model_only", "away_expected_goals_model_only",
    "home_expected_goals_market_integrated", "away_expected_goals_market_integrated",
    "predicted_score_model_only", "predicted_score_market_integrated",
    "predicted_result_model_only", "predicted_result_market_integrated",
    "home_win_prob_model_only", "draw_prob_model_only", "away_win_prob_model_only", "moneyline_pick",
    "dc_raw_home_win_prob", "dc_raw_draw_prob", "dc_raw_away_win_prob",
    "home_win_prob_market_integrated", "draw_prob_market_integrated", "away_win_prob_market_integrated",
    "top_10_scorelines_model_only_json", "top_10_scorelines_market_integrated_json",
    "btts_yes_prob_model_only", "btts_no_prob_model_only", "btts_pick",
    "total_goals_line_model_only", "over_prob_model_only", "under_prob_model_only", "totals_blend_applied", "totals_pick",
    "handicap_line_model_only", "home_cover_prob_model_only", "away_cover_prob_model_only", "handicap_blend_applied", "spread_pick",
    "market_available", "closing_market_available", "market_blend_applied", "squad_data_available", "injury_data_available", "lineup_data_available",
    "home_key_absences_count", "away_key_absences_count",
    "home_expected_lineup_strength", "away_expected_lineup_strength",
    "rest_day_diff", "congestion_diff", "model_market_disagreement", "confidence", "upset_risk",
    "data_quality_score", "run_id", "data_version", "feature_version", "model_version", "generated_at",
    "prediction_source",
]

# Documented data-quality scoring: start at 1.0, subtract a fixed penalty
# for each genuinely-unavailable data category (see config/data_sources.yaml).
DATA_QUALITY_PENALTIES = {"market": 0.25, "injury": 0.25, "lineup": 0.20, "squad_transfer": 0.10}
DATA_QUALITY_SCORE = round(1.0 - sum(DATA_QUALITY_PENALTIES.values()), 2)


def result_from_score(home_goals: int, away_goals: int) -> str:
    if home_goals > away_goals:
        return "home_win"
    if home_goals < away_goals:
        return "away_win"
    return "draw"


def build_model_context(
    df_clean: pd.DataFrame, universe: list[str], model_cfg: dict, as_of_date: pd.Timestamp,
    active_calibrators_path: Path | None = None, promoted_teams: list[str] | None = None,
    league_id: str = "epl", backtest_path: Path | None = None,
) -> dict:
    """Fits Dixon-Coles + Elo on `df_clean` (real historical data, optionally
    extended with locked-in real 2026-27 results for a weekly update) and,
    if a backtest exists, the isotonic calibrators and stacked ensemble.
    Returns a context dict consumed by `predict_fixtures`.

    `promoted_teams` defaults to EPL's real current 3 clubs (Coventry
    City, Ipswich Town, Hull City) only when omitted AND league_id is
    "epl", for backward compatibility with existing callers -- every
    other league must pass its own real promoted-club list (see
    `derive_promoted_teams`)."""
    if promoted_teams is None:
        if league_id != "epl":
            raise ValueError(f"promoted_teams must be passed explicitly for league_id='{league_id}'")
        promoted_teams = ["Coventry City", "Ipswich Town", "Hull City"]
    paths = _paths(league_id)
    backtest_path = backtest_path if backtest_path is not None else paths["backtest"]
    promoted_elo_offset, n_events = compute_promoted_team_elo_offset(df_clean)
    promo_history = compute_promoted_team_history(df_clean)
    promo_summary = summarize_promoted_team_baseline(promo_history)
    points_shortfall = promo_summary["mean_points_below_league_avg"] or -15.0
    # Both offsets share the sign of points_shortfall: defense[i] is
    # SUBTRACTED in the Dixon-Coles exponent, so a lower value means
    # concedes MORE, keeping attack and defense pointing the same
    # (weaker) direction for a below-average promoted team.
    dc_attack_offset = points_shortfall / 100.0
    dc_defense_offset = points_shortfall / 100.0
    # For the season SIMULATION (not these match-level predictions, which
    # still use the point-estimate offset above): promoted clubs are drawn
    # from the real cross-sectional distribution of promoted-club debut
    # ratings instead of a fixed offset -- see
    # simulate_full_season.TeamStrengthUncertainty for why (fixes a
    # double-counting bug for clubs, e.g. Ipswich Town, with real recent
    # data already reflected in their own Dixon-Coles fit).
    promoted_rating_dist = compute_promoted_team_rating_distribution(
        df_clean, l2_reg=model_cfg["dixon_coles"].get("l2_reg", 0.03),
    )

    fit = fit_dixon_coles_model(
        df_clean, universe, as_of_date, half_life_days=model_cfg["dixon_coles"]["time_decay_half_life_days"],
        l2_reg=model_cfg["dixon_coles"].get("l2_reg", 0.03),
    )
    fit = apply_promoted_team_adjustment(fit, promoted_teams, dc_attack_offset, dc_defense_offset)

    elo_run = run_elo(
        df_clean, promoted_offset=promoted_elo_offset,
        k_factor=model_cfg["elo"]["k_factor"], home_advantage=model_cfg["elo"]["home_advantage_elo_points"],
    )
    elo_ratings = dict(elo_run.final_ratings)
    league_avg_goals_overall = float(pd.concat([df_clean["home_goals"], df_clean["away_goals"]]).mean())

    calibrators, calibration_method, active_challenger = {}, "none", None
    ensemble_meta, ensemble_beats_dc, ensemble_metrics = None, False, {}
    if backtest_path.exists():
        backtest_df = pd.read_csv(backtest_path)
        calibrators = fit_calibrators(backtest_df)
        calibration_method = "isotonic" if all(c is not None for c in calibrators.values()) else "raw_fallback"

        # A promoted challenger (recalibration_gate.py) replaces the
        # static historical-only fit above -- but ONLY if a paired
        # bootstrap 95% CI showed it beating the incumbent across
        # rolling-origin real-match evaluations; see that module's
        # docstring. Below MIN_MATCHES_TO_ATTEMPT (150) real matches, no
        # challenger is ever promoted, so this file simply doesn't exist
        # yet and this is a no-op. The challenger may be temperature
        # scaling (below ISOTONIC_MIN_REAL_MATCHES) or isotonic, so it is
        # applied via apply_challenger, not apply_calibration, in
        # predict_fixtures below.
        active_path = active_calibrators_path if active_calibrators_path is not None else paths["active_calibrators"]
        active_challenger = load_active_calibrators(active_path)
        if active_challenger is not None:
            calibration_method = f"{active_challenger['method']}_promoted_challenger"

        ensemble_meta, ensemble_beats_dc, ensemble_metrics = fit_final_meta_learner(backtest_df)
        # ensemble_beats_dc requires a paired-bootstrap 95% CI that excludes
        # zero AND a season-majority win (see final_stacked_model.py) -- not
        # just a lower point-estimate log loss, which was not statistically
        # distinguishable from noise on the real backtest (see
        # reports/epl_2026_27_ensemble_report.md).
        print(f"Stacked ensemble log loss {ensemble_metrics.get('ensemble_log_loss', float('nan')):.4f} vs "
              f"Dixon-Coles {ensemble_metrics.get('dc_log_loss', float('nan')):.4f} "
              f"(bootstrap CI [{ensemble_metrics.get('bootstrap_ci_low', float('nan')):+.4f}, "
              f"{ensemble_metrics.get('bootstrap_ci_high', float('nan')):+.4f}], "
              f"{ensemble_metrics.get('season_wins', '?')}/{ensemble_metrics.get('n_seasons', '?')} seasons) -- "
              f"edge is {'statistically significant' if ensemble_beats_dc else 'NOT statistically significant'}; "
              f"{'using ensemble' if ensemble_beats_dc else 'using calibrated Dixon-Coles'} for final predictions.")

        # Checked fresh every run, same discipline as the ensemble above:
        # a 50/50 model+market log-odds blend, tested via paired
        # bootstrap against 2,660 real historical matches with real
        # market odds (see market_blend_model.py). Applied per-fixture
        # only where BOTH this is significant AND real market odds
        # actually exist for that fixture (predict_fixtures checks the
        # latter). Same precondition as the ensemble above (needs the
        # real backtest match results file) -- guarded the same way.
        market_blend_result = evaluate_market_blend(results_df=backtest_df, league_id=league_id)
        market_blend_significant = market_blend_result["blend_significant"]
        print(f"Model+market blend log loss {market_blend_result['blend_mean_log_loss']:.4f} vs "
              f"Dixon-Coles {market_blend_result['dc_mean_log_loss']:.4f} "
              f"(bootstrap CI [{market_blend_result['significance']['ci_low']:+.4f}, "
              f"{market_blend_result['significance']['ci_high']:+.4f}], "
              f"{market_blend_result['significance']['season_wins']}/{market_blend_result['significance']['n_seasons']} seasons) -- "
              f"edge is {'statistically significant' if market_blend_significant else 'NOT statistically significant'}; "
              f"{'blending market odds in' if market_blend_significant else 'model-only'} for fixtures with real market data.")

        # Same fresh-every-run discipline, for the two derived binary
        # markets that have a real historical baseline (spread_totals_blend_model.py).
        # BTTS has no real market source anywhere (confirmed, not assumed --
        # see that module's docstring) so there is nothing to check here.
        st_result = evaluate_spread_totals_blends(results_df=backtest_df, league_id=league_id)
        spread_blend_significant = st_result["spread"]["blend_significant"]
        totals_blend_significant = st_result["totals"]["blend_significant"]
        for name, r in st_result.items():
            sig = r["significance"]
            print(f"{name.capitalize()} blend log loss {r['blend_mean_log_loss']:.4f} vs "
                  f"model-only {r['model_mean_log_loss']:.4f} (bootstrap CI [{sig['ci_low']:+.4f}, {sig['ci_high']:+.4f}], "
                  f"{sig['season_wins']}/{sig['n_seasons']} seasons) -- "
                  f"edge is {'statistically significant' if r['blend_significant'] else 'NOT statistically significant'}; "
                  f"{'blending market odds in' if r['blend_significant'] else 'model-only'} for fixtures with real market data.")
    else:
        market_blend_significant = False
        spread_blend_significant = False
        totals_blend_significant = False

    return {
        "fit": fit, "elo_ratings": elo_ratings, "promoted_elo_offset": promoted_elo_offset,
        "promoted_rating_dist": promoted_rating_dist, "league_id": league_id,
        "league_avg_goals_overall": league_avg_goals_overall,
        "calibrators": calibrators, "calibration_method": calibration_method, "active_challenger": active_challenger,
        "ensemble_meta": ensemble_meta, "ensemble_beats_dc": ensemble_beats_dc, "ensemble_metrics": ensemble_metrics,
        "market_blend_significant": market_blend_significant,
        "spread_blend_significant": spread_blend_significant,
        "totals_blend_significant": totals_blend_significant,
    }


def predict_fixtures(
    fixtures_df: pd.DataFrame, ctx: dict, df_clean: pd.DataFrame, model_cfg: dict,
    prediction_mode: str, generated_at: str, run_id: str,
    match_odds_by_id: dict | None = None, spread_totals_odds_by_id: dict | None = None,
    promoted_teams: list[str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Core per-fixture prediction loop, shared by the preseason run
    (all 380 fixtures) and the weekly-update engine (only the remaining,
    not-yet-completed fixtures). `match_odds_by_id` (from
    prediction_ledger.load_combined_match_odds) enables the model+market
    blend for any fixture it covers -- see market_blend_model.py: a
    50/50 log-odds pool of the model's own probability and the real
    market's, applied only when `ctx["market_blend_significant"]` (a
    paired-bootstrap test against 2,660 real historical matches, same
    bar the stacked ensemble was held to, checked fresh every run) and
    real market odds exist for that specific fixture -- which, before
    kickoff, is rarely more than a handful of fixtures at a time.
    `spread_totals_odds_by_id` (from prediction_ledger.load_live_spread_totals_odds)
    is the same mechanism for the spread and totals blends
    (spread_totals_blend_model.py) -- independently gated per market
    since real coverage and validated significance can differ between them."""
    fit = ctx["fit"]
    match_odds_by_id = match_odds_by_id or {}
    spread_totals_odds_by_id = spread_totals_odds_by_id or {}
    promoted_teams = promoted_teams if promoted_teams is not None else ["Coventry City", "Ipswich Town", "Hull City"]
    league_id = ctx.get("league_id", "epl")
    # Market's share of the 1X2 blend, cross-validated per league (see
    # src/models/blend_weight.py; 0.5 when no fitted weight was adopted).
    market_weight = load_market_weight(league_id)
    # Expected-goals ratings (src/models/xg_model.py), pooled 50/50 into
    # the model-only probability -- only if that model passed its own
    # walk-forward test (xg_model_comparison.csv); otherwise unused.
    xg_ratings = team_ratings(load_xg(league_id), pd.Timestamp.now()) if xg_adopted() else None
    league_display_name = load_league_config(league_id).display_name
    strength_file_name = league_path(league_id, "2026_27_dynamic_team_strength.csv")
    pred_rows, expl_rows = [], []

    for _, fx in fixtures_df.iterrows():
        home, away = fx["home_team"], fx["away_team"]
        lam, mu = match_lambdas(fit, home, away)
        matrix = score_matrix(lam, mu, fit.rho)
        raw_h, raw_d, raw_a = outcome_probabilities(matrix)

        if ctx.get("active_challenger") is not None:
            calibrated = apply_challenger(ctx["active_challenger"], {"home_win": raw_h, "draw": raw_d, "away_win": raw_a})
        elif ctx["calibrators"]:
            calibrated = apply_calibration(ctx["calibrators"], {"home_win": raw_h, "draw": raw_d, "away_win": raw_a})
        else:
            calibrated = {"home_win": raw_h, "draw": raw_d, "away_win": raw_a}

        if ctx["ensemble_meta"] is not None and ctx["ensemble_beats_dc"]:
            r_home = ctx["elo_ratings"].get(home, 1500.0 + ctx["promoted_elo_offset"])
            r_away = ctx["elo_ratings"].get(away, 1500.0 + ctx["promoted_elo_offset"])
            elo_h, elo_d, elo_a = elo_only_probabilities(r_home, r_away, model_cfg["elo"]["home_advantage_elo_points"])
            ps_h, ps_d, ps_a = previous_season_table_baseline(df_clean, home, away, "2026-27")
            h_gf, h_ga = team_rolling_goal_avgs(df_clean, home)
            a_gf, a_ga = team_rolling_goal_avgs(df_clean, away)
            sp_lam, sp_mu = simple_poisson_baseline(h_gf, h_ga, a_gf, a_ga, ctx["league_avg_goals_overall"])
            sp_matrix = score_matrix(sp_lam, sp_mu, rho=0.0)
            sp_h, sp_d, sp_a = outcome_probabilities(sp_matrix)

            # base_probs tuples are (home, draw, away), matching the column
            # order final_stacked_model._feature_matrix expects per model
            # (f"{model}_home_win", f"{model}_draw", f"{model}_away_win").
            base_probs = {"dc": (raw_h, raw_d, raw_a), "elo": (elo_h, elo_d, elo_a),
                          "prevseason": (ps_h, ps_d, ps_a), "simplepoisson": (sp_h, sp_d, sp_a)}
            feature_vec = np.array([[base_probs[m][j] for m in BASE_MODELS for j in (0, 1, 2)]])
            ens_probs_arr = np.zeros(len(CLASSES))
            ens_probs_arr[ctx["ensemble_meta"].classes_] = ctx["ensemble_meta"].predict_proba(feature_vec)[0]
            class_to_idx = {c: i for i, c in enumerate(CLASSES)}
            calibrated = {
                "home_win": float(ens_probs_arr[class_to_idx["home_win"]]),
                "draw": float(ens_probs_arr[class_to_idx["draw"]]),
                "away_win": float(ens_probs_arr[class_to_idx["away_win"]]),
            }

        if xg_ratings is not None and home in xg_ratings["teams"] and away in xg_ratings["teams"]:
            xg_probs, _, _ = xg_match_probabilities(xg_ratings, home, away)
            ph, pd_, pa = pool_one((calibrated["home_win"], calibrated["draw"], calibrated["away_win"]), xg_probs, 0.5)
            calibrated = {"home_win": ph, "draw": pd_, "away_win": pa}

        market_blend_applied = False
        blended = None
        fixture_odds = match_odds_by_id.get(fx["match_id"])
        if ctx.get("market_blend_significant") and fixture_odds is not None:
            model_tuple = (calibrated["home_win"], calibrated["draw"], calibrated["away_win"])
            market_tuple = (
                fixture_odds["home_implied_probability_no_vig"],
                fixture_odds["draw_implied_probability_no_vig"],
                fixture_odds["away_implied_probability_no_vig"],
            )
            bh, bd, ba = pool_one(model_tuple, market_tuple, market_weight)
            blended = {"home_win": bh, "draw": bd, "away_win": ba}
            market_blend_applied = True
        # Never overwrite `calibrated` itself -- it's the real model-only
        # value written to the *_model_only columns below. `effective`
        # is whichever of the two a downstream pick should actually act
        # on (the blended probability when a real blend happened, the
        # same calibrated dict otherwise) -- same discipline
        # predict_team_sport_matches.py already holds itself to.
        effective = blended if blended is not None else calibrated

        pred_ij = max(
            ((i, j) for i in range(matrix.shape[0]) for j in range(matrix.shape[1])),
            key=lambda ij: matrix[ij[0], ij[1]],
        )
        predicted_score = f"{pred_ij[0]}-{pred_ij[1]}"
        predicted_result = result_from_score(pred_ij[0], pred_ij[1])
        top10 = top_n_scorelines(matrix, 10)

        # BTTS, totals, and Asian Handicap -- all derived from the same
        # scoreline matrix already computed above, no separate model
        # needed. Real market lines/blending (where validated) are
        # applied below, same pattern as the moneyline blend. BTTS has
        # no real market source anywhere (confirmed -- see
        # spread_totals_blend_model.py's docstring) so it stays model-only.
        btts_yes, btts_no = btts_probability(matrix), 1.0 - btts_probability(matrix)
        fixture_spread_totals_odds = spread_totals_odds_by_id.get(fx["match_id"])

        total_line = DEFAULT_TOTAL_GOALS_LINE
        over_prob, under_prob = total_goals_probabilities(matrix, total_line)
        totals_blend_applied = False
        if (ctx.get("totals_blend_significant") and fixture_spread_totals_odds is not None
                and "over_prob" in fixture_spread_totals_odds):
            total_line = fixture_spread_totals_odds["total_line"]
            model_over, _ = total_goals_probabilities(matrix, total_line)
            over_prob = log_odds_average_binary([model_over, fixture_spread_totals_odds["over_prob"]])
            under_prob = 1.0 - over_prob
            totals_blend_applied = True

        handicap_line = model_fair_handicap_line(matrix)
        home_cover_prob = asian_handicap_home_cover_probability(matrix, handicap_line)
        away_cover_prob = 1.0 - home_cover_prob
        handicap_blend_applied = False
        if (ctx.get("spread_blend_significant") and fixture_spread_totals_odds is not None
                and "home_cover_prob" in fixture_spread_totals_odds):
            handicap_line = fixture_spread_totals_odds["spread_line"]
            model_home_cover = asian_handicap_home_cover_probability(matrix, handicap_line)
            home_cover_prob = log_odds_average_binary([model_home_cover, fixture_spread_totals_odds["home_cover_prob"]])
            away_cover_prob = 1.0 - home_cover_prob
            handicap_blend_applied = True

        confidence = max(effective.values())
        upset_risk = round(1 - confidence, 4)

        # A single, explicit pick per market -- whichever side each
        # market's own (blend-aware -- `effective` holds the blended
        # probability when a blend was applied, the same calibrated
        # dict otherwise) probability favors. moneyline_pick uses the
        # aggregated 1X2 probabilities directly, not predicted_result
        # (the single most likely exact scoreline), since those can
        # genuinely disagree in a close match and the aggregated
        # probability is the correct basis for a 1X2 pick.
        moneyline_pick_value = moneyline_pick(effective["home_win"], effective["draw"], effective["away_win"], home, away)
        btts_pick_value = btts_pick(btts_yes)
        totals_pick_value = totals_pick(over_prob, total_line)
        spread_pick_value = spread_pick(home_cover_prob, handicap_line, home, away)

        pred_rows.append({
            "match_id": fx["match_id"], "season": fx["season"], "matchweek": fx["matchweek"],
            "date": fx["date"], "kickoff_utc": fx["kickoff_utc"], "home_team": home, "away_team": away,
            "stadium": fx["stadium"], "status": fx["status"], "prediction_mode": prediction_mode,
            "actual_home_goals": "", "actual_away_goals": "", "actual_result": "",
            "home_expected_goals_model_only": round(lam, 3), "away_expected_goals_model_only": round(mu, 3),
            "home_expected_goals_market_integrated": "", "away_expected_goals_market_integrated": "",
            "predicted_score_model_only": predicted_score, "predicted_score_market_integrated": "",
            "predicted_result_model_only": predicted_result, "predicted_result_market_integrated": "",
            "home_win_prob_model_only": round(calibrated["home_win"], 4),
            "draw_prob_model_only": round(calibrated["draw"], 4),
            "away_win_prob_model_only": round(calibrated["away_win"], 4),
            "moneyline_pick": moneyline_pick_value,
            # Raw (uncalibrated, pre-ensemble) Dixon-Coles probability,
            # captured unconditionally at prediction time -- this is the
            # baseline a later scoring pass compares the production
            # prediction against. Storing it now means scoring never has
            # to recompute it from a model that has since been refit on
            # real results, which would leak.
            "dc_raw_home_win_prob": round(raw_h, 4),
            "dc_raw_draw_prob": round(raw_d, 4),
            "dc_raw_away_win_prob": round(raw_a, 4),
            "home_win_prob_market_integrated": round(blended["home_win"], 4) if blended is not None else "",
            "draw_prob_market_integrated": round(blended["draw"], 4) if blended is not None else "",
            "away_win_prob_market_integrated": round(blended["away_win"], 4) if blended is not None else "",
            "top_10_scorelines_model_only_json": json.dumps(top10),
            "top_10_scorelines_market_integrated_json": "",
            "btts_yes_prob_model_only": round(btts_yes, 4), "btts_no_prob_model_only": round(btts_no, 4),
            "btts_pick": btts_pick_value,
            "total_goals_line_model_only": total_line,
            "over_prob_model_only": round(over_prob, 4), "under_prob_model_only": round(under_prob, 4),
            "totals_blend_applied": totals_blend_applied, "totals_pick": totals_pick_value,
            "handicap_line_model_only": handicap_line,
            "home_cover_prob_model_only": round(home_cover_prob, 4), "away_cover_prob_model_only": round(away_cover_prob, 4),
            "handicap_blend_applied": handicap_blend_applied, "spread_pick": spread_pick_value,
            "market_available": fixture_odds is not None, "closing_market_available": False,
            "market_blend_applied": market_blend_applied,
            "squad_data_available": False, "injury_data_available": False, "lineup_data_available": False,
            "home_key_absences_count": "", "away_key_absences_count": "",
            "home_expected_lineup_strength": "", "away_expected_lineup_strength": "",
            "rest_day_diff": fx.get("rest_day_diff", ""), "congestion_diff": fx.get("congestion_diff", ""),
            "model_market_disagreement": "", "confidence": round(confidence, 4), "upset_risk": upset_risk,
            "data_quality_score": DATA_QUALITY_SCORE,
            "run_id": run_id, "data_version": DATA_VERSION, "feature_version": FEATURE_VERSION,
            "model_version": MODEL_VERSION, "generated_at": generated_at,
            # See src/models/prediction_freeze.py.
            "prediction_source": source_from_timestamps(generated_at, fx["kickoff_utc"]),
        })

        home_is_promoted = home in promoted_teams
        away_is_promoted = away in promoted_teams
        expl_rows.append({
            "match_id": fx["match_id"], "home_team": home, "away_team": away,
            "top_factors_favoring_home": f"Dixon-Coles attack/defense edge (lambda={lam:.2f} expected goals) plus home advantage.",
            "top_factors_favoring_draw": f"Scoreline entropy {scoreline_entropy(matrix):.2f} nats; teams of similar fitted strength." if abs(raw_h - raw_a) < 0.15 else "Model does not see this as a close match.",
            "top_factors_favoring_away": f"Dixon-Coles attack/defense edge (mu={mu:.2f} expected goals).",
            "top_factors_affecting_scoreline": f"Fitted home advantage log-coefficient={fit.home_advantage:.3f}, low-score correlation rho={fit.rho:.3f}.",
            "market_disagreement_explanation": (
                "Real market odds blended in (50/50 log-odds pool, validated via paired bootstrap "
                "against 2,660 real historical matches -- see market_blend_model.py)."
                if market_blend_applied else "No real market odds available for this fixture yet -- model-only prediction."
            ),
            "squad_injury_explanation": (
                f"{'Promoted club' if home_is_promoted else 'Established club'} vs "
                f"{'promoted club' if away_is_promoted else 'established club'}; no verified injury/lineup "
                f"feed connected, so squad_injury factors are not incorporated (see data_quality_notes)."
            ),
            "schedule_congestion_explanation": f"rest_day_diff={fx.get('rest_day_diff','')}, congestion_diff={fx.get('congestion_diff','')} (matches in last 7 days, home minus away).",
            "uncertainty_explanation": (
                f"Promoted-club opponent: wide team-strength uncertainty (see {strength_file_name})."
                if home_is_promoted or away_is_promoted else f"Both clubs have substantial recent {league_display_name} history informing this estimate."
            ),
            "data_quality_notes": f"data_quality_score={DATA_QUALITY_SCORE} (market/injury/lineup/squad-transfer feeds unavailable).",
            "model_version": MODEL_VERSION, "generated_at": generated_at,
        })

    # No published outcome below 0.5% (src/utils/probability_guard.py).
    return guard_rows(pred_rows, two_way=False), expl_rows


def main(league_id: str = "epl") -> None:
    paths = _paths(league_id)
    with open(paths["model_config"]) as f:
        model_cfg = yaml.safe_load(f)

    df = pd.read_csv(paths["historical"], parse_dates=["date"])
    df_clean = df.dropna(subset=["home_goals", "away_goals"])
    fixtures_df = pd.read_csv(paths["fixtures"])
    teams_2627 = sorted(set(fixtures_df["home_team"]) | set(fixtures_df["away_team"]))
    promoted_teams = derive_promoted_teams(teams_2627, df_clean)
    hist_teams = sorted(set(df_clean["home_team"]) | set(df_clean["away_team"]))
    universe = sorted(set(hist_teams) | set(teams_2627))

    as_of_date = pd.Timestamp(now_utc_iso()[:10])
    ctx = build_model_context(
        df_clean, universe, model_cfg, as_of_date, promoted_teams=promoted_teams,
        league_id=league_id, backtest_path=paths["backtest"], active_calibrators_path=paths["active_calibrators"],
    )

    congestion_df = build_schedule_congestion_features(fixtures_df)
    fixtures_df = fixtures_df.merge(congestion_df, on="match_id", how="left")

    generated_at = now_utc_iso()
    effective_method = "ensemble_stacking_logreg" if (ctx["ensemble_meta"] is not None and ctx["ensemble_beats_dc"]) else ctx["calibration_method"]
    meta = make_run_metadata(
        prefix="predict", season="2026-27",
        calibration_method=effective_method, market_weight=0.0,
        latest_source_timestamp_used=fixtures_df["source_timestamp"].max() if "source_timestamp" in fixtures_df else generated_at,
    )

    match_odds_by_id = load_combined_match_odds(paths["real_odds"], paths["match_odds"])
    spread_totals_odds_by_id = load_live_spread_totals_odds(paths["real_odds"])
    pred_rows, expl_rows = predict_fixtures(
        fixtures_df, ctx, df_clean, model_cfg, "preseason_mode", generated_at, meta.run_id,
        match_odds_by_id, spread_totals_odds_by_id, promoted_teams=promoted_teams,
    )

    pred_df = pd.DataFrame(pred_rows)[PREDICTION_COLUMNS]
    paths["out_predictions"].parent.mkdir(parents=True, exist_ok=True)
    pred_df.to_csv(paths["out_predictions"], index=False)
    print(f"Wrote {len(pred_df)} match predictions to {paths['out_predictions']} "
          f"({int(pred_df['market_blend_applied'].sum())} moneyline, "
          f"{int(pred_df['handicap_blend_applied'].sum())} spread, "
          f"{int(pred_df['totals_blend_applied'].sum())} totals with the model+market blend applied)")

    append_to_ledger(pred_rows, paths["ledger"], match_odds_by_id=match_odds_by_id)
    print(f"Appended {len(pred_rows)} pre-kickoff predictions to {paths['ledger']}")

    expl_df = pd.DataFrame(expl_rows)
    expl_df.to_csv(paths["out_explanations"], index=False)
    print(f"Wrote {len(expl_df)} match explanations to {paths['out_explanations']}")

    log_experiment(meta, stage="predict_all_matches", notes=f"{len(pred_df)} fixtures, method={effective_method}")


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", default="epl", dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
