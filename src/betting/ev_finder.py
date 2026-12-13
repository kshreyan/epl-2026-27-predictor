"""Today's +EV legs for upcoming matches, published ONLY where the backtest
says that kind of leg has actually made money.

For every league's not-yet-kicked-off matches, using the latest odds
snapshot (data/raw/{league}_2026_27_real_odds.csv) and our published
model-only probabilities, every leg that src/betting/ev.py rates +EV under
each reference ("model", "pinnacle", "consensus") is listed with:
- validated: True only if this (reference, league) passed the backtest
  (src/betting/ev_backtest.py): >= MIN_VALIDATED_BETS settled bets and a
  95% CI on ROI entirely above zero -- or, as the faster signal, >=
  MIN_CLV_BETS legs with a 95% CI on closing-line value entirely above zero.
- the backtest's own record for that (reference, league), so the reason a
  leg is or isn't validated is visible.

Parlays are built only from validated legs (best leg per match, matches in
different games): every 2- and 3-leg round-robin combination, with its
combined odds, hit probability, EV and a quarter-Kelly stake.

The backtest re-runs weekly on the growing odds history, so a league
unlocks by itself if an edge appears -- and locks again if it fades.

Outputs: data/outputs/betting/ev_legs.csv, data/outputs/dashboard/ev_board.json

Run: python -m src.betting.ev_finder
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.betting import ev as EV  # noqa: E402
from src.betting.ev_backtest import LEAGUES, TWO_WAY  # noqa: E402
from src.leagues import league_path  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

OUT = REPO_ROOT / "data" / "outputs" / "betting"
DASHBOARD = REPO_ROOT / "data" / "outputs" / "dashboard"
MIN_VALIDATED_BETS = 100
MIN_CLV_BETS = 50


def validation_table() -> pd.DataFrame:
    path = OUT / "ev_backtest_by_league.csv"
    if not path.exists():
        return pd.DataFrame(columns=["reference", "league", "validated"])
    t = pd.read_csv(path)
    by_roi = (t["bets"] >= MIN_VALIDATED_BETS) & (t["roi_lo"] > 0)
    by_clv = (t["n_clv"] >= MIN_CLV_BETS) & (t["clv_lo"] > 0)
    t["validated"] = by_roi | by_clv
    return t


def upcoming_legs(league_id: str, now: pd.Timestamp) -> list[dict]:
    two_way = league_id in TWO_WAY
    odds_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_odds.csv")
    pred_path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv")
    if not odds_path.exists() or not pred_path.exists():
        return []
    o = pd.read_csv(odds_path, dtype=str, keep_default_na=False)
    o = o[(o["market_type"] == "h2h") & (o["is_real_data"] == "True") & (o["current_home_odds"] != "")]
    if o.empty:
        return []
    snap = pd.DataFrame({"match_id": o["match_id"], "bookmaker": o["bookmaker"],
                         **{c: pd.to_numeric(o[f"current_{c}_odds"], errors="coerce") for c in ("home", "draw", "away")},
                         "odds_timestamp": o["odds_timestamp"]})
    p = pd.read_csv(pred_path, dtype=str, keep_default_na=False).set_index("match_id")
    legs = []
    for mid, g in snap.groupby("match_id"):
        if mid not in p.index or p.at[mid, "status"] != "scheduled" or pd.Timestamp(p.at[mid, "kickoff_utc"]) <= now:
            continue
        r = p.loc[mid]
        m = {c: pd.to_numeric(r[f"{k}_prob_model_only"], errors="coerce") for c, k in (("home", "home_win"), ("draw", "draw"), ("away", "away_win"))}
        if two_way and not np.isnan(m["home"]):
            s = m["home"] + m["away"]
            m = {"home": m["home"] / s, "away": m["away"] / s}
        model = None if np.isnan(m["home"]) else m
        for leg in EV.candidate_legs(g, model, two_way):
            team = {"home": r["home_team"], "away": r["away_team"], "draw": "Draw"}[leg["outcome"]]
            legs.append({"league": league_id, "match_id": mid, "kickoff_utc": r["kickoff_utc"], "home_team": r["home_team"],
                         "away_team": r["away_team"], "pick": team, **leg, "odds_timestamp": g["odds_timestamp"].max()})
    return legs


def main() -> None:
    now = pd.Timestamp(now_utc_iso())
    val = validation_table()
    ok = {(r.reference, r.league) for r in val.itertuples() if r.validated}
    legs = [l for lg in LEAGUES for l in upcoming_legs(lg, now)]
    df = pd.DataFrame(legs)
    if not df.empty:
        df["validated"] = [(r, lg) in ok for r, lg in zip(df["reference"], df["league"])]
        rec = val.set_index(["reference", "league"]) if not val.empty else None
        for col in ("bets", "roi", "roi_lo", "roi_hi"):
            df[f"backtest_{col}"] = [rec[col].get((r, lg), np.nan) if rec is not None else np.nan
                                     for r, lg in zip(df["reference"], df["league"])]
        df["kelly_quarter"] = [EV.kelly_fraction(p_, o_) for p_, o_ in zip(df["p_true"], df["odds"])]
        df = df.sort_values(["validated", "ev"], ascending=[False, False])
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "ev_legs.csv", index=False)

    validated = df[df["validated"]] if not df.empty else df
    best = validated.sort_values("ev", ascending=False).drop_duplicates("match_id").head(8).to_dict("records") if len(validated) else []
    parlays = []
    for combo in EV.round_robin(best, sizes=(2, 3)):
        pr = EV.parlay(combo)
        parlays.append({**pr, "kelly_quarter": EV.kelly_fraction(pr["p_hit"], pr["odds"]),
                        "legs": [{k: l[k] for k in ("league", "home_team", "away_team", "pick", "odds", "bookmaker", "p_true", "ev")} for l in combo]})
    parlays.sort(key=lambda x: -x["ev"])

    def safe(v):
        if isinstance(v, (np.floating, float)):
            return None if not np.isfinite(v) else float(v)
        if isinstance(v, np.integer):
            return int(v)
        if isinstance(v, np.bool_):
            return bool(v)
        return v
    board = {
        "generated_at": now_utc_iso(),
        "rule": f"EV = p_true x best sportsbook price - 1 >= {EV.MIN_EV:.0%}; published only for (reference, league) pairs whose "
                f"backtest shows ROI with a 95% CI above zero over >= {MIN_VALIDATED_BETS} bets, or CLV with a 95% CI above zero "
                f"over >= {MIN_CLV_BETS} legs.",
        "validated_pairs": sorted(f"{r} / {lg}" for r, lg in ok),
        "backtest": [{k: safe(v) for k, v in r.items()} for r in pd.read_csv(OUT / "ev_backtest_by_reference.csv").to_dict("records")]
                    if (OUT / "ev_backtest_by_reference.csv").exists() else [],
        "validated_legs": [{k: safe(v) for k, v in r.items()} for r in validated.to_dict("records")] if len(validated) else [],
        "unvalidated_leg_count": int((~df["validated"]).sum()) if not df.empty else 0,
        "parlays": parlays[:50],
    }
    DASHBOARD.mkdir(parents=True, exist_ok=True)
    (DASHBOARD / "ev_board.json").write_text(json.dumps(board, allow_nan=False, default=str))
    print(f"{len(df)} candidate +EV legs on upcoming matches; {len(validated)} validated; {len(parlays)} parlays "
          f"(validated pairs: {board['validated_pairs'] or 'none'})")


if __name__ == "__main__":
    main()
