"""D75-T1: per-tick active budget (default 8), deterministic cap and deferred routine records.

Pure unit tests (no Neo4j): scheduler/settings validation, the capped active set and its
deterministic priority order, the deferred `RoutineRecord`s through `TickEngine` with a minimal
signal repo fake, and the `socius bench` activation-ablation over-budget semantics.
"""

from __future__ import annotations

import inspect
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

import socius_engine.api.engine as api_engine
import socius_engine.cli.commands.bench as bench_command
import socius_engine.cli.commands.run as run_command
from socius_engine.config import Settings
from socius_engine.domain import (
    CognitiveState,
    RoutineRecord,
    TickReport,
    routine_kind_for,
)
from socius_engine.orchestrator import ActivationScheduler, EventQueue, TickEngine
from socius_engine.orchestrator.activation import AgentSignals
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

AGENTS_20 = tuple(f"agent-{index:02d}" for index in range(20))


def _routine_states(agents: Sequence[str]) -> dict[str, CognitiveState]:
    return {agent: CognitiveState.ROUTINE for agent in agents}


def _starving(agents: Sequence[str]) -> dict[str, AgentSignals]:
    # tick 50, last_think_tick 0 -> every agent is past its anti-starvation deadline.
    return {agent: AgentSignals(last_think_tick=0) for agent in agents}


# -- defaults + validation ----------------------------------------------------


def test_cognitive_budget_default_is_8_in_settings_and_scheduler() -> None:
    assert Settings.model_fields["cognitive_budget"].default == 8
    assert ActivationScheduler().cognitive_budget == 8


def test_settings_rejects_non_positive_cognitive_budget() -> None:
    with pytest.raises(ValidationError):
        Settings(cognitive_budget=0)
    with pytest.raises(ValidationError):
        Settings(cognitive_budget=-1)


@pytest.mark.parametrize("value", [0, -3, True, False, 8.0, "8", None])
def test_scheduler_rejects_invalid_cognitive_budget(value: Any) -> None:
    with pytest.raises(ValueError, match="cognitive_budget"):
        ActivationScheduler(cognitive_budget=value)


# -- cap behaviour on 20 agents -----------------------------------------------


def test_default_budget_caps_20_starving_agents_to_8_active_and_12_deferred() -> None:
    plan = ActivationScheduler().activate(
        AGENTS_20, _routine_states(AGENTS_20), [], 50, signals=_starving(AGENTS_20)
    )

    assert plan.active == AGENTS_20[:8]
    assert plan.deferred == AGENTS_20[8:]
    assert len(plan.active) == 8
    assert len(plan.deferred) == 12
    assert plan.stats["active"] == 8
    assert plan.stats["deferred"] == 12
    assert plan.stats["total"] == 20
    # deterministic partition of all agents: active + deferred == all, disjoint.
    assert set(plan.active).isdisjoint(plan.deferred)
    assert set(plan.active) | set(plan.deferred) == set(AGENTS_20)

    for agent in plan.active:
        assert "anti_starvation50" in plan.reasons[agent]
        assert not plan.reasons[agent].startswith("budget_capped")
        assert plan.state[agent] is CognitiveState.ACTIVE
    for agent in plan.deferred:
        assert plan.reasons[agent] == "budget_capped(silence50+anti_starvation50)"
        assert plan.state[agent] is CognitiveState.ASLEEP


def test_capped_plan_is_input_order_independent_and_repeatable() -> None:
    scheduler = ActivationScheduler()
    signals = _starving(AGENTS_20)
    first = scheduler.activate(AGENTS_20, _routine_states(AGENTS_20), [], 50, signals=signals)
    again = scheduler.activate(AGENTS_20, _routine_states(AGENTS_20), [], 50, signals=signals)
    reversed_plan = scheduler.activate(
        tuple(reversed(AGENTS_20)), _routine_states(AGENTS_20), [], 50, signals=signals
    )

    assert first == again  # identical plan on re-run
    assert first.active == reversed_plan.active
    assert first.deferred == reversed_plan.deferred
    assert first.reasons == reversed_plan.reasons
    assert list(first.reasons) == list(reversed_plan.reasons)


# -- priority under the cap ---------------------------------------------------


def test_higher_score_wins_under_the_cap() -> None:
    scheduler = ActivationScheduler(cognitive_budget=1)
    agents = ("a1", "a2")
    plan = scheduler.activate(
        agents,
        _routine_states(agents),
        [],
        50,
        signals={
            "a1": AgentSignals(last_think_tick=0),
            "a2": AgentSignals(last_think_tick=0, task_due_in=0),
        },
    )

    assert plan.active == ("a2",)
    assert plan.deferred == ("a1",)
    assert "task_due0" in plan.reasons["a2"]
    assert plan.reasons["a1"] == "budget_capped(silence50+anti_starvation50)"


def test_forced_first_and_event_priority_order_preserved_under_the_cap() -> None:
    scheduler = ActivationScheduler(cognitive_budget=1)

    # A forced (anti-starvation) agent sorts ahead of a higher-scoring non-forced event agent.
    forced_plan = scheduler.activate(
        ["event-agent", "starving-agent"],
        _routine_states(["event-agent", "starving-agent"]),
        [],
        50,
        signals={
            "event-agent": AgentSignals(last_think_tick=50, event_priority=0),
            "starving-agent": AgentSignals(last_think_tick=0),
        },
    )
    assert forced_plan.active == ("starving-agent",)
    assert "anti_starvation50" in forced_plan.reasons["starving-agent"]
    assert forced_plan.reasons["event-agent"] == "budget_capped(event0)"

    # Among non-forced eligible agents, the higher score (event 2.0 > mood 1.0) takes the slot.
    scored_plan = scheduler.activate(
        ["mood-agent", "event-agent"],
        _routine_states(["mood-agent", "event-agent"]),
        [],
        50,
        signals={
            "mood-agent": AgentSignals(last_think_tick=50, mood_delta=1.0),
            "event-agent": AgentSignals(last_think_tick=50, event_priority=0),
        },
    )
    assert scored_plan.active == ("event-agent",)
    assert scored_plan.reasons["event-agent"] == "event0"
    assert scored_plan.reasons["mood-agent"] == "budget_capped(mood)"


# -- deferred agents emit routine records through TickEngine ------------------


class _StarvingSignalsRepo:
    """Minimal activation-signal repository fake (no Neo4j); every agent is starving at tick 50."""

    def __init__(self, agents: Sequence[str]) -> None:
        self._agents = tuple(agents)

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": agent,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
                "social": 0.5,
                "purpose": 0.5,
            }
            for agent in self._agents
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


async def _run_paced_tick(tmp_path: Path, name: str) -> TickReport:
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / f"{name}.jsonl"),
        session_seed=42,
        agents=list(AGENTS_20),
        session_id="d75",
        enable_planner=False,
        repository=_StarvingSignalsRepo(AGENTS_20),
    )
    try:
        return await engine.run_tick(50)
    finally:
        engine.trace.close()


async def test_tick_engine_emits_routine_records_for_the_12_budget_deferred_agents(
    tmp_path: Path,
) -> None:
    report = await _run_paced_tick(tmp_path, "first")

    active_ids = {agent.agent_id for agent in report.agents}
    routine_ids = [record.agent_id for record in report.routine]
    expected_routine = tuple(
        RoutineRecord(
            tick_id=50,
            agent_id=agent,
            routine_kind=routine_kind_for(42, 50, agent),
        )
        for agent in sorted(AGENTS_20[8:])
    )

    assert report.cognitive_active == 8
    assert len(active_ids) == 8
    assert report.deferred_turns == 12
    assert routine_ids == sorted(routine_ids)
    assert routine_ids == list(AGENTS_20[8:])
    assert report.routine == expected_routine
    assert active_ids.isdisjoint(routine_ids)
    assert active_ids | set(routine_ids) == set(AGENTS_20)


async def test_second_identical_engine_run_produces_identical_routine_records(
    tmp_path: Path,
) -> None:
    first = await _run_paced_tick(tmp_path, "run-a")
    second = await _run_paced_tick(tmp_path, "run-b")

    assert len(first.routine) == 12
    assert first.routine == second.routine
    assert first.deterministic_digest() == second.deterministic_digest()


# -- wiring + bench activation ablation ---------------------------------------


def test_settings_cognitive_budget_is_passed_into_the_scheduler_at_every_entrypoint() -> None:
    assert (
        "ActivationScheduler(cognitive_budget=resolved_settings.cognitive_budget)"
        in inspect.getsource(api_engine)
    )
    assert "ActivationScheduler(cognitive_budget=settings.cognitive_budget)" in inspect.getsource(
        run_command
    )
    bench_source = inspect.getsource(bench_command)
    assert "ActivationScheduler(cognitive_budget=settings.cognitive_budget)" in bench_source
    # The bench `activation` ablation stays deliberately over budget (an off-switch).
    assert "engine.scheduler.threshold = -1e9" in bench_source
    assert "engine.scheduler.cognitive_budget = 10_000" in bench_source


def test_bench_activation_ablation_over_budget_activates_all_20_while_default_caps_at_8() -> None:
    quiet = {agent: AgentSignals(last_think_tick=50) for agent in AGENTS_20}
    default_plan = ActivationScheduler().activate(
        AGENTS_20, _routine_states(AGENTS_20), [], 50, signals=_starving(AGENTS_20)
    )
    assert len(default_plan.active) == 8

    # Lowering the threshold alone still hits the default cap.
    threshold_only = ActivationScheduler()
    threshold_only.threshold = -1e9
    capped = threshold_only.activate(AGENTS_20, _routine_states(AGENTS_20), [], 50, signals=quiet)
    assert len(capped.active) == 8

    # The ablation raises the budget to 10_000 -> all 20 agents active, none deferred.
    ablation = ActivationScheduler(cognitive_budget=10_000)
    ablation.threshold = -1e9
    plan = ablation.activate(AGENTS_20, _routine_states(AGENTS_20), [], 50, signals=quiet)
    assert plan.active == AGENTS_20
    assert plan.deferred == ()
    assert plan.stats["active"] == 20
