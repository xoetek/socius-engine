"""D39 integration: deterministic character dynamics against real Neo4j.

Covers T1 (seeded fixture traits in the S1 prompt), T2 (``T14_character_tick`` template values,
version guard and typed parameter refusals), T3 (engine-initiated once-per-tick updates for
ACTIVE and ASLEEP agents through the gatekeeper, committed-command mood bonuses, mood_delta live
in activation signals / plan reasons, replay no-op) and T4 (repo-backed determinism of agent
props and tick digests).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

import pytest

from socius_engine.domain import (
    ActivationPlan,
    CognitiveState,
    Conflict,
    ErrorCode,
    ObservationEvent,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
)
from socius_engine.graph import GraphRAGRetriever, GraphRepository, load_fixture
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ActivationScheduler,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.orchestrator.activation import AgentSignals
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
AGENTS = ["kael", "barris", "marta"]
SESSION = "d39:test"


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


async def _reseed(driver: Any) -> None:
    await reset_world(driver)
    await load_fixture(driver, _fixture())


async def _agent_props(driver: Any, key: str) -> dict[str, Any]:
    async with driver.session() as session:
        record = await (
            await session.run("MATCH (a:Agent {key: $key}) RETURN properties(a) AS props", key=key)
        ).single()
    assert record is not None
    return dict(record["props"])


async def _count(driver: Any, query: str) -> int:
    async with driver.session() as session:
        record = await (await session.run(query)).single()
    assert record is not None
    return int(record[0])


async def _audit_keys(driver: Any) -> set[str]:
    async with driver.session() as session:
        result = await session.run("MATCH (t:_TurnAudit) RETURN t.turn_key AS k")
        return {str(record["k"]) async for record in result}


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


def _event(queue: EventQueue, agent: str, tick: int) -> None:
    # Deterministic input id: the same scenario fed twice is the same scenario (TD-035 records
    # that the production prompt tie-break on random adapter UUIDs is a separate code gate).
    event_id = uuid5(NAMESPACE_URL, f"{SESSION}:{agent}:{tick}")
    queue.ingest(
        ObservationEvent(
            event_id=event_id,
            session_id=SESSION,
            tick_id=tick,
            occurred_at=datetime.now(UTC),
            kind="AGENT_SPEECH",
            source="adapter",
            actor_id=agent,
        )
    )


def _decision(agent: str, action: dict[str, Any], *, task_ref: dict[str, Any] | None = None) -> str:
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "działanie",
    }
    if task_ref is not None:
        payload["task_ref"] = task_ref
    return json.dumps(payload, ensure_ascii=False)


def _wait(agent: str) -> str:
    return _decision(agent, {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"})


def _engine(
    driver: Any,
    responses: list[str],
    tmp_path: Path,
    *,
    name: str = "trace.jsonl",
    scheduler: ActivationScheduler | None = None,
    queue: EventQueue | None = None,
    agents: Sequence[str] = AGENTS,
) -> tuple[TickEngine, GraphRepository, TraceWriter]:
    repo = GraphRepository(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    trace = TraceWriter(tmp_path / name)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue or EventQueue(),
        trace=trace,
        session_seed=42,
        agents=list(agents),
        session_id=SESSION,
        scheduler=scheduler,
        repository=repo,
        writer=Writer(driver),
        turn_runner=runner,
    )
    return engine, repo, trace


class _RecordingScheduler(ActivationScheduler):
    def __init__(self) -> None:
        super().__init__()
        self.plans: list[ActivationPlan] = []

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[ObservationEvent],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        plan = super().activate(agents, states, events, tick, signals=signals)
        self.plans.append(plan)
        return plan


# -- T1: traits from the seeded fixture reach the S1 prompt -------------------


async def test_s1_prompt_from_seeded_graph_renders_kael_traits(seeded):
    repo = GraphRepository(seeded)
    retriever = GraphRAGRetriever(repo)
    ctx = await retriever.retrieve("kael", 0, depth=2, allowed_visibility=("PUBLIC",))
    built = ContextBuilder(budget_tokens=2000).build(ctx, agent_key="kael")
    line = next(x for x in built.text.splitlines() if x.startswith("AGENT a:kael"))
    assert line == (
        "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|"
        "traits=lojalny,podejrzliwy|plec=male|wiek=42l|etap=adult"
    )
    again = ContextBuilder(budget_tokens=2000).build(ctx, agent_key="kael")
    assert again.text == built.text and again.prompt_hash == built.prompt_hash


# -- T2: template contract against real Neo4j --------------------------------


async def test_t14_writes_expected_character_values_and_is_version_guarded(seeded):
    writer = Writer(seeded)
    before = await _agent_props(seeded, "kael")
    events_before = await _count(seeded, "MATCH (e:Event) RETURN count(e)")
    facts_before = await _count(seeded, "MATCH (f:Fact) RETURN count(f)")
    gv_before = await _graph_version(seeded)

    turn = ValidatedTurn(
        turn_id="d39:test:t14:write",
        session_id="d39:t14",
        tick=0,
        agent_key="kael",
        graph_version=gv_before,
        expected_versions={"Agent:kael": int(before["version"])},
        actions=(
            ValidatedAction(
                kind="character_tick",
                params={
                    "mood": 0.57,
                    "energy": 0.78,
                    "mood_delta": -0.03,
                    "social": 0.67,
                    "purpose": 0.93,
                },
            ),
        ),
    )
    outcome = await writer.commit_turn(turn, lease_owner="char-worker")
    assert outcome.replayed is False
    assert await _graph_version(seeded) == gv_before + 1

    after = await _agent_props(seeded, "kael")
    assert after["mood"] == pytest.approx(0.57)
    assert after["energy"] == pytest.approx(0.78)
    assert after["mood_delta"] == pytest.approx(-0.03)
    assert after["social"] == pytest.approx(0.67)
    assert after["purpose"] == pytest.approx(0.93)
    assert after["updated_tick"] == 0
    assert after["version"] == int(before["version"]) + 1
    assert list(after["traits"]) == list(before["traits"])
    assert await _count(seeded, "MATCH (e:Event) RETURN count(e)") == events_before
    assert await _count(seeded, "MATCH (f:Fact) RETURN count(f)") == facts_before

    # Stale expected_version: version guard refuses with Conflict(E_STALE_SNAPSHOT), no write.
    gv_now = await _graph_version(seeded)
    stale = ValidatedTurn(
        turn_id="d39:test:t14:stale",
        session_id="d39:t14",
        tick=1,
        agent_key="kael",
        graph_version=gv_now,
        expected_versions={"Agent:kael": int(before["version"])},
        actions=(
            ValidatedAction(
                kind="character_tick",
                params={
                    "mood": 0.5,
                    "energy": 0.5,
                    "mood_delta": 0.0,
                    "social": 0.5,
                    "purpose": 0.5,
                },
            ),
        ),
    )
    with pytest.raises(Conflict) as exc:
        await writer.commit_turn(stale, lease_owner="char-worker")
    assert exc.value.code is ErrorCode.E_STALE_SNAPSHOT
    assert await _agent_props(seeded, "kael") == after
    assert await _graph_version(seeded) == gv_now

    # Missing / non-finite params are typed TurnRejected, never ParameterMissing.
    version_now = int(after["version"])
    missing = ValidatedTurn(
        turn_id="d39:test:t14:missing",
        session_id="d39:t14",
        tick=1,
        agent_key="kael",
        graph_version=gv_now,
        expected_versions={"Agent:kael": version_now},
        actions=(
            ValidatedAction(
                kind="character_tick",
                params={"mood": 0.5, "energy": 0.5, "social": 0.5, "purpose": 0.5},
            ),
        ),
    )
    with pytest.raises(TurnRejected) as exc:
        await writer.commit_turn(missing, lease_owner="char-worker")
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD

    non_finite = ValidatedTurn(
        turn_id="d39:test:t14:nan",
        session_id="d39:t14",
        tick=1,
        agent_key="kael",
        graph_version=gv_now,
        expected_versions={"Agent:kael": version_now},
        actions=(
            ValidatedAction(
                kind="character_tick",
                params={
                    "mood": float("nan"),
                    "energy": 0.5,
                    "mood_delta": 0.0,
                    "social": 0.5,
                    "purpose": 0.5,
                },
            ),
        ),
    )
    with pytest.raises(TurnRejected) as exc:
        await writer.commit_turn(non_finite, lease_owner="char-worker")
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE
    assert await _agent_props(seeded, "kael") == after
    assert await _graph_version(seeded) == gv_now


# -- T3: engine per-tick path for ACTIVE and ASLEEP agents --------------------


async def test_tick_updates_energy_for_active_and_asleep_agents(seeded, tmp_path):
    queue = EventQueue()
    _event(queue, "kael", 0)
    engine, _, trace = _engine(seeded, [_wait("kael")], tmp_path, queue=queue)
    try:
        report = await engine.run_tick(0)
    finally:
        trace.close()

    assert report.cognitive_active == 1
    assert report.deferred_turns == 2
    kael = await _agent_props(seeded, "kael")
    barris = await _agent_props(seeded, "barris")
    marta = await _agent_props(seeded, "marta")

    # Tick 0 is a night tick (hour 0 in 21..05): kael was ACTIVE -> energy -0.03 (plus S1 idle
    # already bumped version); others ASLEEP -> +0.06 under the D97-D6 circadian rule.
    assert kael["energy"] == pytest.approx(0.77)
    assert barris["energy"] == pytest.approx(0.61)
    assert marta["energy"] == pytest.approx(0.96)
    # Mood drifts 5% toward 0 with no event terms on a WAIT tick.
    assert kael["mood"] == pytest.approx(0.57) and kael["mood_delta"] == pytest.approx(-0.03)
    assert barris["mood"] == pytest.approx(-0.19)
    assert barris["mood_delta"] == pytest.approx(0.01)
    assert marta["mood"] == pytest.approx(0.38)
    assert marta["mood_delta"] == pytest.approx(-0.02)

    keys = await _audit_keys(seeded)
    for agent in AGENTS:
        assert f"{SESSION}:char:0:{agent}" in keys
    assert f"{SESSION}:0:kael" in keys
    assert report.graph_version_after == 4  # 1 S1 commit + 3 character commits


async def test_speak_target_mood_bonus_and_mood_activation_reason(seeded, tmp_path):
    queue = EventQueue()
    _event(queue, "kael", 0)
    spoken = _decision(
        "kael",
        {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "Barris, porozmawiajmy o długu.",
            "rationale": "rozmowa",
        },
    )
    engine, repo, trace = _engine(seeded, [spoken], tmp_path, queue=queue)
    try:
        report0 = await engine.run_tick(0)
    finally:
        trace.close()
    assert report0.status == "COMMIT"
    barris = await _agent_props(seeded, "barris")
    # -0.2 * 0.95 + 0.15 = -0.04; delta = -0.04 - (-0.2) = 0.16.
    assert barris["mood"] == pytest.approx(-0.04)
    assert barris["mood_delta"] == pytest.approx(0.16)
    assert barris["energy"] == pytest.approx(0.61)  # ASLEEP target, night tick
    assert (await _agent_props(seeded, "kael"))["mood"] == pytest.approx(0.57)

    rows = {str(row["agent"]): row for row in await repo.activation_signals(1)}
    assert rows["barris"]["mood_delta"] == pytest.approx(0.16)
    assert rows["kael"]["mood_delta"] == pytest.approx(-0.03)

    # A fresh scheduler at tick 1 scores barris from the live signal (default ACTIVE state, not
    # the ASLEEP short-circuit) and records the "mood" reason in the ActivationPlan.
    scheduler = _RecordingScheduler()
    engine1, _, trace1 = _engine(
        seeded, [], tmp_path, name="trace-tick1.jsonl", scheduler=scheduler, queue=EventQueue()
    )
    try:
        await engine1.run_tick(1)
    finally:
        trace1.close()
    assert scheduler.plans
    assert "mood" in scheduler.plans[0].reasons["barris"]


async def test_complete_task_agent_gets_mood_bonus_from_committed_command(seeded, tmp_path):
    async with seeded.session() as session:
        await session.run("MATCH (t:Task {key: 't_seed_debt'}) SET t.status = 'in_progress'")
    queue = EventQueue()
    _event(queue, "kael", 0)
    complete = _decision(
        "kael",
        {
            "type": "COMPLETE_TASK",
            "task_id": "t_seed_debt",
            "outcome": "PARTIAL",
            "rationale": "częściowo",
        },
        task_ref={"task_id": "t_seed_debt", "title": "dług", "status": "in_progress"},
    )
    engine, _, trace = _engine(seeded, [complete], tmp_path, queue=queue)
    try:
        report = await engine.run_tick(0)
    finally:
        trace.close()

    assert report.status == "COMMIT"
    assert all(not a.degraded for a in report.agents), [a.errors for a in report.agents]
    kael = await _agent_props(seeded, "kael")
    # 0.6 * 0.95 + 0.15 = 0.72; delta = 0.12.
    assert kael["mood"] == pytest.approx(0.72)
    assert kael["mood_delta"] == pytest.approx(0.12)
    assert kael["energy"] == pytest.approx(0.77)
    async with seeded.session() as session:
        record = await (
            await session.run("MATCH (t:Task {key:'t_seed_debt'}) RETURN t.status AS s")
        ).single()
    assert record is not None and record["s"] == "failed"


async def test_replayed_character_turn_writes_nothing(seeded, tmp_path):
    queue = EventQueue()
    _event(queue, "kael", 0)
    engine, _, trace = _engine(seeded, [_wait("kael")], tmp_path, queue=queue)
    try:
        first = await engine.run_tick(0)
        assert first.graph_version_after == 4
        props_before = {agent: await _agent_props(seeded, agent) for agent in AGENTS}
        gv_before = await _graph_version(seeded)
        audits_before = await _audit_keys(seeded)
        events_before = await _count(seeded, "MATCH (e:Event) RETURN count(e)")

        # Same tick/session -> same character turn keys; a replay is a no-op for every agent.
        second = await engine.run_tick(0)
        assert second.status == "COMMIT"
        assert await _graph_version(seeded) == gv_before
        assert await _audit_keys(seeded) == audits_before
        assert await _count(seeded, "MATCH (e:Event) RETURN count(e)") == events_before
        for agent in AGENTS:
            assert await _agent_props(seeded, agent) == props_before[agent]
        assert engine.character_errors == []
    finally:
        trace.close()


# -- T4: repo-backed determinism ---------------------------------------------


async def test_repo_backed_two_runs_have_identical_character_state_and_digest(seeded, tmp_path):
    async def _run(
        tag: str,
    ) -> tuple[list[str], dict[str, dict[str, Any]], list[dict[str, str]]]:
        await _reseed(seeded)
        # D45: kael starts below the 0.3 need gate so tick 0 records a "needs" activation reason;
        # the event still wakes kael, so the active set and response usage stay deterministic.
        async with seeded.session() as session:
            await session.run("MATCH (a:Agent {key: 'kael'}) SET a.social = 0.2")
        queue = EventQueue()
        _event(queue, "kael", 0)
        _event(queue, "kael", 1)
        spoken = _decision(
            "kael",
            {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "dialogue": "Barris, oddaj dług.",
                "rationale": "upomina się",
            },
        )
        scheduler = _RecordingScheduler()
        engine, _, trace = _engine(
            seeded,
            [spoken, _wait("kael")],
            tmp_path,
            name=f"{tag}.jsonl",
            scheduler=scheduler,
            queue=queue,
        )
        try:
            reports = await engine.run(0, 2)
        finally:
            trace.close()
        digests = [report.deterministic_digest() for report in reports]
        props = {agent: await _agent_props(seeded, agent) for agent in AGENTS}
        reasons = [dict(plan.reasons) for plan in scheduler.plans]
        return digests, props, reasons

    digests_a, props_a, reasons_a = await _run("a")
    digests_b, props_b, reasons_b = await _run("b")

    assert digests_a == digests_b
    assert reasons_a == reasons_b
    assert any("needs" in reason for plan in reasons_a for reason in plan.values())
    for agent in AGENTS:
        for field in (
            "mood",
            "energy",
            "mood_delta",
            "social",
            "purpose",
            "version",
            "updated_tick",
        ):
            assert props_a[agent][field] == props_b[agent][field], (agent, field)
    # The fixture actually moved: barris received the speech target bonus on tick 0 and kael's
    # social moved off its seeded 0.2 value; needs persisted alongside mood/energy.
    assert props_a["barris"]["mood"] != -0.2
    assert props_a["kael"]["social"] != 0.2
    assert "social" in props_a["kael"] and "purpose" in props_a["kael"]
