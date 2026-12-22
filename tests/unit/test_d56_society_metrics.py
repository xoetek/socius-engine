"""D56-T2 acceptance tests: additive ``society`` metrics block (pure, no Neo4j)."""

from __future__ import annotations

import statistics
import sys
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.metrics import (
    _percentile,
    answerhood_from_reports,
    degeneracy_from_reports,
    evaluation_from_reports,
    metrics_from_reports,
    outcome_from_reports,
    society_from_reports,
    trust_graph_shape,
)

from socius_engine.domain import (
    ROUTINE_KINDS,
    AgentTurnReport,
    CompleteTask,
    DispatchCommand,
    RoutineRecord,
    SpeakTo,
    TickReport,
)
from socius_engine.domain.day_clock import TICKS_PER_DAY

TRUST_GRAPH_DEFINITION = (
    "directed active KNOWS edges between agents; "
    "mean_degree=edges/nodes; density=edges/(nodes*(nodes-1))"
)
TRUST_GRAPH_NOTE = (
    "trust-graph shape requires a graph snapshot; the harness computes it from the KNOWS graph "
    "and injects it via trust_graph"
)
SOCIAL_THREAD_KEYS = ["thread_count", "longest_thread_ticks", "threads_with_both_speakers"]


def _command(action: Any, *, agent: str, tick: int) -> DispatchCommand:
    return DispatchCommand(
        command_id=f"00000000-0000-4000-8000-{tick:012d}",
        tick_id=tick,
        session_id="s",
        agent_id=agent,
        decision_id=f"00000000-0000-4000-9000-{tick:012d}",
        action=action,
        commit_tx_id=f"t{tick}",
        graph_version=tick,
        issued_at=datetime(2026, 1, 1, tzinfo=UTC),
        idempotency_key="0" * 64,
    )


def _speak(tick: int, agent: str, target: str, dialogue: str) -> DispatchCommand:
    return _command(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id=f"a:{target}",
            dialogue=dialogue,
            rationale="mówię",
        ),
        agent=agent,
        tick=tick,
    )


def _complete(tick: int, agent: str, task: str) -> DispatchCommand:
    return _command(
        CompleteTask(type="COMPLETE_TASK", task_id=task, outcome="SUCCESS", rationale="kończę"),
        agent=agent,
        tick=tick,
    )


def _tick(
    tick: int,
    *,
    commands: tuple[DispatchCommand, ...] = (),
    agents: tuple[AgentTurnReport, ...] = (),
    routine: tuple[RoutineRecord, ...] = (),
    cognitive_active: int = 0,
    deferred_turns: int = 0,
    activation_ratio: float = 0.0,
) -> TickReport:
    return TickReport(
        session_id="d56",
        tick_id=tick,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick,
        agents=agents,
        commands=commands,
        routine=routine,
        cognitive_active=cognitive_active,
        deferred_turns=deferred_turns,
        activation_ratio=activation_ratio,
        tick_duration_ms=tick + 1,
        trace_id=f"d56:{tick}",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _effects() -> dict[str, Any]:
    return {
        "intended_task": "t1",
        "intended_fact": "f1",
        "tasks": {"t1": "in_progress", "t2": "in_progress"},
        "facts": {"f1": "active"},
        "items": {},
    }


def _society_reports() -> list[TickReport]:
    """40 synthetic ticks: 41 non-ROUTINE turns, 3 utterances, 2 closures, 70 routine records."""
    reports: list[TickReport] = []
    for tick in range(40):
        if tick == 0:
            agents = (
                AgentTurnReport(agent_id="kael", action_type="SPEAK_TO"),
                AgentTurnReport(agent_id="barris", action_type="WAIT"),
                AgentTurnReport(agent_id="marta", action_type="ROUTINE"),
            )
        elif tick == 10:
            agents = (AgentTurnReport(agent_id="kael", action_type="COMPLETE_TASK"),)
        elif tick == 20:
            agents = (AgentTurnReport(agent_id="barris", action_type="COMPLETE_TASK"),)
        else:
            agents = (AgentTurnReport(agent_id="kael", action_type="WAIT"),)

        commands: tuple[DispatchCommand, ...] = ()
        if tick == 0:
            commands = (_speak(0, "kael", "barris", "Dzień dobry, Barris."),)
        elif tick == 1:
            commands = (_speak(1, "barris", "kael", "Dzień dobry, Kaelu."),)
        elif tick == 2:
            commands = (_speak(2, "kael", "barris", "Jak się masz?"),)
        elif tick == 10:
            commands = (_complete(10, "kael", "t1"),)
        elif tick == 20:
            commands = (_complete(20, "barris", "t2"),)

        if tick < 10:
            routine = (
                RoutineRecord(
                    tick_id=tick,
                    agent_id="deferred-1",
                    routine_kind=ROUTINE_KINDS[tick % len(ROUTINE_KINDS)],
                ),
            )
            cognitive_active = 1
            deferred_turns = 1
            activation_ratio = 0.5
        else:
            routine = (
                RoutineRecord(tick_id=tick, agent_id="deferred-1", routine_kind="rest"),
                RoutineRecord(tick_id=tick, agent_id="deferred-2", routine_kind="tend"),
            )
            cognitive_active = 3
            deferred_turns = 2
            activation_ratio = 0.25

        reports.append(
            _tick(
                tick,
                commands=commands,
                agents=agents,
                routine=routine,
                cognitive_active=cognitive_active,
                deferred_turns=deferred_turns,
                activation_ratio=activation_ratio,
            )
        )
    return reports


def _dict_keys(node: Any) -> set[str]:
    """Every mapping key reachable inside a JSON-like structure (for duplicate-key checks)."""
    if isinstance(node, Mapping):
        keys = {str(key) for key in node}
        for value in node.values():
            keys |= _dict_keys(value)
        return keys
    if isinstance(node, (list, tuple)):
        keys: set[str] = set()
        for value in node:
            keys |= _dict_keys(value)
        return keys
    return set()


def test_trust_graph_shape_values_and_validation() -> None:
    shape = trust_graph_shape(nodes=5, edges=4, relationship_deltas=2)
    assert shape == {
        "available": True,
        "source": "graph snapshot",
        "nodes": 5,
        "edges": 4,
        "mean_degree": 0.8,
        "density": 0.2,
        "relationship_deltas": 2,
        "definition": TRUST_GRAPH_DEFINITION,
    }
    assert trust_graph_shape(nodes=5, edges=4, relationship_deltas=2) == shape
    assert trust_graph_shape(nodes=5, edges=4, relationship_deltas=2, source="snap")["source"] == (
        "snap"
    )
    assert trust_graph_shape(nodes=0, edges=0)["mean_degree"] == 0.0
    assert trust_graph_shape(nodes=0, edges=0)["density"] == 0.0
    assert trust_graph_shape(nodes=1, edges=0)["density"] == 0.0

    with pytest.raises(ValueError):
        trust_graph_shape(nodes=-1, edges=0)
    with pytest.raises(ValueError):
        trust_graph_shape(nodes=1, edges=-1)
    with pytest.raises(ValueError):
        trust_graph_shape(nodes=1, edges=0, relationship_deltas=-1)


def test_society_block_values_on_synthetic_reports() -> None:
    reports = _society_reports()
    effects = _effects()
    metrics = metrics_from_reports(reports, effects=effects)
    society = metrics["society"]

    for key in (
        "turns_per_tick",
        "task_throughput_per_world_day",
        "task_throughput_detail",
        "trust_graph",
        "speech",
        "activation_routine",
        "social_threads",
    ):
        assert key in society

    # 41 non-ROUTINE turns over 40 ticks (the ROUTINE row on tick 0 is excluded).
    assert society["turns_per_tick"] == 1.025

    # 2 verified closures over 40 ticks = 2 world days -> 1.0 closure per world-day.
    assert TICKS_PER_DAY == 20
    assert society["task_throughput_per_world_day"] == 1.0
    assert society["task_throughput_detail"] == {
        "completed_tasks": 2,
        "completed_tasks_source": "verified_task_closures",
        "world_days": 2.0,
        "ticks_per_world_day": TICKS_PER_DAY,
    }

    # Speech reuses degeneracy.by_speaker, never a competing definition.
    degeneracy = metrics["degeneracy"]
    expected_by_speaker = {
        speaker: int(stats["utterances"] or 0)
        for speaker, stats in sorted(degeneracy["by_speaker"].items())
    }
    assert expected_by_speaker == {"barris": 1, "kael": 2}
    assert society["speech"] == {
        "utterances": 3,
        "by_speaker": expected_by_speaker,
        "distinct_speakers": 2,
        "source": "degeneracy.by_speaker",
    }
    assert society["speech"]["utterances"] == degeneracy["utterances"]

    # Activation / off-stage routine: 10 ticks at 0.5 activation + 30 ticks at 0.25.
    activation = society["activation_routine"]
    assert activation["mean_activation_ratio"] == 0.3125
    assert activation["routine_per_tick"] == [1] * 10 + [2] * 30
    assert activation["routine_records_total"] == 70
    # Per-tick shares: 1/(1+1)=0.5 for 10 ticks, 2/(3+2)=0.4 for 30 ticks -> mean 0.425.
    assert activation["routine_agent_share_per_tick"] == 0.425
    assert activation["routine_kinds"] == {"drift": 2, "keep": 3, "rest": 33, "tend": 32}
    assert list(activation["routine_kinds"]) == sorted(ROUTINE_KINDS)

    # Without an injected graph snapshot the trust-graph block is honestly unavailable.
    assert society["trust_graph"] == {
        "available": False,
        "source": "unavailable_from_reports_alone",
        "nodes": 0,
        "edges": 0,
        "mean_degree": 0.0,
        "density": 0.0,
        "relationship_deltas": 0,
        "definition": TRUST_GRAPH_DEFINITION,
        "note": TRUST_GRAPH_NOTE,
    }

    # Social threads are a pointer only; the D50 evaluation values stay where they were.
    assert society["social_threads"] == {
        "reused_from": "evaluation",
        "keys": SOCIAL_THREAD_KEYS,
    }
    assert metrics["evaluation"]["thread_count"] == 1
    assert metrics["evaluation"]["longest_thread_ticks"] == 3
    assert metrics["evaluation"]["threads_with_both_speakers"] == 1


def test_society_reuses_supplied_degeneracy_and_stays_deterministic() -> None:
    reports = _society_reports()
    custom = {"utterances": 7, "by_speaker": {"kael": {"utterances": 7}}}
    first = society_from_reports(reports, degeneracy=custom)
    second = society_from_reports(reports, degeneracy=custom)
    assert first == second
    assert first["speech"] == {
        "utterances": 7,
        "by_speaker": {"kael": 7},
        "distinct_speakers": 1,
        "source": "degeneracy.by_speaker",
    }


def test_society_from_reports_accepts_evaluation_mapping_for_throughput() -> None:
    reports = _society_reports()

    society = society_from_reports(reports, evaluation={"turns": 80, "verified_task_closures": 4})
    assert society["turns_per_tick"] == 2.0
    assert society["task_throughput_per_world_day"] == 2.0
    assert society["task_throughput_detail"] == {
        "completed_tasks": 4,
        "completed_tasks_source": "verified_task_closures",
        "world_days": 2.0,
        "ticks_per_world_day": TICKS_PER_DAY,
    }
    # No degeneracy supplied -> falls back to degeneracy_from_reports.
    assert society["speech"]["utterances"] == 3
    assert society["speech"]["by_speaker"] == {"barris": 1, "kael": 2}

    no_effects = society_from_reports(
        reports, evaluation={"turns": 41, "verified_task_closures": None}
    )
    assert no_effects["task_throughput_per_world_day"] == 0.0
    assert no_effects["task_throughput_detail"] == {
        "completed_tasks": 0,
        "completed_tasks_source": "unavailable_without_effects_descriptor",
        "world_days": 2.0,
        "ticks_per_world_day": TICKS_PER_DAY,
    }


def test_trust_graph_injected_via_metrics_from_reports_appears_in_society() -> None:
    reports = _society_reports()
    effects = _effects()
    shape = trust_graph_shape(nodes=5, edges=4, relationship_deltas=2)
    metrics = metrics_from_reports(reports, effects=effects, trust_graph=shape)
    assert metrics["society"]["trust_graph"] == shape
    assert metrics["society"]["trust_graph"]["mean_degree"] == 0.8
    assert metrics["society"]["trust_graph"]["density"] == 0.2
    assert metrics["society"]["trust_graph"]["relationship_deltas"] == 2

    # A partial mapping is normalised onto the canonical shape (mean_degree/density recomputed).
    partial = metrics_from_reports(
        reports,
        effects=effects,
        trust_graph={"nodes": 5, "edges": 4, "relationship_deltas": 2, "source": "graph snapshot"},
    )
    assert partial["society"]["trust_graph"] == shape

    # Omitted trust_graph -> honest unavailable block.
    omitted = metrics_from_reports(reports, effects=effects)
    assert omitted["society"]["trust_graph"]["available"] is False
    assert omitted["society"]["trust_graph"]["source"] == "unavailable_from_reports_alone"


def test_society_empty_reports_yield_zero_and_empty_blocks() -> None:
    metrics = metrics_from_reports([])
    society = metrics["society"]

    assert society["turns_per_tick"] == 0.0
    assert society["task_throughput_per_world_day"] == 0.0
    assert society["task_throughput_detail"] == {
        "completed_tasks": 0,
        "completed_tasks_source": "unavailable_without_effects_descriptor",
        "world_days": 0.0,
        "ticks_per_world_day": TICKS_PER_DAY,
    }
    assert society["trust_graph"] == {
        "available": False,
        "source": "unavailable_from_reports_alone",
        "nodes": 0,
        "edges": 0,
        "mean_degree": 0.0,
        "density": 0.0,
        "relationship_deltas": 0,
        "definition": TRUST_GRAPH_DEFINITION,
        "note": TRUST_GRAPH_NOTE,
    }
    assert society["speech"] == {
        "utterances": 0,
        "by_speaker": {},
        "distinct_speakers": 0,
        "source": "degeneracy.by_speaker",
    }
    assert society["activation_routine"] == {
        "mean_activation_ratio": 0.0,
        "routine_per_tick": [],
        "routine_records_total": 0,
        "routine_agent_share_per_tick": 0.0,
        "routine_kinds": {},
    }
    assert society["social_threads"] == {
        "reused_from": "evaluation",
        "keys": SOCIAL_THREAD_KEYS,
    }
    assert society_from_reports([]) == society

    # Existing empty-report safety (D55) is unchanged.
    assert metrics["turns"] == 0
    assert metrics["degraded_rate"] == 0.0
    assert metrics["tick_duration_ms_p50"] == 0
    assert metrics["tick_duration_ms_p95"] == 0
    assert metrics["tick_duration_ms_mean"] == 0
    assert metrics["tick_duration_ms_max"] == 0


def test_society_is_additive_and_preserves_d50_d55_metrics() -> None:
    reports = _society_reports()
    effects = _effects()
    metrics = metrics_from_reports(reports, effects=effects)
    society = metrics["society"]

    # Existing D50/D55 keys are present and keep their pinned values.
    for key in (
        "turns",
        "turn_count",
        "degraded",
        "degraded_rate",
        "conflict_retry",
        "attempts",
        "repairs",
        "schema_repairs",
        "actions",
        "completed_tasks",
        "claims_completed_tasks",
        "answerhood",
        "outcome",
        "degeneracy",
        "evaluation",
        "repair_outcomes",
        "ttft_p50_ms",
        "ttft_p95_ms",
        "tick_duration_ms_p50",
        "tick_duration_ms_p95",
        "tick_duration_ms_mean",
        "tick_duration_ms_max",
        "external_events",
        "adapter_failures",
    ):
        assert key in metrics

    assert metrics["turns"] == 41
    assert metrics["turn_count"] == 41
    assert metrics["degraded"] == 0
    assert metrics["degraded_rate"] == 0.0
    assert metrics["actions"] == {"COMPLETE_TASK": 2, "SPEAK_TO": 1, "WAIT": 38}
    assert metrics["completed_tasks"] == 2
    assert metrics["claims_completed_tasks"] == 2

    durations = list(range(1, 41))
    assert metrics["tick_duration_ms_p50"] == _percentile(durations, 0.50)
    assert metrics["tick_duration_ms_p95"] == _percentile(durations, 0.95)
    assert metrics["tick_duration_ms_mean"] == round(statistics.fmean(durations), 1)
    assert metrics["tick_duration_ms_max"] == max(durations)

    # Direct recomputation of the pre-D56 blocks still matches byte for byte.
    degeneracy = degeneracy_from_reports(reports)
    outcome = outcome_from_reports(reports, effects=effects)
    assert metrics["degeneracy"] == degeneracy
    assert metrics["outcome"] == outcome
    assert metrics["answerhood"] == answerhood_from_reports(reports)
    assert metrics["evaluation"] == evaluation_from_reports(
        reports, effects=effects, outcome=outcome, degeneracy=degeneracy
    )
    assert metrics["evaluation"]["thread_count"] == 1
    assert metrics["evaluation"]["longest_thread_ticks"] == 3
    assert metrics["evaluation"]["threads_with_both_speakers"] == 1

    # The society block carries no duplicated social-thread value under a second name.
    assert society["social_threads"]["reused_from"] == "evaluation"
    assert society["social_threads"]["keys"] == SOCIAL_THREAD_KEYS
    assert _dict_keys(society).isdisjoint(
        {"thread_count", "longest_thread_ticks", "threads_with_both_speakers"}
    )
    for key in ("thread_count", "longest_thread_ticks", "threads_with_both_speakers"):
        assert key not in society
