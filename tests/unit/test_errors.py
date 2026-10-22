"""Error taxonomy: stable codes, structured conflict context."""

from __future__ import annotations

from socius_engine.domain import (
    Conflict,
    ErrorCode,
    LeaseHeld,
    StaleSnapshot,
    TaskTaken,
)


def test_conflict_carries_versions():
    e = Conflict("stale", expected=3, actual=4, holder="w1")
    assert e.code is ErrorCode.E_STALE_SNAPSHOT
    assert e.details["expected"] == 3
    assert e.details["actual"] == 4


def test_lease_held_code():
    e = LeaseHeld("held", holder="w1")
    assert e.code is ErrorCode.E_LEASE_HELD


def test_task_taken_code():
    assert TaskTaken("taken").code is ErrorCode.E_TASK_TAKEN


def test_stale_snapshot_code():
    assert StaleSnapshot("x").code is ErrorCode.E_STALE_SNAPSHOT


def test_error_codes_unique():
    values = [c.value for c in ErrorCode]
    assert len(values) == len(set(values))
