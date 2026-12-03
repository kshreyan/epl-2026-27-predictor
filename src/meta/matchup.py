"""Point-in-time matchup-volatility profiles (proposal filter 3) and
quarterback-change signals (filter 4), oriented to the PICK versus its
opponent. Settings fixed 2026-12-03 before any result was seen.

Each team's profile is an exponentially weighted average over its
EARLIER games only (merge_asof with allow_exact_matches=False, so a game
on the same date never contributes). The same function serves
historical rows and live rows, so training and serving cannot drift.

Basketball (ESPN box scores, collect_espn_shooting_profiles.py)
  pace, offensive / defensive efficiency, 3PA rate, 3P%, turnover %,
  offensive-rebound %, free-throw rate, and the same allowed to
  opponents; scoring-margin volatility.
  -> exp_pace, dog_3pa_rate, dog_3p_vs_def (dog 3PA rate x pick's 3P%
     allowed), tov_mismatch (dog forced-TO% x pick TO%), oreb_mismatch,
     eff_gap, pick_volatility, dog_volatility
NFL (nflverse play-by-play, collect_football_matchup_profiles.py)
  offensive/defensive EPA, explosive-play rate for and allowed, sack rate
  allowed and generated, giveaways and takeaways, starting-QB changes.
  -> epa_gap, dog_explosive_vs_def, pass_rush_mismatch,
     pick_turnover_luck (takeaways - giveaways: regression risk),
     pick_qb_change, dog_qb_change
NCAA football (CollegeFootballData)
  offensive/defensive EPA (PPA), success rate, explosiveness, QB changes.
  -> epa_gap, success_gap, dog_explosive_vs_def, pick_qb_change, dog_qb_change
Soccer (PitchAPI xG, 2021-22 on)
  xG for/against, goals minus xG (finishing luck).
  -> xg_gap, exp_total_xg (low totals raise draw risk), dog_xg_vs_def,
     pick_finishing_luck
Every row also gets profile_missing (1 when either side has fewer than
3 earlier games); missing values are filled with the training median
inside the estimator.

"Favourite vulnerability" and "underdog upset path" are not hand-weighted
scores: the meta-model learns the weights, and the explanation sums the
learned contributions of the pick-side and opponent-side features.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.meta.config import REPO_ROOT, SOCCER

RAW = REPO_ROOT / "data" / "raw"
HALF_LIFE_GAMES = {"basketball": 15, "nfl": 6, "ncaaf": 5, "soccer": 10}
MIN_GAMES = 3

FEATURES = {
    "basketball": ["exp_pace", "dog_3pa_rate", "dog_3p_vs_def", "tov_mismatch", "oreb_mismatch", "eff_gap",
                   "pick_volatility", "dog_volatility", "profile_missing"],
    "nfl": ["epa_gap", "dog_explosive_vs_def", "pass_rush_mismatch", "pick_turnover_luck", "pick_qb_change", "dog_qb_change",
            "profile_missing"],
    "ncaaf": ["epa_gap", "success_gap", "dog_explosive_vs_def", "pick_qb_change", "dog_qb_change", "profile_missing"],
    "soccer": ["xg_gap", "exp_total_xg", "dog_xg_vs_def", "pick_finishing_luck", "profile_missing"],
}
PICK_SIDE = {"pick_volatility", "pick_turnover_luck", "pick_qb_change", "pick_finishing_luck"}
DOG_SIDE = {"dog_3pa_rate", "dog_3p_vs_def", "tov_mismatch", "oreb_mismatch", "dog_volatility", "dog_explosive_vs_def",
            "pass_rush_mismatch", "dog_qb_change", "dog_xg_vs_def"}


def kind(league_id: str) -> str:
    return "basketball" if league_id in ("nba", "ncaab") else "soccer" if league_id in SOCCER else league_id


def features_for(league_id: str) -> list[str]:
    return FEATURES[kind(league_id)]


# ------------------------------------------------------------ team-game tables
def _pair_with_opponent(t: pd.DataFrame, key: str) -> pd.DataFrame:
    opp = t.rename(columns={c: f"opp_{c}" for c in t.columns if c not in (key,)})
    m = t.merge(opp, on=key)
    return m[m["side"] != m["opp_side"]]


def basketball_games(league_id: str) -> pd.DataFrame:
    p = RAW / f"{league_id}_shooting_profiles.csv"
    if not p.exists():
        return pd.DataFrame()
    s = pd.read_csv(p)
    s = s[s["side"].isin(["home", "away"])].drop(columns=["team", "event_id"], errors="ignore")
    ids = _match_index(league_id)
    m = _pair_with_opponent(s, "match_id").merge(ids, on="match_id")
    m["team"] = np.where(m["side"] == "home", m["home_team"], m["away_team"])
    poss = m["fga"] - m["oreb"] + m["tov"] + 0.475 * m["fta"]
    opp_poss = m["opp_fga"] - m["opp_oreb"] + m["opp_tov"] + 0.475 * m["opp_fta"]
    out = pd.DataFrame({"team": m["team"], "date": m["date"],
                        "pace": (poss + opp_poss) / 2, "off_eff": 100 * m["pts"] / poss, "def_eff": 100 * m["opp_pts"] / opp_poss,
                        "fg3a_rate": m["fg3a"] / m["fga"], "tov_pct": m["tov"] / poss,
                        "oreb_pct": m["oreb"] / (m["oreb"] + m["opp_dreb"]), "dreb_pct": m["dreb"] / (m["dreb"] + m["opp_oreb"]),
                        "opp_fg3_pct": m["opp_fg3m"] / m["opp_fg3a"].clip(lower=1), "forced_tov_pct": m["opp_tov"] / opp_poss,
                        "margin": m["pts"] - m["opp_pts"]})
    return out.replace([np.inf, -np.inf], np.nan)


def nfl_games() -> pd.DataFrame:
    p = RAW / "nfl_matchup_profiles.csv"
    if not p.exists():
        return pd.DataFrame()
    s = pd.read_csv(p).drop(columns=["season", "week", "team"])
    m = _pair_with_opponent(s, "game_id")
    ids = _match_index("nfl")
    ids["game_id"] = ids["match_id"].str.split("_", n=2).str[2]
    ids["game_id"] = np.where(ids["match_id"].str.contains("2627_"), ids["match_id"].str.split("_", n=2).str[2], ids["game_id"])
    m = m.merge(ids[["game_id", "date", "home_team", "away_team"]].drop_duplicates("game_id"), on="game_id")
    m["team"] = np.where(m["side"] == "home", m["home_team"], m["away_team"])
    out = pd.DataFrame({"team": m["team"], "date": m["date"], "off_epa": m["off_epa"], "def_epa": m["opp_off_epa"],
                        "explosive_rate": m["explosive_rate"], "explosive_allowed": m["opp_explosive_rate"],
                        "sack_rate_allowed": m["sack_rate"], "pressure": m["opp_sack_rate"],
                        "giveaways": m["turnovers"], "takeaways": m["opp_turnovers"], "starting_qb": m["starting_qb"]})
    return _qb_changes(out)


def ncaaf_games() -> pd.DataFrame:
    p = RAW / "ncaaf_matchup_profiles.csv"
    if not p.exists():
        return pd.DataFrame()
    s = pd.read_csv(p).dropna(subset=["cfbd_game_id"])
    ids = _match_index("ncaaf")
    ids["eid"] = ids["match_id"].str.extract(r"_(\d{6,})_")[0].astype(float)
    m = s.merge(ids[["eid", "date"]].drop_duplicates("eid"), left_on="cfbd_game_id", right_on="eid")
    out = pd.DataFrame({"team": m["team"], "date": m["date"], "off_epa": m["off_epa"], "def_epa": m["def_epa"],
                        "off_success": m["off_success"], "def_success": m["def_success"],
                        "explosive_rate": m["off_explosiveness"], "explosive_allowed": m["def_explosiveness"],
                        "starting_qb": m["starting_qb"]})
    return _qb_changes(out)


def soccer_games(league_id: str) -> pd.DataFrame:
    p = RAW / f"{league_id}_xg_pitchapi.csv"
    if not p.exists():
        return pd.DataFrame()
    x = pd.read_csv(p, parse_dates=["date"]).dropna(subset=["home_xg", "away_xg"])
    rows = []
    for side, oth in (("home", "away"), ("away", "home")):
        rows.append(pd.DataFrame({"team": x[f"{side}_team"], "date": x["date"], "xgf": x[f"{side}_xg"], "xga": x[f"{oth}_xg"],
                                  "finishing": x[f"{side}_goals"] - x[f"{side}_xg"]}))
    return pd.concat(rows, ignore_index=True)


def _qb_changes(t: pd.DataFrame) -> pd.DataFrame:
    t = t.sort_values(["team", "date"]).copy()
    prev = t.groupby("team")["starting_qb"].shift(1)
    t["qb_change"] = ((t["starting_qb"] != prev) & prev.notna() & t["starting_qb"].notna()).astype(float)
    return t.drop(columns=["starting_qb"])


def _match_index(league_id: str) -> pd.DataFrame:
    frames = [pd.read_csv(RAW / f"{league_id}_historical_matches.csv", usecols=["match_id", "date", "home_team", "away_team"])]
    for name in (f"{league_id}_2026_27_real_results.csv", f"{league_id}_2026_27_fixtures.csv"):
        p = RAW / name
        if p.exists():
            d = pd.read_csv(p)
            if {"match_id", "home_team", "away_team"} <= set(d.columns):
                d["date"] = d["date"] if "date" in d else d["kickoff_utc"].str[:10]
                frames.append(d[["match_id", "date", "home_team", "away_team"]])
    out = pd.concat(frames, ignore_index=True).drop_duplicates("match_id")
    out["date"] = pd.to_datetime(out["date"]).dt.tz_localize(None)
    return out


def team_games(league_id: str) -> pd.DataFrame:
    k = kind(league_id)
    g = {"basketball": lambda: basketball_games(league_id), "nfl": nfl_games, "ncaaf": ncaaf_games,
         "soccer": lambda: soccer_games(league_id)}[k]()
    if g.empty:
        return g
    g["date"] = pd.to_datetime(g["date"]).dt.tz_localize(None)
    return g.dropna(subset=["team", "date"])


def rolling_profiles(g: pd.DataFrame, half_life: float) -> pd.DataFrame:
    """Profile AFTER each game (EWM over that game and earlier ones), plus
    games played. Queried as-of strictly earlier dates."""
    g = g.sort_values(["team", "date"], kind="stable").copy()
    stats = [c for c in g.columns if c not in ("team", "date")]
    alpha = 1 - 0.5 ** (1 / half_life)
    out = g[["team", "date"]].copy()
    grp = g.groupby("team", sort=False)
    for c in stats:
        out[c] = grp[c].transform(lambda s: s.ewm(alpha=alpha, ignore_na=True).mean())
    if "margin" in g:
        sq = grp["margin"].transform(lambda s: (s ** 2).ewm(alpha=alpha, ignore_na=True).mean())
        out["volatility"] = np.sqrt((sq - out["margin"] ** 2).clip(lower=0))
    out["n_games"] = grp.cumcount() + 1
    return out


def asof(profiles: pd.DataFrame, teams: pd.Series, dates: pd.Series) -> pd.DataFrame:
    q = pd.DataFrame({"team": teams.to_numpy(), "date": pd.to_datetime(dates).dt.tz_localize(None).to_numpy(), "_i": np.arange(len(teams))})
    q = q.sort_values("date", kind="stable")
    p = profiles.sort_values("date", kind="stable")
    m = pd.merge_asof(q, p, on="date", by="team", allow_exact_matches=False, direction="backward")
    return m.sort_values("_i").reset_index(drop=True)


def add_matchup_features(d: pd.DataFrame, league_id: str, games: pd.DataFrame | None = None) -> pd.DataFrame:
    """d: rows with home_team, away_team, date, selected (home_win/away_win/draw)."""
    k = kind(league_id)
    games = team_games(league_id) if games is None else games
    out = d.copy()
    cols = features_for(league_id)
    if games is None or games.empty:
        for c in cols:
            out[c] = np.nan
        out["profile_missing"] = 1.0
        return out
    prof = rolling_profiles(games, HALF_LIFE_GAMES[k])
    pick_home = (out["selected"] != "away_win").to_numpy()  # a draw pick is oriented to the home side
    pick_team = pd.Series(np.where(pick_home, out["home_team"], out["away_team"]))
    dog_team = pd.Series(np.where(pick_home, out["away_team"], out["home_team"]))
    P, D = asof(prof, pick_team, out["date"]), asof(prof, dog_team, out["date"])
    enough = (P["n_games"].fillna(0) >= MIN_GAMES) & (D["n_games"].fillna(0) >= MIN_GAMES)
    f = {}
    if k == "basketball":
        f["exp_pace"] = (P["pace"] + D["pace"]) / 2
        f["dog_3pa_rate"] = D["fg3a_rate"]
        f["dog_3p_vs_def"] = D["fg3a_rate"] * P["opp_fg3_pct"]
        f["tov_mismatch"] = D["forced_tov_pct"] * P["tov_pct"]
        f["oreb_mismatch"] = D["oreb_pct"] * (1 - P["dreb_pct"])
        f["eff_gap"] = (P["off_eff"] - P["def_eff"]) - (D["off_eff"] - D["def_eff"])
        f["pick_volatility"], f["dog_volatility"] = P["volatility"], D["volatility"]
    elif k == "nfl":
        f["epa_gap"] = (P["off_epa"] - P["def_epa"]) - (D["off_epa"] - D["def_epa"])
        f["dog_explosive_vs_def"] = D["explosive_rate"] * P["explosive_allowed"]
        f["pass_rush_mismatch"] = D["pressure"] * P["sack_rate_allowed"]
        f["pick_turnover_luck"] = P["takeaways"] - P["giveaways"]
        f["pick_qb_change"], f["dog_qb_change"] = P["qb_change"], D["qb_change"]
    elif k == "ncaaf":
        f["epa_gap"] = (P["off_epa"] - P["def_epa"]) - (D["off_epa"] - D["def_epa"])
        f["success_gap"] = (P["off_success"] - P["def_success"]) - (D["off_success"] - D["def_success"])
        f["dog_explosive_vs_def"] = D["explosive_rate"] * P["explosive_allowed"]
        f["pick_qb_change"], f["dog_qb_change"] = P["qb_change"], D["qb_change"]
    else:
        f["xg_gap"] = (P["xgf"] - P["xga"]) - (D["xgf"] - D["xga"])
        f["exp_total_xg"] = (P["xgf"] + D["xga"] + D["xgf"] + P["xga"]) / 2
        f["dog_xg_vs_def"] = D["xgf"] * P["xga"]
        f["pick_finishing_luck"] = P["finishing"]
    for c, v in f.items():
        out[c] = np.where(enough, v.to_numpy(float), np.nan)
    out["profile_missing"] = (~enough).astype(float).to_numpy()
    return out
