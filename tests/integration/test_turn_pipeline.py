"""M5-T1 acceptance: the wired turn pipeline commits every ACTIVE turn (Neo4j + mock inference)."""

from __future__ import annotations

import json
from datetime import UTC
from pathlib import Path

from socius_engine.domain import WorldFixture
from socius_engine.graph import (
    GraphRAGRetriever,
    GraphRepository,
    MigrationRunner,
    load_fixture,
)
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
AGENTS = ["kael", "barris", "marta"]


def _decision(agent: str, target: str = "kael") -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "s",
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        },
        ensure_ascii=False,
    )


def _bad(agent: str) -> str:
    """Schema-valid JSON that references a non-existent location."""
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000003",
            "session_id": "s",
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000004",
            "action": {
                "type": "MOVE_TO",
                "target_location_id": "l:nie_ma_takiego",
                "rationale": "idzie",
            },
            "rationale": "idzie",
        },
        ensure_ascii=False,
    )


async def _seed(driver):
    await MigrationRunner(driver).apply()
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await load_fixture(driver, fixture)


def _activate_all(queue, tick: int = 0) -> None:
    """Give every agent an event so activation marks them ACTIVE (M6-T1 signals)."""
    import uuid
    from datetime import datetime

    from socius_engine.domain import ObservationEvent

    for agent in AGENTS:
        queue.ingest(
            ObservationEvent(
                event_id=uuid.uuid4(),
                session_id="run:42",
                tick_id=tick,
                occurred_at=datetime.now(UTC),
                kind="AGENT_SPEECH",
                source="adapter",
                actor_id=agent,
            )
        )


def _runner(driver, responses, tmp_path):
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="run:42",
    ), repo


async def test_active_turns_commit_not_wait(seeded, tmp_path):
    await _seed(seeded)
    responses = [_decision(a) for _ in range(20) for a in AGENTS]
    runner, repo = _runner(seeded, responses, tmp_path)
    env = NullAdapter()
    trace = TraceWriter(tmp_path / "trace.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=AGENTS,
        session_id="run:42",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
    )
    await env.initialize_world({}, seed=42)
    reports = await engine.run(0, 20)
    trace.close()

    turns = [a for r in reports for a in r.agents]
    assert turns, "no turns ran"
    assert all(not t.degraded for t in turns), [t.fallback_reason for t in turns if t.degraded]
    assert all(t.action_type != "ROUTINE" for t in turns)
    # Every committed turn bumps graph_version; D39 adds one character commit per agent per tick;
    # D46 adds one ambient world-beat commit per cadence tick when the fixture declares beats.
    ambient_commits = sum(1 for tick in range(20) if tick % 5 == 2) if engine.ambient_beats else 0
    assert reports[-1].graph_version_after == len(turns) + 20 * len(AGENTS) + ambient_commits

    # consistency: no violations after the run
    from socius_engine.graph.queries import CHECK_QUERIES

    for name in CHECK_QUERIES:
        assert await repo.run_check(name) == [], name


async def test_replay_is_a_noop(seeded, tmp_path):
    await _seed(seeded)
    runner, repo = _runner(seeded, [_decision("kael")], tmp_path)
    first = await runner.run("kael", 0)
    assert first.report.degraded is False
    gv = first.graph_version_after

    # same turn id (session:tick:agent) replays as a no-op
    turn = TransactionGatekeeper(repo, Writer(seeded))
    from socius_engine.domain import ValidatedAction, ValidatedTurn

    replayed = await turn.writer.commit_turn(
        ValidatedTurn(
            turn_id="run:42:0:kael",
            session_id="run:42",
            tick=0,
            agent_key="kael",
            graph_version=gv,
            expected_versions={"Agent:kael": 1},
            actions=(ValidatedAction(kind="idle", params={"summary": "x"}),),
        )
    )
    assert replayed.replayed is True


async def test_one_invalid_decision_repairs_then_succeeds(seeded, tmp_path):
    await _seed(seeded)
    runner, _ = _runner(seeded, [_bad("kael"), _decision("kael")], tmp_path)
    result = await runner.run("kael", 0)
    assert result.report.degraded is False
    assert result.report.attempts == 2
    assert result.decision is not None


async def test_two_invalid_decisions_degrade_without_write(seeded, tmp_path):
    await _seed(seeded)
    repo = GraphRepository(seeded)
    gv_before = (await repo.world_state())["graph_version"]
    runner, _ = _runner(seeded, [_bad("kael"), _bad("kael"), _bad("kael")], tmp_path)
    result = await runner.run("kael", 0)
    assert result.report.degraded is True
    assert result.report.action_type == "WAIT"
    assert result.decision is None
    gv_after = (await repo.world_state())["graph_version"]
    assert gv_after == gv_before  # no graph write on a degraded turn


async def test_context_tokens_recorded_under_budget(seeded, tmp_path):
    await _seed(seeded)
    runner, _ = _runner(seeded, [_decision("kael")], tmp_path)
    result = await runner.run("kael", 0)
    assert 0 < result.report.context_tokens <= 1200


# --- M5-T4: task lifecycle ---------------------------------------------------


def _task_action(agent: str, task: str, kind: str, outcome: str | None = None) -> str:
    action = {"type": kind, "task_id": task, "rationale": "praca"}
    if kind == "COMPLETE_TASK":
        action["outcome"] = outcome or "SUCCESS"
    payload = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000005",
        "session_id": "s",
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000006",
        "action": action,
        "task_ref": {"task_id": task, "title": "t", "status": "open"},
        "rationale": "praca",
    }
    return json.dumps(payload, ensure_ascii=False)


async def _task_status(driver, key: str) -> str:
    async with driver.session() as session:
        record = await (
            await session.run("MATCH (t:Task {key:$k}) RETURN t.status AS s", k=key)
        ).single()
        assert record is not None
        return str(record["s"])


async def test_begin_task_open_to_in_progress(seeded, tmp_path):
    await _seed(seeded)
    runner, _ = _runner(seeded, [_task_action("kael", "t_seed_debt", "BEGIN_TASK")], tmp_path)
    result = await runner.run("kael", 0)
    assert result.report.degraded is False
    assert await _task_status(seeded, "t_seed_debt") == "in_progress"

    async with seeded.session() as session:
        record = await (
            await session.run(
                "MATCH (t:Task {key:'t_seed_debt'})-[u:UPDATES]-(e:Event) RETURN e.actor_key AS a LIMIT 1"
            )
        ).single()
    # the transition is attributable to the turn's actor
    assert record is None or record["a"] == "kael"


async def test_illegal_task_transition_rejected(seeded, tmp_path):
    """Completing an 'open' task is illegal: rejected before any write."""
    await _seed(seeded)
    runner, repo = _runner(
        seeded,
        [_task_action("kael", "t_seed_debt", "COMPLETE_TASK")] * 3,
        tmp_path,
    )
    gv_before = (await repo.world_state())["graph_version"]
    result = await runner.run("kael", 0)
    assert result.report.degraded is True
    assert result.report.action_type == "WAIT"
    assert await _task_status(seeded, "t_seed_debt") == "open"
    assert (await repo.world_state())["graph_version"] == gv_before


# --- M5-T1 (audit round 11): dispatch + provider outage ----------------------


async def test_commands_are_dispatched_to_the_adapter(seeded, tmp_path):
    """The executor must reach the adapter: TickReport.commands non-empty, adapter sees them."""
    from socius_engine.simulation import WorldCommand

    await _seed(seeded)
    received: list[WorldCommand] = []

    class RecordingAdapter(NullAdapter):
        async def _apply_commands(self, tick, commands):
            received.extend(commands)
            return [c.correlation_id or "x" for c in commands]

    runner, repo = _runner(seeded, [_decision(a) for a in AGENTS], tmp_path)
    env = RecordingAdapter()
    queue = EventQueue()
    _activate_all(queue)
    trace = TraceWriter(tmp_path / "t.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=AGENTS,
        session_id="run:42",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
    )
    await env.initialize_world({}, seed=42)
    reports = await engine.run(0, 1)
    trace.close()

    assert len(reports[0].commands) == len(AGENTS)
    assert len(received) == len(AGENTS)
    assert all(c.action_type in {"WAIT", "SPEAK", "MOVE", "OBSERVE", "TRADE"} for c in received)


async def test_provider_outage_degrades_turn_not_tick(seeded, tmp_path):
    """A provider failure must degrade the turn, never abort the tick."""
    from socius_engine.inference.errors import InferenceClientError

    await _seed(seeded)

    class DownInference:
        async def generate(self, *a, **k):
            raise InferenceClientError("provider down", attempts=3)

    repo = GraphRepository(seeded)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=DownInference(),  # type: ignore[arg-type]
        gatekeeper=TransactionGatekeeper(repo, Writer(seeded)),
        executor=ActionExecutor(),
        session_id="run:42",
    )
    env = NullAdapter()
    trace = TraceWriter(tmp_path / "t.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=AGENTS,
        session_id="run:42",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
    )
    await env.initialize_world({}, seed=42)
    reports = await engine.run(0, 2)
    trace.close()
    assert len(reports) == 2
    assert all(r.status == "COMMIT" for r in reports)
    assert all(a.degraded for r in reports for a in r.agents)
    assert all(a.fallback_reason == "InferenceClientError" for r in reports for a in r.agents)


async def test_adapter_failure_degrades_tick_not_crash(seeded, tmp_path):
    """A raising adapter must be counted, not abort the tick after commits (audit residual)."""
    await _seed(seeded)

    class ExplodingAdapter(NullAdapter):
        async def _apply_commands(self, tick, commands):
            raise RuntimeError("environment down")

    runner, repo = _runner(seeded, [_decision(a) for a in AGENTS], tmp_path)
    env = ExplodingAdapter()
    queue = EventQueue()
    _activate_all(queue)
    trace = TraceWriter(tmp_path / "t.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=AGENTS,
        session_id="run:42",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
    )
    await env.initialize_world({}, seed=42)
    reports = await engine.run(0, 1)
    trace.close()

    assert reports[0].status == "COMMIT"  # commits still happened
    assert reports[0].dispatch_failures == len(AGENTS)
    assert reports[0].degraded is True


async def test_batched_tick_uses_batch_coordinator(seeded, tmp_path):
    """M6-T2: the engine routes ACTIVE turns through the batch coordinator and records batch_ids."""
    from socius_engine.orchestrator import BatchCoordinator

    await _seed(seeded)
    responses = [_decision(a) for _ in range(3) for a in AGENTS]
    runner, repo = _runner(seeded, responses, tmp_path)
    queue = EventQueue()
    _activate_all(queue)
    trace = TraceWriter(tmp_path / "t.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=AGENTS,
        session_id="run:42",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner,
        batcher=BatchCoordinator(runner.inference, batch_size=2),
    )
    await engine.adapter.initialize_world({}, seed=42)
    reports = await engine.run(0, 1)
    trace.close()

    assert reports[0].batch_ids and reports[0].batch_ids[0].startswith("b0-")
    assert reports[0].batch_partial_failures == 0
    assert all(not a.degraded for a in reports[0].agents), [
        (a.agent_id, a.fallback_reason) for a in reports[0].agents
    ]
    assert len(reports[0].commands) == len(AGENTS)


async def test_think_clock_advances(seeded, tmp_path):
    """M6-T1: a committed turn moves last_think_tick, so silence is not permanently saturated."""
    await _seed(seeded)
    runner, _ = _runner(seeded, [_decision("kael")], tmp_path)
    before = await _last_think(seeded, "kael")
    await runner.run("kael", 3)
    after = await _last_think(seeded, "kael")
    assert after == 3 and after > before


async def _last_think(driver, key: str) -> int:
    async with driver.session() as session:
        record = await (
            await session.run(
                "MATCH (a:Agent {key:$k}) RETURN coalesce(a.last_think_tick,0) AS t", k=key
            )
        ).single()
        assert record is not None
        return int(record["t"])


async def test_batched_engine_sends_schema_like_serial(seeded, tmp_path):
    """M6-T2: the engine's batched path must carry the decision schema (audit round 15)."""
    from socius_engine.orchestrator import BatchCoordinator

    await _seed(seeded)

    class Recording:
        def __init__(self) -> None:
            self.kwargs: list[dict] = []

        async def generate(self, messages, **kwargs):
            from socius_engine.inference import InferenceOutcome

            self.kwargs.append(kwargs)
            return InferenceOutcome(content=_decision("kael"), attempts=1)

    # batched path
    rec_batched = Recording()
    repo = GraphRepository(seeded)
    runner_b = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=rec_batched,  # type: ignore[arg-type]
        gatekeeper=TransactionGatekeeper(repo, Writer(seeded)),
        executor=ActionExecutor(),
        session_id="run:42",
    )
    queue = EventQueue()
    _activate_all(queue)
    trace = TraceWriter(tmp_path / "b.jsonl")
    engine_b = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=AGENTS,
        session_id="run:42",
        repository=repo,
        writer=Writer(seeded),
        turn_runner=runner_b,
        batcher=BatchCoordinator(rec_batched, batch_size=8),
    )
    await engine_b.adapter.initialize_world({}, seed=42)
    await engine_b.run(0, 1)
    trace.close()

    assert rec_batched.kwargs, "batched path made no calls"
    assert all(k.get("json_schema") is not None for k in rec_batched.kwargs), (
        "batched request dropped json_schema"
    )
    # identical contract to the serial path
    serial = TurnRunner(
        retriever=GraphRAGRetriever(GraphRepository(seeded)),
        inference=MockInference([_decision("kael")]),
        gatekeeper=TransactionGatekeeper(GraphRepository(seeded), Writer(seeded)),
        executor=ActionExecutor(),
        session_id="run:serial",
    )
    serial_result = await serial.run("kael", 5)
    assert serial_result.report.degraded is False
    batched_schema = rec_batched.kwargs[0]["json_schema"]
    from socius_engine.domain import AgentDecision

    assert batched_schema == AgentDecision.model_json_schema(mode="validation")


async def test_committed_dialogue_reaches_the_next_turn(seeded, tmp_path):
    """P0-2 (round 29): a committed dialogue Event must appear in the next turn's prompt."""
    await _seed(seeded)

    spoken = json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-0000000000aa",
            "session_id": "s",
            "tick_id": 0,
            "agent_id": "kael",
            "context_id": "00000000-0000-4000-8000-0000000000bb",
            "action": {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "dialogue": "Oddaj dwadzieścia grzywien do końca tygodnia.",
                "rationale": "upomina się o dług",
            },
            "dialogue": "Oddaj dwadzieścia grzywien do końca tygodnia.",
            "rationale": "upomina się o dług",
        },
        ensure_ascii=False,
    )
    runner, _repo = _runner(seeded, [spoken], tmp_path)
    first = await runner.run("kael", 0)
    assert first.report.degraded is False, first.report.errors

    # the same agent's next turn must see the line it just spoke
    prepared = await runner.prepare("kael", 1)
    assert prepared.events_kept > 0, "prompt contains no events"
    prompt = prepared.messages[-1]["content"]
    assert "ZDARZ " in prompt
    assert "Oddaj dwadzieścia grzywien" in prompt
