"""Did +EV legs (src/betting/ev.py) make money on this season's real odds?

For every finished 2026/27 match in every league, rebuilds the bookmaker
odds history from git (every committed version of
data/raw/{league}_2026_27_real_odds.csv), takes the LAST snapshot at least
BET_LEAD_HOURS before kickoff (a bet you could actually have placed),
finds every +EV leg under each reference ("model" / "pinnacle" /
"consensus"), and settles it on the real result at the offered price.

Closing line value (CLV): where a later pre-kickoff snapshot exists, the
leg's price is also compared with Pinnacle's last pre-kickoff fair price
(CLV = bet odds x closing fair probability - 1). Positive average CLV is
the standard evidence of a real edge -- it needs far fewer bets than ROI.

Parlays: per reference, each match contributes at most its single best-EV
leg; every UTC day's legs (all leagues pooled) form a round-robin of every
2- and 3-leg combination of different matches (capped at ROUND_ROBIN_MAX
legs per day, best EV first), 1 unit each, settled on the real results.

Run: python -m src.betting.ev_backtest
"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.betting import ev as EV  # noqa: E402
from src.leagues import league_path  # noqa: E402

LEAGUES = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1", "ucl", "uel", "uecl", "nfl", "nba", "ncaaf", "ncaab"]
TWO_WAY = {"nfl", "nba", "ncaaf", "ncaab"}
BET_LEAD_HOURS = 1.0
ROUND_ROBIN_MAX = 6
N_BOOT = 4000
SEED = 20261213
OUT = REPO_ROOT / "data" / "outputs" / "betting"
REPORT = REPO_ROOT / "reports" / "betting" / "ev_backtest.md"
RESULT_INDEX = {"home_win": "home", "draw": "draw", "away_win": "away"}


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout


def odds_history(league_id: str) -> pd.DataFrame:
    rel = f"data/raw/{league_path(league_id, '2026_27_real_odds.csv')}"
    frames = []
    for sha in _git("log", "--format=%H", "--", rel).split():
        try:
            text = _git("show", f"{sha}:{rel}")
        except subprocess.CalledProcessError:
            continue
        df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
        if "bookmaker" not in df:
            continue
        df = df[(df["market_type"] == "h2h") & (df["is_real_data"] == "True") & (df["current_home_odds"] != "")]
        frames.append(df[["match_id", "bookmaker", "current_home_odds", "current_draw_odds", "current_away_odds",
                          "odds_timestamp", "kickoff_utc"]])
    if not frames:
        return pd.DataFrame()
    s = pd.concat(frames, ignore_index=True).drop_duplicates()
    s["fetched"] = pd.to_datetime(s["odds_timestamp"], utc=True, format="ISO8601", errors="coerce")
    s["kickoff"] = pd.to_datetime(s["kickoff_utc"], utc=True, format="ISO8601", errors="coerce")
    for c in ("home", "draw", "away"):
        s[c] = pd.to_numeric(s[f"current_{c}_odds"], errors="coerce")
    s = s[(s["fetched"] < s["kickoff"]) & (s["home"] > 1) & (s["away"] > 1)]
    return s[["match_id", "bookmaker", "home", "draw", "away", "fetched", "kickoff"]]


def results_and_model(league_id: str) -> pd.DataFrame:
    p = pd.read_csv(REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_match_predictions.csv"), dtype=str,
                    keep_default_na=False)
    p = p[(p["status"] == "completed") & p["actual_result"].isin(RESULT_INDEX)]
    m = pd.DataFrame({"match_id": p["match_id"], "home_team": p["home_team"], "away_team": p["away_team"],
                      "result": p["actual_result"].map(RESULT_INDEX),
                      "honest_model": p.get("prediction_source", "").isin(["pre_kickoff", "ledger_pre_kickoff"])})
    for c, col in (("home", "home_win_prob_model_only"), ("draw", "draw_prob_model_only"), ("away", "away_win_prob_model_only")):
        m[f"m_{c}"] = pd.to_numeric(p[col], errors="coerce")
    if league_id in TWO_WAY:  # no draw market: renormalize the two winners
        s = m["m_home"] + m["m_away"]
        m["m_home"], m["m_away"], m["m_draw"] = m["m_home"] / s, m["m_away"] / s, np.nan
    return m


def league_legs(league_id: str) -> pd.DataFrame:
    two_way = league_id in TWO_WAY
    snaps = odds_history(league_id)
    if snaps.empty:
        return pd.DataFrame()
    res = results_and_model(league_id).set_index("match_id")
    rows = []
    for mid, g in snaps.groupby("match_id"):
        if mid not in res.index:
            continue
        r = res.loc[mid]
        kickoff = g["kickoff"].iloc[0]
        eligible = g[g["fetched"] <= kickoff - pd.Timedelta(hours=BET_LEAD_HOURS)]
        if eligible.empty:
            continue
        bet_time = eligible["fetched"].max()
        snap = eligible[eligible["fetched"] == bet_time]
        close_time = g["fetched"].max()
        close = g[g["fetched"] == close_time]
        model = None
        if r["honest_model"] and not np.isnan(r["m_home"]):
            model = {"home": r["m_home"], "away": r["m_away"]} | ({} if two_way else {"draw": r["m_draw"]})
        close_pin = EV.references(close, two_way)["pinnacle"] if close_time > bet_time else None
        for leg in EV.candidate_legs(snap, model, two_way, min_ev=0.0):
            won = leg["outcome"] == r["result"]
            rows.append({"league": league_id, "match_id": mid, "home_team": r["home_team"], "away_team": r["away_team"],
                         "kickoff": kickoff, "bet_time": bet_time, "hours_before": (kickoff - bet_time).total_seconds() / 3600,
                         **leg, "won": won, "profit": leg["odds"] - 1 if won else -1.0,
                         "clv": (leg["odds"] * close_pin[leg["outcome"]] - 1) if close_pin else np.nan})
    return pd.DataFrame(rows)


def _ci(x: np.ndarray, rng) -> tuple[float, float]:
    if len(x) < 2:
        return (np.nan, np.nan)
    m = x[rng.integers(0, len(x), size=(N_BOOT, len(x)))].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def summarize(legs: pd.DataFrame, by: list[str], rng) -> pd.DataFrame:
    out = []
    for key, g in legs.groupby(by):
        lo, hi = _ci(g["profit"].to_numpy(), rng)
        clv = g["clv"].dropna()
        clo, chi = _ci(clv.to_numpy(), rng)
        out.append({**dict(zip(by, key if isinstance(key, tuple) else (key,))), "bets": len(g), "hit_rate": g["won"].mean(),
                    "avg_odds": g["odds"].mean(), "claimed_ev": g["ev"].mean(), "roi": g["profit"].mean(), "roi_lo": lo, "roi_hi": hi,
                    "n_clv": len(clv), "avg_clv": clv.mean() if len(clv) else np.nan, "clv_lo": clo, "clv_hi": chi})
    return pd.DataFrame(out)


def parlay_backtest(legs: pd.DataFrame, rng) -> pd.DataFrame:
    out = []
    for ref, g in legs.groupby("reference"):
        best = g.sort_values("ev", ascending=False).drop_duplicates("match_id")
        best = best.assign(day=best["kickoff"].dt.strftime("%Y-%m-%d"))
        for size in (2, 3):
            profits, evs = [], []
            for _, day in best.groupby("day"):
                pool = day.head(ROUND_ROBIN_MAX).to_dict("records")
                for combo in EV.round_robin(pool, sizes=(size,)):
                    odds = np.prod([l["odds"] for l in combo])
                    profits.append(odds - 1 if all(l["won"] for l in combo) else -1.0)
                    evs.append(EV.parlay(combo)["ev"])
            p = np.array(profits)
            lo, hi = _ci(p, rng)
            out.append({"reference": ref, "legs_per_parlay": size, "parlays": len(p),
                        "hit_rate": float((p > -1).mean()) if len(p) else np.nan, "claimed_ev": float(np.mean(evs)) if evs else np.nan,
                        "roi": float(p.mean()) if len(p) else np.nan, "roi_lo": lo, "roi_hi": hi,
                        "biggest_win": float(p.max()) if len(p) else np.nan})
    return pd.DataFrame(out)


def main() -> None:
    rng = np.random.default_rng(SEED)
    frames = []
    for lg in LEAGUES:
        legs = league_legs(lg)
        print(f"{lg:10} {len(legs):6} candidate legs (EV >= 0)")
        frames.append(legs)
    all_legs = pd.concat([f for f in frames if not f.empty], ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    all_legs.to_csv(OUT / "ev_backtest_legs.csv", index=False)
    legs = all_legs[all_legs["ev"] >= EV.MIN_EV]
    by_ref = summarize(legs, ["reference"], rng)
    by_league = summarize(legs, ["reference", "league"], rng)
    by_threshold = pd.concat([summarize(all_legs[all_legs["ev"] >= t].assign(min_ev=t), ["reference", "min_ev"], rng)
                              for t in (0.0, 0.02, 0.05, 0.10)], ignore_index=True)
    parlays = parlay_backtest(legs, rng)
    for name, df in (("by_reference", by_ref), ("by_league", by_league), ("by_threshold", by_threshold), ("parlays", parlays)):
        df.to_csv(OUT / f"ev_backtest_{name}.csv", index=False)
    _report(all_legs, by_ref, by_league, by_threshold, parlays)
    print(by_ref.round(4).to_string(index=False))
    print(parlays.round(4).to_string(index=False))


def _fmt(df: pd.DataFrame) -> str:
    d = df.copy()
    for c in d.columns:
        if c in ("hit_rate", "claimed_ev", "roi", "roi_lo", "roi_hi", "avg_clv", "clv_lo", "clv_hi"):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{v:+.1%}" if c != "hit_rate" else f"{v:.0%}")
        elif c in ("avg_odds", "biggest_win", "min_ev"):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{v:.2f}")
    return d.to_markdown(index=False)


def _report(all_legs, by_ref, by_league, by_threshold, parlays) -> None:
    span = f"{all_legs['kickoff'].min():%Y-%m-%d} to {all_legs['kickoff'].max():%Y-%m-%d}"
    lines = ["# +EV legs and parlays -- backtest on this season's real odds", "",
             f"Every finished match {span} with a bookmaker odds snapshot in git history taken >= {BET_LEAD_HOURS:g}h before "
             f"kickoff. A leg is +EV when p_true x best sportsbook price - 1 >= {EV.MIN_EV:.0%} (prices above {EV.MAX_ODDS:g} "
             "excluded; exchanges excluded). Flat 1-unit stakes. ROI and closing-line-value (CLV, vs Pinnacle's last "
             "pre-kickoff fair price) with paired-bootstrap 95% CIs. See src/betting/ev.py for the exact rules, fixed "
             "before this was run.", "",
             "References: **model** = our published model-only probability; **pinnacle** = Pinnacle's margin-free price; "
             "**consensus** = every other bookmaker's margin-free price, averaged.", "",
             "## Single legs", "", _fmt(by_ref), "",
             "## By EV threshold", "", _fmt(by_threshold), "",
             "## By league", "", _fmt(by_league), "",
             "## Parlays (daily round-robins of the best leg per match, all leagues pooled)", "", _fmt(parlays), ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
