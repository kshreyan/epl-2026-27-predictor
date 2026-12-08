"""Predicts every real 2026-27 regular-season NFL/NBA/NCAA Football
game.

**Moneyline (home/draw/away for NFL, which keeps ties structurally
possible in this schema; home/away only for NBA/NCAA Football, which
cannot end in a real tie at all) uses whichever model actually won
this league's own real backtest** (src/evaluation/backtest_team_sport
.py) -- the point-margin model for NFL, plain Elo-only win probability
for NBA/NCAA Football (see reports/{league}_model_selection_report.md
for the real numbers; never assumed). `should_use_point_margin_model()`
reads this fresh from that backtest's own comparison CSV.

**No BTTS market**: unlike soccer, "both teams to score" has no real
meaning for any of these sports (both sides score in nearly every real
game) -- dropped entirely, not faked. **Totals** (a real, standard
market in all three sports) uses a simple real rolling points/goals-for
and -against average per team, NOT independently backtested the way
the moneyline model is -- flagged as less validated, same honesty
pattern soccer's Simple-Poisson-derived derived markets use.

**Frozen at kickoff**: once a game has kicked off, its published row
is never recomputed -- every later run keeps the row exactly as the
last pre-kickoff run wrote it and only fills in the real result. Before
this (fixed 2026-11-30), every run re-predicted every game, finished
ones included, with a model already refit on those games' own results,
so a finished game's displayed probabilities were in-sample and its
apparent accuracy inflated (e.g. NCAAB Brier 0.273 published vs 0.353
from the real pre-kickoff ledger). Each row's `prediction_source` says
how honest it is:
- "pre_kickoff": the whole row was written before kickoff.
- "ledger_pre_kickoff": a game re-predicted after kickoff before the
  freeze existed, whose win probabilities were restored from the
  hash-chained ledger's last pre-kickoff entry (see
  scripts/repair_team_sport_post_kickoff_predictions.py); its score,
  totals and spread columns are still from the after-kickoff rerun.
- "after_kickoff": no pre-kickoff record exists, so the row was
  computed after kickoff and may reflect the result -- never score it
  as a real prediction.

Run: python -m src.models.predict_team_sport_matches --league nfl
(also accepts nba, ncaaf, ncaab)
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.calibration.calibrate_probabilities import apply_calibration, fit_calibrators  # noqa: E402
from src.evaluation.backtest_team_sport import (  # noqa: E402
    ALLOWS_TIES,
    ELO_K_FACTOR,
    home_advantage_from_history,
    team_sport_elo_probabilities,
    tie_rate_from_history,
)
from src.evaluation.closing_line_value import append_odds_snapshot  # noqa: E402
from src.evaluation.hash_chained_ledger import append_prediction  # noqa: E402
from src.utils.probability_guard import guard_row  # noqa: E402
from src.features.build_market_features import log_odds_average_binary  # noqa: E402
from src.features.market_devig import DEVIG_METHODS, select_devig_method  # noqa: E402
from src.leagues import league_path, load_league_config  # noqa: E402
from src.models.compute_margin_survival_team_sport import cover_probability_at_line  # noqa: E402
from src.models.nfl_qb_rating import fit_qb_elo, qb_adjustment, shrink_qb_ratings  # noqa: E402
from src.models.blend_weight import load_market_weight, pool_one  # noqa: E402
from src.models.prediction_freeze import (  # noqa: E402
    AFTER_KICKOFF,
    LEDGER_PRE_KICKOFF,  # noqa: F401 -- re-exported for scripts/tests
    PRE_KICKOFF,
    has_kicked_off,
    load_existing_rows,
)
from src.models.prediction_freeze import frozen_row as _frozen_row  # noqa: E402
from src.models.point_margin_model import (  # noqa: E402
    fit_point_margin_model,
    outcome_probabilities,
    predict_margin_distribution,
    predicted_score_from_margin,
    should_use_point_margin_model,
    top_n_scorelines,
)
from src.models.scoreline_models import moneyline_pick, spread_pick, totals_pick  # noqa: E402
from src.utils.versioning import MODEL_VERSION, log_experiment, make_run_metadata, now_utc_iso  # noqa: E402

DEFAULT_TOTAL_LINE = {"nfl": 44.5, "nba": 228.5, "ncaaf": 53.5, "ncaab": 144.5}  # real league-average-ish fallback, overridden per-game below (ncaab: real mean combined score across 5 real prior seasons, 27,611 games)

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


DATA_QUALITY_SCORE = 0.3  # several real seasons of real data -- a real step up from the UEFA club competitions' 0.2


def result_from_margin(margin: float, allows_ties: bool) -> str:
    if allows_ties and margin == 0:
        return "draw"
    return "home_win" if margin > 0 else "away_win"


def team_rolling_score_avgs(df: pd.DataFrame, team: str, league_avg: float) -> tuple[float, float]:
    home_rows = df[df["home_team"] == team]
    away_rows = df[df["away_team"] == team]
    sf = pd.concat([home_rows["home_score"], away_rows["away_score"]])
    sa = pd.concat([home_rows["away_score"], away_rows["home_score"]])
    if len(sf) == 0:
        return league_avg, league_avg
    return float(sf.mean()), float(sa.mean())


def load_market_odds(odds_path: Path, league_id: str) -> dict[str, dict]:
    """Real h2h market odds per match_id, de-vigged per real bookmaker
    row with this league's own real backtested-best method (see
    backtest_market_devig.py), then averaged across every real
    bookmaker in logit space -- the same "don't just take the first
    quote" discipline build_market_features.py already established for
    soccer, generalized here to a 2-outcome market (no real draw price
    exists for NFL/NBA/NCAA Football's real h2h market -- confirmed
    directly, 0 of 815 real NFL h2h rows this session had one)."""
    devig_fn = DEVIG_METHODS[select_devig_method(league_id)]
    rows_by_match: dict[str, list[tuple[float, float, float, float]]] = {}
    sharp_by_match: dict[str, float] = {}
    if odds_path.exists():
        with open(odds_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["market_type"] != "h2h" or row["is_real_data"] != "True":
                    continue
                if not row["current_home_odds"] or not row["current_away_odds"]:
                    continue
                home_odds, away_odds = float(row["current_home_odds"]), float(row["current_away_odds"])
                # Real anomaly, confirmed directly this session: several
                # bookmakers (paddypower, onexbet, fanatics, ...) post a
                # real decimal odds of exactly 1.0 on extreme-mismatch
                # NCAAB/NCAAF games -- a real price that is mathematically
                # impossible (implies betting $100 to win $0), traced to
                # The Odds API's own raw response for that bookmaker, not
                # a bug in this collector. Skipping that one bookmaker's
                # row rather than feeding it into the logit-space average,
                # where it would dominate (logit(1 - 1e-9) is enormous
                # compared to every sane bookmaker's own logit).
                if home_odds <= 1.0 or away_odds <= 1.0:
                    continue
                fair_home, fair_away = devig_fn((home_odds, away_odds))
                rows_by_match.setdefault(row["match_id"], []).append((home_odds, away_odds, fair_home, fair_away))
                if row.get("bookmaker") == "pinnacle":
                    sharp_by_match[row["match_id"]] = fair_home

    from src.evaluation.us_sharp_market_test import us_market_source
    use_sharp = us_market_source(league_id) == "pinnacle"  # see us_sharp_market_test.py
    out: dict[str, dict] = {}
    for match_id, book_rows in rows_by_match.items():
        fair_home_probs = [r[2] for r in book_rows]
        blended_home_prob = log_odds_average_binary(fair_home_probs)
        if use_sharp and match_id in sharp_by_match:
            blended_home_prob = sharp_by_match[match_id]
        out[match_id] = {
            # Real representative decimal odds for display (mean across every
            # real bookmaker quoting this match) -- NOT a probability.
            "home": round(float(np.mean([r[0] for r in book_rows])), 3),
            "away": round(float(np.mean([r[1] for r in book_rows])), 3),
            # Real de-vigged fair probability, averaged across bookmakers in
            # logit space -- what the market blend below actually uses.
            "home_fair_prob": blended_home_prob, "away_fair_prob": 1 - blended_home_prob,
            "n_bookmakers": len(book_rows),
        }
    return out


def load_market_lines(odds_path: Path, league_id: str) -> dict[str, dict]:
    """Consensus spread and total per match_id: the median line across
    bookmakers, and the de-vigged home-cover / over probability averaged
    in logit space over the bookmakers quoting exactly that line."""
    if not odds_path.exists():
        return {}
    devig_fn = DEVIG_METHODS[select_devig_method(league_id)]
    df = pd.read_csv(odds_path, low_memory=False)
    df = df[df["is_real_data"].astype(str) == "True"]
    out: dict[str, dict] = {}
    for (match_id, market), g in df[df["market_type"].isin(["spreads", "totals"])].groupby(["match_id", "market_type"]):
        line_col, a_col, b_col = (("spread_line", "home_spread_odds", "away_spread_odds") if market == "spreads"
                                  else ("total_line", "over_odds", "under_odds"))
        g = g.dropna(subset=[line_col, a_col, b_col])
        g = g[(g[a_col].astype(float) > 1) & (g[b_col].astype(float) > 1)]
        if g.empty:
            continue
        line = float(g[line_col].astype(float).median())
        at_line = g[g[line_col].astype(float) == line]
        if at_line.empty:  # median between two quoted lines: take the most quoted
            line = float(g[line_col].astype(float).mode().iloc[0])
            at_line = g[g[line_col].astype(float) == line]
        prob = log_odds_average_binary([devig_fn((float(a), float(b)))[0] for a, b in zip(at_line[a_col], at_line[b_col])])
        entry = out.setdefault(match_id, {})
        if market == "spreads":
            entry.update(spread_line=line, home_cover_prob=prob)
        else:
            entry.update(total_line=line, over_prob=prob)
    return out


def should_apply_market_blend(league_id: str) -> bool:
    """Whether THIS league's own real backtest (backtest_nfl_market_blend
    .py-style module) found a statistically significant edge from
    blending the model with the real market -- never assumed. Defaults
    to False (model-only) if that backtest hasn't been run yet for
    this league, the same "no evidence, no blend" discipline
    market_blend_model.py already established for soccer."""
    path = REPO_ROOT / "data" / "outputs" / f"{league_id}_market_blend_comparison.csv"
    if not path.exists():
        return False
    return bool(pd.read_csv(path).iloc[0]["blend_significant"])


def load_real_results(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not path.exists():
        return out
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hg, ag = int(float(row["home_goals"])), int(float(row["away_goals"]))
            out[row["match_id"]] = {"home_goals": hg, "away_goals": ag}
    return out


def frozen_row(existing: dict, fx: pd.Series, rr: dict | None, allows_ties: bool) -> dict:
    """A kicked-off game's previously published row, unchanged except
    for the real status/result (see the module docstring's "Frozen at
    kickoff" and src/models/prediction_freeze.py)."""
    return _frozen_row(
        existing, OUTPUT_COLUMNS,
        status="completed" if rr else fx["status"],
        actual_home_goals=rr["home_goals"] if rr else "",
        actual_away_goals=rr["away_goals"] if rr else "",
        actual_result=result_from_margin(rr["home_goals"] - rr["away_goals"], allows_ties) if rr else "",
    )


def postseason_note(fx) -> str:
    """Bowls / College Football Playoff (fixtures `stage`, 2026-12-08): the
    same model predicts them, but no backtest covers postseason games."""
    stage = fx.get("stage") if hasattr(fx, "get") else None
    if not isinstance(stage, str) or stage in ("", "regular_season"):
        return ""
    return (f" POSTSEASON ({stage}): not covered by the model-selection backtests. A separate check on 212 FBS bowl and "
            "Playoff games (2021-2025) found its probabilities roughly calibrated there but less accurate than in the regular "
            "season (bowls pair closer teams; opt-outs are not modelled) -- see reports/ncaaf_postseason_check.md.")


def main(league_id: str) -> None:
    cfg = load_league_config(league_id)
    allows_ties = ALLOWS_TIES[league_id]
    historical_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv")
    fixtures_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_fixtures.csv")
    odds_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_odds.csv")
    real_results_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_results.csv")
    out_path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")

    from src.evaluation.team_rating_test import model_choice, primary_prefix
    choice = model_choice(league_id)  # see src/evaluation/team_rating_test.py
    use_margin_rating = choice["base"] == "margin"
    use_point_margin = should_use_point_margin_model(league_id) and not use_margin_rating
    winner_name = ("margin rating (recency-weighted least squares on point margins)" if use_margin_rating
                   else "point-margin model (Elo + real fitted margin regression)" if use_point_margin else "Elo-only win probability")
    moneyline_source_note = (
        f"{winner_name}, real-backtested (winner of {cfg.display_name}'s own real moneyline backtest -- "
        f"see reports/{league_id}_model_selection_report.md)."
    )
    derived_markets_source_note = (
        "Simple rolling points-for/against average (NOT independently backtested as a totals model -- "
        f"see reports/{league_id}_model_selection_report.md -- treat as less validated than the moneyline "
        "prediction above). No BTTS market: not a real concept in this sport, dropped rather than faked."
    )

    historical = pd.read_csv(historical_path, parse_dates=["date"])
    fixtures = pd.read_csv(fixtures_path)
    market_odds = load_market_odds(odds_path, league_id)
    # PropLine as the market where The Odds API has no price -- only once
    # src/evaluation/propline_test.py has adopted it on finished games.
    from src.evaluation.propline_test import propline_adopted
    propline_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "propline_market.csv")
    if propline_adopted() and propline_path.exists():
        for _, r in pd.read_csv(propline_path).iterrows():
            if r["match_id"] not in market_odds:
                p = float(r["home_prob"])
                market_odds[r["match_id"]] = {"home": round(1 / p, 3), "away": round(1 / (1 - p), 3), "home_fair_prob": p,
                                              "away_fair_prob": 1 - p, "n_bookmakers": int(r["n_books"]), "source": "PropLine"}
    real_results = load_real_results(real_results_path)
    apply_blend = should_apply_market_blend(league_id)
    devig_method = select_devig_method(league_id)

    if real_results:
        completed_rows = []
        for _, fx in fixtures.iterrows():
            rr = real_results.get(fx["match_id"])
            if rr is None:
                continue
            completed_rows.append({
                "match_id": fx["match_id"], "date": pd.Timestamp(fx["date"]), "season": fx["season"], "home_team": fx["home_team"], "away_team": fx["away_team"],
                "home_score": rr["home_goals"], "away_score": rr["away_goals"], "venue": fx.get("stadium", ""),
                "home_qb_name": fx.get("home_qb_name", ""), "away_qb_name": fx.get("away_qb_name", ""),
            })
        if completed_rows:
            historical = pd.concat([historical, pd.DataFrame(completed_rows)], ignore_index=True)

    # NCAA Football only: real conference-aware reversion (see
    # elo_model.run_elo's team_group docstring), used for the margin
    # distribution regardless of which model wins THIS league's own
    # moneyline backtest (margin-survival/scorelines/spread always use
    # the point-margin model's own real margin distribution -- see
    # module docstring above) -- confirmed via a real paired-bootstrap
    # test to beat the flat-reversion fit on this specific margin task
    # (CI [+0.0023, +0.0029], 4/5 real seasons -- see
    # reports/ncaaf_model_selection_report.md), never assumed.
    team_group = None
    if league_id == "ncaaf":
        from src.data_collection.espn_api import fetch_real_college_conferences
        conferences = fetch_real_college_conferences("ncaaf")
        team_group = {t["display_name"]: conf for conf, roster in conferences.items() for t in roster}

    fit = fit_point_margin_model(historical, allows_ties=allows_ties, k_factor=ELO_K_FACTOR, team_group=team_group)
    # Elo-only candidate's home advantage and tie rate, from real history
    # exactly as backtest_team_sport.py estimates them per window.
    elo_hfa = home_advantage_from_history(historical)
    elo_tie_rate = tie_rate_from_history(historical) if allows_ties else 0.0
    league_avg_points = float(pd.concat([historical["home_score"], historical["away_score"]]).mean())

    # QB-rating adjustment (see nfl_qb_rating.py/backtest_nfl_qb_adjustment.py)
    # -- only for a league with real per-QB data (NFL, via nflverse) AND
    # only if its own real held-out-season backtest found the signal
    # significant; never assumed, and silently skipped (team-only
    # prediction) for any league/fixture without both real pieces.
    qb_shrunk_ratings: dict[str, float] = {}
    qb_coefficient = 0.0
    if "home_qb_name" in historical.columns:
        coef_path = REPO_ROOT / "data" / "outputs" / f"{league_id}_qb_adjustment_coefficient.csv"
        if coef_path.exists():
            coef_row = pd.read_csv(coef_path).iloc[0]
            if bool(coef_row["significant"]):
                qb_coefficient = float(coef_row["coefficient"])
                raw_qb_ratings, qb_n_starts = fit_qb_elo(historical)
                qb_shrunk_ratings = shrink_qb_ratings(raw_qb_ratings, qb_n_starts)

    # Real isotonic calibration (see calibrate_nfl_probabilities.py) --
    # only if that league's own real calibration backtest has actually
    # been run; refit fresh here each call, same "cheap, no stale
    # artifact" pattern market_blend_model.py already established for
    # soccer's own calibrators.
    calibrators = {}
    calibration_classes = ["home_win", "away_win"]
    calibration_summary_path = REPO_ROOT / "data" / "outputs" / f"{league_id}_2026_27_calibration_summary.csv"
    # Calibration only where its season-forward test adopted it (none, as
    # of 2026-12-02: it made every league's probabilities worse out of
    # sample -- see reports/team_rating_report.md).
    if choice["calibrate"] and calibration_summary_path.exists():
        calibration_backtest_path = REPO_ROOT / "data" / "outputs" / f"{league_id}_backtest_match_results.csv"
        if calibration_backtest_path.exists():
            calibration_backtest_df = pd.read_csv(calibration_backtest_path)
            calibration_backtest_df = calibration_backtest_df[calibration_backtest_df["actual_result"] != "draw"].reset_index(drop=True)
            # Calibrate whichever model actually won this league's own
            # real moneyline backtest (use_point_margin, computed
            # above) -- calibrating the LOSING model's raw probabilities
            # and applying that mapping to the WINNING model's live
            # output would be a real mismatch, not a cosmetic one.
            calibration_prefix = primary_prefix(league_id)
            calibration_backtest_df = calibration_backtest_df.dropna(subset=[f"{calibration_prefix}home_win"])
            calibrators = fit_calibrators(calibration_backtest_df, classes=calibration_classes, raw_col_prefix=calibration_prefix)

    # Spread / over-under sources, each chosen by its own walk-forward test
    # (src/evaluation/spread_total_test.py), separately from the moneyline.
    from src.evaluation.spread_total_test import choice as spread_total_choice
    st_choice = spread_total_choice(league_id)
    market_lines = load_market_lines(odds_path, league_id) if st_choice["market_lines"] else {}
    margin_fit = scoring_fit = efficiency_fit = None
    from src.evaluation.efficiency_test import efficiency_choice as _ef_choice
    if use_margin_rating or st_choice["margin"] == "margin_rating" or st_choice["total"] == "scoring" or _ef_choice(league_id)["total"]:
        from src.models import margin_rating
        games = historical.dropna(subset=["home_score", "away_score"]).copy()
        games["date"] = pd.to_datetime(games["date"])
        venue_source = pd.concat([games[["home_team", "venue"]],
                                  fixtures.rename(columns={"stadium": "venue"})[["home_team", "venue"]]], ignore_index=True)
        venues = margin_rating.home_venues(venue_source)
        games["neutral"] = [margin_rating.is_neutral(h, v, venues) for h, v in zip(games["home_team"], games.get("venue", pd.Series([""] * len(games))))]
        as_of = pd.Timestamp.now()
        st_bt_path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "spread_total_backtest.csv")
        st_bt = pd.read_csv(st_bt_path) if st_bt_path.exists() else None
        if use_margin_rating or st_choice["margin"] == "margin_rating":
            margin_fit = margin_rating.fit(games, as_of, league_id)
            oos = pd.read_csv(REPO_ROOT / "data" / "outputs" / league_path(league_id, "team_rating_backtest.csv"))
            margin_sigma = margin_rating.oos_sigma(
                ((oos["home_score"] - oos["away_score"]) - oos["mr_mean_margin"]).to_numpy(float), margin_fit.fit_sigma)
        # NBA over/under: possession-based efficiency ratings where
        # src/evaluation/efficiency_test.py adopted them.
        from src.evaluation.efficiency_test import efficiency_choice
        box_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "team_boxscores.csv")
        efficiency_fit = None
        if efficiency_choice(league_id)["total"] and box_path.exists():
            from src.models import efficiency_rating
            efficiency_fit = efficiency_rating.fit(efficiency_rating.add_possessions(games, pd.read_csv(box_path)), as_of, league_id)
            ef_bt = pd.read_csv(REPO_ROOT / "data" / "outputs" / league_path(league_id, "efficiency_backtest.csv"))
            efficiency_total_sigma = margin_rating.oos_sigma(
                ((ef_bt["home_score"] + ef_bt["away_score"]) - ef_bt["ef_total"]).to_numpy(float), efficiency_fit.fit_sigma_total)
        if st_choice["total"] == "scoring":
            scoring_fit = margin_rating.fit_scoring(games, as_of, league_id)
            total_sigma = margin_rating.oos_sigma(
                (st_bt["total"] - st_bt["sc_total"]).to_numpy(float) if st_bt is not None else np.array([]), scoring_fit.fit_sigma_total)

    meta = make_run_metadata(prefix=f"predict_{league_id}", season="2026-27")
    generated_at = now_utc_iso()
    market_weight = load_market_weight(league_id)  # see src/models/blend_weight.py
    existing_rows = load_existing_rows(out_path)
    rows = []
    n_frozen = 0
    for _, fx in fixtures.iterrows():
        home, away = fx["home_team"], fx["away_team"]
        kicked_off = has_kicked_off(fx["kickoff_utc"], generated_at)
        if kicked_off and fx["match_id"] in existing_rows:
            rows.append(frozen_row(existing_rows[fx["match_id"]], fx, real_results.get(fx["match_id"]), allows_ties))
            n_frozen += 1
            continue
        mean, sigma = predict_margin_distribution(fit, home, away)

        if qb_shrunk_ratings:
            adj = qb_adjustment(fx.get("home_qb_name"), fx.get("away_qb_name"), qb_shrunk_ratings)
            if adj is not None:
                mean += qb_coefficient * adj

        pm_mean, pm_sigma = mean, sigma  # point-margin model (+ NFL QB adjustment)
        neutral = margin_rating.is_neutral(home, fx.get("stadium", ""), venues) if margin_fit is not None or scoring_fit is not None else False
        mr_mean = margin_rating.predicted_margin(margin_fit, home, away, neutral) if margin_fit is not None else None
        if use_margin_rating:
            home_win, draw, away_win = margin_rating.win_probabilities(mr_mean, margin_sigma, elo_tie_rate)
        elif use_point_margin:
            home_win, draw, away_win = outcome_probabilities(pm_mean, pm_sigma, allows_ties)
        else:
            r_home = fit.elo_run.final_ratings.get(home, 1500.0)
            r_away = fit.elo_run.final_ratings.get(away, 1500.0)
            home_win, draw, away_win = team_sport_elo_probabilities(r_home, r_away, elo_hfa, elo_tie_rate)

        if calibrators:
            two_way_total = home_win + away_win
            raw_probs = {
                "home_win": home_win / two_way_total if two_way_total > 0 else 0.5,
                "away_win": away_win / two_way_total if two_way_total > 0 else 0.5,
            }
            calibrated = apply_calibration(calibrators, raw_probs, classes=calibration_classes)
            home_win = calibrated["home_win"] * (1 - draw)
            away_win = calibrated["away_win"] * (1 - draw)

        # Margin distribution for spread / scorelines (spread_total_test A).
        if st_choice["margin"] == "margin_rating":
            mean, sigma = mr_mean, margin_sigma
        else:
            mean, sigma = pm_mean, pm_sigma
        # Total distribution for over/under (spread_total_test B).
        home_sf, home_sa = team_rolling_score_avgs(historical, home, league_avg_points)
        away_sf, away_sa = team_rolling_score_avgs(historical, away, league_avg_points)
        if scoring_fit is not None:
            home_sf, away_sf = margin_rating.predicted_points(scoring_fit, home, away, neutral)
            mean_total, total_sd = home_sf + away_sf, total_sigma
        if efficiency_fit is not None:
            mean_total, total_sd = efficiency_rating.predict(efficiency_fit, home, away, neutral)[1], efficiency_total_sigma
        else:
            mean_total, total_sd = (home_sf + home_sa + away_sf + away_sa) / 2, fit.sigma
        home_pts, away_pts = predicted_score_from_margin(mean_total, mean, allows_ties)
        predicted_score = f"{home_pts}-{away_pts}"
        predicted_result = result_from_margin(home_pts - away_pts, allows_ties)

        # Lines: the market's consensus line where bookmakers post one, else
        # the model's own fair line. Where a market line exists its
        # de-vigged probability is published (spread_total_test C: the
        # models lose to the market at NFL closing lines).
        line_mkt = market_lines.get(fx["match_id"], {})
        total_line = line_mkt.get("total_line", round(mean_total * 2) / 2)
        over_prob = float(1 - norm.cdf(total_line, loc=mean_total, scale=total_sd))
        totals_blend_applied = "over_prob" in line_mkt
        if totals_blend_applied:
            over_prob = line_mkt["over_prob"]
        under_prob = 1 - over_prob

        handicap_line = line_mkt.get("spread_line", round(-mean * 2) / 2)  # home handicap
        home_cover_prob = cover_probability_at_line(mean, sigma, handicap_line)
        handicap_blend_applied = "home_cover_prob" in line_mkt
        if handicap_blend_applied:
            home_cover_prob = line_mkt["home_cover_prob"]

        odds = market_odds.get(fx["match_id"])
        rr = real_results.get(fx["match_id"])
        confidence = max(home_win, draw, away_win)

        blend_home_win = blend_draw = blend_away_win = ""
        market_blend_applied = False
        if apply_blend and odds is not None:
            # Real market has no real draw price (see load_market_odds) --
            # renormalize the model's own home/away share to 2-way before
            # blending, then rescale back down so the model's own real
            # draw estimate (the market has no real signal on tie risk)
            # still accounts for its own share of the final 3 probabilities.
            two_way_total = home_win + away_win
            model_home_2way = home_win / two_way_total if two_way_total > 0 else 0.5
            blended_home_2way = pool_one((model_home_2way, 1 - model_home_2way), (odds["home_fair_prob"], 1 - odds["home_fair_prob"]), market_weight)[0]
            blend_home_win = round(blended_home_2way * (1 - draw), 4)
            blend_away_win = round((1 - blended_home_2way) * (1 - draw), 4)
            blend_draw = round(draw, 4)
            market_blend_applied = True

        rows.append({
            "match_id": fx["match_id"], "season": fx["season"], "matchweek": fx["matchweek"],
            "date": fx["date"], "kickoff_utc": fx["kickoff_utc"], "home_team": home, "away_team": away,
            "stadium": fx["stadium"], "status": "completed" if rr else fx["status"],
            "prediction_mode": "regular_season_mode",
            "actual_home_goals": rr["home_goals"] if rr else "",
            "actual_away_goals": rr["away_goals"] if rr else "",
            "actual_result": result_from_margin(rr["home_goals"] - rr["away_goals"], allows_ties) if rr else "",
            "home_expected_goals_model_only": round(home_sf, 1), "away_expected_goals_model_only": round(away_sf, 1),
            "home_expected_goals_market_integrated": "", "away_expected_goals_market_integrated": "",
            "predicted_score_model_only": predicted_score, "predicted_score_market_integrated": "",
            "predicted_result_model_only": predicted_result, "predicted_result_market_integrated": "",
            "home_win_prob_model_only": round(home_win, 4), "draw_prob_model_only": round(draw, 4),
            "away_win_prob_model_only": round(away_win, 4),
            "home_win_prob_market_integrated": blend_home_win, "draw_prob_market_integrated": blend_draw,
            "away_win_prob_market_integrated": blend_away_win,
            "moneyline_pick": moneyline_pick(home_win, draw, away_win, home, away),
            "btts_pick": "", "totals_pick": totals_pick(over_prob, total_line),
            "spread_pick": spread_pick(home_cover_prob, handicap_line, home, away),
            "top_10_scorelines_model_only_json": json.dumps(top_n_scorelines(mean_total, mean, sigma, n=10)),
            "top_10_scorelines_market_integrated_json": "",
            "market_available": odds is not None, "closing_market_available": False,
            "market_blend_applied": market_blend_applied,
            "btts_yes_prob_model_only": "", "btts_no_prob_model_only": "",
            "total_goals_line_model_only": total_line, "over_prob_model_only": round(over_prob, 4),
            "under_prob_model_only": round(under_prob, 4), "totals_blend_applied": totals_blend_applied,
            "handicap_line_model_only": handicap_line, "home_cover_prob_model_only": round(home_cover_prob, 4),
            "away_cover_prob_model_only": round(1 - home_cover_prob, 4), "handicap_blend_applied": handicap_blend_applied,
            "squad_data_available": False, "injury_data_available": False, "lineup_data_available": False,
            "rest_day_diff": "", "congestion_diff": "",
            "home_elo": round(fit.elo_run.final_ratings.get(home, 1500.0), 1),
            "away_elo": round(fit.elo_run.final_ratings.get(away, 1500.0), 1),
            "confidence": round(confidence, 4), "upset_risk": round(1 - confidence, 4),
            "data_quality_score": DATA_QUALITY_SCORE,
            "market_home_odds": odds["home"] if odds else "",
            # No real draw price exists for these sports' h2h market (confirmed directly, see load_market_odds).
            "market_draw_odds": "",
            "market_away_odds": odds["away"] if odds else "",
            "moneyline_model_source": moneyline_source_note + postseason_note(fx), "derived_markets_model_source": derived_markets_source_note,
            "run_id": meta.run_id, "model_version": MODEL_VERSION, "generated_at": generated_at,
            # Only reachable for a kicked-off game with no earlier row
            # (e.g. a fixture first seen after it started).
            "prediction_source": AFTER_KICKOFF if kicked_off else PRE_KICKOFF,
        })
        # No published winner below 0.5% (src/utils/probability_guard.py);
        # the ledger below records the same guarded values.
        rows[-1] = guard_row(rows[-1], two_way=True)
        home_win, draw, away_win = (rows[-1]["home_win_prob_model_only"], rows[-1]["draw_prob_model_only"],
                                    rows[-1]["away_win_prob_model_only"])
        if blend_home_win != "":
            blend_home_win, blend_draw, blend_away_win = (rows[-1]["home_win_prob_market_integrated"], rows[-1]["draw_prob_market_integrated"],
                                                          rows[-1]["away_win_prob_market_integrated"])

        # Real audit trail + CLV history: only for a fixture that hasn't
        # kicked off (a pre-kickoff prediction, the only kind that can
        # ever be honestly scored or have real future closing-line
        # history) -- matches prediction_ledger.py's own leak-safe
        # discipline for soccer, generalized here via the new
        # hash-chained ledger (see hash_chained_ledger.py). Gated on
        # kickoff, not on "no result yet": a game in progress, awaiting
        # its result, or postponed after its listed time must never get
        # a ledger entry stamped after kickoff.
        if not kicked_off:
            append_prediction(league_id, {
                "match_id": fx["match_id"], "kickoff_utc": fx["kickoff_utc"], "prediction_timestamp": generated_at,
                "model_version": MODEL_VERSION, "run_id": meta.run_id,
                "model_home_win_prob": home_win, "model_draw_prob": draw, "model_away_win_prob": away_win,
                "market_home_win_prob": odds["home_fair_prob"] if odds else None,
                "market_away_win_prob": odds["away_fair_prob"] if odds else None,
                "blended_home_win_prob": blend_home_win or None, "blended_draw_prob": blend_draw or None,
                "blended_away_win_prob": blend_away_win or None,
            })
            if odds is not None:
                append_odds_snapshot(league_id, [{
                    "match_id": fx["match_id"], "snapshot_timestamp": generated_at, "kickoff_utc": fx["kickoff_utc"],
                    "home_fair_prob": odds["home_fair_prob"], "away_fair_prob": odds["away_fair_prob"],
                    "devig_method": devig_method, "run_id": meta.run_id,
                }])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    n_with_market = sum(1 for r in rows if r["market_available"] in (True, "True"))
    print(f"Wrote {len(rows)} predictions to {out_path} ({n_with_market} with real current market odds, "
          f"{n_frozen} kicked-off games kept frozen at their published prediction)")
    log_experiment(meta, stage=f"predict_{league_id}_matches", notes=f"{len(rows)} fixtures, moneyline={'point_margin' if use_point_margin else 'elo_only'}")


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", required=True, choices=["nfl", "nba", "ncaaf", "ncaab"], dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
