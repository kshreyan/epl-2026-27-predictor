"""A cancelled run that a later successful run of the same workflow replaced is not a failure."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prediction_health_check as hc  # noqa: E402

DEPLOY = "Deploy dashboard to GitHub Pages"


def run(name, conclusion, t):
    return {"name": name, "status": "completed", "conclusion": conclusion, "createdAt": t}


def test_cancelled_deploy_replaced_by_a_later_success_is_ignored():
    runs = [run(DEPLOY, "success", "2026-12-03T21:17:09Z"), run(DEPLOY, "cancelled", "2026-12-03T21:17:07Z")]
    assert hc.real_failures(runs) == []


def test_cancelled_run_without_a_later_success_still_fails():
    runs = [run(DEPLOY, "cancelled", "2026-12-03T21:17:07Z"), run(DEPLOY, "success", "2026-12-03T20:00:00Z")]
    assert [r["createdAt"] for r in hc.real_failures(runs)] == ["2026-12-03T21:17:07Z"]


def test_a_real_failure_is_never_excused():
    runs = [run(DEPLOY, "success", "2026-12-03T21:17:09Z"), run(DEPLOY, "failure", "2026-12-03T21:17:07Z")]
    assert len(hc.real_failures(runs)) == 1


def test_cancelled_schedule_keeper_is_ignored():
    assert hc.real_failures([run("Schedule keeper", "cancelled", "2026-12-03T21:00:00Z")]) == []
