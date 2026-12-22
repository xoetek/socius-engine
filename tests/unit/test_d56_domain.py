"""D56 domain/graph unit tests: deterministic off-stage routine + digest coverage.

No Neo4j required (pure domain code + static query registry).
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from socius_engine.domain import ROUTINE_KINDS, RoutineRecord, TickReport, routine_kind_for
from socius_engine.graph.queries import READ_QUERIES, read_query


def _report(routine: tuple[RoutineRecord, ...] = ()) -> TickReport:
    return TickReport(
        session_id="session-d56",
        tick_id=3,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=7,
        trace_id="trace-d56",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
        routine=routine,
    )


def test_routine_kinds_is_closed_and_documented() -> None:
    assert ROUTINE_KINDS == ("rest", "keep", "drift", "tend")
    assert len(set(ROUTINE_KINDS)) == len(ROUTINE_KINDS)


def test_routine_kind_for_is_deterministic_and_in_closed_set() -> None:
    agents = ("kael", "barris", "marta", "agent-004")
    for tick in range(25):
        for agent in agents:
            first = routine_kind_for(42, tick, agent)
            assert first == routine_kind_for(42, tick, agent)
            assert first in ROUTINE_KINDS


def test_routine_kind_for_different_seed_changes_distribution() -> None:
    sample = [
        routine_kind_for(seed, tick, f"agent-{i:03d}")
        for seed in (42, 43)
        for tick in range(30)
        for i in range(10)
    ]
    first = Counter(sample[:300])
    second = Counter(sample[300:])
    assert set(first) <= set(ROUTINE_KINDS)
    assert set(second) <= set(ROUTINE_KINDS)
    assert first != second


@pytest.mark.parametrize("bad_kind", ["", "REST", "sleep", "unknown"])
def test_routine_record_rejects_unknown_kind(bad_kind: str) -> None:
    with pytest.raises(ValidationError):
        RoutineRecord(tick_id=0, agent_id="kael", routine_kind=bad_kind)


def test_routine_record_validates_fields() -> None:
    record = RoutineRecord(tick_id=0, agent_id="kael", routine_kind="rest")
    assert record.routine_kind == "rest"
    assert record.model_dump() == {"tick_id": 0, "agent_id": "kael", "routine_kind": "rest"}
    with pytest.raises(ValidationError):
        RoutineRecord(tick_id=-1, agent_id="kael", routine_kind="rest")
    with pytest.raises(ValidationError):
        RoutineRecord(tick_id=0, agent_id="", routine_kind="rest")
    with pytest.raises(ValidationError):
        RoutineRecord(tick_id=0, agent_id="kael", routine_kind="rest", extra_field=1)  # type: ignore[call-arg]


def test_tick_report_digest_covers_routine_records() -> None:
    baseline = _report()
    with_routine = _report((RoutineRecord(tick_id=3, agent_id="kael", routine_kind="rest"),))
    assert baseline.deterministic_digest() != with_routine.deterministic_digest()

    tampered_agent = _report((RoutineRecord(tick_id=3, agent_id="barris", routine_kind="rest"),))
    tampered_kind = _report((RoutineRecord(tick_id=3, agent_id="kael", routine_kind="tend"),))
    assert tampered_agent.deterministic_digest() != with_routine.deterministic_digest()
    assert tampered_kind.deterministic_digest() != with_routine.deterministic_digest()
    assert tampered_agent.deterministic_digest() != tampered_kind.deterministic_digest()


def test_graph_shape_query_registered_and_read_only() -> None:
    assert "graph_shape" in READ_QUERIES
    query = read_query("graph_shape")
    assert "OPTIONAL MATCH" in query
    assert ":KNOWS" in query
    assert "r.valid_to_tick IS NULL" in query
    assert "count(r) AS edges" in query
    for write_keyword in ("MERGE", "CREATE", "SET ", "DELETE", "DETACH"):
        assert write_keyword not in query
