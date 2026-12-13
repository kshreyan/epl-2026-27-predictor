"""The weekly self-improvement loop: post-mortem -> walk-forward test of
every candidate correction -> gated promotion / rollback -> refit.

Walk-forward: every BLOCK_DAYS days from one year into the league's data
(past seasons' out-of-sample model predictions + this season's live raw
model predictions), each candidate is fitted on everything strictly before
the block and scored on the block. So every score is on matches the
candidate never saw.

Gate (all must hold to replace the champion):
- the challenger's mean log-loss gain over the champion is positive with a
  one-sided paired-bootstrap p-value below ALPHA / (number of challengers)
  (Bonferroni -- several candidates are tried every week);
- it beats the champion in at least half of the blocks;
- on this season's live matches (when there are at least MIN_LIVE of them)
  it is not worse than the champion -- past seasons' model output is not
  identical to the live model's (e.g. domestic calibration), so a
  correction must hold up on the real target too.
Rollback: a non-identity champion that is no longer significantly better
than no correction at all (same test, one candidate) is replaced by
"identity". The champion's parameters are refit on all data every run, so
each week's misses feed next week's correction.

Outputs per league:
- model_registry/improve/{league}.json        champion + full promotion history
- data/outputs/improve/{league}_walkforward.csv  every candidate's scores
- data/outputs/improve/{league}_postmortem_matches.csv  per-match post-mortem
- reports/improve/{league}.md                   human-readable review
- data/outputs/dashboard/model_review.json      all leagues, for the site

Run: python -m src.improve.loop                 (every league)
     python -m src.improve.loop --league epl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.improve import corrections as C  # noqa: E402
from src.improve import postmortem as PM  # noqa: E402
from src.improve.data import IMPROVE_OUT, LEAGUES, TWO_WAY, history_rows, scored_live_rows  # noqa: E402
from src.utils.versioning import now_utc_iso  # noqa: E402

REGISTRY = REPO_ROOT / "model_registry" / "improve"
REPORTS = REPO_ROOT / "reports" / "improve"
DASHBOARD = REPO_ROOT / "data" / "outputs" / "dashboard"
BLOCK_DAYS = 28
WARMUP_DAYS = 365
ALPHA = 0.05
MIN_LIVE = 50
N_BOOT = 4000
SEED = 20261213
COLUMNS = ["source", "date", "home_team", "away_team", "p_home", "p_draw", "p_away", "actual"]


def _dataset(league_id: str) -> pd.DataFrame:
    hist = history_rows(league_id)
    live = scored_live_rows(league_id)
    d = pd.concat([hist[COLUMNS], live[COLUMNS]], ignore_index=True)
    return d.sort_values("date", kind="stable").reset_index(drop=True)


def walk_forward(league_id: str, data: pd.DataFrame) -> pd.DataFrame:
    """One row per (scored match, spec): log loss of that spec's
    out-of-sample prediction."""
    two_way = league_id in TWO_WAY
    start = data["date"].min() + pd.Timedelta(days=WARMUP_DAYS)
    end = data["date"].max()
    rows = []
    t = start
    while t <= end:
        test = data[(data["date"] >= t) & (data["date"] < t + pd.Timedelta(days=BLOCK_DAYS))]
        if not test.empty:
            train = data[data["date"] < t]
            P = test[["p_home", "p_draw", "p_away"]].to_numpy(float)
            y = test["actual"].to_numpy(int)
            for spec in C.SPECS:
                corr = C.fit(spec, train, two_way, as_of=t)
                Q = corr.apply(P, test["home_team"].to_numpy(), test["away_team"].to_numpy())
                rows.append(pd.DataFrame({"block": t.strftime("%Y-%m-%d"), "spec": spec, "source": test["source"].to_numpy(),
                                          "row": test.index.to_numpy(), "loss": C.log_loss_rows(Q, y, two_way)}))
        t += pd.Timedelta(days=BLOCK_DAYS)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["block", "spec", "source", "row", "loss"])


def compare(wf: pd.DataFrame, champion: str, challenger: str, n_tests: int, rng: np.random.Generator) -> dict:
    a = wf[wf["spec"] == champion].set_index("row")
    b = wf[wf["spec"] == challenger].set_index("row")
    gain = (a["loss"] - b["loss"]).to_numpy()  # positive = challenger better
    boot = gain[rng.integers(0, len(gain), size=(N_BOOT, len(gain)))].mean(axis=1)
    p = float((boot <= 0).mean())
    blocks = (a["loss"] - b["loss"]).groupby(a["block"]).mean()
    live = (a["source"] == "live").to_numpy()
    live_gain = float(gain[live].mean()) if live.sum() else float("nan")
    passes = (gain.mean() > 0 and p < ALPHA / max(n_tests, 1) and (blocks > 0).mean() >= 0.5
              and (live.sum() < MIN_LIVE or live_gain >= 0))
    return {"challenger": challenger, "champion": champion, "n": int(len(gain)), "mean_gain": round(float(gain.mean()), 5),
            "ci95": [round(float(np.percentile(boot, 2.5)), 5), round(float(np.percentile(boot, 97.5)), 5)],
            "p_one_sided": round(p, 5), "alpha_needed": round(ALPHA / max(n_tests, 1), 5),
            "blocks_won": f"{int((blocks > 0).sum())}/{len(blocks)}",
            "n_live": int(live.sum()), "live_gain": None if np.isnan(live_gain) else round(live_gain, 5), "passes": bool(passes)}


def load_registry(league_id: str) -> dict:
    path = REGISTRY / f"{league_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    return {"league": league_id, "champion": {"spec": "identity", "params": C.Correction("identity", league_id in TWO_WAY).to_dict(),
                                              "since": None, "evidence": None}, "history": []}


def run_league(league_id: str) -> dict:
    rng = np.random.default_rng(SEED)
    two_way = league_id in TWO_WAY
    now = now_utc_iso()
    reg = load_registry(league_id)
    champion = reg["champion"]["spec"]

    # 1. post-mortem of this season's published predictions
    scored = scored_live_rows(league_id)
    table = PM.match_table(league_id, scored)
    diag = PM.diagnostics(league_id, scored, table)
    IMPROVE_OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(IMPROVE_OUT / f"{league_id}_postmortem_matches.csv", index=False)

    # 2. walk-forward test of every candidate
    data = _dataset(league_id)
    wf = walk_forward(league_id, data)
    summary = wf.groupby("spec")["loss"].agg(["mean", "size"]).rename(columns={"mean": "log_loss", "size": "n"})
    live_summary = wf[wf["source"] == "live"].groupby("spec")["loss"].mean().rename("live_log_loss")
    summary = summary.join(live_summary).reset_index()
    summary.to_csv(IMPROVE_OUT / f"{league_id}_walkforward.csv", index=False)

    # 3. gate: challengers vs champion, then rollback check
    challengers = [s for s in C.SPECS if s != champion]
    tests = [compare(wf, champion, s, len(challengers), rng) for s in challengers] if not wf.empty else []
    passing = sorted([t for t in tests if t["passes"]], key=lambda t: -t["mean_gain"])
    event = None
    if passing:
        new = passing[0]["challenger"]
        event = {"at": now, "action": "promote", "from": champion, "to": new, "evidence": passing[0]}
        champion = new
    elif champion != "identity" and not wf.empty:
        keep = compare(wf, "identity", champion, 1, rng)
        if not keep["passes"]:
            event = {"at": now, "action": "rollback", "from": champion, "to": "identity", "evidence": keep}
            champion = "identity"

    # 4. refit the champion on everything known now
    corr = C.fit(champion, data, two_way, as_of=pd.Timestamp(now[:10]) + pd.Timedelta(days=1))
    reg["champion"] = {"spec": champion, "params": corr.to_dict(),
                       "since": event["at"] if event else reg["champion"].get("since"),
                       "evidence": event["evidence"] if event else reg["champion"].get("evidence"),
                       "refit_at": now, "n_train": len(data)}
    if event:
        reg["history"].append(event)
    reg["last_run"] = {"at": now, "candidates": summary.round(5).to_dict("records"), "tests": tests}
    REGISTRY.mkdir(parents=True, exist_ok=True)
    (REGISTRY / f"{league_id}.json").write_text(json.dumps(_json_safe(reg), indent=1, default=str, allow_nan=False))

    review = {"league": league_id, "generated_at": now, "champion": champion, "event": event,
              "diagnostics": diag, "candidates": summary.round(5).to_dict("records"), "tests": tests,
              "this_week": _this_week(table, now)}
    _write_report(league_id, review)
    return review


def _this_week(table: pd.DataFrame, now: str) -> list[dict]:
    if table.empty:
        return []
    recent = table[table["date"] >= pd.Timestamp(now[:10]) - pd.Timedelta(days=7)].copy()
    recent = recent.sort_values("pub_log_loss", ascending=False)
    cols = [c for c in ["date", "home_team", "away_team", "home_score", "away_score", "result", "pick", "pub_prob_of_result",
                        "market_prob_of_result", "attribution", "home_xg", "away_xg", "against_run_of_play"] if c in recent]
    recent["date"] = recent["date"].dt.strftime("%Y-%m-%d")
    return json.loads(recent[cols].to_json(orient="records"))


def _write_report(league_id: str, r: dict) -> None:
    from src.leagues import load_league_config
    name = load_league_config(league_id).display_name
    d = r["diagnostics"]
    lines = [f"# {name} -- model review", "", f"Generated {r['generated_at']}. Active correction: **{r['champion']}**.", ""]
    if r["event"]:
        e = r["event"]
        lines += [f"**This run: {e['action']} {e['from']} -> {e['to']}** "
                  f"(gain {e['evidence']['mean_gain']:+.4f}, 95% CI {e['evidence']['ci95']}, blocks won {e['evidence']['blocks_won']}).", ""]
    sc = d.get("scorecard", {})
    if sc:
        lines += ["## Season scorecard (published pre-kickoff predictions)", "",
                  f"- Matches scored: {d['n_matches']} ({d['n_with_market']} with a market price)",
                  f"- Log loss: published {sc['published_log_loss']}, raw model {sc['raw_model_log_loss']}"
                  + (f"; on the {d['n_with_market']} with a price: ours {sc['same_matches_published_log_loss']} vs market "
                     f"{sc['same_matches_market_log_loss']}" if "same_matches_market_log_loss" in sc else ""),
                  f"- Accuracy (top pick right): ours {sc['published_accuracy']:.1%}"
                  + (f", market {sc['market_accuracy']:.1%} (the practical ceiling)" if "market_accuracy" in sc else ""),
                  f"- Published 0% outcomes that happened: {sc['zero_probability_misses']}", "",
                  "## Where predictions went wrong", "",
                  "| Attribution | Matches |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in sorted(d["attribution"].items(), key=lambda kv: -kv[1])]
        if "misses_against_run_of_play" in d:
            lines += ["", f"Misses where the result went against the run of play (>= 0.5 xG the other way): "
                          f"{d['misses_against_run_of_play']} -- variance, not model error."]
        lines += ["", "Outcome bias (predicted vs observed rate): "
                  + ", ".join(f"{k} {v['predicted']:.1%} vs {v['observed']:.1%}" for k, v in d["outcome_bias"].items()),
                  f"Expected calibration error: {d['expected_calibration_error']:.3f}", "",
                  "Teams we keep over-rating: " + ", ".join(f"{t['team']} ({t['mean_residual']:+.2f}, n={t['n']})" for t in d["most_overrated_teams"]),
                  "Teams we keep under-rating: " + ", ".join(f"{t['team']} ({t['mean_residual']:+.2f}, n={t['n']})" for t in d["most_underrated_teams"]), ""]
        be = d.get("betting_edge")
        if be:
            lines += ["## Betting edge vs the market", "", f"Rule: {be['rule']} ({be['prices']} prices).",
                      f"Bets: {be['n_bets']}, ROI {be['roi']}, 95% CI {be['roi_ci95']}. "
                      + ("**Proven edge.**" if be["proven_edge"] else "**No proven edge** -- do not bet on these disagreements."), ""]
    lines += ["## Candidate corrections (walk-forward, every score out of sample)", "",
              "| Candidate | Matches | Log loss | This season |", "|---|---|---|---|"]
    lines += [f"| {c['spec']} | {c['n']} | {c['log_loss']:.4f} | {'' if pd.isna(c.get('live_log_loss')) else round(c['live_log_loss'], 4)} |"
              for c in r["candidates"]]
    if r["tests"]:
        lines += ["", f"Gate vs the champion ({r['tests'][0]['champion']}): one-sided paired bootstrap, Bonferroni across "
                      f"{len(r['tests'])} challengers, >= half the blocks, not worse on this season's matches.", "",
                  "| Challenger | Gain | 95% CI | p | needed | Blocks won | Season gain | Passes |", "|---|---|---|---|---|---|---|---|"]
        lines += [f"| {t['challenger']} | {t['mean_gain']:+.4f} | {t['ci95']} | {t['p_one_sided']} | {t['alpha_needed']} | "
                  f"{t['blocks_won']} | {t['live_gain']} | {'yes' if t['passes'] else 'no'} |" for t in r["tests"]]
    if r["this_week"]:
        lines += ["", "## Last 7 days, biggest misses first", "",
                  "| Date | Match | Score | Result | Our pick | Our p(result) | Market p(result) | Attribution |", "|---|---|---|---|---|---|---|---|"]
        for m in r["this_week"][:20]:
            score = "" if m.get("home_score") is None else f"{int(m['home_score'])}-{int(m['away_score'])}"
            lines.append(f"| {m['date']} | {m['home_team']} v {m['away_team']} | {score} | {m['result']} | {m['pick']} | "
                         f"{m['pub_prob_of_result']} | {'' if m.get('market_prob_of_result') is None else m['market_prob_of_result']} | {m['attribution']} |")
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / f"{league_id}.md").write_text("\n".join(lines) + "\n")


def main(leagues: list[str]) -> None:
    reviews = []
    for lg in leagues:
        try:
            r = run_league(lg)
        except Exception as exc:  # one league's failure must not stop the others
            print(f"{lg}: FAILED -- {exc!r}")
            continue
        reviews.append(r)
        sc = r["diagnostics"].get("scorecard", {})
        print(f"{lg:10} champion={r['champion']:17} event={(r['event'] or {}).get('action', '-'):8} "
              f"season log loss {sc.get('published_log_loss')} (market {sc.get('same_matches_market_log_loss')})")
    if set(leagues) == set(LEAGUES):
        DASHBOARD.mkdir(parents=True, exist_ok=True)
        (DASHBOARD / "model_review.json").write_text(json.dumps(
            _json_safe({"generated_at": now_utc_iso(), "leagues": reviews}), allow_nan=False))


def _json_safe(x):
    """NaN/inf -> null, numpy/pandas scalars -> Python (browsers reject NaN in JSON)."""
    if isinstance(x, dict):
        return {str(k): _json_safe(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json_safe(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, pd.Timestamp):
        return x.isoformat()
    return x


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", default=None)
    a = ap.parse_args()
    main([a.league] if a.league else LEAGUES)
