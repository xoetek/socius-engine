"""D94 integration (real Neo4j): the human player as a distinct, contactable speaker.

Covers per-observer CALLS claims to a Player (T27, witness-scoped, supersede, C15 with a Player
target), an agent SPEAK_TO a Player listener (T2 MATCH, T26 bound-agent co-location, no phantom
Agent), player question -> agent reply closure (PYTANIA both ways), trust-neutral player speech,
same-tick player + bound-agent attribution, and TD-265 dispatch health with a ScriptedAdapter.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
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
    player_key_for,
)
from socius_engine.graph import (
    CHECK_QUERIES,
    GraphRepository,
    MigrationRunner,
    Neo4jConnection,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.provisioning import provision_role_users
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
from socius_engine.orchestrator import ConsistencyChecker, ContextBuilder
from socius_engine.simulation import deterministic_uuid

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
SESSION = "d94:test"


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


def _settings(uri: str, tmp_path: Path | None = None) -> Settings:
    return Settings(
        neo4j_uri=uri,
        neo4j_user="neo4j",
        neo4j_password="testpass",
        neo4j_database="neo4j",
        trace_dir=str(tmp_path) if tmp_path is not None else "traces/",
        batch_size=1,
        interactive=True,
        interactive_system2_every=None,
        _env_file=None,
    )


async def _reseed(uri: str) -> None:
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


async def _cleanup(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)


async def _rows(driver: Any, query: str, **params: Any) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: Any) -> Any:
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


def _player_speak_action(
    *,
    player_id: str,
    target_key: str,
    bound_agent_key: str,
    summary: str,
    location_key: str,
    private: bool = False,
) -> ValidatedAction:
    player_key = player_key_for(player_id)
    return ValidatedAction(
        kind="player_speak",
        params={
            "player_key": player_key,
            "player_id": str(deterministic_uuid(SESSION, "player-id", player_key)),
            "player_name": player_id,
            "target_key": target_key,
            "bound_agent_key": bound_agent_key,
            "summary": summary,
            "location_key": location_key,
            "private": private,
            "visibility": "PRIVATE" if private else "PUBLIC",
            "owner_id": target_key if private else None,
            "source": "system",
        },
    )


async def _commit_player_speech(
    driver: Any,
    *,
    turn_id: str,
    tick: int,
    player_id: str = "alice",
    bound_agent_key: str = "kael",
    target_key: str = "barris",
    location_key: str = "karczma",
    dialogue: str = "Cześć.",
    introduces_as: str | None = None,
    private: bool = False,
) -> str:
    """Commit a raw player_speak (+ optional player_introduce) and return the Event key."""
    writer = Writer(driver)
    gv = await _graph_version(driver)
    actions: list[ValidatedAction] = [
        _player_speak_action(
            player_id=player_id,
            target_key=target_key,
            bound_agent_key=bound_agent_key,
            summary=dialogue,
            location_key=location_key,
            private=private,
        )
    ]
    if introduces_as is not None:
        actions.append(
            ValidatedAction(
                kind="player_introduce",
                params={"player_key": player_key_for(player_id), "introduces_as": introduces_as},
            )
        )
    turn = ValidatedTurn(
        turn_id=turn_id,
        session_id=SESSION,
        tick=tick,
        agent_key=player_key_for(player_id),
        graph_version=gv,
        expected_versions={},
        actions=tuple(actions),
    )
    await writer.commit_turn(turn, lease_owner="d94-test")
    await writer.seal_tick(tick)
    return f"e_{turn_id}:speak:0"


async def _commit_agent_speak(
    driver: Any,
    *,
    turn_id: str,
    tick: int,
    actor: str,
    target: str,
    location_key: str = "karczma",
    dialogue: str = "Cześć.",
    introduces_as: str | None = None,
) -> str:
    writer = Writer(driver)
    gv = await _graph_version(driver)
    actor_version = await _agent_version(driver, actor)
    actions: list[ValidatedAction] = [
        ValidatedAction(
            kind="speak",
            params={
                "targets": [target],
                "summary": dialogue,
                "location_key": location_key,
                "private": False,
                "visibility": "PUBLIC",
                "owner_id": None,
            },
        )
    ]
    if introduces_as is not None:
        actions.append(ValidatedAction(kind="introduce", params={"introduces_as": introduces_as}))
    turn = ValidatedTurn(
        turn_id=turn_id,
        session_id=SESSION,
        tick=tick,
        agent_key=actor,
        graph_version=gv,
        expected_versions={f"Agent:{actor}": actor_version},
        actions=tuple(actions),
    )
    await writer.commit_turn(turn, lease_owner="d94-test")
    await writer.seal_tick(tick)
    return f"e_{turn_id}:speak:0"


async def _calls(driver: Any) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (o:Agent)-[r:CALLS]->(t) WHERE t:Agent OR t:Player "
        "RETURN o.key AS observer, t.key AS target, labels(t) AS labels, properties(r) AS props "
        "ORDER BY o.key, t.key",
    )


async def _knows_snapshot(driver: Any) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (a:Agent)-[r:KNOWS]->(b:Agent) "
        "RETURN a.key AS source, b.key AS target, properties(r) AS props "
        "ORDER BY a.key, b.key",
    )


async def _participants(driver: Any, event_key: str) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (x)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN x.key AS key, labels(x) AS labels, r.role AS role ORDER BY x.key, r.role",
        key=event_key,
    )


class _RecordingInference:
    """Deterministic inference recording calls/prompts; returns WAIT by default."""

    def __init__(self, decisions: Mapping[tuple[int, str], dict[str, Any]] | None = None) -> None:
        self._decisions = dict(decisions or {})
        self.prompts: dict[tuple[int, str], str] = {}
        self.calls: list[tuple[int, str]] = []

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
        self.calls.append((tick, agent))
        self.prompts[(tick, agent)] = text
        action = self._decisions.get(
            (tick, agent), {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"}
        )
        payload = {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "test",
            "tick_id": tick,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": action,
            "rationale": str(action.get("rationale", "obserwuje")),
        }
        return InferenceOutcome(content=json.dumps(payload, ensure_ascii=False), attempts=1)


# -- A1: Player introductions write CALLS (Agent -> Player) for listener + witnesses only --


def test_player_introduction_writes_claims_to_player_for_listener_and_witnesses_only(
    neo4j_container: Any,
) -> None:
    uri = neo4j_container.get_connection_url()

    async def _run() -> None:
        await _reseed(uri)
        try:
            conn = Neo4jConnection(uri, "neo4j", "testpass")
            async with conn:
                driver = conn.driver
                event_key = await _commit_player_speech(
                    driver,
                    turn_id="d94:intro:1:player",
                    tick=1,
                    introduces_as="Alicja",
                    dialogue="Cześć, jestem Alicja.",
                )
                claims = await _calls(driver)
                observers = {row["observer"]: row for row in claims}
                # Listener barris + co-located witness kael (the bound agent); marta at rynek
                # is not a participant and gets no claim.
                assert set(observers) == {"barris", "kael"}
                for observer in ("barris", "kael"):
                    row = observers[observer]
                    assert row["target"] == "player:alice"
                    assert tuple(row["labels"]) == ("Entity", "Player")
                    props = row["props"]
                    assert props["name"] == "Alicja"
                    assert props["learned_tick"] == 1
                    assert props["source_key"] == "player:alice"
                    assert props["evidence_event_id"] == event_key
                    assert props["version"] == 1
                # The bound agent binding is stamped on the Player node.
                assert (
                    await _scalar(
                        driver,
                        "MATCH (p:Player {key: 'player:alice'}) RETURN p.bound_agent_key",
                    )
                    == "kael"
                )
                # Never a phantom Agent for the player; no KNOWS edge touched by player speech.
                assert (
                    await _scalar(driver, "MATCH (a:Agent {key: 'player:alice'}) RETURN count(a)")
                    == 0
                )
                assert (
                    await _scalar(driver, "MATCH (:Agent)-[:KNOWS]->(:Player) RETURN count(*)") == 0
                )
                repo = GraphRepository(driver)
                assert await repo.run_check("C15_calls_integrity") == []

                # Replay of the same turn is a no-op on claims and graph version.
                gv_before = await _graph_version(driver)
                await _commit_player_speech(
                    driver,
                    turn_id="d94:intro:1:player",
                    tick=1,
                    introduces_as="Alicja",
                    dialogue="Cześć, jestem Alicja.",
                )
                assert await _graph_version(driver) == gv_before
                assert len(await _calls(driver)) == 2

                # Re-introduction supersedes the observer claim in place (single edge, v2).
                await _commit_player_speech(
                    driver,
                    turn_id="d94:intro:2:player",
                    tick=2,
                    introduces_as="Maja",
                    dialogue="Mówcie mi Maja.",
                )
                claims_after = await _calls(driver)
                assert len(claims_after) == 2
                for row in claims_after:
                    assert row["props"]["name"] == "Maja"
                    assert row["props"]["learned_tick"] == 2
                    assert row["props"]["version"] == 2
                assert await repo.run_check("C15_calls_integrity") == []

                # No introduces_as -> no new/updated claim.
                await _commit_player_speech(
                    driver,
                    turn_id="d94:nointro:3:player",
                    tick=3,
                    dialogue="Bez przedstawienia.",
                )
                claims_plain = await _calls(driver)
                assert all(row["props"]["version"] == 2 for row in claims_plain)
                assert all(row["props"]["name"] == "Maja" for row in claims_plain)

                # C15 accepts a Player target but still flags a bad temporal claim on it.
                async with driver.session() as session:
                    await session.run(
                        "MATCH (o:Agent {key:'barris'}), (p:Player {key:'player:alice'}) "
                        "CREATE (o)-[:CALLS {name:'X', learned_tick:999, source_key:'player:alice', "
                        "evidence_event_id:'missing', version:1}]->(p)"
                    )
                bad = await repo.run_check("C15_calls_integrity")
                assert bad and {row["problem"] for row in bad} == {
                    "invalid_claim",
                    "duplicate_claim",
                }
                async with driver.session() as session:
                    await session.run(
                        "MATCH (:Agent {key:'barris'})-[r:CALLS]->(:Player {key:'player:alice'}) "
                        "WHERE r.evidence_event_id = 'missing' DELETE r"
                    )
                assert await repo.run_check("C15_calls_integrity") == []

                # Observer-scoped prompt rendering from the committed graph: claim shown for
                # barris, placeholder for an outsider; never an AGENT line or a:player key.
                barris_ctx = await repo.ego_subgraph(
                    "barris", 4, depth=2, allowed_visibility=["PUBLIC"]
                )
                barris_events = await repo.recent_events("barris", 4)
                barris_prompt = (
                    ContextBuilder(budget_tokens=2400)
                    .build(barris_ctx, agent_key="barris", events=barris_events)
                    .text
                )
                assert "player:alice (Maja)" in barris_prompt
                assert "a:player:alice" not in barris_prompt
                assert not any(
                    line.startswith("AGENT ") and "player:alice" in line
                    for line in barris_prompt.splitlines()
                )
                marta_ctx = await repo.ego_subgraph(
                    "marta", 4, depth=2, allowed_visibility=["PUBLIC"]
                )
                marta_events = await repo.recent_events("marta", 4)
                marta_prompt = (
                    ContextBuilder(budget_tokens=2400)
                    .build(marta_ctx, agent_key="marta", events=marta_events)
                    .text
                )
                assert "a:player:alice" not in marta_prompt
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


# -- A2: agent SPEAK_TO player:alice (T2 MATCH, T26 bound-agent co-location, no phantom) ----


def test_agent_speak_to_player_commits_colocated_and_refuses_when_bound_agent_leaves(
    neo4j_container: Any,
) -> None:
    uri = neo4j_container.get_connection_url()

    async def _run() -> None:
        await _reseed(uri)
        try:
            conn = Neo4jConnection(uri, "neo4j", "testpass")
            async with conn:
                driver = conn.driver
                # Create the Player node (bound to kael at karczma) via a player speech at tick 1.
                await _commit_player_speech(
                    driver, turn_id="d94:create:1:player", tick=1, dialogue="Hej Barris."
                )
                # barris SPEAK_TO player:alice while kael (bound agent) is co-located at karczma.
                event_key = await _commit_agent_speak(
                    driver,
                    turn_id="d94:agent:2:barris",
                    tick=2,
                    actor="barris",
                    target="player:alice",
                    dialogue="Cześć, alice.",
                )
                participants = await _participants(driver, event_key)
                assert {
                    "key": "player:alice",
                    "labels": ["Entity", "Player"],
                    "role": "listener",
                } in participants
                assert {
                    "key": "barris",
                    "labels": ["Entity", "Agent"],
                    "role": "actor",
                } in participants
                # T2 MATCHed the existing Player node: no phantom Agent was created.
                assert (
                    await _scalar(driver, "MATCH (a:Agent {key: 'player:alice'}) RETURN count(a)")
                    == 0
                )
                assert (
                    await _scalar(
                        driver,
                        "MATCH (a:Agent {key: 'player:alice'}) RETURN count(a)",
                    )
                    == 0
                )
                # Trust-neutral agent->Player speech: no KNOWS edge and no relation_note.
                assert (
                    await _scalar(
                        driver,
                        "MATCH (:Agent {key:'barris'})-[r:KNOWS]->(:Player {key:'player:alice'}) "
                        "RETURN count(r)",
                    )
                    == 0
                )
                repo = GraphRepository(driver)
                assert await repo.run_check("C15_calls_integrity") == []

                # Move the bound agent kael away at tick 3; barris at karczma may no longer speak
                # to player:alice (derived location = kael's open stay at rynek).
                await _move_agent(driver, "kael", "rynek", 3)
                gv_before = await _graph_version(driver)
                with pytest.raises(Conflict) as excinfo:
                    await _commit_agent_speak(
                        driver,
                        turn_id="d94:left:3:barris",
                        tick=3,
                        actor="barris",
                        target="player:alice",
                        dialogue="Gdzie jesteś?",
                    )
                exc = excinfo.value
                assert exc.code is ErrorCode.E_TARGET_LEFT
                assert exc.guard == "speak_target_present"
                assert exc.node == "player:alice"
                assert exc.details["expected"] == "co_located"
                assert exc.details["actual"] == "target_left"
                assert await _graph_version(driver) == gv_before
                assert (
                    await _scalar(
                        driver,
                        "MATCH (e:Event {key: 'e_d94:left:3:barris:speak:0'}) RETURN count(e)",
                    )
                    == 0
                )
                assert (
                    await _scalar(driver, "MATCH (a:Agent {key: 'player:ghost'}) RETURN count(a)")
                    == 0
                )
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


# -- A3/A4/A5: engine question closure, same-tick attribution, trust-neutral, dispatch ----


def test_engine_player_question_reply_same_tick_attribution_and_dispatch_health(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference(
                {
                    (0, "kael"): {
                        "type": "SPEAK_TO",
                        "target_agent_id": "a:barris",
                        "dialogue": "Barris, też mówię.",
                        "rationale": "mówię",
                    },
                    (1, "barris"): {
                        "type": "SPEAK_TO",
                        "target_agent_id": "player:alice",
                        "dialogue": "Tak, oddam dług.",
                        "rationale": "odpowiadam",
                    },
                }
            )
            engine = await create_engine(
                settings=_settings(uri, tmp_path),
                adapter="scripted",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "d94.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                ingress = engine.submit_external_event(
                    summary="Sygnał wybudzający Kaela.", target_ids=["kael"]
                )
                assert ingress.status == "accepted"
                receipt = await engine.submit_player_message(
                    "alice", "barris", "Czy oddasz dług, Barris?", introduces_as="Alicja"
                )
                assert receipt.status == "accepted" and receipt.queued is True
                report0 = await engine.step()
                # TD-265: the player command is carried in the report but never dispatched to
                # the agent-scoped adapter; the tick is COMMIT, not degraded.
                assert report0.tick_id == 0 and report0.status == "COMMIT"
                assert report0.dispatch_failures == 0
                assert report0.adapter_failures == ()
                assert report0.degraded is False
                player_commands = [
                    c for c in report0.commands if c.agent_id == player_key_for("alice")
                ]
                assert [c.action.type for c in player_commands] == ["SPEAK_TO"]
                kael_commands = [
                    c
                    for c in report0.commands
                    if c.agent_id == "kael" and c.action.type == "SPEAK_TO"
                ]
                assert len(kael_commands) == 1
                # Deterministic order: player talk command precedes the bound agent's S1 command.
                assert report0.commands[0].agent_id == player_key_for("alice")
                assert report0.commands.index(player_commands[0]) < report0.commands.index(
                    kael_commands[0]
                )

                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    driver = conn.driver
                    events = await _rows(
                        driver,
                        "MATCH (e:Event {kind:'dialogue', tick:0}) "
                        "WHERE NOT e.key STARTS WITH 'e_seed' "
                        "RETURN e.key AS key, e.actor_key AS actor ORDER BY e.actor_key",
                    )
                    assert [row["actor"] for row in events] == ["kael", "player:alice"]
                    # Both lines addressed barris in the same tick (two attributed events).
                    for row in events:
                        parts = await _participants(driver, str(row["key"]))
                        assert any(
                            p["key"] == "barris" and p["role"] == "listener" for p in parts
                        ), parts
                    # Player intro claims from the engine path (listener barris + witness kael).
                    claims = await _calls(driver)
                    assert {row["observer"] for row in claims} == {"barris", "kael"}
                    assert all(row["props"]["name"] == "Alicja" for row in claims)
                    assert (
                        await _scalar(
                            driver, "MATCH (a:Agent {key: 'player:alice'}) RETURN count(a)"
                        )
                        == 0
                    )
                    repo = GraphRepository(driver)
                    check = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
                    assert check.ok, check.failing_rules

                # At tick 1 barris sees the player's question in PYTANIA and both same-tick
                # speakers with their own names, then replies to player:alice.
                report1 = await engine.step()
                assert report1.tick_id == 1 and report1.status == "COMMIT"
                assert report1.dispatch_failures == 0 and report1.degraded is False
                barris_prompt1 = inference.prompts[(1, "barris")]
                assert (
                    'PYTANIE od player:alice (Alicja) (czeka na odpowiedź): "Czy oddasz dług, Barris?"'
                    in barris_prompt1
                )
                assert "player:alice (Alicja) -> a:barris" in barris_prompt1
                assert "a:kael (nieznajomy) -> a:barris" in barris_prompt1
                assert "a:player:alice" not in barris_prompt1

                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    driver = conn.driver
                    reply_event = await _scalar(
                        driver,
                        "MATCH (e:Event {kind:'dialogue', actor_key:'barris', tick:1}) "
                        "RETURN e.key",
                    )
                    parts = await _participants(driver, str(reply_event))
                    assert any(
                        p["key"] == "player:alice" and p["role"] == "listener" for p in parts
                    ), parts
                    assert (
                        await _scalar(
                            driver,
                            "MATCH (:Agent {key:'barris'})-[r:KNOWS]->(:Player {key:'player:alice'}) "
                            "RETURN count(r)",
                        )
                        == 0
                    )

                # After the reply commits, barris's next prompt no longer carries the player's
                # question (the reply to player:alice closed it).
                await engine.step()  # tick 2
                barris_prompt2 = inference.prompts[(2, "barris")]
                assert "Czy oddasz dług, Barris?" not in "\n".join(
                    line for line in barris_prompt2.splitlines() if line.startswith("PYTANIE ")
                )
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_player_speech_is_trust_neutral_public_and_private(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference()
            engine = await create_engine(
                settings=_settings(uri, tmp_path),
                adapter="scripted",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "d94-trust.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    before = await _knows_snapshot(conn.driver)
                public = await engine.submit_player_message(
                    "alice", "barris", "Publiczna linia.", introduces_as="Alicja"
                )
                assert public.status == "accepted"
                report0 = await engine.step()
                assert report0.status == "COMMIT" and report0.degraded is False
                assert report0.dispatch_failures == 0
                secret = await engine.submit_player_message(
                    "alice", "barris", "Prywatna linia.", private=True
                )
                assert secret.status == "accepted"
                report1 = await engine.step()
                assert report1.status == "COMMIT" and report1.degraded is False
                assert report1.dispatch_failures == 0
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    after = await _knows_snapshot(conn.driver)
                    # A Player has no KNOWS edge; no Agent's KNOWS edge/version moved.
                    assert (
                        await _scalar(conn.driver, "MATCH ()-[r:KNOWS]->(p:Player) RETURN count(r)")
                        == 0
                    )
                assert after == before
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())
