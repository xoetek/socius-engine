"""D98 integration (real Neo4j): engine death write, exclusions, checks, writer/player refusals.

Covers the one-transaction T28 death write, in-transit death, task reassignment/failure,
C17/C18 clean and violation cases, activation-signal exclusion, the writer commit-time dead
guard, the ``at(...)`` committed guard after death and the bound-player typed receipt.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from socius_engine.api import create_engine
from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.config import Settings
from socius_engine.domain import (
    Conflict,
    ErrorCode,
    ValidatedAction,
    ValidatedTurn,
)
from socius_engine.graph import (
    GraphRepository,
    MigrationRunner,
    Neo4jConnection,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.provisioning import provision_role_users
from socius_engine.graph.queries import read_query
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

AGENTS = ["kael", "barris", "marta"]
DEATH_SEED = 856  # old_age_death(856, 0, "marta", -23200) is True (day-1 draw < 0.002)


@pytest.fixture(autouse=True)
def _close_stray_event_loop() -> Any:
    policy = asyncio.get_event_loop_policy()
    try:
        loop = policy.get_event_loop()
    except RuntimeError:
        loop = None
    if loop is not None and not loop.is_closed():
        loop.close()
    yield


async def _rows(driver: Any, query: str, **params: object) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _props(driver: Any, key: str) -> dict[str, Any]:
    rows = await _rows(
        driver,
        "MATCH (a:Agent {key: $key}) RETURN properties(a) AS props",
        key=key,
    )
    assert rows
    return dict(rows[0]["props"])


async def _move_agent(driver: Any, agent: str, location: str, tick: int = 0) -> None:
    async with driver.session() as session:
        await session.run(
            "MATCH (:Agent {key: $agent})-[r:LOCATED_IN]->() "
            "WHERE r.valid_to_tick IS NULL "
            "SET r.valid_to_tick = $tick, r.updated_tick = $tick, "
            "r.version = coalesce(r.version, 1) + 1",
            agent=agent,
            tick=tick,
        )
        await session.run(
            "MATCH (a:Agent {key: $agent}), (l:Location {key: $location}) "
            "CREATE (a)-[r:LOCATED_IN {valid_from_tick: $tick, since_tick: $tick, "
            "valid_to_tick: null, source: 'world_init', confidence: 1.0, version: 1}]->(l)",
            agent=agent,
            location=location,
            tick=tick,
        )


def _engine(driver: Any, tmp_path: Path, *, seed: int = DEATH_SEED) -> tuple[Any, Any, Any]:
    repo = GraphRepository(driver)
    writer = Writer(driver)
    trace = TraceWriter(tmp_path / "d98-trace.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=seed,
        agents=list(AGENTS),
        repository=repo,
        writer=writer,
        session_id="d98",
        enable_planner=False,
    )
    return engine, repo, writer


async def _death_events(driver: Any, agent: str) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (e:Entity:Event {kind: 'death', actor_key: $agent}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        agent=agent,
    )


async def _participants(driver: Any, event_key: str) -> dict[str, str]:
    rows = await _rows(
        driver,
        "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN a.key AS agent, r.role AS role",
        key=event_key,
    )
    return {str(row["agent"]): str(row["role"]) for row in rows}


# --------------------------------------------------------------------------- D98-D4/T3


async def test_engine_death_pass_commits_full_death_state_on_real_graph(
    seeded: Any, tmp_path: Path
) -> None:
    # Put barris (adult, 31y) at rynek so he is the co-located living adult heir and witness.
    await _move_agent(seeded, "barris", "rynek", 0)
    async with seeded.session() as session:
        await session.run(
            "MATCH (o:Agent {key:'marta'}), (t:Agent {key:'kael'}) "
            "CREATE (o)-[:CALLS {claimed_name: 'Marta', learned_tick: 0, "
            "evidence_event_id: 'e_seed_01', version: 1}]->(t)"
        )

    engine, repo, _writer = _engine(seeded, tmp_path)
    try:
        await engine._death_pass(0)
        assert engine.death_errors == []
        assert "marta" in engine._dead_agents

        # (a) status/died_tick, gold zeroed, journey props cleared.
        marta = await _props(seeded, "marta")
        assert marta["status"] == "dead"
        assert marta["died_tick"] == 0
        assert marta["gold"] == 0
        for prop in ("moving_from", "moving_to", "arrival_tick", "travel_ticks", "moving_path"):
            assert marta.get(prop) is None, prop

        # (b) closed LOCATED_IN, no transit state.
        assert (
            await _scalar(
                seeded,
                "MATCH (:Agent {key:'marta'})-[r:LOCATED_IN]->() "
                "WHERE r.valid_to_tick IS NULL RETURN count(r)",
            )
            == 0
        )
        closed = await _rows(
            seeded,
            "MATCH (:Agent {key:'marta'})-[r:LOCATED_IN]->(l:Location) "
            "RETURN l.key AS loc, r.valid_to_tick AS valid_to, r.updated_tick AS updated",
        )
        assert closed == [{"loc": "rynek", "valid_to": 0, "updated": 0}]

        # (d) witnessed death Event at rynek, source=system, actor + co-located living witness.
        events = await _death_events(seeded, "marta")
        assert len(events) == 1
        event = events[0]["props"]
        assert events[0]["locations"] == ["rynek"]
        assert event["tick"] == 0 and event["source"] == "system"
        assert event["visibility"] == "PUBLIC" and event["location_key"] == "rynek"
        assert event["summary"]
        assert await _participants(seeded, str(event["key"])) == {
            "marta": "actor",
            "barris": "witness",
        }

        # (e) owned items dropped at the location, OWNS closed, public ownership cleared.
        for item_key in ("i_list", "i_ziola"):
            rows = await _rows(
                seeded,
                "MATCH (i:Item {key: $key}) RETURN properties(i) AS props",
                key=item_key,
            )
            item = dict(rows[0]["props"])
            assert item.get("owner_key") is None and item.get("owner_id") is None
            assert item["visibility"] == "PUBLIC"
            assert (
                await _scalar(
                    seeded,
                    "MATCH (i:Item {key:$key})-[:LOCATED_IN]->(l:Location {key:'rynek'}) "
                    "WHERE i.owner_key IS NULL RETURN count(i)",
                    key=item_key,
                )
                == 1
            )
        assert (
            await _scalar(
                seeded,
                "MATCH (:Agent {key:'marta'})-[o:OWNS]->(:Item) "
                "WHERE o.valid_to_tick IS NULL RETURN count(o)",
            )
            == 0
        )

        # (f) open task reassigned to the deterministic co-located living adult (barris).
        task = await _rows(
            seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN properties(t) AS props"
        )
        tprops = dict(task[0]["props"])
        assert tprops["assignee_key"] == "barris"
        assert tprops["status"] == "open"
        assert (
            await _scalar(
                seeded,
                "MATCH (:Agent {key:'barris'})-[r:ASSIGNED_TO]->(t:Task {key:'t_seed_herbs'}) "
                "WHERE r.valid_to_tick IS NULL RETURN count(r)",
            )
            == 1
        )
        assert (
            await _scalar(
                seeded,
                "MATCH (:Agent {key:'marta'})-[r:ASSIGNED_TO]->(:Task) "
                "WHERE r.valid_to_tick IS NULL RETURN count(r)",
            )
            == 0
        )

        # (g) KNOWS and CALLS memory edges are untouched.
        assert (
            await _scalar(
                seeded,
                "MATCH (:Agent {key:'marta'})-[k:KNOWS]->(:Agent {key:'kael'}) "
                "WHERE k.valid_to_tick IS NULL RETURN count(k)",
            )
            == 1
        )
        assert (
            await _scalar(
                seeded,
                "MATCH (:Agent {key:'marta'})-[c:CALLS]->(:Agent {key:'kael'}) RETURN count(c)",
            )
            == 1
        )

        # Consistency green after the death commit.
        for check in (
            "C05_location_cardinality",
            "C08_assignment_mismatch",
            "C15_calls_integrity",
            "C17_agent_death",
            "C18_agent_dead_tasks",
        ):
            assert await repo.run_check(check) == [], check

        # Idempotent replay: a second same-tick pass is a no-op with no duplicate Event.
        await engine._death_pass(0)
        assert engine.death_errors == []
        assert len(await _death_events(seeded, "marta")) == 1
    finally:
        engine.trace.close()


async def test_death_fails_open_tasks_without_co_located_adult(seeded: Any, tmp_path: Path) -> None:
    # Default fixture: marta (rynek) has no co-located agent at all.
    engine, repo, _writer = _engine(seeded, tmp_path)
    try:
        await engine._death_pass(0)
        assert engine.death_errors == []
    finally:
        engine.trace.close()

    task = await _rows(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN properties(t) AS props")
    props = dict(task[0]["props"])
    assert props["status"] == "failed"
    assert props.get("assignee_key") is None
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'marta'})-[r:ASSIGNED_TO]->(:Task) "
            "WHERE r.valid_to_tick IS NULL RETURN count(r)",
        )
        == 0
    )
    events = await _death_events(seeded, "marta")
    assert len(events) == 1
    assert await _participants(seeded, str(events[0]["props"]["key"])) == {"marta": "actor"}
    for check in (
        "C05_location_cardinality",
        "C08_assignment_mismatch",
        "C17_agent_death",
        "C18_agent_dead_tasks",
    ):
        assert await repo.run_check(check) == [], check


async def test_death_ignores_co_located_child_and_fails_tasks(seeded: Any, tmp_path: Path) -> None:
    await _move_agent(seeded, "barris", "rynek", 0)
    async with seeded.session() as session:
        # barris is 10 years old (child, not adult) at tick 0.
        await session.run("MATCH (a:Agent {key:'barris'}) SET a.birth_tick = -4000")
    engine, repo, _writer = _engine(seeded, tmp_path)
    try:
        await engine._death_pass(0)
        assert engine.death_errors == []
    finally:
        engine.trace.close()

    task = await _rows(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN properties(t) AS props")
    assert dict(task[0]["props"])["status"] == "failed"
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'barris'})-[r:ASSIGNED_TO]->(:Task) "
            "WHERE r.valid_to_tick IS NULL RETURN count(r)",
        )
        == 0
    )
    assert await repo.run_check("C17_agent_death") == []
    assert await repo.run_check("C18_agent_dead_tasks") == []


async def test_death_in_transit_uses_last_known_location_and_clears_journey(
    seeded: Any, tmp_path: Path
) -> None:
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'marta'})-[r:LOCATED_IN]->() "
            "WHERE r.valid_to_tick IS NULL "
            "SET r.valid_to_tick = 0, r.updated_tick = 0, r.version = coalesce(r.version,1)+1"
        )
        await session.run(
            "MATCH (a:Agent {key:'marta'}) "
            "SET a.moving_from = 'rynek', a.moving_to = 'karczma', a.arrival_tick = 5, "
            "a.travel_ticks = 5, a.moving_path = ['rynek', 'karczma']"
        )
    engine, repo, _writer = _engine(seeded, tmp_path)
    try:
        await engine._death_pass(0)
        assert engine.death_errors == []
    finally:
        engine.trace.close()

    marta = await _props(seeded, "marta")
    assert marta["status"] == "dead" and marta["died_tick"] == 0
    for prop in ("moving_from", "moving_to", "arrival_tick", "travel_ticks", "moving_path"):
        assert marta.get(prop) is None, prop
    events = await _death_events(seeded, "marta")
    assert len(events) == 1
    assert events[0]["props"]["location_key"] == "rynek"
    assert events[0]["locations"] == ["rynek"]
    # Items dropped at the last known location; task failed (no co-located adult there).
    assert (
        await _scalar(
            seeded,
            "MATCH (i:Item {key:'i_list'})-[:LOCATED_IN]->(:Location {key:'rynek'}) "
            "WHERE i.owner_key IS NULL RETURN count(i)",
        )
        == 1
    )
    task = await _rows(seeded, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN properties(t) AS props")
    assert dict(task[0]["props"])["status"] == "failed"
    for check in (
        "C05_location_cardinality",
        "C08_assignment_mismatch",
        "C17_agent_death",
        "C18_agent_dead_tasks",
    ):
        assert await repo.run_check(check) == [], check


async def test_death_pass_recomputes_identical_death_after_fresh_reseed(
    seeded: Any, tmp_path: Path
) -> None:
    engine, _repo, _writer = _engine(seeded, tmp_path)
    try:
        await engine._death_pass(0)
    finally:
        engine.trace.close()
    first = (await _death_events(seeded, "marta"))[0]
    first_props = dict(first["props"])

    # Fresh reseed (same fixture, seed, tick) replays the same deterministic death.
    await reset_world(seeded)
    await load_fixture(seeded, load_world_fixture("demo"))
    engine2, _repo2, _writer2 = _engine(seeded, tmp_path, seed=DEATH_SEED)
    try:
        await engine2._death_pass(0)
    finally:
        engine2.trace.close()
    second = (await _death_events(seeded, "marta"))[0]
    second_props = dict(second["props"])
    assert first_props["key"] == second_props["key"]
    assert first_props["tick"] == second_props["tick"] == 0
    assert first_props["summary"] == second_props["summary"]
    assert first_props["location_key"] == second_props["location_key"] == "rynek"
    assert (await _props(seeded, "marta"))["died_tick"] == 0


# --------------------------------------------------------------------------- A6: C17/C18


async def test_c17_c18_clean_graph_and_violations(seeded: Any) -> None:
    repo = GraphRepository(seeded)
    assert await repo.run_check("C17_agent_death") == []
    assert await repo.run_check("C18_agent_dead_tasks") == []

    async with seeded.session() as session:
        # C17: dead without died_tick.
        await session.run("MATCH (a:Agent {key:'marta'}) SET a.status = 'dead'")
    rows = await repo.run_check("C17_agent_death")
    assert any(row["agent"] == "marta" for row in rows)

    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key:'marta'}) SET a.status = 'alive' REMOVE a.died_tick")
    assert await repo.run_check("C17_agent_death") == []

    async with seeded.session() as session:
        # C17: dead with an open LOCATED_IN.
        await session.run("MATCH (a:Agent {key:'marta'}) SET a.status = 'dead', a.died_tick = 0")
    rows = await repo.run_check("C17_agent_death")
    by_agent = {row["agent"]: row for row in rows}
    assert "marta" in by_agent and by_agent["marta"]["open_location"] == "rynek"

    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key:'marta'}) SET a.status = 'alive' REMOVE a.died_tick")
    assert await repo.run_check("C17_agent_death") == []

    async with seeded.session() as session:
        # C17: alive agent carrying a died_tick.
        await session.run("MATCH (a:Agent {key:'kael'}) SET a.died_tick = 5")
    rows = await repo.run_check("C17_agent_death")
    assert any(row["agent"] == "kael" for row in rows)
    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key:'kael'}) REMOVE a.died_tick")
    assert await repo.run_check("C17_agent_death") == []

    async with seeded.session() as session:
        # C18: open task still assigned to a dead agent.
        await session.run("MATCH (a:Agent {key:'marta'}) SET a.status = 'dead', a.died_tick = 0")
    rows = await repo.run_check("C18_agent_dead_tasks")
    by_task = {row["task"]: row for row in rows}
    assert "t_seed_herbs" in by_task and by_task["t_seed_herbs"]["agent"] == "marta"


# --------------------------------------------------------------------------- A4: activation signals


async def test_activation_signals_query_excludes_dead_agent(seeded: Any, tmp_path: Path) -> None:
    engine, repo, _writer = _engine(seeded, tmp_path)
    try:
        await engine._death_pass(0)
    finally:
        engine.trace.close()
    rows = await repo.activation_signals(0)
    keys = {str(row["agent"]) for row in rows}
    assert "marta" not in keys
    assert {"kael", "barris"} <= keys


# --------------------------------------------------------------------------- A5: writer + at


async def test_writer_commit_time_dead_guard_and_at_condition_after_death(
    seeded: Any, tmp_path: Path
) -> None:
    engine, repo, writer = _engine(seeded, tmp_path)
    try:
        await engine._death_pass(0)
    finally:
        engine.trace.close()

    state = await repo.world_state()
    graph_version = int(state["graph_version"])
    marta_version = int((await repo.agent_core("marta"))["agent"]["version"])
    kael_version = int((await repo.agent_core("kael"))["agent"]["version"])

    dead_actor_turn = ValidatedTurn(
        turn_id="d98:writer-dead-actor",
        session_id="d98",
        tick=0,
        agent_key="marta",
        graph_version=graph_version,
        expected_versions={"Agent:marta": marta_version},
        actions=(ValidatedAction(kind="idle", params={"summary": "test"}),),
        strict_graph_version=False,
    )
    with pytest.raises(Conflict) as excinfo:
        await writer.commit_turn(dead_actor_turn)
    assert excinfo.value.code is ErrorCode.E_AGENT_DEAD
    assert excinfo.value.guard == "agent_alive" and excinfo.value.node == "marta"

    dead_target_turn = ValidatedTurn(
        turn_id="d98:writer-dead-target",
        session_id="d98",
        tick=0,
        agent_key="kael",
        graph_version=graph_version,
        expected_versions={"Agent:kael": kael_version},
        actions=(
            ValidatedAction(
                kind="transfer_gold",
                params={"to_key": "marta", "amount": 1, "summary": "test"},
            ),
        ),
        strict_graph_version=False,
    )
    with pytest.raises(Conflict) as excinfo2:
        await writer.commit_turn(dead_target_turn)
    assert excinfo2.value.code is ErrorCode.E_AGENT_DEAD
    assert excinfo2.value.guard == "agent_alive" and excinfo2.value.node == "marta"

    # at(agent, loc) committed guard reports the closed LOCATED_IN as unmet after death.
    async with seeded.session() as session:
        await session.run(
            "MERGE (t:Entity:Task {key:'t_at_death'}) "
            "SET t.condition_kind = 'at', t.condition_agent = 'marta', "
            "t.condition_location = 'rynek'"
        )
        record = await (
            await session.run(read_query("T22_condition_at"), task_key="t_at_death", tick=1)
        ).single()
    assert record is not None and record["key"] == "t_at_death"


# --------------------------------------------------------------------------- A5: player receipt


def _settings(uri: str, tmp_path: Path) -> Settings:
    return Settings(
        neo4j_uri=uri,
        neo4j_user="neo4j",
        neo4j_password="testpass",
        neo4j_database="neo4j",
        trace_dir=str(tmp_path),
        batch_size=1,
        interactive=True,
        interactive_system2_every=None,
        _env_file=None,
    )


class _WaitInference:
    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(
            provider="mock", supports_json_schema=True, supports_grammar=True
        )

    async def generate(self, messages: Any, **kwargs: Any) -> InferenceOutcome:
        del kwargs
        text = str(messages[-1]["content"])
        tick = int(text.split("t=", 1)[1].split(" ", 1)[0]) if "t=" in text else 0
        agent = ""
        for line in text.splitlines():
            if line.startswith("AGENT a:"):
                agent = line.split("a:", 1)[1].split(" ", 1)[0].split("|", 1)[0]
                break
        payload = {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "test",
            "tick_id": tick,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        }
        return InferenceOutcome(content=json.dumps(payload, ensure_ascii=False), attempts=1)


async def _reseed_roles(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)
        await MigrationRunner(conn.driver).apply()
        await provision_role_users(
            conn.driver,
            read_user="socius_ro",
            read_password="socius_ro",
            write_user="socius_rw",
            write_password="socius_rw",
        )
        await load_fixture(conn.driver, load_world_fixture("demo"))


async def _cleanup_roles(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)


def test_bound_player_gets_typed_agent_dead_receipts_and_keeps_binding(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed_roles(uri)
        try:
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=_WaitInference(),
                scenario="demo",
                seed=DEATH_SEED,
                trace_path=tmp_path / "player.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "marta")
                # Queued while marta is still alive; the tick-0 death pass kills her first, so
                # the tick's possession turn is refused typed with E_AGENT_DEAD.
                queued = await engine.submit_player_action(
                    "alice",
                    {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
                )
                assert queued.status in {"accepted", "queued"} and queued.queued is True
                report = await engine.step()
                assert report.tick_id == 0
                dead_outcomes = [o for o in report.player_outcomes if o.agent_id == "marta"]
                assert dead_outcomes and dead_outcomes[0].status == "rejected"
                assert dead_outcomes[0].reason == ErrorCode.E_AGENT_DEAD.value

                # Bound agent is dead in the graph, binding stays intact.
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    rows = await _rows(
                        conn.driver,
                        "MATCH (a:Agent {key:'marta'}) RETURN a.status AS status, "
                        "a.died_tick AS died_tick",
                    )
                    assert rows == [{"status": "dead", "died_tick": 0}]
                assert engine.binding_for_client("alice") == "marta"
                assert engine.client_for_agent("marta") == "alice"
                assert engine.player_for_client("alice") is not None

                # Later submissions are refused at validation with the typed code.
                action_receipt = await engine.submit_player_action(
                    "alice",
                    {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
                )
                assert action_receipt.status == "rejected"
                assert action_receipt.reason == ErrorCode.E_AGENT_DEAD.value
                talk_receipt = await engine.submit_player_message("alice", "kael", "Cześć Kael.")
                assert talk_receipt.status == "rejected"
                assert talk_receipt.reason == ErrorCode.E_AGENT_DEAD.value
                assert engine.binding_for_client("alice") == "marta"
                assert engine._pending_player == []
            finally:
                await engine.close()
        finally:
            await _cleanup_roles(uri)

    asyncio.run(_run())
