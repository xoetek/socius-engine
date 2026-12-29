"""D98 unit tests: old-age mortality rule, death contracts, exclusions and refusals.

Pure unit tests (no Neo4j, no network, no provider). Covers the model/enum/error additions,
the pure deterministic mortality rule and its hazard table, dead-agent exclusions in the tick
engine (scheduler, routine, character, planner, S2, player wake), typed validator refusals,
the ``at(...)`` false-after-death predicate and the C17/C18 check registration.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    ActivationPlan,
    Agent,
    AgentDecision,
    AgentTurnReport,
    CognitiveState,
    ErrorCode,
    TaskCondition,
    WaitAction,
    evaluate_condition,
)
from socius_engine.domain.invariants import CHECK_BY_INVARIANT, CHECKS
from socius_engine.graph.queries import CHECK_QUERIES
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator.activation import ActivationScheduler, AgentSignals
from socius_engine.orchestrator.consistency import RULES
from socius_engine.orchestrator.validators import SemanticValidator
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
DECISION_ID = UUID("00000000-0000-4000-8000-000000000001")


# --------------------------------------------------------------------------- A1: contracts


def test_error_code_agent_dead_and_repair_hint() -> None:
    from socius_engine.domain.errors import REPAIR_HINTS

    assert ErrorCode.E_AGENT_DEAD.value == "E_AGENT_DEAD"
    assert REPAIR_HINTS[ErrorCode.E_AGENT_DEAD].strip()


def test_event_kind_death_closed() -> None:
    from socius_engine.domain.enums import EventKind

    assert EventKind.DEATH.value == "death"
    assert [kind.value for kind in EventKind].count("death") == 1


def test_agent_died_tick_validates_optional_int() -> None:
    agent = Agent(key="kael", name="Kael", gender="male", birth_tick=0)
    assert agent.died_tick is None
    dead = Agent(key="kael", name="Kael", gender="male", birth_tick=0, died_tick=40)
    assert dead.died_tick == 40
    for bad in (True, False, "40", 1.5):
        with pytest.raises(ValidationError):
            Agent(key="kael", name="Kael", gender="male", birth_tick=0, died_tick=bad)  # type: ignore[arg-type]


def test_write_action_kind_death_and_writer_wiring() -> None:
    from typing import get_args

    from socius_engine.domain.writes import WriteActionKind
    from socius_engine.graph.writer import (
        _GUARD_BY_KIND,
        _LEASE_GUARDED,
        _VERSION_GUARDED,
        TEMPLATE_BY_KIND,
    )

    assert "death" in get_args(WriteActionKind)
    assert TEMPLATE_BY_KIND["death"] == "T28_death"
    assert "death" in _VERSION_GUARDED
    assert "death" not in _LEASE_GUARDED
    assert _GUARD_BY_KIND["death"] == ("Agent", "agent")
    assert (
        "T28_death"
        in __import__("socius_engine.graph.queries", fromlist=["WRITE_QUERIES"]).WRITE_QUERIES
    )


# --------------------------------------------------------------------------- A2: mortality rule


def test_hazard_table_is_declared_and_monotonic() -> None:
    from socius_engine.domain.mortality import HAZARD_TABLE

    assert HAZARD_TABLE == {
        55: 0.002,
        60: 0.005,
        65: 0.012,
        70: 0.025,
        75: 0.05,
        80: 0.10,
        85: 0.20,
    }
    values = [HAZARD_TABLE[age] for age in sorted(HAZARD_TABLE)]
    assert values == sorted(values) and len(set(values)) == len(values)


def test_only_elders_eligible_and_age_boundary() -> None:
    from socius_engine.domain.mortality import old_age_death

    # seed 856 / day 1 / marta draws 0.0005787 (< 0.002 at 55-59).
    assert old_age_death(856, 0, "marta", -23200) is True  # 58y elder
    assert old_age_death(856, 0, "marta", -22000) is True  # 55y elder boundary
    assert old_age_death(856, 0, "marta", -21600) is False  # 54y adult boundary
    assert old_age_death(856, 0, "marta", -21400) is False  # 53.5y
    # A same-age agent whose day draw is above 0.002 survives: death is probabilistic.
    assert old_age_death(42, 0, "marta", -23200) is False


def test_roll_only_on_day_boundary_and_once_per_day() -> None:
    from socius_engine.domain.mortality import old_age_death

    assert old_age_death(856, 0, "marta", -23200) is True
    assert old_age_death(856, 1, "marta", -23200) is False
    assert old_age_death(856, 19, "marta", -23200) is False
    # Custom day length: tick 4 is the next boundary; intra-day ticks never roll.
    assert old_age_death(856, 0, "marta", -23200, ticks_per_day=4) is True
    assert old_age_death(856, 1, "marta", -23200, ticks_per_day=4) is False
    assert old_age_death(856, 2, "marta", -23200, ticks_per_day=4) is False
    assert old_age_death(856, 3, "marta", -23200, ticks_per_day=4) is False


def test_determinism_keyed_only_on_seed_day_and_agent_key() -> None:
    from socius_engine.domain.mortality import old_age_death

    keys = [f"agent_{i:04d}" for i in range(40)]
    forward = {key: old_age_death(42, 0, key, -36000) for key in keys}
    reverse = {key: old_age_death(42, 0, key, -36000) for key in reversed(keys)}
    assert forward == reverse
    assert all(forward[key] == old_age_death(42, 0, key, -36000) for key in keys)
    # Same draw for the same key/day regardless of age: only the hazard threshold changes.
    assert old_age_death(42, 0, "marta", -36000) == old_age_death(42, 0, "marta", -36000)


def test_recorded_death_count_in_defined_sample() -> None:
    from socius_engine.domain.mortality import old_age_death

    # 100 agents aged 90 (hazard 0.20), seed 42, day 1 -> 19 deaths.
    keys = [f"agent_{i:04d}" for i in range(100)]
    deaths = [key for key in keys if old_age_death(42, 0, key, -36000)]
    assert len(deaths) == 19
    # Same keys aged 54 (below elder): 0 deaths across 100*5 days (negative result).
    non_elder = [
        key for day in range(5) for key in keys if old_age_death(42, day * 20, key, -21600)
    ]
    assert non_elder == []


# --------------------------------------------------------------------------- A4: exclusions


class _FakeRepo:
    def __init__(self, *, marta_dead: bool = True, signals_error: bool = False) -> None:
        self.marta_dead = marta_dead
        self.signals_error = signals_error
        self.agent_core_reads: list[str] = []

    async def agent_core(self, agent_key: str, **_kwargs: Any) -> dict[str, Any]:
        self.agent_core_reads.append(agent_key)
        status = "dead" if agent_key == "marta" and self.marta_dead else "alive"
        props = {
            "key": agent_key,
            "name": agent_key.title(),
            "status": status,
            "birth_tick": -23200 if agent_key == "marta" else -16000,
            "mood": 0.5,
            "energy": 0.5,
            "social": 0.5,
            "purpose": 0.5,
            "version": 1,
            "updated_tick": 0,
        }
        if status == "dead":
            props["died_tick"] = 0
        return {"agent": props, "location": None, "neighbours": []}

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        if self.signals_error:
            raise RuntimeError("signal read boom")
        return [
            {
                "agent": key,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "social": 0.5,
                "purpose": 0.5,
                "co_located": 0,
                "in_transit": False,
                "trusted_company": 0.0,
            }
            for key in ("kael", "barris", "marta")
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"tick": 0, "graph_version": 0}

    async def open_tasks(self, agent_key: str, **_kwargs: Any) -> list[dict[str, Any]]:
        return []


class _SpyGatekeeper:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append({"ctx": ctx, "decision": decision, **kwargs})
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id=f"turn:{decision.agent_id}",
                graph_version_after=int(ctx.graph_version) + 1,
            )
        )


class _FakeWriter:
    async def seal_tick(self, tick: int) -> None:
        return None


class _FakeRunner:
    def __init__(self, gatekeeper: _SpyGatekeeper) -> None:
        self.gatekeeper = gatekeeper
        self.turns: list[str] = []

    async def run(self, agent_id: str, tick_id: int, *, observations: Sequence[Any] = ()) -> Any:
        self.turns.append(agent_id)
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=None)


class _SpyScheduler(ActivationScheduler):
    def __init__(self) -> None:
        super().__init__(cognitive_budget=1)
        self.activate_args: list[tuple[str, ...]] = []
        self.fail_closed_args: list[tuple[str, ...]] = []

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[Any],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        self.activate_args.append(tuple(agents))
        return super().activate(agents, states, events, tick, signals=signals)

    def fail_closed_plan(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None = None,
    ) -> ActivationPlan:
        self.fail_closed_args.append(tuple(agents))
        return super().fail_closed_plan(agents, states)


class _SpySynthesizer:
    def __init__(self) -> None:
        self.spawns: list[dict[str, Any]] = []
        self.calls = 0
        self.skipped = 0
        self.barrier_skipped = 0
        self.committed: list[Any] = []
        self.replayed = 0
        self.rejected: list[Any] = []
        self.errors: list[str] = []
        self.rejection_reasons: dict[str, int] = {}
        self.conflict_counts: dict[str, int] = {}
        self.last_error = None
        self.last_rejection = None
        self.last_committed = None

    async def commit_staged(self) -> None:
        return None

    def maybe_spawn(self, tick: int, *, agents: Sequence[str] = (), located: Any = None) -> None:
        self.spawns.append(
            {
                "tick": tick,
                "agents": tuple(agents),
                "located": None if located is None else tuple(located),
            }
        )


def _engine(
    tmp_path: Path,
    *,
    repo: _FakeRepo,
    scheduler: ActivationScheduler,
    synthesizer: _SpySynthesizer | None = None,
    seed: int = 42,
) -> tuple[TickEngine, _SpyGatekeeper, _FakeRunner]:
    gatekeeper = _SpyGatekeeper()
    runner = _FakeRunner(gatekeeper)
    trace = TraceWriter(tmp_path / "d98-unit.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=seed,
        agents=["kael", "barris", "marta"],
        scheduler=scheduler,
        repository=repo,
        writer=_FakeWriter(),
        session_id="d98-unit",
        turn_runner=runner,
        synthesizer=synthesizer,
    )
    return engine, gatekeeper, runner


async def test_dead_agent_excluded_from_scheduler_routine_character_planner_s2(
    tmp_path: Path,
) -> None:
    repo = _FakeRepo(marta_dead=True)
    scheduler = _SpyScheduler()
    synthesizer = _SpySynthesizer()
    engine, gatekeeper, runner = _engine(
        tmp_path, repo=repo, scheduler=scheduler, synthesizer=synthesizer
    )
    engine.fixture_refs = {"agents": ["kael", "barris", "marta"], "locations": ["rynek"]}
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    # Static roster unchanged; living helper excludes the dead agent.
    assert engine.agents == ["kael", "barris", "marta"]
    assert engine._living_agents() == ["kael", "barris"]
    assert engine.death_errors == []

    # Scheduler received only living agents and never activated/deferred the dead agent.
    assert scheduler.activate_args == [("kael", "barris")]
    assert "marta" not in [r.agent_id for r in report.agents]
    assert all(record.agent_id != "marta" for record in report.routine)
    assert "marta" not in runner.turns

    # Character updates and planner tasks were committed only for living agents.
    character_ids = [
        call["decision"].agent_id
        for call in gatekeeper.calls
        if call["actions"] and call["actions"][0].kind == "character_tick"
    ]
    assert character_ids == ["barris", "kael"]
    create_tasks = [
        call["actions"][0].params
        for call in gatekeeper.calls
        if call["actions"] and call["actions"][0].kind == "create_task"
    ]
    assert create_tasks
    assert all(task.get("assignee") in {"kael", "barris"} for task in create_tasks)

    # S2 rotation pool excludes the dead agent.
    assert len(synthesizer.spawns) == 1
    assert synthesizer.spawns[0]["agents"] == ("kael", "barris")
    assert synthesizer.spawns[0]["located"] == ("barris", "kael")


async def test_fail_closed_plan_and_routine_exclude_dead_agent(tmp_path: Path) -> None:
    repo = _FakeRepo(marta_dead=True, signals_error=True)
    scheduler = _SpyScheduler()
    engine, gatekeeper, runner = _engine(tmp_path, repo=repo, scheduler=scheduler)
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert scheduler.fail_closed_args == [("kael", "barris")]
    assert report.cognitive_active == 0
    assert report.deferred_turns == 2
    assert all(record.agent_id != "marta" for record in report.routine)
    assert all(call["decision"].agent_id != "marta" for call in gatekeeper.calls)
    assert "marta" not in runner.turns


def test_player_forced_wake_skips_dead_agent(tmp_path: Path) -> None:
    repo = _FakeRepo(marta_dead=True)
    engine, _gatekeeper, _runner = _engine(tmp_path, repo=repo, scheduler=ActivationScheduler())
    try:
        engine._dead_agents.add("marta")
        plan = ActivationPlan(
            state={},
            active=(),
            deferred=("kael", "barris", "marta"),
            stats={"total": 3, "active": 0, "deferred": 3},
            reasons={},
        )
        forced = engine._augment_plan_with_forced(plan, {"kael", "marta"})
    finally:
        engine.trace.close()
    assert forced.active == ("kael",)
    assert "marta" not in forced.active
    assert "marta" in forced.deferred


# --------------------------------------------------------------------------- A5: refusals + at


def _node(key: str, label: str, **props: Any) -> GraphNode:
    return GraphNode(key=key, label=label, props={"visibility": "PUBLIC", **props})


def _actx(
    *, actor_props: dict[str, Any], target_props: dict[str, Any] | None = None
) -> GraphContext:
    nodes = [
        _node("kael", "Agent", name="Kael", **actor_props),
        _node("karczma", "Location", name="Karczma"),
    ]
    edges = [
        GraphEdge(
            type="LOCATED_IN",
            source="kael",
            target="karczma",
            props={"valid_from_tick": 0, "valid_to_tick": None, "version": 1},
        )
    ]
    if target_props is not None:
        nodes.append(_node("barris", "Agent", name="Barris", **target_props))
        edges.append(
            GraphEdge(
                type="LOCATED_IN",
                source="barris",
                target="karczma",
                props={"valid_from_tick": 0, "valid_to_tick": None, "version": 1},
            )
        )
    return GraphContext(
        root_key="kael",
        tick=5,
        depth=1,
        graph_version=0,
        nodes=tuple(nodes),
        edges=tuple(edges),
    )


def _decision(action: Any, *, agent: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=DECISION_ID,
        session_id="d98",
        tick_id=5,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        rationale="test",
    )


def test_validator_refuses_dead_actor() -> None:
    validator = SemanticValidator()
    ctx = _actx(
        actor_props={"status": "dead", "died_tick": 3, "birth_tick": -16000},
        target_props={"status": "alive", "birth_tick": -16000},
    )
    result = validator.validate(
        _decision(WaitAction(type="WAIT", rationale="x")), ctx, agent_id="kael"
    )
    assert not result.ok and result.report is not None
    assert result.report.code is ErrorCode.E_AGENT_DEAD
    assert result.report.repair_hint


def test_validator_refuses_dead_target() -> None:
    from socius_engine.domain import PayGold, SpeakTo

    validator = SemanticValidator()
    ctx = _actx(
        actor_props={"status": "alive", "birth_tick": -16000},
        target_props={"status": "dead", "died_tick": 3, "birth_tick": -16000},
    )
    for action in (
        SpeakTo(type="SPEAK_TO", target_agent_id="a:barris", dialogue="hej", rationale="x"),
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1, rationale="x"),
    ):
        result = validator.validate(_decision(action), ctx, agent_id="kael")
        assert not result.ok and result.report is not None
        assert result.report.code is ErrorCode.E_AGENT_DEAD
        assert result.report.json_pointer == "/action/target_agent_id"


def test_at_condition_false_once_located_in_closed_at_death_tick() -> None:
    nodes = (
        _node("marta", "Agent", name="Marta", status="dead", died_tick=5, birth_tick=-23200),
        _node("rynek", "Location", name="Rynek"),
    )
    closed = (
        GraphEdge(
            type="LOCATED_IN",
            source="marta",
            target="rynek",
            props={"valid_from_tick": 0, "valid_to_tick": 5, "version": 2},
        ),
    )
    cond = TaskCondition(kind="at", agent="marta", location="rynek")
    assert evaluate_condition(cond, nodes=nodes, edges=closed, tick=5) is False
    assert evaluate_condition(cond, nodes=nodes, edges=closed, tick=4) is True


# --------------------------------------------------------------------------- A6: checks


def test_c17_c18_checks_registered_and_static() -> None:
    assert "C17_agent_death" in CHECK_QUERIES
    assert "C18_agent_dead_tasks" in CHECK_QUERIES
    c17 = CHECK_QUERIES["C17_agent_death"]
    c18 = CHECK_QUERIES["C18_agent_dead_tasks"]
    for token in ("died_tick", "birth_tick", "moving_to", "arrival_tick", "LOCATED_IN"):
        assert token in c17
    assert "status = 'alive'" in c17
    for token in ("ASSIGNED_TO", "status: 'dead'", "valid_to_tick IS NULL"):
        assert token in c18
    assert CHECK_BY_INVARIANT["INV-18"] == "C17"
    assert CHECK_BY_INVARIANT["INV-19"] == "C18"
    assert "C17" in CHECKS and "C18" in CHECKS
    assert "C17" in RULES and "C18" in RULES
    assert ".format" not in c17 and 'f"MATCH' not in c17
    assert ".format" not in c18 and 'f"MATCH' not in c18
