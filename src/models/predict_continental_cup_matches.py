"""Predicts every real 2026-27 league-phase fixture for a UEFA club
competition (UCL, UEL, UECL), parameterized by --league. UEL and UECL
were re-added 2026-12-10 with deeper history (ESPN backfill) and the
pooled-UEFA-history candidates (see backtest_continental_cup.py); when
the "Elo + pooled Dixon-Coles, 50/50 pool" is selected, the moneyline is
that pool and the scoreline markets come from the pooled Dixon-Coles.

**Moneyline (home/draw/away) uses whichever model this competition's
own real backtest (src/evaluation/backtest_continental_cup.py,
reports/{league}_model_selection_report.md) actually found wins --
read fresh from data/outputs/{league}_backtest_model_comparison.csv
every run, never hardcoded.** Confirmed directly 2026-11-14: after
fixing a real stage-labeling bug that had silently zeroed out both
competitions' 2024-25/2025-26 league-phase rows from scoring, UCL's
backtest now has enough real league-phase data (944 matches) for
Dixon-Coles to actually beat Elo; UEL (840 matches) still has flat-
start Elo winning. Before that fix, this file hardcoded Elo-only for
both, which happened to match UCL's own result too, on much thinner,
wrongly-labeled data -- not something to trust going forward without
re-checking the comparison file.

**When Dixon-Coles is the primary model**, its own real scoreline
matrix also powers BTTS/spread/totals (one real goal model, not two).
**When Elo wins instead** (no real scoreline from Elo alone), BTTS/
spread/totals fall back to a Simple-Poisson-derived scoreline, NOT
independently backtested for those specific markets -- treat as less
validated than the moneyline prediction in that case.

**Real current market odds (The Odds API) are blended in via the
same 50/50 log-odds pool every other market in this project uses**
(src.features.build_market_features.log_odds_average), but ONLY when
this competition's own real backtest
(backtest_continental_cup_market_blend.py,
data/outputs/{league}_market_blend_comparison.csv) found that blend
significant -- confirmed directly 2026-11-14 via a real ESPN-sourced
closing-line collection (collect_espn_continental_cup_odds.py) that
UEL's blend IS significant (CI [+0.037, +0.106], one real season)
while UCL's is NOT yet (too few real league-phase matches with both a
real backtest prediction and a real posted market line, 54 of them,
CI crosses zero) -- re-checked fresh every run, same "no evidence, no
blend" discipline as everywhere else in this project.

Run: python -m src.models.predict_continental_cup_matches --league ucl
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.backtest import team_rolling_goal_avgs  # noqa: E402
from src.evaluation.backtest_continental_cup import ELO_HOME_ADVANTAGE, ELO_K_FACTOR, HALF_LIFE_DAYS, L2_REG  # noqa: E402
from src.evaluation.backtest_continental_cup import MODEL_NAMES, load_pooled_uefa_history  # noqa: E402
from src.features.build_market_features import log_odds_average, remove_overround  # noqa: E402
from src.models.dixon_coles_fast import fit_dixon_coles_model_fast  # noqa: E402
from src.leagues import continental_cup_league_ids, league_path, load_league_config  # noqa: E402
from src.models.baselines import elo_only_probabilities, simple_poisson_baseline  # noqa: E402
from src.models.cross_competition_elo import cross_competition_seed_ratings, should_use_domestic_seed  # noqa: E402
from src.models.elo_model import run_elo  # noqa: E402
from src.models.scoreline_models import (  # noqa: E402
    asian_handicap_home_cover_probability,
    btts_pick,
    btts_probability,
    fit_dixon_coles_model,
    model_fair_handicap_line,
    moneyline_pick,
    outcome_probabilities,
    score_matrix,
    spread_pick,
    top_n_scorelines,
    total_goals_probabilities,
    totals_pick,
)
from src.models.blend_weight import load_market_weight, pool_one  # noqa: E402
from src.models.xg_model import load_xg, team_ratings, xg_adopted  # noqa: E402
from src.models.xg_model import match_probabilities as xg_match_probabilities  # noqa: E402
from src.models.prediction_freeze import AFTER_KICKOFF, PRE_KICKOFF, frozen_row, has_kicked_off, load_existing_rows  # noqa: E402
from src.utils.probability_guard import guard_rows  # noqa: E402
from src.utils.versioning import MODEL_VERSION, log_experiment, make_run_metadata, now_utc_iso  # noqa: E402

DEFAULT_TOTAL_GOALS_LINE = 2.5

# Column names match the domestic predict_all_matches.py / "_model_only"
# schema exactly (not the old, now-removed predict_nations_league_matches.py's
# bare-field naming) so the site's FixturesPage.tsx (and MatchPredictionRow
# in site/src/lib/types.ts) need zero changes to render these leagues.
# "_market_integrated" columns are always null (no validated market blend
# exists for this competition -- same honest-null pattern every other
# league uses while market_blend_applied is False), not duplicated
# model-only values.
OUTPUT_COLUMNS = [
    "match_id", "season", "matchweek", "date", "kickoff_utc", "home_team", "away_team",
    "stadium", "status", "prediction_mode", "actual_home_goals", "actual_away_goals", "actual_result",
    "home_expected_goals_model_only", "away_expected_goals_model_only",
    "home_expected_goals_market_integrated", "away_expected_goals_market_integrated",
    "predicted_score_model_only", "predicted_score_market_integrated",
    "predicted_result_model_only", "predicted_result_market_integrated",
    "home_win_prob_model_only", "draw_prob_model_only", "away_win_prob_model_only",
    "home_win_prob_market_integrated", "draw_prob_market_integrated", "away_win_prob_market_integrated",
    "moneyline_pick", "btts_pick", "totals_pick", "spread_pick",
    "top_10_scorelines_model_only_json", "top_10_scorelines_market_integrated_json",
    "market_available", "closing_market_available", "market_blend_applied",
    "btts_yes_prob_model_only", "btts_no_prob_model_only",
    "total_goals_line_model_only", "over_prob_model_only", "under_prob_model_only", "totals_blend_applied",
    "handicap_line_model_only", "home_cover_prob_model_only", "away_cover_prob_model_only", "handicap_blend_applied",
    "squad_data_available", "injury_data_available", "lineup_data_available",
    "rest_day_diff", "congestion_diff",
    "home_elo", "away_elo", "confidence", "upset_risk", "data_quality_score",
    "market_home_odds", "market_draw_odds", "market_away_odds",
    "moneyline_model_source", "derived_markets_model_source",
    "run_id", "model_version", "generated_at", "prediction_source",
]

# Thin-sample, uncalibrated, no squad/injury/lineup feed -- same honest
# low constant every preseason-era domestic prediction used before more
# signal existed, not a precisely-estimated figure.
DATA_QUALITY_SCORE = 0.2


def result_from_score(home_goals: int, away_goals: int) -> str:
    if home_goals > away_goals:
        return "home_win"
    if home_goals < away_goals:
        return "away_win"
    return "draw"


def select_primary_model(league_id: str) -> str:
    """Whichever model backtest_continental_cup.py's own real backtest
    found wins for this competition -- read fresh from its real
    comparison file (sorted ascending by log loss, so the first row is
    the winner), never hardcoded. Raises if that backtest hasn't been
    run yet for this league rather than silently defaulting to
    something that was never actually validated."""
    path = REPO_ROOT / "data" / "outputs" / f"{league_id}_backtest_model_comparison.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found -- run backtest_continental_cup.py --league {league_id} first")
    comparison = pd.read_csv(path)
    # `selected` (added 2026-12-10): a rebuild-era candidate with the
    # lowest log loss is only selected if it also clears a paired-bootstrap
    # bar (see backtest_continental_cup.select_model). Files written
    # before that column existed fall back to the lowest-log-loss row.
    if "selected" in comparison.columns:
        return comparison[comparison["selected"].astype(bool)].iloc[0]["model"]
    return comparison.iloc[0]["model"]


def should_apply_market_blend(league_id: str) -> bool:
    """Whether THIS competition's own real backtest
    (backtest_continental_cup_market_blend.py) found a statistically
    significant edge from blending the model with the real market --
    never assumed. Defaults to False (model-only) if that backtest
    hasn't been run yet, the same "no evidence, no blend" discipline
    market_blend_model.py already established."""
    path = REPO_ROOT / "data" / "outputs" / f"{league_id}_market_blend_comparison.csv"
    if not path.exists():
        return False
    return bool(pd.read_csv(path).iloc[0]["blend_significant"])


def load_market_odds(odds_path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not odds_path.exists():
        return out
    with open(odds_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["market_type"] != "h2h" or row["is_real_data"] != "True":
                continue
            mid = row["match_id"]
            if mid in out:
                continue
            if not row["current_home_odds"] or not row["current_draw_odds"] or not row["current_away_odds"]:
                continue
            home_odds, draw_odds, away_odds = float(row["current_home_odds"]), float(row["current_draw_odds"]), float(row["current_away_odds"])
            # A real anomaly seen from this same source for other
            # sports: a decimal odds of exactly 1.0 from one bookmaker
            # is mathematically impossible -- skip this row (not yet
            # seen for UCL, but the same real_odds.csv schema/source,
            # so the same defense applies here too) and let a later
            # real bookmaker row for this match_id be used instead.
            if home_odds <= 1.0 or draw_odds <= 1.0 or away_odds <= 1.0:
                continue
            out[mid] = {"home": home_odds, "draw": draw_odds, "away": away_odds}
    return out


def load_real_results(completed_path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not completed_path.exists():
        return out
    with open(completed_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hg, ag = int(float(row["home_goals"])), int(float(row["away_goals"]))
            out[row["match_id"]] = {"home_goals": hg, "away_goals": ag, "result": result_from_score(hg, ag)}
    return out


def main(league_id: str) -> None:
    cfg = load_league_config(league_id)
    historical_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv")
    fixtures_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_fixtures.csv")
    odds_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_odds.csv")
    real_results_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_results.csv")
    out_path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")

    primary_model = select_primary_model(league_id)
    # Pooled-UEFA-history variants (UEL/UECL only -- see
    # backtest_continental_cup.py): fit on every UCL+UEL+UECL match,
    # including each competition's 2026-27 results so far.
    use_elo_dc_pool = primary_model == MODEL_NAMES["elodcpool"]
    use_pooled_dc = primary_model == MODEL_NAMES["dcpooled"] or use_elo_dc_pool
    use_pooled_elo = primary_model == MODEL_NAMES["elopooled"]
    use_dc = primary_model.startswith("Dixon-Coles") or use_elo_dc_pool
    use_domestic_seed = should_use_domestic_seed(league_id)
    apply_market_blend = should_apply_market_blend(league_id)
    seed_note = (
        " Seeded from real domestic-league Elo where one exists (see src/models/cross_competition_elo.py) "
        "-- this competition's own real backtest found that helps here."
        if use_domestic_seed else
        " Flat-start (no domestic-Elo seed): this competition's own real backtest found the domestic-seeded "
        "variant does NOT beat it here, unlike some of the other UEFA club competitions this project covers."
    )
    moneyline_source_note = (
        f"{primary_model}, real-backtested (selected among every candidate tested on "
        f"{cfg.display_name}'s real league-phase data -- see reports/{league_id}_model_selection_report.md)."
        f"{'' if use_dc or use_pooled_elo else seed_note}"
        + (
            " Model+market blend applied where a real current market line exists -- this competition's own "
            "real backtest (backtest_continental_cup_market_blend.py) found that significant."
            if apply_market_blend else
            " Model-only: this competition's own real market-blend backtest did not find blending "
            "significant (or hasn't been run yet)."
        )
    )
    derived_markets_source_note = (
        "Pooled-UEFA-history Dixon-Coles scoreline matrix (one half of the moneyline pool above; its own "
        "backtest RPS is reported in the model selection report)."
        if use_elo_dc_pool else
        f"Dixon-Coles's own real scoreline matrix (the same model used for the moneyline above)."
        if use_dc else
        "Simple-Poisson-derived scoreline (NOT independently backtested for BTTS/spread/totals specifically "
        f"-- its own moneyline log loss was clearly worse than Elo's -- see "
        f"reports/{league_id}_model_selection_report.md -- treat as less validated than the moneyline "
        "prediction above)."
    )

    historical = pd.read_csv(historical_path, parse_dates=["date"])
    fixtures = pd.read_csv(fixtures_path)
    market_odds = load_market_odds(odds_path)
    real_results = load_real_results(real_results_path)

    # Fold real, completed 2026-27 league-phase matches into the same
    # pool used to fit Elo/rolling goal averages, so ratings/form move
    # as the league phase progresses rather than staying frozen on the
    # historical cycles.
    if real_results:
        completed_rows = []
        for _, fx in fixtures.iterrows():
            rr = real_results.get(fx["match_id"])
            if rr is None:
                continue
            completed_rows.append({
                "season": "2026-27", "match_id": fx["match_id"], "date": pd.Timestamp(fx["date"]),
                "home_team": fx["home_team"], "away_team": fx["away_team"],
                "home_goals": rr["home_goals"], "away_goals": rr["away_goals"],
            })
        if completed_rows:
            historical = pd.concat([historical, pd.DataFrame(completed_rows)], ignore_index=True)

    # "Today's" live domestic ratings are correct to use here (not
    # backtest_continental_cup.py's leak-free historical-window seed):
    # this is predicting real future matches, so every currently
    # available real result is fair game.
    seed_ratings = cross_competition_seed_ratings() if use_domestic_seed else None
    pooled = load_pooled_uefa_history(include_current_season=True) if (use_pooled_dc or use_pooled_elo) else None
    elo_input = pooled if use_pooled_elo else historical
    elo_run = run_elo(elo_input, seed_ratings=seed_ratings, k_factor=ELO_K_FACTOR, home_advantage=ELO_HOME_ADVANTAGE)
    ratings = elo_run.final_ratings

    league_avg_goals = float(pd.concat([historical["home_goals"], historical["away_goals"]]).mean())

    dc_fit = None
    if use_pooled_dc:
        teams_universe = sorted(set(pooled["home_team"]) | set(pooled["away_team"]) | set(fixtures["home_team"]) | set(fixtures["away_team"]))
        dc_fit = fit_dixon_coles_model_fast(pooled, teams_universe, pd.Timestamp.now(), half_life_days=HALF_LIFE_DAYS, l2_reg=L2_REG)
    elif use_dc:
        teams_universe = sorted(set(historical["home_team"]) | set(historical["away_team"]) | set(fixtures["home_team"]) | set(fixtures["away_team"]))
        dc_fit = fit_dixon_coles_model(historical, teams_universe, pd.Timestamp.now(), half_life_days=HALF_LIFE_DAYS, l2_reg=L2_REG)

    meta = make_run_metadata(prefix=f"predict_{league_id}", season="2026-27")
    generated_at = now_utc_iso()
    market_weight = load_market_weight(league_id)  # see src/models/blend_weight.py
    # Expected-goals ratings from UCL matches, pooled 50/50 into the
    # model-only probability -- only if that passed its own walk-forward
    # test (ucl_xg_model_comparison.csv, src/models/xg_model.py).
    xg_ratings = team_ratings(load_xg(league_id), pd.Timestamp.now()) if xg_adopted(league_id) else None
    # Frozen at kickoff (see src/models/prediction_freeze.py): a match
    # that has kicked off keeps its published row and only gets its real
    # result. Before 2026-12-01 every run re-predicted finished matches
    # with ratings already updated on their own results.
    existing_rows = load_existing_rows(out_path)
    rows = []
    n_frozen = 0
    for _, fx in fixtures.iterrows():
        home, away = fx["home_team"], fx["away_team"]
        kicked_off = has_kicked_off(fx["kickoff_utc"], generated_at)
        if kicked_off and fx["match_id"] in existing_rows:
            rr = real_results.get(fx["match_id"])
            rows.append(frozen_row(
                existing_rows[fx["match_id"]], OUTPUT_COLUMNS,
                status="completed" if rr else fx["status"],
                actual_home_goals=rr["home_goals"] if rr else "",
                actual_away_goals=rr["away_goals"] if rr else "",
                actual_result=rr["result"] if rr else "",
            ))
            n_frozen += 1
            continue
        r_home = ratings.get(home, 1500.0)
        r_away = ratings.get(away, 1500.0)

        if use_dc:
            hi, ai = dc_fit.team_index[home], dc_fit.team_index[away]
            lam = float(np.exp(dc_fit.home_advantage + dc_fit.attack[hi] - dc_fit.defense[ai]))
            mu = float(np.exp(dc_fit.attack[ai] - dc_fit.defense[hi]))
            matrix = score_matrix(lam, mu, dc_fit.rho)
            home_win, draw, away_win = outcome_probabilities(matrix)
            if use_elo_dc_pool:
                home_win, draw, away_win = log_odds_average(
                    [elo_only_probabilities(r_home, r_away, ELO_HOME_ADVANTAGE), (home_win, draw, away_win)])
        else:
            home_win, draw, away_win = elo_only_probabilities(r_home, r_away, ELO_HOME_ADVANTAGE)
            h_gf, h_ga = team_rolling_goal_avgs(historical, home)
            a_gf, a_ga = team_rolling_goal_avgs(historical, away)
            lam, mu = simple_poisson_baseline(h_gf, h_ga, a_gf, a_ga, league_avg_goals)
            matrix = score_matrix(lam, mu, rho=0.0)

        if xg_ratings is not None and home in xg_ratings["teams"] and away in xg_ratings["teams"]:
            xg_probs, _, _ = xg_match_probabilities(xg_ratings, home, away)
            home_win, draw, away_win = pool_one((home_win, draw, away_win), xg_probs, 0.5)
        model_home_win, model_draw, model_away_win = home_win, draw, away_win
        odds = market_odds.get(fx["match_id"])
        market_blend_applied = False
        if apply_market_blend and odds is not None:
            market_no_vig = remove_overround((odds["home"], odds["draw"], odds["away"]))
            home_win, draw, away_win = pool_one((model_home_win, model_draw, model_away_win), market_no_vig, market_weight)
            market_blend_applied = True

        pred_ij = max(((i, j) for i in range(matrix.shape[0]) for j in range(matrix.shape[1])), key=lambda ij: matrix[ij[0], ij[1]])
        predicted_score = f"{pred_ij[0]}-{pred_ij[1]}"

        btts_yes = btts_probability(matrix)
        over_prob, under_prob = total_goals_probabilities(matrix, DEFAULT_TOTAL_GOALS_LINE)
        handicap_line = model_fair_handicap_line(matrix)
        home_cover_prob = asian_handicap_home_cover_probability(matrix, handicap_line)

        rr = real_results.get(fx["match_id"])
        # Confidence/the actual pick use the FINAL (blended, when
        # applied) probabilities -- the blend, when this competition's
        # own real backtest found it significant, is the better
        # estimate, same as every other blended market in this
        # project uses for its own real pick.
        confidence = max(home_win, draw, away_win)

        rows.append({
            "match_id": fx["match_id"], "season": fx["season"], "matchweek": fx["matchweek"],
            "date": fx["date"], "kickoff_utc": fx["kickoff_utc"], "home_team": home, "away_team": away,
            "stadium": fx["stadium"], "status": "completed" if rr else fx["status"],
            "prediction_mode": "league_phase_mode",
            "actual_home_goals": rr["home_goals"] if rr else "",
            "actual_away_goals": rr["away_goals"] if rr else "",
            "actual_result": rr["result"] if rr else "",
            "home_expected_goals_model_only": round(lam, 3), "away_expected_goals_model_only": round(mu, 3),
            "home_expected_goals_market_integrated": "", "away_expected_goals_market_integrated": "",
            "predicted_score_model_only": predicted_score, "predicted_score_market_integrated": "",
            "predicted_result_model_only": result_from_score(*pred_ij), "predicted_result_market_integrated": "",
            "home_win_prob_model_only": round(model_home_win, 4), "draw_prob_model_only": round(model_draw, 4),
            "away_win_prob_model_only": round(model_away_win, 4),
            "home_win_prob_market_integrated": round(home_win, 4) if market_blend_applied else "",
            "draw_prob_market_integrated": round(draw, 4) if market_blend_applied else "",
            "away_win_prob_market_integrated": round(away_win, 4) if market_blend_applied else "",
            "moneyline_pick": moneyline_pick(home_win, draw, away_win, home, away),
            "btts_pick": btts_pick(btts_yes), "totals_pick": totals_pick(over_prob, DEFAULT_TOTAL_GOALS_LINE),
            "spread_pick": spread_pick(home_cover_prob, handicap_line, home, away),
            "home_elo": round(r_home, 1), "away_elo": round(r_away, 1),
            "top_10_scorelines_model_only_json": json.dumps(top_n_scorelines(matrix, 10)),
            "top_10_scorelines_market_integrated_json": "",
            "market_available": odds is not None, "closing_market_available": False, "market_blend_applied": market_blend_applied,
            "btts_yes_prob_model_only": round(btts_yes, 4), "btts_no_prob_model_only": round(1 - btts_yes, 4),
            "total_goals_line_model_only": DEFAULT_TOTAL_GOALS_LINE,
            "over_prob_model_only": round(over_prob, 4), "under_prob_model_only": round(under_prob, 4),
            "totals_blend_applied": False,
            "handicap_line_model_only": handicap_line, "home_cover_prob_model_only": round(home_cover_prob, 4),
            "away_cover_prob_model_only": round(1 - home_cover_prob, 4), "handicap_blend_applied": False,
            "squad_data_available": False, "injury_data_available": False, "lineup_data_available": False,
            "rest_day_diff": "", "congestion_diff": "",
            "confidence": round(confidence, 4), "upset_risk": round(1 - confidence, 4),
            "data_quality_score": DATA_QUALITY_SCORE,
            "market_home_odds": odds["home"] if odds else "", "market_draw_odds": odds["draw"] if odds else "",
            "market_away_odds": odds["away"] if odds else "",
            "moneyline_model_source": moneyline_source_note, "derived_markets_model_source": derived_markets_source_note,
            "run_id": meta.run_id, "model_version": MODEL_VERSION, "generated_at": generated_at,
            "prediction_source": AFTER_KICKOFF if kicked_off else PRE_KICKOFF,
        })

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(guard_rows(rows, two_way=False))  # no published outcome below 0.5%

    n_with_market = sum(1 for r in rows if r["market_available"] in (True, "True"))
    print(f"Wrote {len(rows)} predictions to {out_path} ({n_with_market} with real current market odds, "
          f"{n_frozen} kicked-off matches kept frozen at their published prediction)")
    n_blended = sum(1 for r in rows if r["market_blend_applied"] in (True, "True"))
    log_experiment(
        meta, stage=f"predict_{league_id}_matches",
        notes=f"{len(rows)} fixtures, moneyline={primary_model}, "
              f"derived_markets={'dixon_coles' if use_dc else 'simple_poisson'}, market_blend_applied={n_blended}",
    )


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", required=True, choices=continental_cup_league_ids(), dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
