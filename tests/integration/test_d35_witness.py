"""D35-T2 witness-scoped speech integration tests (real Neo4j via ``seeded``).

A committed ``SPEAK_TO`` records speaker, named target and every co-located witness as
``PARTICIPATED_IN`` edges plus ``OCCURRED_AT``; the tightened Event gate admits the Event only to
participants/perceivers, so a non-witness in the same ego graph cannot reach it.
"""

from __future__ import annotations

import json
from typing import Any

from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    TransactionGatekeeper,
    TurnRunner,
)

SESSION = "d35:witness"
UTTERANCE = "Barris, oddaj dług przed zmrokiem."


def _speak_json(agent: str, target: str, dialogue: str) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-0000000000aa",
            "session_id": SESSION,
            "tick_id": 1,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-0000000000bb",
            "action": {
                "type": "SPEAK_TO",
                "target_agent_id": f"a:{target}",
                "dialogue": dialogue,
                "rationale": "mówię",
            },
            "dialogue": dialogue,
            "rationale": "mówię",
        },
        ensure_ascii=False,
    )


async def _move_agent(driver: Any, agent: str, location: str, tick: int) -> None:
    """Close only the currently open LOCATED_IN edge and open a new one at ``tick``."""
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


async def _spoken_event(driver: Any) -> dict[str, Any]:
    async with driver.session() as session:
        result = await session.run(
            """
            MATCH (e:Event {kind: 'dialogue', tick: 1})
            WHERE e.summary = $utterance
            RETURN e.key AS key
            """,
            utterance=UTTERANCE,
        )
        records = [dict(record) async for record in result]
    assert len(records) == 1, records
    return records[0]


async def _event_roles(driver: Any, event_key: str) -> dict[str, str]:
    async with driver.session() as session:
        result = await session.run(
            """
            MATCH (e:Event {key: $key})<-[r:PARTICIPATED_IN]-(a:Agent)
            RETURN a.key AS agent, r.role AS role
            """,
            key=event_key,
        )
        return {str(record["agent"]): str(record["role"]) async for record in result}


async def _event_locations(driver: Any, event_key: str) -> list[str]:
    async with driver.session() as session:
        result = await session.run(
            "MATCH (e:Event {key: $key})-[:OCCURRED_AT]->(l:Location) RETURN l.key AS key",
            key=event_key,
        )
        return [str(record["key"]) async for record in result]


async def _has_event_path(driver: Any, agent: str, event_key: str) -> bool:
    async with driver.session() as session:
        record = await (
            await session.run(
                """
                MATCH (a:Agent {key: $agent})-[:LOCATED_IN]->(l:Location)
                      <-[:OCCURRED_AT]-(e:Event {key: $key})
                RETURN count(*) AS n
                """,
                agent=agent,
                key=event_key,
            )
        ).single()
        assert record is not None
        return int(record["n"]) > 0


async def _participant_edge_count(driver: Any, agent: str, event_key: str) -> int:
    async with driver.session() as session:
        record = await (
            await session.run(
                """
                MATCH (:Agent {key: $agent})-[r:PARTICIPATED_IN]->(:Event {key: $key})
                RETURN count(r) AS n
                """,
                agent=agent,
                key=event_key,
            )
        ).single()
        assert record is not None
        return int(record["n"])


async def _prompt_for(repo: GraphRepository, agent: str, tick: int) -> tuple[set[str], str]:
    ctx = await repo.ego_subgraph(agent, tick, depth=2, allowed_visibility=["PUBLIC"])
    tasks = await repo.open_tasks(agent)
    events = await repo.recent_events(agent, tick)
    built = ContextBuilder(budget_tokens=2000).build(
        ctx, agent_key=agent, tasks=tasks, events=events
    )
    return {node.key for node in ctx.nodes}, built.text


def _has_event_line(prompt: str, utterance: str) -> bool:
    return any(line.startswith("ZDARZ") and utterance in line for line in prompt.splitlines())


async def test_witness_snapshot_and_visibility_scope(seeded):
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    # kael/barris start in karczma; move marta in at tick 0 and add dorian in rynek.
    await _move_agent(seeded, "marta", "karczma", 0)
    await _create_dorian(seeded)

    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([_speak_json("kael", "barris", UTTERANCE)]),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    result = await runner.run("kael", 1)
    assert result.report.degraded is False, result.report.errors

    event = await _spoken_event(seeded)
    event_key = str(event["key"])
    roles = await _event_roles(seeded, event_key)
    assert roles["kael"] == "actor"
    assert roles["barris"] == "listener"
    assert roles["marta"] == "witness"
    assert "dorian" not in roles
    assert await _event_locations(seeded, event_key) == ["karczma"]

    # B and C (listener + witness) retrieve the Event; the witness sees the stranger placeholder,
    # never the untold true name (D93-D4.3/D4.4).
    for agent in ("barris", "marta"):
        keys, prompt = await _prompt_for(repo, agent, 2)
        assert event_key in keys, agent
        assert any(
            line.startswith("ZDARZ") and "oddaj dług przed zmrokiem." in line
            for line in prompt.splitlines()
        ), agent
    _, barris_prompt = await _prompt_for(repo, "barris", 2)
    assert _has_event_line(barris_prompt, UTTERANCE)
    _, marta_prompt = await _prompt_for(repo, "marta", 2)
    assert "Barris" not in marta_prompt
    assert "nieznajomy, oddaj dług przed zmrokiem." in marta_prompt

    # D (dorian, in rynek) cannot.
    keys_d, prompt_d = await _prompt_for(repo, "dorian", 2)
    assert event_key not in keys_d
    assert not _has_event_line(prompt_d, UTTERANCE)
    assert UTTERANCE not in prompt_d


async def test_non_witness_reaching_the_location_cannot_see_the_event(seeded):
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    await _move_agent(seeded, "marta", "karczma", 0)
    await _create_dorian(seeded)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([_speak_json("kael", "barris", UTTERANCE)]),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    result = await runner.run("kael", 1)
    assert result.report.degraded is False, result.report.errors
    event_key = str((await _spoken_event(seeded))["key"])

    # dorian moves into karczma at tick 2: at tick 3 there is a depth-2 graph path to the PUBLIC
    # Event, yet the tightened Event gate keeps it out of his slice and no witness edge appears.
    await _move_agent(seeded, "dorian", "karczma", 2)
    assert await _has_event_path(seeded, "dorian", event_key) is True

    keys, prompt = await _prompt_for(repo, "dorian", 3)
    assert event_key not in keys
    assert UTTERANCE not in prompt
    assert not _has_event_line(prompt, UTTERANCE)
    assert await _participant_edge_count(seeded, "dorian", event_key) == 0
    assert "dorian" not in await _event_roles(seeded, event_key)


async def test_moving_away_and_back_does_not_change_the_witness_snapshot(seeded):
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    await _move_agent(seeded, "marta", "karczma", 0)
    await _create_dorian(seeded)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference([_speak_json("kael", "barris", UTTERANCE)]),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    result = await runner.run("kael", 1)
    assert result.report.degraded is False, result.report.errors
    event_key = str((await _spoken_event(seeded))["key"])

    # marta leaves at tick 3 and returns at tick 4: her existing witness edge is permanent.
    await _move_agent(seeded, "marta", "rynek", 3)
    await _move_agent(seeded, "marta", "karczma", 4)
    keys_m, prompt_m = await _prompt_for(repo, "marta", 5)
    assert event_key in keys_m
    assert any(
        line.startswith("ZDARZ") and "oddaj dług przed zmrokiem." in line
        for line in prompt_m.splitlines()
    )
    assert "Barris" not in prompt_m
    assert (await _event_roles(seeded, event_key))["marta"] == "witness"

    # dorian moves in/out/in and still never becomes a witness.
    await _move_agent(seeded, "dorian", "karczma", 2)
    await _move_agent(seeded, "dorian", "rynek", 4)
    await _move_agent(seeded, "dorian", "karczma", 5)
    keys_d, prompt_d = await _prompt_for(repo, "dorian", 6)
    assert event_key not in keys_d
    assert UTTERANCE not in prompt_d
    assert await _participant_edge_count(seeded, "dorian", event_key) == 0
    roles = await _event_roles(seeded, event_key)
    assert "dorian" not in roles
    assert roles["marta"] == "witness"
