"""Last line of defence before a prediction is published: no real outcome
may be given a probability below FLOOR.

Why: a published 0% is a claim of certainty. Before the 2026-12-01
calibration floor, isotonic calibration gave newly promoted soccer sides
exactly 0% to win (e.g. Nottingham Forest v Coventry, 2026-09-19:
Coventry 0.0%, Coventry won), and the US margin rating rounds extreme
mismatches to 100% / 0% (e.g. Arkansas v Mississippi Valley State,
NCAAB 2026-11-20). One such miss costs about 27.6 in log loss (the
probability is clipped at 1e-12 when scored), which alone pushed the
Premier League's season log loss from 1.01 to 1.21.

FLOOR matches src/calibration/calibrate_probabilities.PROBABILITY_FLOOR
(0.5%). It is applied only to games that have not kicked off, so frozen
pre-kickoff predictions are never altered. For two-way sports the draw
(tie) probability is left as is and only the two winners are floored.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

FLOOR = 0.005
KINDS = ("model_only", "market_integrated")
OUTCOMES = ("home_win", "draw", "away_win")


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if f != f else f


def floor_probabilities(p: dict[str, float], two_way: bool, floor: float = FLOOR) -> dict[str, float]:
    """p: {"home_win", "draw", "away_win"} -> same keys, floored, summing to 1."""
    if two_way:
        draw = min(max(p.get("draw", 0.0) or 0.0, 0.0), 1 - 2 * floor)
        rest = 1 - draw
        h = p["home_win"] / max(p["home_win"] + p["away_win"], 1e-12) * rest
        h = min(max(h, floor), rest - floor)
        return {"home_win": h, "draw": draw, "away_win": rest - h}
    q = {k: max(p[k], floor) for k in OUTCOMES}
    total = sum(q.values())
    q = {k: v / total for k, v in q.items()}
    # renormalising can pull a floored value just under the floor; one pass fixes it
    low = [k for k in OUTCOMES if q[k] < floor]
    if low:
        spare = 1 - floor * len(low)
        hi_total = sum(v for k, v in q.items() if k not in low)
        q = {k: (floor if k in low else v / hi_total * spare) for k, v in q.items()}
    return q


def _like(original, value: float):
    """Same type as the value it replaces: callers that read the CSV as
    text (reblend_with_latest_odds.py, dtype=str) must get text back --
    pandas 3 refuses a float in a string column."""
    v = round(value, 4)
    return str(v) if isinstance(original, str) else v


def _not_started(row: dict, now: datetime) -> bool:
    k = row.get("kickoff_utc")
    if not k:
        return False
    try:
        return pd.Timestamp(k).tz_convert("UTC") > pd.Timestamp(now) if pd.Timestamp(k).tzinfo else pd.Timestamp(k).tz_localize("UTC") > pd.Timestamp(now)
    except (ValueError, TypeError):
        return False


def guard_row(row: dict, two_way: bool, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    if not _not_started(row, now):
        return row
    out = dict(row)
    for kind in KINDS:
        keys = [f"{o}_prob_{kind}" for o in OUTCOMES]
        vals = [_num(out.get(k)) for k in keys]
        if two_way:
            if vals[0] is None or vals[2] is None:
                continue
            vals[1] = vals[1] or 0.0
        elif any(v is None for v in vals):
            continue
        old_max = max(vals)
        new = floor_probabilities(dict(zip(OUTCOMES, vals)), two_way)
        if all(abs(new[o] - v) < 1e-9 for o, v in zip(OUTCOMES, vals)):
            continue
        for o in OUTCOMES:
            out[f"{o}_prob_{kind}"] = _like(row.get(f"{o}_prob_{kind}"), new[o])
        conf = _num(out.get("confidence"))
        if conf is not None and abs(conf - old_max) < 1e-6:
            c = round(max(new.values()), 4)
            out["confidence"] = _like(row.get("confidence"), c)
            if "upset_risk" in out:
                out["upset_risk"] = _like(row.get("upset_risk"), 1 - c)
    return out


def guard_rows(rows: list[dict], two_way: bool, now: datetime | None = None) -> list[dict]:
    return [guard_row(r, two_way, now) for r in rows]


def guard_frame(df: pd.DataFrame, two_way: bool, now: datetime | None = None) -> pd.DataFrame:
    if df.empty:
        return df
    cols = list(df.columns)
    return pd.DataFrame(guard_rows(df.to_dict("records"), two_way, now))[cols]
