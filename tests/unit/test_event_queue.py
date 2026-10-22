"""EventQueue: dedup, deterministic ordering, freeze, late-event roll."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from socius_engine.domain import ObservationEvent
from socius_engine.orchestrator import EventQueue


def _event(tick, priority=1, **kw) -> ObservationEvent:
    return ObservationEvent(
        event_id=uuid4(),
        session_id="s",
        tick_id=tick,
        occurred_at=datetime.now(),
        kind="SYSTEM",
        source="adapter",
        priority=priority,
        **kw,
    )


async def test_duplicate_dropped():
    q = EventQueue()
    e = _event(0)
    assert q.ingest(e) is True
    assert q.ingest(e) is False
    assert await q.freeze(0) == [e]


async def test_ordering_by_tick_priority_seq():
    q = EventQueue()
    a = _event(0, priority=2)
    b = _event(0, priority=0)  # CRITICAL first
    c = _event(1, priority=1)
    q.ingest(a)
    q.ingest(b)
    q.ingest(c)
    frozen = await q.freeze(1)
    assert [e.priority for e in frozen] == [0, 2, 1]  # tick 0 (CRITICAL, then AMBIENT), then tick 1
    assert [e.tick_id for e in frozen] == [0, 0, 1]


async def test_freeze_removes_due_events():
    q = EventQueue()
    q.ingest(_event(0))
    q.ingest(_event(1))
    q.ingest(_event(2))
    assert len(await q.freeze(0)) == 1
    assert q.depth == 2


async def test_late_event_rolls_forward():
    q = EventQueue()
    await q.freeze(0)  # freeze tick 0
    late = _event(0)
    q.ingest(late)  # arrives late → rolls to tick 1
    frozen = await q.freeze(1)
    assert [e.tick_id for e in frozen] == [1]
