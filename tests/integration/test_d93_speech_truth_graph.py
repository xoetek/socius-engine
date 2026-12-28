"""D93 integration (real Neo4j): E_TARGET_LEFT commit guard, CALLS introduction claims, C15."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.domain import Conflict, ErrorCode, ValidatedAction, ValidatedTurn
from socius_engine.graph import GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.orchestrator import ConsistencyChecker, ContextBuilder

SESSION = "d93:test"


async def _rows(driver: Any, query: str, **params: object) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


async def _agent_version(driver: Any, agent: str) -> int:
    return int(await _scalar(driver, "MATCH (a:Agent {key: $agent}) RETURN a.version", agent=agent))


async def _move_agent(driver: Any, agent: str, location: str, tick: int) -> None:
    async with driver.session() as session:
        await session.run(
            "MATCH (:Agent {key: $agent})-[r:LOCATED_IN]->() "
            "WHERE r.valid_to_tick IS NULL SET r.valid_to_tick = $tick",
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


async def _create_dorian(driver: Any) -> None:
    async with driver.session() as session:
        await session.run(
            """
            CREATE (d:Entity:Agent {
                key: 'dorian', id: 'test_dorian', label: 'Agent', name: 'Dorian',
                kind: 'npc', role: 'gosc', mood: 0.1, energy: 0.8, gold: 2,
                traits: [], status: 'alive', cognitive_state: 'ACTIVE',
                last_think_tick: 0, next_think_tick: 0, source: 'world_init',
                confidence: 1.0, visibility: 'PUBLIC', schema_version: 1,
                created_tick: 0, updated_tick: 0, version: 1
            })
            WITH d
            MATCH (l:Entity:Location {key: 'rynek'})
            CREATE (d)-[:LOCATED_IN {
                valid_from_tick: 0, since_tick: 0, valid_to_tick: null,
                source: 'world_init', confidence: 1.0, version: 1
            }]->(l)
            """
        )


async def _commit_speech(
    driver: Any,
    *,
    turn_id: str,
    tick: int,
    actor: str,
    listener: str,
    location: str,
    dialogue: str = "Cześć.",
    introduces_as: str | None = None,
    private: bool = False,
) -> tuple[str, int]:
    """Commit a raw SPEAK_TO (+ optional introduce action), returning (event_key, actor_ver)."""
    writer = Writer(driver)
    gv = await _graph_version(driver)
    version = await _agent_version(driver, actor)
    actions: list[ValidatedAction] = [
        ValidatedAction(
            kind="speak",
            params={
                "targets": [listener],
                "summary": dialogue,
                "location_key": location,
                "private": private,
                "visibility": "PRIVATE" if private else "PUBLIC",
                "owner_id": listener if private else None,
            },
        )
    ]
    if introduces_as is not None:
        actions.append(
            ValidatedAction(
                kind="introduce",
                params={"introduces_as": introduces_as},
            )
        )
    turn = ValidatedTurn(
        turn_id=turn_id,
        session_id=SESSION,
        tick=tick,
        agent_key=actor,
        graph_version=gv,
        expected_versions={f"Agent:{actor}": version},
        actions=tuple(actions),
    )
    await writer.commit_turn(turn, lease_owner="d93-test")
    return f"e_{turn_id}:speak:0", version


async def _calls(driver: Any) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (o:Agent)-[r:CALLS]->(t:Agent) "
        "RETURN o.key AS observer, t.key AS target, properties(r) AS props "
        "ORDER BY o.key, t.key",
    )


async def _event_key(driver: Any, *, actor: str, tick: int) -> str:
    return str(
        await _scalar(
            driver,
            "MATCH (e:Event {kind: 'dialogue', actor_key: $actor, tick: $tick}) "
            "RETURN e.key ORDER BY e.key LIMIT 1",
            actor=actor,
            tick=tick,
        )
    )


async def test_e_target_left_commit_guard_refuses_departed_target_with_zero_writes(seeded):
    writer = Writer(seeded)
    repo = GraphRepository(seeded)

    # Present target at tick 0 passes unchanged and writes the Event/participants.
    event_key, before_present = await _commit_speech(
        seeded,
        turn_id="d93:present:0:kael",
        tick=0,
        actor="kael",
        listener="barris",
        location="karczma",
    )
    assert await _agent_version(seeded, "kael") == before_present + 1
    assert await _scalar(seeded, "MATCH (e:Event {key: $key}) RETURN count(e)", key=event_key) == 1

    # Same-tick departure shape: barris's LOCATED_IN stay closes at the event tick.
    await _move_agent(seeded, "barris", "rynek", 1)
    gv_before = await _graph_version(seeded)
    actor_version = await _agent_version(seeded, "kael")
    departed_turn = ValidatedTurn(
        turn_id="d93:departed:1:kael",
        session_id=SESSION,
        tick=1,
        agent_key="kael",
        graph_version=gv_before,
        expected_versions={"Agent:kael": actor_version},
        actions=(
            ValidatedAction(
                kind="speak",
                params={
                    "targets": ["barris"],
                    "summary": "Cześć, Barris.",
                    "location_key": "karczma",
                    "private": False,
                    "visibility": "PUBLIC",
                    "owner_id": None,
                },
            ),
        ),
    )
    with pytest.raises(Conflict) as excinfo:
        await writer.commit_turn(departed_turn, lease_owner="d93-test")
    exc = excinfo.value
    assert exc.code is ErrorCode.E_TARGET_LEFT
    assert exc.guard == "speak_target_present"
    assert exc.node == "barris"
    assert exc.details["expected"] == "co_located"
    assert exc.details["actual"] == "target_left"
    # Zero writes: actor version, graph version, Event and participant edges all unchanged.
    assert await _graph_version(seeded) == gv_before
    assert await _agent_version(seeded, "kael") == actor_version
    attempt_event_key = "e_d93:departed:1:kael:speak:0"
    assert (
        await _scalar(seeded, "MATCH (e:Event {key: $key}) RETURN count(e)", key=attempt_event_key)
        == 0
    )
    assert (
        await _scalar(
            seeded,
            "MATCH (:Event {key: $key})<-[:PARTICIPATED_IN]-() RETURN count(*)",
            key=attempt_event_key,
        )
        == 0
    )
    for name in (
        "C01_dangling_refs",
        "C05_location_cardinality",
        "C07_duplicate_open_edges",
        "C15_calls_integrity",
    ):
        assert await repo.run_check(name) == [], name


async def test_public_introduction_writes_claims_for_listener_and_witnesses_only(seeded):
    await _move_agent(seeded, "marta", "karczma", 0)
    await _create_dorian(seeded)
    event_key, _ = await _commit_speech(
        seeded,
        turn_id="d93:intro:1:kael",
        tick=1,
        actor="kael",
        listener="barris",
        location="karczma",
        dialogue="Cześć, jestem Kael.",
        introduces_as="Kael",
    )
    claims = await _calls(seeded)
    observers = {row["observer"]: row for row in claims}
    # Listener + co-located witness learn the speaker's claimed name; non-witness dorian does not.
    assert set(observers) == {"barris", "marta"}
    for observer in ("barris", "marta"):
        row = observers[observer]
        assert row["target"] == "kael"
        props = row["props"]
        assert props["name"] == "Kael"
        assert props["learned_tick"] == 1
        assert props["source_key"] == "kael"
        assert props["evidence_event_id"] == event_key
        assert props["version"] == 1
    # Orthogonal to KNOWS: no observer->speaker trust/acquaintance edge is created by CALLS.
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'barris'})-[:KNOWS]->(:Agent {key:'kael'}) RETURN count(*)",
        )
        == 0
    )
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'marta'})-[:KNOWS]->(:Agent {key:'barris'}) RETURN count(*)",
        )
        == 0
    )
    # No claim => no CALLS edge at all.
    await _commit_speech(
        seeded,
        turn_id="d93:noclaim:2:kael",
        tick=2,
        actor="kael",
        listener="barris",
        location="karczma",
        dialogue="Bez przedstawienia.",
    )
    after = await _calls(seeded)
    assert len(after) == 2


async def test_introduction_turn_replay_is_noop(seeded):
    await _commit_speech(
        seeded,
        turn_id="d93:replay:1:kael",
        tick=1,
        actor="kael",
        listener="barris",
        location="karczma",
        introduces_as="Kael",
    )
    claims_before = await _calls(seeded)
    graph_before = await _graph_version(seeded)
    actor_before = await _agent_version(seeded, "kael")
    assert len(claims_before) == 1
    # A replay of the same committed turn is a no-op: no new claim/version bump, no writes.
    await _commit_speech(
        seeded,
        turn_id="d93:replay:1:kael",
        tick=1,
        actor="kael",
        listener="barris",
        location="karczma",
        introduces_as="Kael",
    )
    assert await _calls(seeded) == claims_before
    assert await _graph_version(seeded) == graph_before
    assert await _agent_version(seeded, "kael") == actor_before


async def test_private_introduction_is_listener_only(seeded):
    await _move_agent(seeded, "marta", "karczma", 0)
    event_key, _ = await _commit_speech(
        seeded,
        turn_id="d93:private:1:kael",
        tick=1,
        actor="kael",
        listener="barris",
        location="karczma",
        introduces_as="Szept",
        private=True,
    )
    claims = await _calls(seeded)
    assert [(row["observer"], row["target"], row["props"]["name"]) for row in claims] == [
        ("barris", "kael", "Szept")
    ]
    assert claims[0]["props"]["evidence_event_id"] == event_key
    participants = await _rows(
        seeded,
        "MATCH (:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN count(r) AS n, collect(r.role) AS roles",
        key=event_key,
    )
    assert participants == [{"n": 2, "roles": ["actor", "listener"]}] or sorted(
        participants[0]["roles"]
    ) == ["actor", "listener"]


async def test_lie_is_per_observer_and_reintroduction_supersedes_in_place(seeded):
    # Scene 1: kael tells barris in karczma he is "Marta"; marta is in rynek and does not hear.
    await _commit_speech(
        seeded,
        turn_id="d93:lie:1:kael",
        tick=1,
        actor="kael",
        listener="barris",
        location="karczma",
        introduces_as="Marta",
    )
    # Scene 2: kael travels to rynek and tells marta he is "Maja"; barris keeps the earlier claim.
    await _move_agent(seeded, "kael", "rynek", 2)
    await _commit_speech(
        seeded,
        turn_id="d93:lie:2:kael",
        tick=2,
        actor="kael",
        listener="marta",
        location="rynek",
        introduces_as="Maja",
    )
    claims = {row["observer"]: row for row in await _calls(seeded)}
    assert set(claims) == {"barris", "marta"}
    assert claims["barris"]["target"] == "kael"
    assert claims["barris"]["props"]["name"] == "Marta"
    assert claims["marta"]["props"]["name"] == "Maja"
    assert claims["barris"]["props"]["version"] == 1
    assert claims["marta"]["props"]["version"] == 1

    # Re-introduction supersedes in place: one edge, version bumped, learned_tick stamped.
    await _commit_speech(
        seeded,
        turn_id="d93:lie:3:kael",
        tick=3,
        actor="kael",
        listener="marta",
        location="rynek",
        introduces_as="Nowa Maja",
    )
    rows = await _calls(seeded)
    assert len(rows) == 2
    claims = {row["observer"]: row for row in rows}
    assert claims["marta"]["props"]["name"] == "Nowa Maja"
    assert claims["marta"]["props"]["learned_tick"] == 3
    assert claims["marta"]["props"]["version"] == 2
    assert claims["barris"]["props"]["name"] == "Marta"
    assert claims["barris"]["props"]["version"] == 1
    assert (
        await _scalar(
            seeded,
            "MATCH (:Agent {key:'marta'})-[r:CALLS]->(:Agent {key:'kael'}) RETURN count(r)",
        )
        == 1
    )


async def test_context_renders_claim_per_observer_placeholder_and_no_leak(seeded):
    await _commit_speech(
        seeded,
        turn_id="d93:ctx:1:kael",
        tick=1,
        actor="kael",
        listener="barris",
        location="karczma",
        dialogue="Cześć, jestem Maja.",
        introduces_as="Maja",
    )
    await Writer(seeded).seal_tick(1)
    repo = GraphRepository(seeded)

    async def prompt(agent: str) -> str:
        ctx = await repo.ego_subgraph(agent, 2, depth=2, allowed_visibility=["PUBLIC"])
        events = await repo.recent_events(agent, 2)
        tasks = await repo.open_tasks(agent)
        return (
            ContextBuilder(budget_tokens=2400)
            .build(ctx, agent_key=agent, tasks=tasks, events=events)
            .text
        )

    barris_prompt = await prompt("barris")
    assert "a:kael (Maja)" in barris_prompt
    assert "Kael" not in barris_prompt
    assert "a:kael (Maja) -> a:barris" in barris_prompt
    assert "a:kael (Kael)" not in barris_prompt
    # A non-witness stranger sees the placeholder and no claim from barris's slice.
    marta_prompt = await prompt("marta")
    assert "a:kael (nieznajomy)" in marta_prompt
    assert "Maja" not in marta_prompt
    assert "Kael" not in marta_prompt
    # Own line keeps the agent's own name for the speaker.
    kael_prompt = await prompt("kael")
    assert "AGENT a:kael (Kael)" in kael_prompt


async def test_c15_consistency_check_passes_clean_then_flags_corruption(seeded):
    await _commit_speech(
        seeded,
        turn_id="d93:c15:1:kael",
        tick=1,
        actor="kael",
        listener="barris",
        location="karczma",
        introduces_as="Kael",
    )
    await Writer(seeded).seal_tick(1)
    repo = GraphRepository(seeded)
    assert await repo.run_check("C15_calls_integrity") == []
    report = await ConsistencyChecker(repo).run(["C15_calls_integrity"], trace=None)
    assert report.ok, report.to_json()

    # Duplicate active claim per (observer,target) is reported.
    async with seeded.session() as session:
        await session.run(
            "MATCH (o:Agent {key:'barris'}), (t:Agent {key:'kael'}) "
            "CREATE (o)-[:CALLS {name:'Kael', learned_tick:1, source_key:'kael', "
            "evidence_event_id:'missing', version:1}]->(t)"
        )
    rows = await repo.run_check("C15_calls_integrity")
    assert rows and {row["problem"] for row in rows} == {"invalid_claim", "duplicate_claim"}

    # Remove the duplicate; a claim ahead of the world tick or with missing evidence still fails.
    async with seeded.session() as session:
        await session.run(
            "MATCH (:Agent {key:'barris'})-[r:CALLS]->(:Agent {key:'kael'}) "
            "WHERE r.evidence_event_id = 'missing' DELETE r"
        )
        await session.run(
            "MATCH (:Agent {key:'barris'})-[r:CALLS]->(:Agent {key:'kael'}) "
            "SET r.learned_tick = 999, r.evidence_event_id = 'missing'"
        )
    rows = await repo.run_check("C15_calls_integrity")
    assert rows and {row["problem"] for row in rows} == {"invalid_claim"}
