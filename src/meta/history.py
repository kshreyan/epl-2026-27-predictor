"""Point-in-time historical predictions for the meta-model.

Every row is a pregame prediction that was produced walk-forward (the
primary model was fitted only on games before that date) by the
project's existing backtests, plus the real pregame market price where
one was recorded. Nothing here refits a primary model on its own test
games.

Two regimes, matching the live site (src/meta/config.py):

market -- the published probability is the de-vigged bookmaker price
  (blend weight 1.0; UCL 0.9 market / 0.1 model):
    * domestic soccer: football-data.co.uk pre-match all-bookmaker
      average (Avg*) prices, 2019-20..2025-26, model = Dixon-Coles;
    * UCL: The Odds API pre-match snapshots + ESPN, 2020-21..2025-26,
      published = 0.9/0.1 log-odds pool of market and Dixon-Coles;
    * NBA / NCAAB: ESPN closing moneylines, 2025-26 only;
    * NFL: nflverse closing moneylines, 2021-2025;
    * NCAAF: The Odds API pre-match snapshot, 2023-2025.
model -- no price: the league's deployed rating model alone:
    * domestic soccer: 50/50 log-odds pool of Dixon-Coles and the
      expected-goals ratings (xg_model.py), 2022-23..2025-26 -- the live
      model additionally applies isotonic calibration to Dixon-Coles,
      which cannot be reproduced point-in-time, so it is left out here
      (documented gap);
    * UCL: the same pool from UCL's own xG ratings, 2022-23..2025-26;
    * US: the deployed rating (margin rating; NFL Elo) from
      {league}_team_rating_backtest.csv.

Results are 90-minute / final-score results as recorded by each source.
An NFL tie is a void (push) for a two-way moneyline: kept with
actual_result = "tie" and excluded from training and scoring.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from src.meta.config import CONTINENTAL, REPO_ROOT, SOCCER_DOMESTIC, UCL_MARKET_WEIGHT

sys.path.insert(0, str(REPO_ROOT))
OUTPUTS = REPO_ROOT / "data" / "outputs"
RAW = REPO_ROOT / "data" / "raw"

COLUMNS = ["league", "season", "date", "home_team", "away_team", "regime", "p_home", "p_draw", "p_away",
           "m_home", "m_draw", "m_away", "neutral", "home_rest", "away_rest", "actual_result", "source",
           # v2 (2026-12-03): real decimal prices (payout tests), earlier price (line movement),
           # best-vs-average price gap (bookmaker dispersion), Elo probability (model disagreement)
           "odds_home", "odds_draw", "odds_away", "e_home", "e_draw", "e_away",
           "disp_home", "disp_draw", "disp_away", "elo_home"]


def _frame(df: pd.DataFrame, **const) -> pd.DataFrame:
    out = df.assign(**const)
    for c in COLUMNS:
        if c not in out:
            out[c] = np.nan
    out["date"] = pd.to_datetime(out["date"]).dt.tz_localize(None)
    out["season"] = out["season"].astype(str)
    return out[COLUMNS]


# ---------------------------------------------------------------- soccer
def football_data_odds(league_id: str, seasons: list[str]) -> pd.DataFrame:
    """football-data.co.uk all-bookmaker average prices: pre-match (Avg*,
    collected a few days out) and closing (AvgC*), plus the best closing
    price (MaxC*). Rows missing either average are skipped, never filled."""
    from src.features.market_devig import DEVIG_METHODS
    from src.leagues import load_league_config
    from src.models.market_blend_model import RAW_CACHE_DIR, SEASON_CODES
    from src.utils.team_names import normalize_team_name
    devig = DEVIG_METHODS["multiplicative"]
    code = load_league_config(league_id).football_data_code
    rows = []
    for season in seasons:
        f = pd.read_csv(RAW_CACHE_DIR / f"{code}_{SEASON_CODES[season]}.csv")
        for r in f.to_dict("records"):
            pre = [r.get(c) for c in ("AvgH", "AvgD", "AvgA")]
            close = [r.get(c) for c in ("AvgCH", "AvgCD", "AvgCA")]
            mx = [r.get(c) for c in ("MaxCH", "MaxCD", "MaxCA")]
            if any(pd.isna(x) or x <= 1 for x in pre + close):
                continue
            pp, pc = devig(tuple(pre)), devig(tuple(close))
            disp = [(1 / c - 1 / m) if (m and not pd.isna(m) and m > 1) else np.nan for c, m in zip(close, mx)]
            rows.append({"date": pd.to_datetime(r["Date"], dayfirst=True), "home_team": normalize_team_name(r["HomeTeam"], league_id=league_id),
                         "away_team": normalize_team_name(r["AwayTeam"], league_id=league_id),
                         "p_home": pc[0], "p_draw": pc[1], "p_away": pc[2], "e_home": pp[0], "e_draw": pp[1], "e_away": pp[2],
                         "odds_home": close[0], "odds_draw": close[1], "odds_away": close[2],
                         "disp_home": disp[0], "disp_draw": disp[1], "disp_away": disp[2]})
    return pd.DataFrame(rows)


def soccer_market(league_id: str) -> pd.DataFrame:
    d = pd.read_csv(OUTPUTS / f"{league_id}_market_blend_backtest.csv", parse_dates=["date"]).dropna(
        subset=["market_home_win", "market_draw", "market_away_win"])
    if league_id in CONTINENTAL:
        from src.models.blend_weight import load_market_weight, weighted_pool
        # UCL: Dixon-Coles at its fixed 0.9 weight (unchanged). UEL/UECL:
        # the selected model's primary_* columns at the league's own
        # cross-validated weight -- what the live predictor publishes.
        # UCL switched to its selected model's primary_* columns and its
        # cross-validated weight when its pooled model was selected (2026-12-10).
        if "primary_home_win" in d.columns:
            prefix, weight = "primary", load_market_weight(league_id)
        else:
            prefix, weight = "dc", UCL_MARKET_WEIGHT
        d = d.dropna(subset=[f"{prefix}_home_win"])
        mk = d[["market_home_win", "market_draw", "market_away_win"]].to_numpy(float)
        md = d[[f"{prefix}_home_win", f"{prefix}_draw", f"{prefix}_away_win"]].to_numpy(float)
        pub = weighted_pool(md, mk, weight)
        # The live UCL model-only column is a dc+xG pool, the historical one
        # Dixon-Coles alone, so model-vs-market disagreement is not used.
        out = d[["season", "date", "home_team", "away_team", "actual_result"]].copy()
        out[["p_home", "p_draw", "p_away"]] = pub
        odds_path = RAW / f"{league_id}_historical_odds_api.csv"
        if odds_path.exists():
            o = pd.read_csv(odds_path, parse_dates=["date"]).dropna(subset=["home_odds", "draw_odds", "away_odds"])
            o = o.drop_duplicates(["date", "home_team", "away_team"]).rename(
                columns={"home_odds": "odds_home", "draw_odds": "odds_draw", "away_odds": "odds_away"})
            out = out.merge(o[["date", "home_team", "away_team", "odds_home", "odds_draw", "odds_away"]], on=["date", "home_team", "away_team"], how="left")
        else:
            out[["odds_home", "odds_draw", "odds_away"]] = np.nan
        return _frame(out, league=league_id, regime="market", neutral=False,
                      source=f"the-odds-api/espn pre-match + {'Dixon-Coles' if prefix == 'dc' else 'selected model'} "
                             f"({weight:.2f}/{1 - weight:.2f} pool)")
    fd = football_data_odds(league_id, sorted(d["season"].astype(str).unique()))
    out = d[["season", "date", "home_team", "away_team", "actual_result", "dc_home_win", "dc_draw", "dc_away_win"]].merge(
        fd, on=["date", "home_team", "away_team"], how="inner")
    out = out.rename(columns={"dc_home_win": "m_home", "dc_draw": "m_draw", "dc_away_win": "m_away"})
    return _frame(out, league=league_id, regime="market", neutral=False,
                  source="football-data.co.uk closing average odds (pre-match average for movement)")


def soccer_model(league_id: str) -> pd.DataFrame:
    """Walk-forward dc + xG pool, recomputed exactly as xg_model.backtest_league.
    UEL/UECL: their selected model (primary_*), pooled with xG only if
    their own xG test adopted it -- what the live predictor publishes."""
    from src.features.build_market_features import log_odds_average
    from src.leagues import league_path
    from src.models.xg_model import TEST_FROM, load_xg, match_probabilities, team_ratings, xg_adopted
    bt = pd.read_csv(OUTPUTS / league_path(league_id, "backtest_match_results.csv"), parse_dates=["date"])
    bt = bt[(bt["date"] >= TEST_FROM) & (bt["date"] < "2026-07-01")]
    if league_id in ("ucl", "uel", "uecl") and "primary_home_win" in bt.columns:
        if not xg_adopted(league_id):
            out = bt[["season", "date", "home_team", "away_team", "actual_result"]].copy()
            out[["p_home", "p_draw", "p_away"]] = bt[["primary_home_win", "primary_draw", "primary_away_win"]].to_numpy()
            return _frame(out, league=league_id, regime="model", neutral=False,
                          source="walk-forward selected model (xG not adopted; uncalibrated)")
        bt = bt.assign(dc_home_win=bt["primary_home_win"], dc_draw=bt["primary_draw"], dc_away_win=bt["primary_away_win"])
    xg = load_xg(league_id)
    rows = []
    for date, day in bt.groupby("date"):
        ratings = team_ratings(xg, date)
        for m in day.itertuples(index=False):
            if m.home_team not in ratings["teams"] or m.away_team not in ratings["teams"]:
                continue
            xp, _, _ = match_probabilities(ratings, m.home_team, m.away_team)
            pooled = log_odds_average([(m.dc_home_win, m.dc_draw, m.dc_away_win), xp])
            rows.append({"season": m.season, "date": date, "home_team": m.home_team, "away_team": m.away_team,
                         "actual_result": m.actual_result, "p_home": pooled[0], "p_draw": pooled[1], "p_away": pooled[2]})
    return _frame(pd.DataFrame(rows), league=league_id, regime="model", neutral=False,
                  source="walk-forward Dixon-Coles + xG ratings pool (uncalibrated)")


# ---------------------------------------------------------------- US
# NFL: the reliability engine validates on 2006-2025 (5,199 games) rather
# than the live model's 2021+ window -- same Elo walk-forward code
# (team_rating_test.walk_forward), more seasons. Built by
# `python -m src.meta.history --build-nfl-extended`.
NFL_EXTENDED_GAMES = RAW / "nfl_extended_history.csv"
NFL_EXTENDED_BACKTEST = OUTPUTS / "meta" / "nfl_extended_rating_backtest.csv"


def build_nfl_extended_backtest() -> pd.DataFrame:
    from src.evaluation.team_rating_test import walk_forward
    games = pd.read_csv(NFL_EXTENDED_GAMES)
    games["date"] = pd.to_datetime(games["date"])
    out = walk_forward("nfl", games=games.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True))
    # Neutral site straight from nflverse's own `location` field: the
    # venue-name inference used elsewhere misfires across 20 years of
    # stadium renames (it flagged 1,523 games instead of the real ~75).
    loc = games.drop_duplicates(["date", "home_team", "away_team"]).set_index(["date", "home_team", "away_team"])["location"]
    out["neutral"] = loc.reindex(pd.MultiIndex.from_frame(out[["date", "home_team", "away_team"]])).to_numpy() == "Neutral"
    NFL_EXTENDED_BACKTEST.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(NFL_EXTENDED_BACKTEST, index=False)
    return out


def _use_nfl_extended(league_id: str) -> bool:
    return league_id == "nfl" and NFL_EXTENDED_BACKTEST.exists() and NFL_EXTENDED_GAMES.exists()


def _us_base(league_id: str) -> pd.DataFrame:
    from src.evaluation.team_rating_test import model_choice
    col = "mr_home_win" if model_choice(league_id)["base"] == "margin" else "elo_home_win"
    path = NFL_EXTENDED_BACKTEST if _use_nfl_extended(league_id) else OUTPUTS / f"{league_id}_team_rating_backtest.csv"
    b = pd.read_csv(path, parse_dates=["date"]).dropna(subset=[col])
    b = b.drop_duplicates(subset=["date", "home_team", "away_team"], keep=False)
    b["model_home"] = b[col]
    b["elo_home"] = b["elo_home_win"]
    b["actual_result"] = np.where(b["is_tie"].astype(bool), "tie", np.where(b["home_won"].astype(bool), "home_win", "away_win"))
    return b


def us_model(league_id: str) -> pd.DataFrame:
    b = _us_base(league_id)
    out = b[["season", "date", "home_team", "away_team", "neutral", "home_rest", "away_rest", "actual_result", "elo_home"]].copy()
    out["p_home"], out["p_away"], out["p_draw"] = b["model_home"], 1 - b["model_home"], 0.0
    return _frame(out, league=league_id, regime="model", source=f"walk-forward {league_id} rating backtest")


def _us_market_prices(league_id: str) -> pd.DataFrame:
    """match_id -> (home decimal, away decimal) from the real recorded prices."""
    from src.evaluation.backtest_market_devig import american_to_decimal
    if league_id in ("nba", "ncaab"):
        o = pd.read_csv(RAW / f"{league_id}_historical_closing_odds.csv").dropna(subset=["home_moneyline_close", "away_moneyline_close"])
        o["home_dec"] = o["home_moneyline_close"].map(american_to_decimal)
        o["away_dec"] = o["away_moneyline_close"].map(american_to_decimal)
        o["home_open"] = o["home_moneyline_open"].map(american_to_decimal)
        o["away_open"] = o["away_moneyline_open"].map(american_to_decimal)
        return o[["match_id", "home_dec", "away_dec", "home_open", "away_open"]].assign(source="ESPN closing moneyline (opening for movement)")
    if league_id == "nfl":
        h = pd.read_csv(NFL_EXTENDED_GAMES if _use_nfl_extended("nfl") else RAW / "nfl_historical_matches.csv").dropna(
            subset=["home_moneyline", "away_moneyline"])
        h["home_dec"] = h["home_moneyline"].map(american_to_decimal)
        h["away_dec"] = h["away_moneyline"].map(american_to_decimal)
        return h[["match_id", "home_dec", "away_dec"]].assign(source="nflverse closing moneyline")
    o = pd.read_csv(RAW / "ncaaf_historical_odds_api.csv").dropna(subset=["home_odds", "away_odds"])
    return o.rename(columns={"home_odds": "home_dec", "away_odds": "away_dec"})[["match_id", "home_dec", "away_dec"]].assign(
        source="The Odds API pre-match snapshot")


def us_market(league_id: str) -> pd.DataFrame:
    from src.features.market_devig import DEVIG_METHODS, select_devig_method
    b = _us_base(league_id)
    h_path = NFL_EXTENDED_GAMES if _use_nfl_extended(league_id) else RAW / f"{league_id}_historical_matches.csv"
    h = pd.read_csv(h_path, parse_dates=["date"])[["match_id", "date", "home_team", "away_team"]]
    prices = _us_market_prices(league_id).merge(h, on="match_id")
    prices = prices[(prices["home_dec"] > 1) & (prices["away_dec"] > 1)]
    d = prices.merge(b, on=["date", "home_team", "away_team"], how="inner")
    devig = DEVIG_METHODS[select_devig_method(league_id)]
    ph = np.array([devig((x, y))[0] for x, y in zip(d["home_dec"], d["away_dec"])])
    out = d[["season", "date", "home_team", "away_team", "neutral", "home_rest", "away_rest", "actual_result", "source", "elo_home"]].copy()
    out["p_home"], out["p_away"], out["p_draw"] = ph, 1 - ph, 0.0
    out["odds_home"], out["odds_away"] = d["home_dec"].to_numpy(), d["away_dec"].to_numpy()
    if "home_open" in d:
        ok = (d["home_open"] > 1) & (d["away_open"] > 1)
        eo = np.array([devig((x, y))[0] if k else np.nan for x, y, k in zip(d["home_open"], d["away_open"], ok)])
        out["e_home"], out["e_away"], out["e_draw"] = eo, 1 - eo, 0.0
    out["m_home"], out["m_away"], out["m_draw"] = d["model_home"].to_numpy(), 1 - d["model_home"].to_numpy(), 0.0
    return _frame(out, league=league_id, regime="market")


def build(league_id: str) -> pd.DataFrame:
    if league_id in SOCCER_DOMESTIC or league_id in CONTINENTAL:
        parts = [soccer_market(league_id), soccer_model(league_id)]
    else:
        parts = [us_market(league_id), us_model(league_id)]
    return pd.concat(parts, ignore_index=True).sort_values(["regime", "date", "home_team"], kind="stable").reset_index(drop=True)


def games_list(league_id: str) -> pd.DataFrame:
    """Every recorded real game (season, date, home, away) -- used only to
    count each side's earlier games in the same season."""
    path = NFL_EXTENDED_GAMES if _use_nfl_extended(league_id) else RAW / f"{league_id}_historical_matches.csv"
    g = pd.read_csv(path, usecols=["season", "date", "home_team", "away_team"], parse_dates=["date"])
    g["season"] = g["season"].astype(str)
    return g


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-nfl-extended", action="store_true")
    if ap.parse_args().build_nfl_extended:
        b = build_nfl_extended_backtest()
        print(f"Wrote {len(b)} NFL walk-forward rows ({b['season'].min()}-{b['season'].max()}) to {NFL_EXTENDED_BACKTEST}")
