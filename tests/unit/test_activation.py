"""Selective activation skeleton."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from socius_engine.domain import CognitiveState, ObservationEvent
from socius_engine.orchestrator import ActivationScheduler


def _event(targets, actor=None):
    return ObservationEvent(
        event_id=uuid4(),
        session_id="s",
        tick_id=0,
        occurred_at=datetime.now(),
        kind="AGENT_SPEECH",
        source="adapter",
        actor_id=actor,
        target_ids=tuple(targets),
    )


def test_events_make_agents_active():
    scheduler = ActivationScheduler(default_state=CognitiveState.ROUTINE)
    plan = scheduler.activate(["kael", "barris", "marta"], None, [_event(["marta"])], 0)
    assert plan.state["marta"] is CognitiveState.ACTIVE
    assert plan.state["kael"] is CognitiveState.ROUTINE
    assert plan.active == ("marta",)


def test_default_state_applies_to_unknown_agents():
    scheduler = ActivationScheduler(default_state=CognitiveState.ACTIVE)
    plan = scheduler.activate(["kael", "barris"], None, [], 0)
    assert set(plan.active) == {"kael", "barris"}
    assert plan.deferred == ()


def test_deferred_are_kept_out_of_turn_order():
    scheduler = ActivationScheduler(default_state=CognitiveState.ASLEEP)
    plan = scheduler.activate(["kael", "barris"], None, [], 0)
    assert plan.active == ()
    assert plan.deferred == ("barris", "kael")  # sorted
