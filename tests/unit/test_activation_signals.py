"""M6-T1: signal scoring, anti-starvation, determinism, budget cap."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from socius_engine.domain import CognitiveState, ObservationEvent
from socius_engine.orchestrator import ActivationScheduler
from socius_engine.orchestrator.activation import (
    DEFAULT_THRESHOLD,
    NEED_WEIGHT,
    SIGNAL_WEIGHTS,
    AgentSignals,
)


def _event(targets=(), actor=None):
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


def _all_routine(agents):
    return {a: CognitiveState.ROUTINE for a in agents}


def test_event_signal_activates():
    s = ActivationScheduler()
    plan = s.activate(
        ["a1", "a2"],
        _all_routine(["a1", "a2"]),
        [_event(["a1"])],
        5,
        signals={"a1": AgentSignals(last_think_tick=5), "a2": AgentSignals(last_think_tick=5)},
    )
    assert plan.active == ("a1",)
    assert "event" in plan.reasons["a1"]


def test_task_due_signal_activates():
    s = ActivationScheduler()
    plan = s.activate(
        ["a1", "a2"],
        _all_routine(["a1", "a2"]),
        [],
        5,
        signals={
            "a1": AgentSignals(last_think_tick=5, task_due_in=1),
            "a2": AgentSignals(last_think_tick=5),
        },
    )
    assert plan.active == ("a1",)
    assert "task_due" in plan.reasons["a1"]


def test_mood_and_proximity_signals():
    """Mood (1.0) and proximity (0.25) cross the threshold together; either alone stays below."""
    s = ActivationScheduler(threshold=1.0)
    plan = s.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        5,
        signals={"a1": AgentSignals(last_think_tick=5, mood_delta=1.0, co_located=4)},
    )
    assert plan.active == ("a1",)
    assert "mood" in plan.reasons["a1"] and "proximity" in plan.reasons["a1"]

    mood_only = s.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        5,
        signals={"a1": AgentSignals(last_think_tick=5, mood_delta=1.0)},
    )
    proximity_only = s.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        5,
        signals={"a1": AgentSignals(last_think_tick=5, co_located=4)},
    )
    assert mood_only.active == ("a1",)  # mood alone reaches the threshold
    assert proximity_only.active == ()  # proximity alone never wakes an agent


def test_no_signal_stays_deferred():
    s = ActivationScheduler()
    plan = s.activate(
        ["a1"], _all_routine(["a1"]), [], 5, signals={"a1": AgentSignals(last_think_tick=5)}
    )
    assert plan.active == ()
    assert plan.reasons["a1"] == "idle"


def test_anti_starvation_forces_activation():
    s = ActivationScheduler(max_silence_ticks=10)
    plan = s.activate(
        ["a1"], _all_routine(["a1"]), [], 50, signals={"a1": AgentSignals(last_think_tick=0)}
    )
    assert plan.active == ("a1",)
    assert "anti_starvation" in plan.reasons["a1"]


def test_asleep_agent_wakes_on_deadline():
    s = ActivationScheduler(max_silence_ticks=10)
    states = {"a1": CognitiveState.ASLEEP}
    awake = s.activate(["a1"], states, [], 30, signals={"a1": AgentSignals(last_think_tick=0)})
    asleep = s.activate(["a1"], states, [], 5, signals={"a1": AgentSignals(last_think_tick=0)})
    assert awake.active == ("a1",)
    assert asleep.active == ()


def test_determinism_same_input_same_set():
    s = ActivationScheduler()
    agents = [f"a{i}" for i in range(10)]
    sig = {a: AgentSignals(last_think_tick=0) for a in agents}
    p1 = s.activate(agents, _all_routine(agents), [], 20, signals=sig)
    p2 = s.activate(list(reversed(agents)), _all_routine(agents), [], 20, signals=sig)
    assert p1.active == p2.active
    assert list(p1.reasons) == list(p2.reasons)


def test_budget_caps_active_set():
    s = ActivationScheduler(cognitive_budget=3)
    agents = [f"a{i}" for i in range(10)]
    sig = {a: AgentSignals(last_think_tick=0) for a in agents}  # all starving
    plan = s.activate(agents, _all_routine(agents), [], 50, signals=sig)
    assert len(plan.active) == 3
    assert len(plan.deferred) == 7
    assert any(r.startswith("budget_capped") for k, r in plan.reasons.items() if k in plan.deferred)


def test_higher_score_wins_under_budget():
    s = ActivationScheduler(cognitive_budget=1)
    agents = ["a1", "a2"]
    sig = {
        "a1": AgentSignals(last_think_tick=0),  # starving
        "a2": AgentSignals(last_think_tick=0, task_due_in=0),  # starving + due
    }
    plan = s.activate(agents, _all_routine(agents), [], 50, signals=sig)
    assert plan.active == ("a2",)


def test_ratio_reported():
    s = ActivationScheduler()
    agents = [f"a{i}" for i in range(4)]
    sig = {a: AgentSignals(last_think_tick=0) for a in agents}
    plan = s.activate(agents, _all_routine(agents), [], 50, signals=sig)
    assert plan.stats["total"] == 4
    assert plan.stats["ratio_ppm"] == 1_000_000


# -- D45-T4: needs drive activation -------------------------------------------


def test_existing_signal_weights_and_threshold_unchanged():
    assert DEFAULT_THRESHOLD == 1.0
    assert NEED_WEIGHT == 1.0
    assert SIGNAL_WEIGHTS == {
        "event": 2.0,
        "task_due": 1.5,
        "mood_delta": 1.0,
        "proximity": 0.25,
        "recency": 0.5,
    }


def test_satisfied_needs_contribute_zero_and_no_needs_reason():
    s = ActivationScheduler()
    for social, purpose in ((0.3, 0.3), (0.5, 0.5), (0.9, 0.8)):
        plan = s.activate(
            ["a1"],
            _all_routine(["a1"]),
            [],
            5,
            signals={"a1": AgentSignals(last_think_tick=5, social=social, purpose=purpose)},
        )
        assert plan.active == ()
        assert plan.reasons["a1"] == "idle"
        assert "needs" not in plan.reasons["a1"]


def test_fully_deprived_social_wakes_agent_alone_with_needs_reason():
    s = ActivationScheduler()
    plan = s.activate(
        ["a1", "a2"],
        _all_routine(["a1", "a2"]),
        [],
        5,
        signals={
            "a1": AgentSignals(last_think_tick=5, social=0.0, purpose=0.5),
            "a2": AgentSignals(last_think_tick=5, social=0.5, purpose=0.5),
        },
    )
    assert plan.active == ("a1",)
    assert plan.reasons["a1"] == "needs"
    assert plan.reasons["a2"] == "idle"


def test_fully_deprived_purpose_wakes_agent_alone_with_needs_reason():
    s = ActivationScheduler()
    plan = s.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        5,
        signals={"a1": AgentSignals(last_think_tick=5, social=0.5, purpose=0.0)},
    )
    assert plan.active == ("a1",)
    assert plan.reasons["a1"] == "needs"


def test_partial_deficit_boundaries_and_needs_reason():
    # social=0.27 -> pressure 0.1: with threshold 0.2 it stays below but records "needs".
    s = ActivationScheduler()
    plan = s.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        5,
        signals={"a1": AgentSignals(last_think_tick=5, social=0.27, purpose=0.5)},
    )
    assert plan.active == ()
    assert plan.reasons["a1"] == "needs"

    # social=0.24 -> pressure 0.2 crosses a 0.2 threshold but not the default one.
    precise = ActivationScheduler(threshold=0.2)
    active = precise.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        5,
        signals={"a1": AgentSignals(last_think_tick=5, social=0.24, purpose=0.5)},
    )
    assert active.active == ("a1",)
    assert active.reasons["a1"] == "needs"

    below = precise.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        5,
        signals={"a1": AgentSignals(last_think_tick=5, social=0.27, purpose=0.5)},
    )
    assert below.active == ()
    assert below.reasons["a1"] == "needs"


def test_partial_need_combines_with_recency_to_cross_threshold():
    s = ActivationScheduler()
    # social=0.09 -> pressure 0.7; silence=8 -> recency 0.4; each is below 1.0, sum is 1.1.
    signals = {"a1": AgentSignals(last_think_tick=0, social=0.09, purpose=0.5)}
    plan = s.activate(["a1"], _all_routine(["a1"]), [], 8, signals=signals)
    assert plan.active == ("a1",)
    assert "needs" in plan.reasons["a1"]
    assert "silence8" in plan.reasons["a1"]

    need_only = s.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        8,
        signals={"a1": AgentSignals(last_think_tick=8, social=0.09, purpose=0.5)},
    )
    recency_only = s.activate(
        ["a1"],
        _all_routine(["a1"]),
        [],
        8,
        signals={"a1": AgentSignals(last_think_tick=0, social=0.5, purpose=0.5)},
    )
    assert need_only.active == () and need_only.reasons["a1"] == "needs"
    assert recency_only.active == () and recency_only.reasons["a1"] == "silence8"
