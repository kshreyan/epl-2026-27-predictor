"""Fixed settings for the meta-prediction engine (chosen 2026-12-03, before
any meta-model was fitted)."""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "data" / "outputs" / "meta"
DASHBOARD = REPO_ROOT / "data" / "outputs" / "dashboard"
REGISTRY = REPO_ROOT / "model_registry" / "meta"

SOCCER_DOMESTIC = ["epl", "la_liga", "serie_a", "bundesliga", "ligue_1"]
# UEFA club competitions. UEL/UECL added 2026-12-10; like UCL, their
# market regime is a weighted market/model pool, not the bare market.
CONTINENTAL = ["ucl", "uel", "uecl"]
SOCCER = SOCCER_DOMESTIC + CONTINENTAL
US = ["nfl", "nba", "ncaaf", "ncaab"]
LEAGUES = SOCCER + US
FAMILY = {**{lg: "soccer" for lg in SOCCER}, "nba": "basketball", "ncaab": "basketball",
          "nfl": "american_football", "ncaaf": "american_football"}
OUTCOMES = {**{lg: ["home_win", "draw", "away_win"] for lg in SOCCER}, **{lg: ["home_win", "away_win"] for lg in US}}

# Two regimes, matching what the site publishes:
#   "market": a bookmaker price exists -> published probability is the
#             de-vigged market (UCL: 90% market / 10% model pool);
#   "model":  no price yet -> the league's own rating model.
REGIMES = ["market", "model"]

REJECTION_LEVELS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90]
GROUP_SIZES = [2, 3, 4, 5, 6, 8, 10, 12, 15, 20]
RISK_LABELS = ["Very Low Risk", "Low Risk", "Moderate Risk", "High Risk", "Very High Risk"]
STATUS_PASS, STATUS_REVIEW, STATUS_FAIL = "PASSES VALIDATED FILTER", "REQUIRES REVIEW", "FAILS VALIDATED FILTER"
STATUS_INSUFFICIENT, STATUS_UNVALIDATED = "INSUFFICIENT DATA", "MODEL NOT VALIDATED"

MIN_PERIOD_ROWS = 100      # a walk-forward test period smaller than this is merged into the next
MIN_TRAIN_ROWS = 300       # no meta-model is fitted on fewer earlier predictions
MIN_TEAM_GAMES = 3         # model-regime pick with a side on fewer games this season -> insufficient data
N_BOOTSTRAP = 2000
N_UNCERTAINTY_FITS = 20
SEED = 20261203
UCL_MARKET_WEIGHT = 0.9
