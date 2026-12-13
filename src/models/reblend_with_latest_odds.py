"""Re-blend every not-yet-kicked-off published prediction with the latest
real odds, without refitting any model.

Why: odds sharpen as kickoff approaches, but a published prediction only
picked up new odds when its predictor re-ran -- daily for the UCL and US
sports, and only on a gameweek lock for the domestic soccer leagues, so
a domestic market-integrated probability could be days old. This runs
after every odds refresh (daily, and in the near-kickoff workflow).

For each match that has NOT kicked off and has real odds now, it applies
the SAME pieces the league's own predictor uses -- its odds loader, its
"is blending significant" gate, and its cross-validated market weight
(src/models/blend_weight.py) -- to the row's unchanged model-only
probabilities, and rewrites only the odds-dependent fields:
- market_available, market_blend_applied, *_market_integrated 1X2,
- market_*_odds where the league's schema has them,
- for soccer (where picks follow the blended probability):
  moneyline_pick, confidence, upset_risk.
A row whose odds-dependent fields actually change becomes a new
published prediction: generated_at/run_id are stamped now (necessarily
before kickoff), prediction_source stays "pre_kickoff", and the change
is appended to the league's ledger. Spread/totals blends are NOT
re-blended here -- they still refresh when the predictor next runs.

Run: python -m src.models.reblend_with_latest_odds --league epl
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.leagues import league_path, load_league_config  # noqa: E402
from src.models.blend_weight import load_market_weight, pool_one  # noqa: E402
from src.models.prediction_freeze import PRE_KICKOFF, has_kicked_off, write_csv_like_original  # noqa: E402
from src.utils.probability_guard import guard_row  # noqa: E402
from src.models.scoreline_models import moneyline_pick  # noqa: E402
from src.utils.versioning import MODEL_VERSION, make_run_metadata, now_utc_iso  # noqa: E402

DOMESTIC = {"epl", "la_liga", "serie_a", "bundesliga", "ligue_1"}
TEAM_SPORTS = {"nfl", "nba", "ncaaf", "ncaab"}
OUT = REPO_ROOT / "data" / "outputs"
RAW = REPO_ROOT / "data" / "raw"


def _fmt(v: float) -> str:
    return str(round(v, 4))


def latest_market(league_id: str) -> tuple[dict[str, dict], bool]:
    """({match_id: {"probs": (home, draw, away) fair probabilities,
    "odds": (home, draw, away) decimal or None}}, blend gate) using the
    league's own predictor's loader and gate."""
    odds_path = RAW / league_path(league_id, "2026_27_real_odds.csv")
    if league_id in DOMESTIC:
        from src.evaluation.prediction_ledger import load_combined_match_odds
        from src.models.market_blend_model import evaluate_market_blend
        raw = load_combined_match_odds(odds_path, RAW / league_path(league_id, "2026_27_match_odds.csv"))
        market = {
            mid: {"probs": (float(o["home_implied_probability_no_vig"]), float(o["draw_implied_probability_no_vig"]),
                            float(o["away_implied_probability_no_vig"])), "odds": None}
            for mid, o in raw.items()
        }
        backtest = pd.read_csv(OUT / league_path(league_id, "backtest_match_results.csv"))
        return market, bool(evaluate_market_blend(results_df=backtest, league_id=league_id)["blend_significant"])
    if league_id in ("ucl", "uel", "uecl"):
        from src.features.build_market_features import remove_overround
        from src.models.predict_continental_cup_matches import load_market_odds, should_apply_market_blend
        raw = load_market_odds(odds_path)
        market = {mid: {"probs": remove_overround((o["home"], o["draw"], o["away"])), "odds": (o["home"], o["draw"], o["away"])}
                  for mid, o in raw.items()}
        return market, should_apply_market_blend(league_id)
    from src.models.predict_team_sport_matches import load_market_odds, should_apply_market_blend
    raw = load_market_odds(odds_path, league_id)
    market = {mid: {"probs": (o["home_fair_prob"], 0.0, o["away_fair_prob"]), "odds": (o["home"], None, o["away"])}
              for mid, o in raw.items()}
    return market, should_apply_market_blend(league_id)


def reblend_row(row: dict, market: dict, apply_blend: bool, weight: float, league_id: str) -> dict:
    """The row's odds-dependent fields recomputed from `market` (pure;
    returns a new dict, `row` untouched)."""
    out = dict(row)
    model = tuple(float(row[c] or 0.0) for c in ("home_win_prob_model_only", "draw_prob_model_only", "away_win_prob_model_only"))
    out["market_available"] = "True"
    if "market_home_odds" in out and market["odds"] is not None:
        h, d, a = market["odds"]
        out["market_home_odds"], out["market_away_odds"] = str(h), str(a)
        out["market_draw_odds"] = "" if d is None else str(d)

    blended = None
    if apply_blend:
        if league_id in TEAM_SPORTS:
            # No real draw price for these sports: blend the 2-way home
            # share, then rescale so the model's own draw estimate keeps
            # its share -- exactly as predict_team_sport_matches.py does.
            draw = model[1]
            two_way = model[0] + model[2]
            model_home = model[0] / two_way if two_way > 0 else 0.5
            market_home = market["probs"][0] / (market["probs"][0] + market["probs"][2])
            home2 = pool_one((model_home, 1 - model_home), (market_home, 1 - market_home), weight)[0]
            blended = (home2 * (1 - draw), draw, (1 - home2) * (1 - draw))
        else:
            blended = pool_one(model, market["probs"], weight)
    out["market_blend_applied"] = str(blended is not None)
    names = ("home_win_prob_market_integrated", "draw_prob_market_integrated", "away_win_prob_market_integrated")
    for name, value in zip(names, blended or ("", "", "")):
        out[name] = _fmt(value) if blended is not None else ""

    if league_id not in TEAM_SPORTS:
        effective = blended or model
        confidence = max(effective)
        out["moneyline_pick"] = moneyline_pick(*effective, row["home_team"], row["away_team"])
        out["confidence"], out["upset_risk"] = _fmt(confidence), _fmt(1 - confidence)
    return out


ODDS_FIELDS = ("market_available", "market_blend_applied", "home_win_prob_market_integrated", "draw_prob_market_integrated",
               "away_win_prob_market_integrated", "market_home_odds", "market_draw_odds", "market_away_odds",
               "moneyline_pick", "confidence", "upset_risk")


def _same(a: str, b: str) -> bool:
    if a == b:
        return True
    try:
        return abs(float(a) - float(b)) < 5e-5
    except (TypeError, ValueError):
        return str(a).lower() == str(b).lower()


def reblend_league(league_id: str, now: str | None = None) -> int:
    path = OUT / league_path(league_id, "2026_27_match_predictions.csv")
    if not path.exists():
        return 0
    now = now or now_utc_iso()
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    market, apply_blend = latest_market(league_id)
    weight = load_market_weight(league_id)
    meta = make_run_metadata(prefix=f"reblend_{league_id}", season="2026-27")

    changed_rows = []
    for idx, row in df.iterrows():
        mkt = market.get(row["match_id"])
        if mkt is None or row["status"] != "scheduled" or has_kicked_off(row["kickoff_utc"], now):
            continue
        # two_way for the US sports (fixed 2026-12-13): the guard leaves their
        # tie probability alone; two_way=False gave NBA/NCAAB games a 0.5% "draw".
        new = guard_row(reblend_row(row.to_dict(), mkt, apply_blend, weight, league_id), two_way=league_id in TEAM_SPORTS)
        if all(_same(str(row.get(f, "")), str(new.get(f, ""))) for f in ODDS_FIELDS if f in df.columns):
            continue
        new.update(generated_at=now, run_id=meta.run_id, model_version=MODEL_VERSION, prediction_source=PRE_KICKOFF)
        for col in df.columns:
            df.at[idx, col] = new.get(col, "")
        changed_rows.append((new, mkt))

    if changed_rows:
        write_csv_like_original(df, path)
        _append_ledger(league_id, changed_rows)
    print(f"{league_id}: re-blended {len(changed_rows)} upcoming prediction(s) with the latest odds "
          f"(market weight {weight}, blend {'on' if apply_blend else 'off'})")
    return len(changed_rows)


def _append_ledger(league_id: str, changed: list[tuple[dict, dict]]) -> None:
    if league_id in DOMESTIC:
        from src.evaluation.prediction_ledger import append_to_ledger
        odds_by_id = {r["match_id"]: {"home_implied_probability_no_vig": m["probs"][0], "draw_implied_probability_no_vig": m["probs"][1],
                                      "away_implied_probability_no_vig": m["probs"][2]} for r, m in changed}
        append_to_ledger([r for r, _ in changed], OUT / league_path(league_id, "2026_27_prediction_ledger.csv"), match_odds_by_id=odds_by_id)
    elif league_id in TEAM_SPORTS:
        from src.evaluation.hash_chained_ledger import append_prediction
        for r, m in changed:
            append_prediction(league_id, {
                "match_id": r["match_id"], "kickoff_utc": r["kickoff_utc"], "prediction_timestamp": r["generated_at"],
                "model_version": r["model_version"], "run_id": r["run_id"],
                "model_home_win_prob": r["home_win_prob_model_only"], "model_draw_prob": r["draw_prob_model_only"],
                "model_away_win_prob": r["away_win_prob_model_only"],
                "market_home_win_prob": m["probs"][0], "market_away_win_prob": m["probs"][2],
                "blended_home_win_prob": r["home_win_prob_market_integrated"] or None,
                "blended_draw_prob": r["draw_prob_market_integrated"] or None,
                "blended_away_win_prob": r["away_win_prob_market_integrated"] or None,
            })
    # The UEFA club competitions keep no ledger (see predict_continental_cup_matches.py).


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", required=True, dest="league_id")
    args = parser.parse_args()
    load_league_config(args.league_id)
    reblend_league(args.league_id)
