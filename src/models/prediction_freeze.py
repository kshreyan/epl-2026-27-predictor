"""Shared kickoff-freeze helpers for every league's published predictions.

A published prediction is only honest if it was made before its match
kicked off. Every predictions CSV carries a `prediction_source` column:

- "pre_kickoff": the row was written before kickoff.
- "ledger_pre_kickoff" (US sports only): a row re-predicted after
  kickoff before the freeze existed, whose win probabilities were
  restored from the hash-chained ledger's last pre-kickoff entry.
- "after_kickoff": no pre-kickoff prediction exists for this row; it was
  computed after kickoff and may reflect the result. Never score it.

Kickoff means the REAL kickoff: soccer fixture times are re-synced daily
(see src/data_collection/refresh_fixture_times.py), and a row is
relabeled whenever its kickoff moves.
"""
from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

PRE_KICKOFF = "pre_kickoff"
LEDGER_PRE_KICKOFF = "ledger_pre_kickoff"
AFTER_KICKOFF = "after_kickoff"
PREDICTION_SOURCES = (PRE_KICKOFF, LEDGER_PRE_KICKOFF, AFTER_KICKOFF)


def has_kicked_off(kickoff_utc: str, as_of_utc: str) -> bool:
    return pd.Timestamp(kickoff_utc) <= pd.Timestamp(as_of_utc)


def source_from_timestamps(generated_at: str, kickoff_utc: str) -> str:
    """pre_kickoff if the row was generated at or before kickoff, else
    after_kickoff. A missing timestamp is never assumed honest."""
    if not generated_at or not kickoff_utc or pd.isna(generated_at) or pd.isna(kickoff_utc):
        return AFTER_KICKOFF
    return PRE_KICKOFF if pd.Timestamp(generated_at) <= pd.Timestamp(kickoff_utc) else AFTER_KICKOFF


def relabel(current: str, generated_at: str, kickoff_utc: str) -> str:
    """The label a row should carry for its current kickoff. A ledger-
    restored row keeps its label while its (ledger) timestamp still
    precedes kickoff; every other row is labeled from its timestamps,
    so a kickoff that moves earlier than the prediction demotes it."""
    from_timestamps = source_from_timestamps(generated_at, kickoff_utc)
    if current == LEDGER_PRE_KICKOFF and from_timestamps == PRE_KICKOFF:
        return LEDGER_PRE_KICKOFF
    return from_timestamps


def load_existing_rows(path: Path) -> dict[str, dict]:
    """The previously published rows, keyed by match_id, every value
    kept as its exact CSV string so a frozen row is written back
    byte-for-byte."""
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {row["match_id"]: row for row in csv.DictReader(f)}


def frozen_row(existing: dict, columns: list[str], *, status: str, actual_home_goals, actual_away_goals, actual_result: str) -> dict:
    """A kicked-off match's previously published row, unchanged except
    for its real status/result and a prediction_source label (derived
    from its own timestamps if it has none yet)."""
    row = {col: existing.get(col, "") for col in columns}
    row["status"] = status
    row["actual_home_goals"] = actual_home_goals
    row["actual_away_goals"] = actual_away_goals
    row["actual_result"] = actual_result
    if not row.get("prediction_source"):
        row["prediction_source"] = source_from_timestamps(row.get("generated_at", ""), row.get("kickoff_utc", ""))
    return row


def write_csv_like_original(df: pd.DataFrame, path: Path) -> None:
    """Rewrites `path` from `df` keeping the file's existing line ending
    (csv-module writers use CRLF, pandas LF) so an edit to a few rows
    doesn't show up as a whole-file diff."""
    crlf = path.exists() and b"\r\n" in path.open("rb").read(4096)
    df.to_csv(path, index=False, lineterminator="\r\n" if crlf else "\n")
