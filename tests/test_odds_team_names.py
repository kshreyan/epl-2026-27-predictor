"""Team names as The Odds API spells them (2026-12-02: seven soccer clubs
and 35 NCAA basketball teams were unrecognised, so their games silently got
no odds)."""
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from src.utils import team_names  # noqa: E402
from src.utils.team_names import normalize_team_name  # noqa: E402


@pytest.mark.parametrize("league,raw,canonical", [
    ("serie_a", "Inter Milan", "Internazionale"), ("serie_a", "Atalanta BC", "Atalanta"),
    ("bundesliga", "Borussia Monchengladbach", "Borussia Mönchengladbach"), ("bundesliga", "FSV Mainz 05", "1. FSV Mainz 05"),
    ("bundesliga", "SC Paderborn", "SC Paderborn 07"), ("la_liga", "Real Racing Club de Santander", "R. Racing Club"),
    ("la_liga", "Deportivo La Coruña", "RC Deportivo"),
    ("ncaab", "Michigan St Spartans", "Michigan State Spartans"), ("ncaab", "CSU Northridge Matadors", "Cal State Northridge Matadors"),
    ("ncaab", "N Colorado Bears", "Northern Colorado Bears"), ("ncaab", "Loyola (MD) Greyhounds", "Loyola Maryland Greyhounds"),
    ("ncaab", "Florida Int'l Golden Panthers", "Florida International Panthers"), ("ncaab", "American Eagles", "American University Eagles"),
    ("ncaab", "LIU Sharks", "Long Island University Sharks"), ("ncaab", "Tenn-Martin Skyhawks", "UT Martin Skyhawks"),
])
def test_odds_api_spellings_resolve(league, raw, canonical):
    assert normalize_team_name(raw, league_id=league) == canonical


def test_college_fallback_is_exact_not_fuzzy():
    with pytest.raises(KeyError):
        normalize_team_name("Michigan Stat Spartanz", league_id="ncaab")
    with pytest.raises(KeyError):  # soccer leagues get no abbreviation fallback
        normalize_team_name("Inter Milan FC", league_id="serie_a")


def test_no_two_college_teams_share_an_expanded_name():
    for lg in ("ncaab", "ncaaf"):
        seen = {}
        for canonical in team_names.CANONICAL_TEAMS[lg]:
            k = team_names._college_key(canonical)
            assert seen.setdefault(k, canonical) == canonical, (lg, k, seen[k], canonical)
