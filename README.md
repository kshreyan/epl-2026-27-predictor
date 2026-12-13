# Premier League 2026/27 Prediction System

A probabilistic forecasting system for the English Premier League
2026/27 season: match-level scoreline distributions, result
probabilities, and a full-season Monte Carlo simulation (title, top-4,
top-5, relegation probabilities, and a full 1st-20th position
distribution for every club).

**This is a forecasting and sports-analytics project, not betting
advice.** Every output is a probability, not a guarantee. See
`reports/epl_2026_27_model_risk_audit.md` for where the model is least
reliable.

**Repository:** https://github.com/kshreyan/epl-2026-27-predictor

**Live dashboard:** https://kshreyan.github.io/epl-2026-27-predictor/
(live once Pages is enabled with source "GitHub Actions" in repo
Settings and `.github/workflows/deploy.yml` has run once).

## Backtest headline numbers (real, not illustrative)

Rolling-origin backtest, 2019/20-2025/26, 2,660 real historical
matches, no random splitting:

| Model | Log loss | Exact-score accuracy |
|---|---|---|
| **Dixon-Coles (primary model)** | **0.9865** | **11.2%** |
| Elo-only baseline | 0.9931 | -- |
| Simple Poisson baseline | 1.0178 | -- |
| Previous-season-table baseline | 1.2100 | -- |

Isotonic calibration brings top-class Expected Calibration Error to
**0.0114**. A stacked ensemble of the four models above was evaluated
with a paired bootstrap (10,000 resamples) and demoted: its apparent
edge (log loss 0.9834) was not statistically significant (95% CI
[-0.0021, +0.0087], wins only 3/7 backtest seasons) -- Dixon-Coles
alone is the primary model. Full detail:
`reports/epl_2026_27_ensemble_report.md`,
`reports/epl_model_selection_report.md`.

## Known data gaps

- **Player-minutes/xG/xA**: rejected. `understat.com`'s robots.txt
  disallows all automated access; `FBref`'s Terms of Use explicitly
  prohibit scraping and explicitly prohibit building a website/tool
  from scraped data (this project builds a public dashboard); FBref
  also actively blocks bots via Cloudflare.
- ~~Live 1X2 odds~~ **connected, 2026-08-21** (`src/data_collection/collect_odds.py`,
  The Odds API, real `ODDS_API_KEY` configured -- both locally and as a
  GitHub Actions secret, refreshed automatically every day). Real
  market data now also feeds a validated model+market blend into live
  predictions for any fixture it covers (see
  `reports/epl_2026_27_model_report.md` "Model+market blend") -- a
  paired-bootstrap-tested edge (log loss 0.9865 -> 0.9717 vs Dixon-Coles
  alone, 7/7 backtest seasons), not an assumption that blending helps.
- ~~Spread/totals/BTTS predictions~~ **added, 2026-08-25**: every fixture
  now also gets a both-teams-to-score, Asian Handicap (spread), and
  Over/Under 2.5 (totals) prediction, with real market data connected
  for spread and totals (also via The Odds API and football-data.co.uk)
  and each blended in only where independently validated -- see
  `reports/epl_2026_27_model_report.md` "BTTS, spread, and totals
  predictions". BTTS has no real market source anywhere (checked
  directly: unsupported by the live odds API for this sport, no column
  in the historical data either) and stays model-only.
- **Injuries/suspensions**: no free source with confirmable current-season
  EPL coverage. Left as an honest `unknown` sentinel, never proxied.

See `reports/epl_2026_27_data_audit.md` "Known limitation" for the full
writeup.

## Status: Phases 1-4

This is a staged build. Phases 1-3 deliver a real, working, backtested
core pipeline, Optuna-tuned hyperparameters, a stacked ensemble, the
full report/audit suite, dashboard JSON, and a weekly-update engine
(verified against synthetic data since the real season hasn't started
yet). Phase 4 added a paired-bootstrap significance test that found
the ensemble's apparent edge over Dixon-Coles was not statistically
distinguishable from noise (95% CI straddles zero, wins only 3/7
backtest seasons) -- Dixon-Coles alone is the primary model -- plus a
provenance audit and a real investigation of the three previously-
deferred data feeds (player-minutes/xG/xA: rejected on real terms/
technical grounds; live odds: built and tested, needs a user-supplied
API key; injuries: no viable free source confirmed, left as an honest
gap). See `reports/epl_2026_27_data_audit.md` "Known limitation."
Player-minutes modeling, injury/transfer features, and live market
integration remain explicitly deferred --
all blocked on data sources with no connection in this environment,
not on missing effort. See
`reports/epl_2026_27_model_report.md` "Deferred to later phases" for
the complete list and why.

## Data honesty

Every raw data file is either **real** (fetched from a named, citable
source, with a `source_name`/`source_timestamp` on every row) or an
**explicitly flagged sentinel** (`is_real_data=False`,
`data_status=unavailable`) when no verified source is connected. Never
both, never fabricated. See `reports/epl_2026_27_data_audit.md` for
the full accounting and `config/data_sources.yaml` for the source
registry.

Real sources used: `football-data.co.uk` (EPL historical results
2014/15-2025/26) and `fixturedownload.com` (the 380 real 2026-27
fixtures, cross-checked against Wikipedia).

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python run_pipeline.py --season 2026-27 --mode preseason
pytest tests/
```

This collects real data, validates it, builds features, runs a
rolling-origin backtest on 7 real historical seasons, calibrates
probabilities, runs a 250,000-simulation Monte Carlo season
simulation, and predicts all 380 real 2026-27 fixtures (via the
stacked ensemble only when a paired-bootstrap significance test says
its edge over Dixon-Coles alone is real, checked fresh every run --
currently it isn't, so Dixon-Coles alone is used; see
`reports/epl_2026_27_ensemble_report.md`).

**This now happens automatically.** `.github/workflows/weekly_update.yml`
runs daily: refreshes live match odds (`ODDS_API_KEY` GitHub Actions
secret), fetches real completed 2026-27 results
(`src/data_collection/fetch_live_results.py`, football-data.co.uk's
live-updating current-season file, no key needed for this part), locks
any gameweek that has newly and fully concluded, refits, re-predicts
the rest of the season (including next gameweek), scores what just
happened, lets the gated recalibration process evaluate itself (150
real matches minimum, paired-bootstrap 95% CI required to promote a
challenger -- never automatic on a small sample, see
`reports/epl_2026_27_model_report.md` "Recalibration gate"), and
commits the result -- a genuine no-op (beyond the odds refresh) on any
day no gameweek concluded. That commit triggers `deploy.yml` to
redeploy the dashboard.

To do the same thing manually for one matchweek (e.g. to test a
results file before the automation would pick it up):

```bash
python run_pipeline.py --season 2026-27 --mode weekly_update --matchweek 1 --results path/to/results.csv
```

`results.csv` needs columns `match_id,home_goals,away_goals,source_name,source_timestamp`.

## Key outputs

- `data/outputs/epl_2026_27_match_predictions.csv` -- every fixture: predicted score, top-10 scorelines, 1X2/BTTS/spread/totals probabilities, confidence, upset risk
- `data/outputs/epl_2026_27_expected_table.csv` -- expected final table with uncertainty bands
- `data/outputs/epl_2026_27_position_distribution.csv` -- full 1st-20th finish probability for every club
- `data/outputs/epl_2026_27_title_race.csv`, `_top4_probabilities.csv`, `_relegation_probabilities.csv`
- `data/outputs/epl_backtest_model_comparison.csv` -- how the model performs against honest baselines on real history
- `reports/epl_2026_27_data_audit.md` -- what's real vs. flagged
- `reports/epl_2026_27_model_report.md` -- methodology and limitations

## UEFA Europa League and Conference League

Re-added 2026-12-10 on the same pipeline as the Champions League
(`src/models/predict_continental_cup_matches.py` and friends, all
`--league ucl|uel|uecl`), with three additions:

- **Deeper history.** fixturedownload.com only reaches back to 2019-20
  (UEL) and 2024-25 (UECL); ESPN's scoreboard fills UEL 2017-18/2018-19
  and UECL's first three seasons (2021-22..2023-24). Checked against
  fixturedownload.com where both cover a season: 0 score disagreements
  in 294 matched matches. UEL: 1,611 matches over 9 seasons; UECL: 729
  over 5.
- **Pooled UEFA history.** The three competitions share one club-name
  table, so a club's UCL/UEL/UECL matches can be fit together. The
  backtest scores a pooled Dixon-Coles (`src/models/dixon_coles_fast.py`,
  exact-gradient fit), a pooled Elo, and a 50/50 pool of Elo with the
  pooled Dixon-Coles alongside the original four candidates. A new
  candidate is only selected if it beats the best original one on a
  paired bootstrap (CI excludes zero, majority of seasons).

  | | Selected model | Log loss | Best original model |
  |---|---|---|---|
  | UEL (1,128 league-phase matches) | Elo + pooled Dixon-Coles, 50/50 pool | 0.9870 | Elo, flat start: 1.0110 (CI on the gain [+0.007, +0.041], 7/9 seasons) |
  | UECL (488) | Elo, flat start | 1.0208 | (the pool's 1.0132 did not clear the bar: CI [-0.024, +0.037], 2/5 seasons) |
  | UCL (944; tested afterwards with the same candidates and bar) | Elo + pooled Dixon-Coles, 50/50 pool | 0.9013 | Dixon-Coles: 0.9577 (CI on the gain [+0.030, +0.083], 9/9 seasons) |

  For UCL the new base model made two downstream results change under the
  same rules: its xG pool is no longer adopted (it now hurts: CI
  [-0.031, -0.006], 0/4 seasons), and its market weight fell from 0.9 to
  0.5 (a fitted weight no longer beats 50/50 significantly, one-sided
  p=0.157). Its knockout simulation now uses the pooled model and runs
  daily.

- **Honest record for matches played while they were out.** Both were
  re-added mid-league-phase. `scripts/restore_continental_pre_kickoff_predictions.py`
  recovers, from git history, the last prediction actually published
  before each kickoff (54 matches each); the rest of the finished
  matches are labelled `after_kickoff` and never scored.

Also per competition, like UCL: ESPN-closing-line and The Odds API
historical-odds market-blend tests and a cross-validated market weight,
a PitchAPI xG test (xG pooled across the three competitions), +2 Margin
Survival (on the pooled Dixon-Coles), a daily knockout-bracket
simulation, and the pick-reliability layer. The paid-data parts (xG,
historical odds) are backfilled once by
`.github/workflows/uefa_secondary_backfill.yml`. Reports:
`reports/{uel,uecl}_model_selection_report.md`,
`reports/{uel,uecl}_market_blend_report.md`,
`reports/{uel,uecl}_xg_model_report.md`.

## Weekly self-improvement loop (`src/improve/`)

Added 2026-12-13. Every Sunday (`team_sport_model_refresh.yml`) and for
every league:

1. **Post-mortem** of each finished match's published pre-kickoff
   prediction against the result, the market's price and the match's
   own stats (PitchAPI xG/shots for soccer). Each miss is attributed:
   *upset* (the market missed too), *model error* (the market was right),
   *unlucky* (the result went against >= 0.5 xG). Per league: calibration,
   home/draw/away bias, teams we keep over/under-rating, and a betting-
   edge check (did betting where we disagree with the market make money,
   with a bootstrap CI).
2. **Candidate corrections** of the model's own output: confidence
   scaling, home/draw/away bias, per-team misjudgment (recency-weighted,
   ridge-shrunk), and combinations (`src/improve/corrections.py`; all
   settings fixed before testing).
3. **Walk-forward test** on matches each candidate never saw: past
   seasons' out-of-sample model predictions (rebuilt by the
   pick-reliability engine) plus this season's raw live predictions,
   refit every 28 days.
4. **Gate**: a candidate replaces the active correction only with a
   significant gain (one-sided paired bootstrap, Bonferroni across
   candidates), winning at least half the blocks, and not worse on this
   season's live matches. An active correction that stops helping is
   rolled back. The champion is refit on all data every week, so each
   week's misses shape the next week's predictions.
5. **Apply** (daily and near kickoff, `src/improve/apply.py`): the active
   correction is applied to every upcoming prediction (the raw model
   output is kept in `data/outputs/improve/{league}_prediction_log.csv`,
   so corrections never stack and rollback restores it), then re-blended
   with the market.

Each league's **Review** tab on the site, `reports/improve/{league}.md`
and `model_registry/improve/{league}.json` (promotion history) show the
results.

**On accuracy:** no model gets close to 99% on match results. Even the
bookmakers' closing prices pick the right outcome about half the time in
soccer and roughly 70% in US sports, which is the practical ceiling. The
loop's job is to remove systematic error, never be worse than the market,
and flag a betting edge only when one is statistically proven. First run
(2026-12-13):

| League | Matches scored | Our top pick right | Market's top pick right (matches) | Active correction | Proven betting edge |
|---|---|---|---|---|---|
| Premier League | 144 | 47.2% | 46.5% (144) | identity | no |
| La Liga | 73 | 56.2% | 47.7% (44) | identity | no |
| Serie A | 104 | 58.7% | 59.7% (72) | identity | no |
| Bundesliga | 86 | 50.0% | 51.0% (51) | identity | no |
| Ligue 1 | 86 | 57.0% | 57.0% (86) | identity | no |
| Champions League | 18 | 33.3% | 33.3% (18) | identity | no |
| Europa League | 72 | 47.2% | 59.7% (72) | identity | no |
| Conference League | 72 | 48.6% | 58.1% (62) | identity | no |
| NFL | 87 | 70.1% | 66.7% (15) | identity | no |
| NBA | 308 | 67.2% | 56.9% (58) | identity | no |
| NCAA Football | 327 | 60.9% | 80.0% (10) | full | no |
| NCAA Basketball | 1557 | 72.5% | 71.8% (412) | identity | no |

The one correction promoted: NCAA Football, where the model was
under-confident (scaled by ~1.4) and misjudged specific teams; out-of-
sample gain +0.0051 log loss, 95% CI [+0.0013, +0.0088], 14/21 blocks.
Note on the Premier League's season numbers: one match published before
the 0.5% floor existed (Nottingham Forest v Coventry, Coventry 0%) adds
~0.19 to its season log loss on its own.

## 100,000-simulation match predictions (`src/uncertainty/`)

Added 2026-12-14. Before each daily prediction run, every upcoming soccer
match is simulated 100,000 times with each team's strength drawn from its
own uncertainty (Dixon-Coles Laplace standard errors, capped at the spread
of well-observed teams), then played out exactly. Simulating a model's
own probabilities 100,000 times would only reproduce them with noise; this
version adds what a single fit leaves out -- that team strengths are
estimates.

It changes published probabilities only for a league where it improves
**the model that league actually publishes**, judged walk-forward
(Bonferroni across the 8 soccer leagues, better in most seasons;
re-tested weekly). First result (2026-12-14): it improves a plain
Dixon-Coles fit in the UEFA competitions (UECL +0.015 log loss), but the
published UEFA models already absorb that uncertainty and get worse with
it (UECL -0.017, UCL -0.008); domestic gains are tiny and not significant.
So no league uses it yet. See `reports/uncertainty_simulation_report.md`.

## Multi-sport expansion: NFL, NBA, NCAA Football, NCAA Basketball

Beyond EPL and the other seven soccer competitions this repo covers
(La Liga, Serie A, Bundesliga, Ligue 1, and the three UEFA club
competitions -- Champions League, Europa League and Conference League;
see `config/leagues.yaml` and "UEFA Europa League and Conference League"
below), four American team
sports share this same real-data-only pipeline, each with its own
real backtested model, real "+2 Margin Survival" equivalent, and a
real heavy-stack layer (de-vig methods, player-level signals,
calibration, a hash-chained audit ledger, drift detection) added on
top where a real backtest found a genuine edge -- and left out,
explicitly documented, where it didn't.

**Core team-sport pattern** (`src/models/point_margin_model.py`): Elo
+ a real fitted margin-of-victory regression, NOT soccer's Dixon-
Coles/Poisson grid (confirmed directly not to fit these sports'
scoring scale). Every league's own real rolling-origin backtest
(`src/evaluation/backtest_team_sport.py`) decides which real model
actually wins the moneyline -- never assumed:

| League | Data source | Winning moneyline model | Real +2-equivalent threshold |
|---|---|---|---|
| NFL | `nflverse` (real closing lines, weather, rest, QB names) | Elo-only (+ QB adjustment) | +14 points |
| NBA | ESPN site API | Margin rating | +20 points |
| NCAA Football | ESPN site API | Margin rating | +21 points |
| NCAA Basketball | ESPN site API | Margin rating | +20 points |

**Margin ratings** (`src/models/margin_rating.py`, tested 2026-12-02 in
`src/evaluation/team_rating_test.py`, report `reports/team_rating_report.md`):
recency-weighted, ridge-shrunk least squares on capped point margins with
a fitted home advantage and venue-based neutral-site detection. Walk-forward
2022/23-2025/26 log loss vs Elo: NBA 0.6157 vs 0.6256, NCAA Football 0.5572
vs 0.5663, NCAA Basketball 0.5481 vs 0.5524 (each 4/4 seasons, CI excluding
zero); NFL 0.6601 vs 0.6571, not adopted. The same test found isotonic
calibration makes every league's probabilities worse out of sample, so it
is off; an NBA rest/back-to-back adjustment helped (0.6138 vs 0.6157) but
its CI [-0.0002, +0.0040] did not exclude zero, so it is not applied. A
Pinnacle-vs-average market test for these leagues
(`src/evaluation/us_sharp_market_test.py`) re-runs weekly as the season's
pre-kickoff odds accumulate.

**Spreads and over/unders** (`src/evaluation/spread_total_test.py`, report
`reports/spread_total_report.md`, 2026-12-02): where bookmakers post a spread
or total, the site shows that line with the market's de-vigged probability --
at the NFL's closing lines the models lose to the market's 50/50 (log loss
0.716 vs 0.693 for spreads, 0.717 vs 0.693 for totals). Elsewhere the line
and probability come from the best-tested distribution: margin rating for
the NCAA football/basketball spread (point-margin model for NFL/NBA);
scoring ratings (`margin_rating.fit_scoring`) for NBA/NCAA over/unders
instead of all-time scoring averages; and for the NBA over/under,
possession-based efficiency ratings (`src/models/efficiency_rating.py`,
`src/evaluation/efficiency_test.py`; ESPN box scores via
`collect_espn_team_boxscores.py`). Efficiency ratings did not beat the
margin/scoring ratings for NCAA basketball or for any moneyline.

**Schedule keeper** (`.github/workflows/odds_keeper.yml`): GitHub's scheduler
did not reliably start this repo's workflows, so a self-renewing keeper run
starts the near-kickoff refresh every ~30 minutes and the daily update /
weekly refresh when they have not run.

**Tested, not adopted (re-run weekly)**, 2026-12-02:
NFL EPA-per-play ratings from nflverse play-by-play (`src/models/nfl_epa_rating.py`,
`src/evaluation/nfl_epa_test.py`): moneyline 0.6630 vs Elo 0.6571, CI
[-0.0160, +0.0039]; NFL rest-day adjustment CI [-0.0041, +0.0024];
NCAA football preseason priors from CollegeFootballData talent / returning
production (`src/evaluation/cfbd_prior_test.py`): moneyline CI [-0.0041,
+0.0016], margin CI [-0.0031, +0.0067].

**PropLine** (`src/data_collection/collect_propline_odds.py`): a second market
source (sportsbooks plus the Kalshi / Polymarket / Novig exchanges) that prices
most of the NBA / NCAA slate, including many games The Odds API does not. Its
free plan has no price history, so the project records its own last
pre-kickoff snapshot per game; `src/evaluation/propline_test.py` decides on
finished games (at least 200 that had no Odds API price) whether those prices
replace the model-only number. Where both sources priced a game on
2026-12-02, they agreed to within 0.004 on average.

**Real heavy-stack additions, each gated on its own real backtest
result -- adopted where significant, explicitly left out where not**:

- **Hash-chained prediction ledger** (`src/evaluation/hash_chained_ledger.py`,
  SQLite + sha256, both stdlib): every pre-kickoff prediction is
  appended with each row's hash depending on the previous row's, so
  tampering with or deleting history is detectable
  (`python -m src.evaluation.hash_chained_ledger --verify --league <id>`).
- **Market de-vig**: Shin's method and the power method added
  alongside the existing proportional-normalization one
  (`src/features/market_devig.py`); each league's own real backtest
  against real historical closing lines picks the winner (power, for
  both NFL and NBA). NCAA Football has no real historical closing-line
  source confirmed (checked directly, not assumed) -- de-vig/blend is
  honestly not built for it yet.
- **Model+market blend**: a real, paired-bootstrap-tested logit blend,
  live for NFL and NBA (both found significant); not applied for NCAA
  Football for the same real-data-source reason above.
- **Player-level signals**: NFL gets a per-QB Elo-style rating with
  empirical shrinkage (real, significant -- `src/models/nfl_qb_rating.py`);
  NBA gets a real box-score-informed adjusted-plus-minus signal (game-
  level Ridge regression, not true stint-level RAPM -- tested on two
  different real splits, confirmed significant on only one, so **not**
  wired in -- `src/models/nba_apm_model.py`).
- **Real conference-aware hierarchical shrinkage** (NCAA Football
  only): `elo_model.run_elo`'s optional `team_group` parameter reverts
  a team toward its own real conference's mean instead of the full
  league-wide one -- real, paired-bootstrap-confirmed to improve the
  margin-prediction task specifically, now live.
- **Calibration**: isotonic regression (reusing
  `src/calibration/calibrate_probabilities.py`'s now-generalized
  core) for NFL, NBA, and NCAA Football.
- **Drift detection** (`src/evaluation/drift_detection.py`): real PSI/
  KS checks comparing each league's own backtested model's predicted-
  probability distribution between the earlier and later halves of
  its real backtest window -- flagged for human review, never acted
  on automatically (NFL shows a real, notable shift worth investigating
  further; NBA/NCAA Football do not).

**Automation**: `.github/workflows/weekly_update.yml` runs daily
(real fixture/odds refresh, predictions, margin survival, season
simulation); `.github/workflows/team_sport_model_refresh.yml` runs
weekly (the heavier real backtests, de-vig/blend tests, calibration,
and drift checks -- model selection is a periodic question, not a
daily one, same discipline `recalibration_gate.py` already
established for soccer).

**Known, disclosed limitations** (never silently assumed away): no
CFBD API key was supplied, so NCAA Football has no real recruiting/
transfer-portal/returning-production data and stays on ESPN; no real
model-derived CFP-seeding simulation was built (the real 12-team CFP
is committee-selected, not a standings formula -- this project does
not fabricate a substitute for that real human judgment, see
`config/leagues.yaml`'s note); NBA's adjusted-plus-minus signal is
real but did not clear this project's own significance bar on one of
two splits and is not live. Full detail in each league's own
`reports/{league}_model_selection_report.md`,
`reports/{league}_calibration_report.md`,
`reports/{league}_market_blend_report.md`, and the player/conference-
specific adjustment reports.

## Project layout

See `reports/epl_2026_27_model_report.md` for full methodology.
Production code lives in `src/`; notebooks (if any) are exploration
only. Every model run is versioned in `experiments/`,
`model_registry/`, and `data/versions/`. `site/` is the static
dashboard (Vite + React + TypeScript + Tailwind + Recharts) that reads
`data/outputs/dashboard/*.json` -- no backend, no runtime API calls,
deployed to GitHub Pages by `.github/workflows/deploy.yml` on every
push to `main`. See `site/README.md` for local dev instructions.
