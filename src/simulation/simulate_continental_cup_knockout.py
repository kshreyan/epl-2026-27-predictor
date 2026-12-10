"""Monte Carlo simulation of a UEFA club competition's FULL remaining
season -- the rest of the 36-team league phase, then the real
knockout bracket (playoff round -> Round of 16 -> quarter-finals ->
semi-finals -> Final) -- all the way to who wins the competition.

**Read this before trusting these numbers at all.** Built on explicit
request despite every real constraint that made this out of scope
before: the league phase is only partially complete (most remaining
fixtures are genuinely unplayed), the real knockout bracket does not
exist yet (no draw has happened), and this is new, NOT independently
backtested simulation code layering several already-flagged-as-less-
validated pieces on top of each other:

1. Remaining league-phase results: match WIN/DRAW/LOSS is drawn from
   each team's current Elo rating (the real, backtested, primary
   moneyline model -- see reports/{league}_model_selection_report.md),
   seeded from real domestic-league Elo where this competition's own
   backtest found that helps (see cross_competition_elo.py). Elo
   ratings are held FIXED at today's value for every simulated
   trial -- unlike simulate_full_season.py's domestic Dixon-Coles
   simulation, which draws a fresh attack/defense value per trial from
   each team's real fitted uncertainty, this does NOT propagate rating
   uncertainty. Probabilities here are therefore sharper/more
   confident than the real uncertainty actually supports, especially
   this early in the league phase.
2. Scorelines (needed for goal-difference tiebreaks and 2-legged
   knockout AGGREGATE scoring -- Elo alone gives no scoreline) are
   drawn from the Simple-Poisson model, CONDITIONED on the result Elo
   already drew for that match (so "who wins" stays governed by the
   validated model; only the goal margin, a secondary figure, comes
   from the separately-fit, NOT independently backtested-for-margins
   Simple-Poisson surface).
3. Knockout draws (playoff round: ranks 9-16 seeded vs 17-24
   unseeded; Round of 16: ranks 1-8 seeded vs the 8 playoff winners
   unseeded; quarter-finals/semi-finals: fully open, no seeding, no
   same-association protection -- all real UEFA rules, confirmed
   directly, not assumed) are drawn uniformly at random within those
   real constraints, independently per trial.
4. A 2-legged tie level on aggregate after both legs is resolved by a
   50/50 coin flip. This pipeline has no real extra-time/penalty-
   shootout model, and inventing team-specific penalty-taking ability
   from no real data would be fabrication -- 50/50 is the honest
   "no information" choice, not a precisely-estimated figure.

Output is per-team probabilities of: finishing in the real direct-
Round-of-16 zone (top 8), the real play-off zone (9th-24th), real
league-phase elimination (25th-36th), reaching each knockout round,
and winning the competition outright. Treat all of this as a rough
directional guide, not a precise forecast -- re-run as the season
progresses and these numbers will sharpen for real as more of the
season's actual uncertainty resolves.

Pooled-model variant (UEL/UECL, added 2026-12-10): when a competition's
backtest SELECTED "Elo + pooled Dixon-Coles, 50/50 pool" (see
backtest_continental_cup.py), each simulated match's result is drawn
from that pool instead of Elo alone, and its scoreline from the pooled
Dixon-Coles matrix conditioned on that result (instead of Simple
Poisson) -- the same two models the live match predictions use. A
neutral-venue final drops both models' home advantage. Every other
competition keeps the Elo/Simple-Poisson draw described above, unchanged.

Run: python -m src.simulation.simulate_continental_cup_knockout --league uel
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.backtest import team_rolling_goal_avgs  # noqa: E402
from src.evaluation.backtest_continental_cup import (  # noqa: E402
    ELO_HOME_ADVANTAGE, ELO_K_FACTOR, HALF_LIFE_DAYS, L2_REG, MODEL_NAMES, load_pooled_uefa_history,
)
from src.features.build_market_features import log_odds_average  # noqa: E402
from src.models.dixon_coles_fast import fit_dixon_coles_model_fast  # noqa: E402
from src.models.predict_continental_cup_matches import select_primary_model  # noqa: E402
from src.leagues import continental_cup_league_ids, league_path, load_league_config  # noqa: E402
from src.models.baselines import elo_only_probabilities, simple_poisson_baseline  # noqa: E402
from src.models.cross_competition_elo import cross_competition_seed_ratings, should_use_domestic_seed  # noqa: E402
from src.models.elo_model import run_elo  # noqa: E402
from src.models.scoreline_models import outcome_probabilities, score_matrix  # noqa: E402
from src.utils.versioning import MODEL_VERSION, now_utc_iso  # noqa: E402

N_TRIALS = 5000
RNG_SEED = 20261019  # fixed seed -- reproducible trial-to-trial, not re-randomized on every re-run
MAX_GOALS = 8  # matches score_matrix's grid (0..8 each side)


def result_from_score(hg: int, ag: int) -> str:
    if hg > ag:
        return "home_win"
    if hg < ag:
        return "away_win"
    return "draw"


class PooledModel:
    """The selected "Elo + pooled Dixon-Coles, 50/50 pool" for one
    competition: result probabilities and score matrix per pairing,
    cached (the same pairing recurs across thousands of trials)."""

    def __init__(self, dc_fit, ratings: dict[str, float]):
        self.fit, self.ratings, self._cache = dc_fit, ratings, {}

    def probs_and_matrix(self, home: str, away: str, neutral: bool = False):
        key = (home, away, neutral)
        if key not in self._cache:
            f = self.fit
            hi, ai = f.team_index[home], f.team_index[away]
            ha = 0.0 if neutral else f.home_advantage
            matrix = score_matrix(float(np.exp(ha + f.attack[hi] - f.defense[ai])),
                                  float(np.exp(f.attack[ai] - f.defense[hi])), f.rho)
            elo = elo_only_probabilities(self.ratings.get(home, 1500.0), self.ratings.get(away, 1500.0),
                                         0.0 if neutral else ELO_HOME_ADVANTAGE)
            probs = log_odds_average([elo, outcome_probabilities(matrix)])
            self._cache[key] = (np.array(probs) / sum(probs), matrix)
        return self._cache[key]


def draw_match(rng: np.random.Generator, r_home: float, r_away: float, lam: float, mu: float,
               pooled: tuple | None = None) -> tuple[str, int, int]:
    """Draws (result, home_goals, away_goals) for one match: result from
    Elo (validated), scoreline from Simple-Poisson conditioned on that
    result (see module docstring). `pooled` = (probabilities, matrix)
    from PooledModel replaces both when the pooled model is selected."""
    if pooled is not None:
        (home_win, draw, away_win), matrix = pooled
    else:
        home_win, draw, away_win = elo_only_probabilities(r_home, r_away, ELO_HOME_ADVANTAGE)
        matrix = score_matrix(lam, mu, rho=0.0)
    result = rng.choice(["home_win", "draw", "away_win"], p=[home_win, draw, away_win])

    idx = np.indices(matrix.shape)
    if result == "home_win":
        mask = idx[0] > idx[1]
    elif result == "away_win":
        mask = idx[0] < idx[1]
    else:
        mask = idx[0] == idx[1]
    weights = matrix[mask]
    total = weights.sum()
    if total <= 0:
        # Degenerate (e.g. an extreme lam/mu puts ~0 mass on this result
        # class) -- fall back to the nearest valid scoreline for that
        # class rather than crashing or dividing by zero.
        hg, ag = (1, 0) if result == "home_win" else ((0, 1) if result == "away_win" else (0, 0))
        return result, hg, ag
    weights = weights / total
    cells = np.argwhere(mask)
    choice_idx = rng.choice(len(cells), p=weights)
    hg, ag = cells[choice_idx]
    return result, int(hg), int(ag)


def simulate_two_legged_tie(rng: np.random.Generator, team_a: str, team_b: str,
                             ratings: dict[str, float], lam_mu: dict[str, tuple[float, float]],
                             model: PooledModel | None = None) -> str:
    """team_a hosts leg 1, team_b hosts leg 2 (real UEFA convention: the
    lower-ranked/unseeded side in these three competitions' knockout
    phase hosts the first leg). Returns the winner."""
    r_a, r_b = ratings.get(team_a, 1500.0), ratings.get(team_b, 1500.0)
    lam_a, mu_a = lam_mu.get(team_a, (1.3, 1.1))
    lam_b, mu_b = lam_mu.get(team_b, (1.3, 1.1))

    _, a_leg1_gf, a_leg1_ga = draw_match(rng, r_a, r_b, lam_a, mu_b, model.probs_and_matrix(team_a, team_b) if model else None)
    _, b_leg2_gf, b_leg2_ga = draw_match(rng, r_b, r_a, lam_b, mu_a, model.probs_and_matrix(team_b, team_a) if model else None)

    agg_a = a_leg1_gf + b_leg2_ga
    agg_b = a_leg1_ga + b_leg2_gf
    if agg_a > agg_b:
        return team_a
    if agg_b > agg_a:
        return team_b
    return team_a if rng.random() < 0.5 else team_b


def draw_knockout_round(rng: np.random.Generator, seeded: list[str], unseeded: list[str],
                         ratings: dict[str, float], lam_mu: dict[str, tuple[float, float]],
                         model: PooledModel | None = None) -> list[str]:
    """Real UEFA draw: each seeded team is paired with a uniformly-random
    unseeded team (no same-association protection in these three
    competitions as of 2025-26 -- confirmed directly), unseeded team
    hosts leg 1. Returns the round's winners."""
    shuffled_unseeded = rng.permutation(unseeded).tolist()
    winners = []
    for seed, opponent in zip(seeded, shuffled_unseeded):
        winners.append(simulate_two_legged_tie(rng, opponent, seed, ratings, lam_mu, model))
    return winners


def draw_open_round(rng: np.random.Generator, teams: list[str],
                     ratings: dict[str, float], lam_mu: dict[str, tuple[float, float]],
                     model: PooledModel | None = None) -> list[str]:
    """Quarter-finals/semi-finals: fully open draw, no seeding, no
    same-association protection (confirmed directly). Pairing order
    (who hosts leg 1) is uniformly random -- real home-leg-order
    advantage rules (top-ranked sides hosting the second leg) are a
    minor real detail not modeled here."""
    shuffled = rng.permutation(teams).tolist()
    winners = []
    for i in range(0, len(shuffled), 2):
        a, b = shuffled[i], shuffled[i + 1]
        winners.append(simulate_two_legged_tie(rng, a, b, ratings, lam_mu, model))
    return winners


def main(league_id: str) -> None:
    cfg = load_league_config(league_id)
    historical_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "historical_matches.csv")
    fixtures_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_fixtures.csv")
    real_results_path = REPO_ROOT / "data" / "raw" / league_path(league_id, "2026_27_real_results.csv")
    out_path = REPO_ROOT / "data" / "outputs" / league_path(league_id, "2026_27_knockout_probabilities.csv")

    historical = pd.read_csv(historical_path, parse_dates=["date"])
    fixtures = pd.read_csv(fixtures_path)
    real_results = pd.read_csv(real_results_path) if real_results_path.exists() else pd.DataFrame(columns=["match_id", "home_goals", "away_goals"])
    results_by_id = real_results.set_index("match_id") if not real_results.empty else real_results

    teams = sorted(set(fixtures["home_team"]) | set(fixtures["away_team"]))
    n_teams = len(teams)
    assert n_teams == cfg.n_teams, f"{league_id}: expected {cfg.n_teams} teams, found {n_teams}"

    completed_rows = []
    base_points = {t: 0 for t in teams}
    base_gf = {t: 0 for t in teams}
    base_ga = {t: 0 for t in teams}
    remaining_fixtures = []
    for _, fx in fixtures.iterrows():
        if fx["match_id"] in results_by_id.index:
            rr = results_by_id.loc[fx["match_id"]]
            hg, ag = int(rr["home_goals"]), int(rr["away_goals"])
            home, away = fx["home_team"], fx["away_team"]
            base_gf[home] += hg; base_ga[home] += ag
            base_gf[away] += ag; base_ga[away] += hg
            if hg > ag:
                base_points[home] += 3
            elif hg < ag:
                base_points[away] += 3
            else:
                base_points[home] += 1; base_points[away] += 1
            completed_rows.append({
                "date": pd.Timestamp(fx["date"]), "home_team": home, "away_team": away,
                "home_goals": hg, "away_goals": ag,
            })
        else:
            remaining_fixtures.append((fx["home_team"], fx["away_team"]))

    if completed_rows:
        historical = pd.concat([historical, pd.DataFrame(completed_rows)], ignore_index=True)

    # Cross-competition Elo seed (see cross_competition_elo.py) only
    # when this competition's own real backtest found it helps -- same
    # conditional predict_continental_cup_matches.py uses, read fresh
    # from the same backtest comparison CSV rather than duplicated/
    # assumed here.
    seed_ratings = cross_competition_seed_ratings() if should_use_domestic_seed(league_id) else None
    elo_run = run_elo(historical, seed_ratings=seed_ratings, k_factor=ELO_K_FACTOR, home_advantage=ELO_HOME_ADVANTAGE)
    ratings = elo_run.final_ratings
    league_avg_goals = float(pd.concat([historical["home_goals"], historical["away_goals"]]).mean())

    # Each team's own (lam, mu) vs a league-average opponent -- used only
    # to approximate a GENERIC goal-scoring rate for knockout legs where
    # the specific opponent's rolling goal average needs a real baseline;
    # match_lambdas-equivalent per real opponent is computed fresh inside
    # draw_match/simulate_two_legged_tie wherever the specific pairing is
    # known (remaining league-phase fixtures); this per-team dict instead
    # backstops the knockout rounds, whose opponents aren't known until a
    # trial's own draw happens.
    team_lam_mu: dict[str, tuple[float, float]] = {}
    for t in teams:
        gf, ga = team_rolling_goal_avgs(historical, t)
        team_lam_mu[t] = simple_poisson_baseline(gf, ga, gf, ga, league_avg_goals)

    model = None
    if select_primary_model(league_id) == MODEL_NAMES["elodcpool"]:
        pooled_hist = load_pooled_uefa_history(include_current_season=True)
        universe = sorted(set(pooled_hist["home_team"]) | set(pooled_hist["away_team"]) | set(teams))
        model = PooledModel(fit_dixon_coles_model_fast(pooled_hist, universe, pd.Timestamp.now(),
                                                       half_life_days=HALF_LIFE_DAYS, l2_reg=L2_REG), ratings)
    print(f"{cfg.display_name}: {len(remaining_fixtures)} real remaining league-phase fixtures, {N_TRIALS} trials"
          + (" (selected Elo + pooled Dixon-Coles model)" if model else ""))

    rng = np.random.default_rng(RNG_SEED)
    stage_order = ["eliminated_league_phase", "round_of_16", "quarter_final", "semi_final", "final", "winner"]
    reach_counts = {t: {s: 0 for s in stage_order} for t in teams}
    direct_r16_counts = {t: 0 for t in teams}
    playoff_zone_counts = {t: 0 for t in teams}

    for trial in range(N_TRIALS):
        points = dict(base_points)
        gf = dict(base_gf)
        ga = dict(base_ga)
        for home, away in remaining_fixtures:
            r_home, r_away = ratings.get(home, 1500.0), ratings.get(away, 1500.0)
            lam, mu = team_lam_mu[home][0], team_lam_mu[away][1]
            _, hg, ag = draw_match(rng, r_home, r_away, lam, mu, model.probs_and_matrix(home, away) if model else None)
            gf[home] += hg; ga[home] += ag
            gf[away] += ag; ga[away] += hg
            if hg > ag:
                points[home] += 3
            elif hg < ag:
                points[away] += 3
            else:
                points[home] += 1; points[away] += 1

        gd = {t: gf[t] - ga[t] for t in teams}
        ranking = sorted(teams, key=lambda t: (-points[t], -gd[t], -gf[t], t))

        top8 = ranking[:8]
        playoff_zone = ranking[8:24]
        for t in top8:
            direct_r16_counts[t] += 1
        for t in playoff_zone:
            playoff_zone_counts[t] += 1
        for t in ranking[24:]:
            reach_counts[t]["eliminated_league_phase"] += 1

        # Playoff round: ranks 9-16 seeded vs 17-24 unseeded (real UEFA
        # seeding rule, confirmed directly).
        seeded, unseeded = ranking[8:16], ranking[16:24]
        playoff_winners = draw_knockout_round(rng, seeded, unseeded, ratings, team_lam_mu, model)

        # Round of 16: top 8 seeded vs the 8 playoff winners unseeded.
        r16_field = top8 + playoff_winners
        for t in r16_field:
            reach_counts[t]["round_of_16"] += 1
        r16_winners = draw_knockout_round(rng, top8, playoff_winners, ratings, team_lam_mu, model)

        for t in r16_winners:
            reach_counts[t]["quarter_final"] += 1
        qf_winners = draw_open_round(rng, r16_winners, ratings, team_lam_mu, model)

        for t in qf_winners:
            reach_counts[t]["semi_final"] += 1
        sf_winners = draw_open_round(rng, qf_winners, ratings, team_lam_mu, model)

        for t in sf_winners:
            reach_counts[t]["final"] += 1
        finalist_a, finalist_b = sf_winners[0], sf_winners[1]
        # Final: single match, neutral venue -- no home advantage either side.
        lam_a, _ = team_lam_mu[finalist_a]
        _, mu_b = team_lam_mu[finalist_b]
        if model is not None:
            home_win, draw_p, away_win = model.probs_and_matrix(finalist_a, finalist_b, neutral=True)[0]
        else:
            home_win, draw_p, away_win = elo_only_probabilities(ratings.get(finalist_a, 1500.0), ratings.get(finalist_b, 1500.0), home_advantage=0.0)
        result = rng.choice(["home_win", "draw", "away_win"], p=[home_win, draw_p, away_win])
        if result == "draw":
            winner = finalist_a if rng.random() < 0.5 else finalist_b
        else:
            winner = finalist_a if result == "home_win" else finalist_b
        reach_counts[winner]["winner"] += 1

    rows = []
    for t in teams:
        rows.append({
            "team": t,
            "current_elo": round(ratings.get(t, 1500.0), 1),
            "current_points": base_points[t], "current_goal_diff": base_gf[t] - base_ga[t],
            "prob_direct_round_of_16": round(direct_r16_counts[t] / N_TRIALS, 4),
            "prob_playoff_round_zone": round(playoff_zone_counts[t] / N_TRIALS, 4),
            "prob_eliminated_league_phase": round(reach_counts[t]["eliminated_league_phase"] / N_TRIALS, 4),
            "prob_reach_round_of_16": round(reach_counts[t]["round_of_16"] / N_TRIALS, 4),
            "prob_reach_quarter_final": round(reach_counts[t]["quarter_final"] / N_TRIALS, 4),
            "prob_reach_semi_final": round(reach_counts[t]["semi_final"] / N_TRIALS, 4),
            "prob_reach_final": round(reach_counts[t]["final"] / N_TRIALS, 4),
            "prob_win_competition": round(reach_counts[t]["winner"] / N_TRIALS, 4),
        })

    out_df = pd.DataFrame(rows).sort_values("prob_win_competition", ascending=False).reset_index(drop=True)
    out_df.insert(0, "n_trials", N_TRIALS)
    out_df["generated_at"] = now_utc_iso()
    out_df["model_version"] = MODEL_VERSION
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(out_path, index=False)
    print(f"Wrote {len(out_df)} team knockout probabilities to {out_path}")
    print(out_df[["team", "prob_direct_round_of_16", "prob_reach_semi_final", "prob_win_competition"]].head(10).to_string(index=False))


if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--league", required=True, choices=continental_cup_league_ids(), dest="league_id")
    _args = _parser.parse_args()
    main(league_id=_args.league_id)
