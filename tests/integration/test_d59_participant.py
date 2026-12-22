"""D59 integration: participant mode (talk, possession, private speech, spectator) on real Neo4j."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from socius_engine.api import TraceCursor, TraceView, create_engine
from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.config import Settings
from socius_engine.domain import (
    ErrorCode,
    WorldFixture,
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
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
from socius_engine.orchestrator import ConsistencyChecker, ContextBuilder
from socius_engine.simulation import deterministic_uuid

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
AGENTS = ["kael", "barris", "marta"]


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


class _BlockingInference:
    """Inference that blocks the first generate call so host input arrives mid-tick."""

    def __init__(self) -> None:
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.block = True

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
        self.entered.set()
        if self.block:
            await self.release.wait()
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


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


async def _dialogue_rows(driver: Any, summary: str) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (e:Entity:Event {kind: 'dialogue', summary: $summary}) "
        "RETURN e.key AS key, e.actor_key AS actor_key, e.visibility AS visibility, "
        "e.owner_id AS owner_id, e.tick AS tick, e.location_key AS location_key",
        summary=summary,
    )


async def _participant_agents(driver: Any, event_key: str) -> dict[str, str]:
    rows = await _rows(
        driver,
        "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN a.key AS agent, r.role AS role",
        key=event_key,
    )
    return {str(row["agent"]): str(row["role"]) for row in rows}


async def _participant_edges(driver: Any, event_key: str) -> set[tuple[str, tuple[str, ...], str]]:
    rows = await _rows(
        driver,
        "MATCH (x)-[r:PARTICIPATED_IN]->(:Event {key: $key}) "
        "RETURN x.key AS key, labels(x) AS labels, r.role AS role",
        key=event_key,
    )
    return {(str(row["key"]), tuple(row["labels"]), str(row["role"])) for row in rows}


async def _prompt_for(repo: GraphRepository, agent: str, tick: int) -> tuple[str, set[str]]:
    ctx = await repo.ego_subgraph(agent, tick, depth=3, allowed_visibility=["PUBLIC"])
    tasks = await repo.open_tasks(agent)
    events = await repo.recent_events(agent, tick)
    built = ContextBuilder(budget_tokens=2400).build(
        ctx, agent_key=agent, tasks=tasks, events=events
    )
    return built.text, {node.key for node in ctx.nodes}


def test_player_talk_event_witness_prompt_invariants_and_replay(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            conn = Neo4jConnection(uri, "neo4j", "testpass")
            async with conn:
                await _move_agent(conn.driver, "marta", "karczma", 0)
            message = "Cześć Barris, tu Alice z karczmy."
            inference = _RecordingInference()
            trace_path = tmp_path / "talk.jsonl"
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=trace_path,
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                receipt = await engine.submit_player_message("alice", "barris", message)
                assert receipt.status == "accepted" and receipt.queued is True
                assert receipt.target_tick == 0
                assert receipt.decision_id == __import__("uuid").UUID(
                    deterministic_uuid(
                        engine.session_id,
                        "player-talk",
                        "0",
                        "alice",
                        "barris",
                        "public",
                        message,
                        "decision",
                    )
                )
                report = await engine.step()
                assert report.tick_id == 0 and report.degraded is False
                talk_commands = [
                    c for c in report.commands if c.agent_id == player_key_for("alice")
                ]
                assert [(c.agent_id, c.action.type) for c in talk_commands] == [
                    (player_key_for("alice"), "SPEAK_TO")
                ]
                outcome = report.player_outcomes[0]
                assert outcome.status == "accepted" and outcome.event_key is not None
                assert outcome.decision_id == receipt.decision_id

                # The target was woken at this tick and its prompt names the human speaker.
                prompt = inference.prompts[(0, "barris")]
                assert message in prompt
                assert any(
                    line.startswith("ZDARZ t=0") and player_key_for("alice") in line
                    for line in prompt.splitlines()
                )
                assert f"AGENT a:{player_key_for('alice')}" not in prompt

                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    events = await _dialogue_rows(conn.driver, message)
                    assert len(events) == 1
                    event = events[0]
                    assert event["actor_key"] == player_key_for("alice")
                    assert event["visibility"] == "PUBLIC" and event["owner_id"] is None
                    assert event["location_key"] == "karczma"
                    event_key = str(event["key"])
                    assert await _participant_agents(conn.driver, event_key) == {
                        "barris": "listener",
                        "kael": "witness",
                        "marta": "witness",
                    }
                    edges = await _participant_edges(conn.driver, event_key)
                    assert (player_key_for("alice"), ("Entity", "Player"), "actor") in edges
                    players = await _rows(
                        conn.driver,
                        "MATCH (p:Player) RETURN p.key AS key, labels(p) AS labels",
                    )
                    assert players == [
                        {"key": player_key_for("alice"), "labels": ["Entity", "Player"]}
                    ]
                    agents = await _rows(conn.driver, "MATCH (a:Agent) RETURN a.key AS key")
                    assert {row["key"] for row in agents} == {"kael", "barris", "marta"}
                    repo = GraphRepository(conn.driver)
                    check = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
                    assert check.ok, check.failing_rules

                # Digest-covered command and replay re-commit the same dialogue event.
                saved = tmp_path / "bundle"
                await engine.save_session(saved)
                assert (
                    report.deterministic_digest() == (await engine.rewind(0)).deterministic_digest()
                )
                replayed = engine.reports[0]
                assert [
                    c.action.type
                    for c in replayed.commands
                    if c.agent_id == player_key_for("alice")
                ] == ["SPEAK_TO"]
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    events_after = await _dialogue_rows(conn.driver, message)
                    assert len(events_after) == 1
                    assert events_after[0]["key"] == event_key
                    edges_after = await _participant_edges(conn.driver, event_key)
                    assert (player_key_for("alice"), ("Entity", "Player"), "actor") in edges_after
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_talk_rejected_payloads_and_unbound_do_not_write(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference()
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "reject.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                unbound = await engine.submit_player_message("bob", "barris", "hello")
                assert unbound.status == "rejected" and unbound.reason == "unbound_client"
                empty = await engine.submit_player_message("alice", "barris", "")
                assert empty.status == "rejected" and empty.reason.startswith("E_SCHEMA")
                oversize = await engine.submit_player_message("alice", "barris", "x" * 1201)
                assert oversize.status == "rejected" and oversize.reason.startswith("E_SCHEMA")
                leak = await engine.submit_player_message("alice", "barris", "MATCH (n) RETURN n")
                assert leak.status == "rejected" and leak.reason == ErrorCode.E_CYPHER_LEAK.value
                report = await engine.step()
                assert report.player_outcomes == ()
                assert report.commands == ()
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    assert (
                        await _scalar(
                            conn.driver,
                            "MATCH (e:Event {kind: 'dialogue'}) WHERE e.actor_key STARTS WITH 'player:' RETURN count(e)",
                        )
                        == 0
                    )
                    assert await _scalar(conn.driver, "MATCH (p:Player) RETURN count(p)") == 0
                    assert await _scalar(conn.driver, "MATCH (a:Agent) RETURN count(a)") == 3
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_talk_wakes_cooled_target_and_inflight_submissions_queue(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference()
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "wake.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                # Tick 0: external event wakes kael+barris; both WAIT and enter cooldown.
                engine.submit_external_event(
                    summary="sygnał", actor_id="kael", target_ids=("barris",)
                )
                first = await engine.step()
                assert {"kael", "barris"} <= {a.agent_id for a in first.agents}
                await engine.submit_player_message("alice", "barris", "Barris, wracaj do rozmowy.")
                second = await engine.step()
                # Barris was in cooldown, but the human message wakes it at tick 1.
                assert "barris" in {a.agent_id for a in second.agents}
                assert "Barris, wracaj do rozmowy." in inference.prompts[(1, "barris")]
            finally:
                await engine.close()

            # In-flight submission: queued for tick+1, never applied mid-tick.
            blocking = _BlockingInference()
            engine2 = await create_engine(
                settings=settings,
                adapter="null",
                inference=blocking,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "inflight.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine2.bind_client("alice", "kael")
                engine2.submit_external_event(
                    summary="wake", actor_id="kael", target_ids=("barris",)
                )
                task = asyncio.create_task(engine2.step())
                await asyncio.wait_for(blocking.entered.wait(), timeout=5)
                talk = await engine2.submit_player_message(
                    "alice", "barris", "Wiadomość w trakcie tury."
                )
                action = await engine2.submit_player_action(
                    "alice",
                    {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
                )
                assert talk.status == "queued" and talk.queued is True
                assert talk.target_tick == 1
                assert action.status == "queued" and action.queued is True
                assert action.target_tick == 1
                blocking.release.set()
                first = await asyncio.wait_for(task, timeout=5)
                assert first.tick_id == 0
                assert first.player_outcomes == ()
                assert not any(
                    c.action.type == "SPEAK_TO" and "Wiadomość w trakcie" in c.action.dialogue
                    for c in first.commands
                    if hasattr(c.action, "dialogue")
                )
                blocking.block = False
                second = await engine2.step()
                assert second.tick_id == 1
                assert [(o.kind, o.status) for o in second.player_outcomes] == [
                    ("dialogue", "accepted"),
                    ("action", "accepted"),
                ]
                assert any(
                    c.action.type == "SPEAK_TO" and c.action.dialogue == "Wiadomość w trakcie tury."
                    for c in second.commands
                )
                kael_reports = [a for a in second.agents if a.agent_id == "kael"]
                assert len(kael_reports) == 1
                assert kael_reports[0].inference_attempts == 0
            finally:
                await engine2.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_possession_actions_replace_s1_turn_with_several_action_types(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference()
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "possess.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("bob", "kael")
                # tick 0: WAIT possession replaces kael's S1 turn (no model call).
                wait_receipt = await engine.submit_player_action(
                    "bob", {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
                )
                assert wait_receipt.status == "accepted" and wait_receipt.target_tick == 0
                tick0 = await engine.step()
                assert (0, "kael") not in inference.calls
                assert [a.action_type for a in tick0.agents if a.agent_id == "kael"] == ["WAIT"]
                assert [c.action.type for c in tick0.commands if c.agent_id == "kael"] == ["WAIT"]
                assert tick0.player_outcomes[0].status == "accepted"

                # tick 1: SPEAK_TO possession (agent speaks as itself through T2).
                speak_receipt = await engine.submit_player_action(
                    "bob",
                    {
                        "type": "SPEAK_TO",
                        "target_agent_id": "a:barris",
                        "dialogue": "Cześć Barris, mówi Kael.",
                        "rationale": "mówię",
                    },
                )
                assert speak_receipt.status == "accepted"
                tick1 = await engine.step()
                assert (1, "kael") not in inference.calls
                assert [a.action_type for a in tick1.agents if a.agent_id == "kael"] == ["SPEAK_TO"]
                command1 = next(c for c in tick1.commands if c.agent_id == "kael")
                assert command1.action.type == "SPEAK_TO"
                assert command1.action.dialogue == "Cześć Barris, mówi Kael."
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    assert (
                        await _scalar(
                            conn.driver,
                            "MATCH (e:Event {summary: 'Cześć Barris, mówi Kael.'}) "
                            "RETURN e.actor_key",
                        )
                        == "kael"
                    )

                # tick 2: BEGIN_TASK possession writes the normal task transition.
                begin_receipt = await engine.submit_player_action(
                    "bob",
                    {"type": "BEGIN_TASK", "task_id": "t_seed_debt", "rationale": "zaczynam"},
                )
                assert begin_receipt.status == "accepted"
                tick2 = await engine.step()
                assert (2, "kael") not in inference.calls
                assert [a.action_type for a in tick2.agents if a.agent_id == "kael"] == [
                    "BEGIN_TASK"
                ]
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    assert (
                        await _scalar(
                            conn.driver, "MATCH (t:Task {key:'t_seed_debt'}) RETURN t.status"
                        )
                        == "in_progress"
                    )

                # tick 3: no player action -> kael turns normally through the model.
                engine.submit_external_event(summary="obudź", actor_id="kael", target_ids=("kael",))
                tick3 = await engine.step()
                assert (3, "kael") in inference.calls
                kael3 = [a for a in tick3.agents if a.agent_id == "kael"]
                assert len(kael3) == 1 and kael3[0].inference_attempts >= 1
                assert kael3[0].decision_id != wait_receipt.decision_id

                # tick 4: MOVE_TO possession commits the D49 journey.
                move_receipt = await engine.submit_player_action(
                    "bob",
                    {
                        "type": "MOVE_TO",
                        "target_location_id": "l:rynek",
                        "rationale": "idę",
                    },
                )
                assert move_receipt.status == "accepted"
                tick4 = await engine.step()
                assert (4, "kael") not in inference.calls
                assert [a.action_type for a in tick4.agents if a.agent_id == "kael"] == ["MOVE_TO"]
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    row = (
                        await _rows(
                            conn.driver,
                            "MATCH (a:Agent {key:'kael'}) "
                            "RETURN a.moving_to AS moving_to, a.arrival_tick AS arrival_tick",
                        )
                    )[0]
                    assert row == {"moving_to": "rynek", "arrival_tick": 6}

                # While in transit the same validators refuse a possessed action.
                in_transit = await engine.submit_player_action(
                    "bob", {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
                )
                assert in_transit.status == "rejected"
                assert in_transit.reason == ErrorCode.E_IN_TRANSIT.value
                assert engine._pending_player == []
                # One actor per agent per tick: a second pending possession action conflicts.
                engine.submit_external_event(
                    summary="czekaj", actor_id="kael", target_ids=("kael",)
                )
                # (kael is in transit until tick 6; move to tick 6 via steps)
                await engine.step()
                await engine.step()
                await engine.step()
                first = await engine.submit_player_action(
                    "bob", {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
                )
                assert first.status in {"accepted", "queued"}
                second = await engine.submit_player_action(
                    "bob",
                    {
                        "type": "SPEAK_TO",
                        "target_agent_id": "a:barris",
                        "dialogue": "Druga akcja",
                        "rationale": "mówię",
                    },
                )
                assert second.status == "rejected" and second.reason == "pending_conflict"
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_concurrent_player_admission_is_atomic_and_never_drops_turns(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            # Overflow cap=1: two distinct concurrent submissions cannot both be admitted.
            overflow = await create_engine(
                settings=settings,
                adapter="null",
                inference=_RecordingInference(),
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "overflow.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
                max_pending_external_events=1,
            )
            try:
                overflow.bind_client("bob", "kael")
                overflow.bind_client("ann", "barris")
                first, second = await asyncio.gather(
                    overflow.submit_player_action(
                        "bob", {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
                    ),
                    overflow.submit_player_action(
                        "ann", {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
                    ),
                )
                assert sorted([first.status, second.status]) == ["accepted", "deferred"]
                deferred = next(
                    receipt for receipt in (first, second) if receipt.status == "deferred"
                )
                assert deferred.reason == "queue_full"
            finally:
                await overflow.close()

            inference = _RecordingInference()
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "concurrent.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("bob", "kael")
                wait_action = {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
                speak_action = {
                    "type": "SPEAK_TO",
                    "target_agent_id": "a:barris",
                    "dialogue": "Równoległa mowa Kaela.",
                    "rationale": "mówię",
                }
                wait_receipt, speak_receipt = await asyncio.gather(
                    engine.submit_player_action("bob", wait_action),
                    engine.submit_player_action("bob", speak_action),
                )
                assert sorted([wait_receipt.status, speak_receipt.status]) == [
                    "accepted",
                    "rejected",
                ]
                rejected = wait_receipt if wait_receipt.status == "rejected" else speak_receipt
                accepted = speak_receipt if rejected is wait_receipt else wait_receipt
                assert rejected.reason == "pending_conflict"
                assert accepted.status in {"accepted", "queued"}
                report0 = await engine.step()
                assert report0.tick_id == 0
                assert len(report0.player_outcomes) == 1
                outcome0 = report0.player_outcomes[0]
                assert outcome0.kind == "action" and outcome0.status == "accepted"
                assert outcome0.decision_id == accepted.decision_id
                kael_commands = [c for c in report0.commands if c.agent_id == "kael"]
                assert len(kael_commands) == 1
                assert kael_commands[0].action.type == (
                    "WAIT" if accepted is wait_receipt else "SPEAK_TO"
                )
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    written = await _dialogue_rows(conn.driver, "Równoległa mowa Kaela.")
                    if accepted is speak_receipt:
                        assert len(written) == 1
                    else:
                        assert written == []

                # Concurrent duplicate dialogue at tick 1: one admission and one event.
                message = "Równoległa wiadomość do Barrisa."
                first_talk, second_talk = await asyncio.gather(
                    engine.submit_player_message("bob", "barris", message),
                    engine.submit_player_message("bob", "barris", message),
                )
                assert sorted([first_talk.status, second_talk.status]) == [
                    "accepted",
                    "rejected",
                ]
                rejected_talk = first_talk if first_talk.status == "rejected" else second_talk
                accepted_talk = second_talk if rejected_talk is first_talk else first_talk
                assert rejected_talk.reason == "duplicate_pending"
                assert accepted_talk.status in {"accepted", "queued"}
                report1 = await engine.step()
                assert report1.tick_id == 1
                assert len(report1.player_outcomes) == 1
                talk_outcome = report1.player_outcomes[0]
                assert talk_outcome.kind == "dialogue" and talk_outcome.status == "accepted"
                assert talk_outcome.decision_id == accepted_talk.decision_id
                talk_commands = [
                    c
                    for c in report1.commands
                    if c.agent_id == player_key_for("bob") and c.action.type == "SPEAK_TO"
                ]
                assert len(talk_commands) == 1
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    events = await _dialogue_rows(conn.driver, message)
                    assert len(events) == 1
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_possession_replay_reproduces_live_ticks(neo4j_container: Any, tmp_path: Path) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference()
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "possession-replay.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("bob", "kael")
                submissions = (
                    {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
                    {"type": "BEGIN_TASK", "task_id": "t_seed_debt", "rationale": "zaczynam"},
                    {"type": "MOVE_TO", "target_location_id": "l:rynek", "rationale": "idę"},
                )
                live_reports = []
                for tick, action in enumerate(submissions):
                    receipt = await engine.submit_player_action("bob", action)
                    assert receipt.status == "accepted"
                    report = await engine.step()
                    assert report.tick_id == tick
                    live_reports.append(report)
                assert "kael" not in [agent for _tick, agent in inference.calls]
                live_digests = [report.deterministic_digest() for report in live_reports]
                live_commands = [
                    [
                        (c.agent_id, c.action.type, c.action.model_dump(mode="json"))
                        for c in report.commands
                    ]
                    for report in live_reports
                ]
                live_outcomes = [
                    [(o.kind, o.status, str(o.decision_id)) for o in report.player_outcomes]
                    for report in live_reports
                ]
                assert [
                    [c.action.type for c in report.commands if c.agent_id == "kael"]
                    for report in live_reports
                ] == [["WAIT"], ["BEGIN_TASK"], ["MOVE_TO"]]
                assert [len(report.player_outcomes) for report in live_reports] == [1, 1, 1]
                assert all(
                    outcome.kind == "action" and outcome.status == "accepted"
                    for report in live_reports
                    for outcome in report.player_outcomes
                )
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    live_task_status = await _scalar(
                        conn.driver,
                        "MATCH (t:Task {key: 't_seed_debt'}) RETURN t.status",
                    )
                    live_move = (
                        await _rows(
                            conn.driver,
                            "MATCH (a:Agent {key: 'kael'}) "
                            "RETURN a.moving_to AS moving_to, a.arrival_tick AS arrival_tick",
                        )
                    )[0]
                assert live_task_status == "in_progress"
                assert live_move["moving_to"] == "rynek"
                assert live_move["arrival_tick"] is not None

                saved = tmp_path / "possession-replay-bundle"
                await engine.save_session(saved)
                replayed_last = await engine.rewind(live_reports[-1].tick_id)
                assert replayed_last.deterministic_digest() == live_digests[-1]
                assert [report.tick_id for report in engine.reports] == [0, 1, 2]
                assert [report.deterministic_digest() for report in engine.reports] == live_digests
                replayed_commands = [
                    [
                        (c.agent_id, c.action.type, c.action.model_dump(mode="json"))
                        for c in report.commands
                    ]
                    for report in engine.reports
                ]
                assert replayed_commands == live_commands
                replayed_outcomes = [
                    [(o.kind, o.status, str(o.decision_id)) for o in report.player_outcomes]
                    for report in engine.reports
                ]
                assert replayed_outcomes == live_outcomes
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    replayed_task_status = await _scalar(
                        conn.driver,
                        "MATCH (t:Task {key: 't_seed_debt'}) RETURN t.status",
                    )
                    replayed_move = (
                        await _rows(
                            conn.driver,
                            "MATCH (a:Agent {key: 'kael'}) "
                            "RETURN a.moving_to AS moving_to, a.arrival_tick AS arrival_tick",
                        )
                    )[0]
                assert replayed_task_status == live_task_status
                assert replayed_move == live_move
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_possession_validator_refusals_writes_nothing_and_matches_agent_refusal(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference(
                {
                    (1, "kael"): {
                        "type": "SPEAK_TO",
                        "target_agent_id": "a:kael",
                        "dialogue": "sam do siebie",
                        "rationale": "mówię",
                    },
                    (2, "marta"): {
                        "type": "COMPLETE_TASK",
                        "task_id": "t_seed_herbs",
                        "outcome": "SUCCESS",
                        "rationale": "kończę",
                    },
                }
            )
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=tmp_path / "refuse.jsonl",
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                engine.bind_client("bob", "marta")
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    events_before = await _scalar(conn.driver, "MATCH (e:Event) RETURN count(e)")
                    kael_gold_before = await _scalar(
                        conn.driver, "MATCH (a:Agent {key:'kael'}) RETURN a.gold"
                    )

                co_loc = await engine.submit_player_action(
                    "alice",
                    {
                        "type": "PAY_GOLD",
                        "target_agent_id": "a:marta",
                        "amount": 1,
                        "rationale": "płacę",
                    },
                )
                assert co_loc.status == "rejected"
                assert co_loc.reason == ErrorCode.E_NOT_CO_LOCATED.value
                self_target = await engine.submit_player_action(
                    "alice",
                    {
                        "type": "SPEAK_TO",
                        "target_agent_id": "a:kael",
                        "dialogue": "sam do siebie",
                        "rationale": "mówię",
                    },
                )
                assert self_target.status == "rejected"
                assert self_target.reason == ErrorCode.E_SELF_TARGET.value
                unknown = await engine.submit_player_action(
                    "alice",
                    {
                        "type": "MOVE_TO",
                        "target_location_id": "l:nowhere",
                        "rationale": "idę",
                    },
                )
                assert unknown.status == "rejected"
                assert unknown.reason == ErrorCode.E_REF_UNKNOWN_NODE.value
                assert engine._pending_player == []
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    assert (
                        await _scalar(conn.driver, "MATCH (e:Event) RETURN count(e)")
                        == events_before
                    )
                    assert (
                        await _scalar(conn.driver, "MATCH (a:Agent {key:'kael'}) RETURN a.gold")
                        == kael_gold_before
                    )

                # Task condition refusal: marta starts t_seed_herbs, then completing SUCCESS is
                # refused while item_at(i_ziola, rynek) is unmet; the task stays in_progress.
                begin = await engine.submit_player_action(
                    "bob",
                    {"type": "BEGIN_TASK", "task_id": "t_seed_herbs", "rationale": "zaczynam"},
                )
                assert begin.status == "accepted"
                await engine.step()
                condition = await engine.submit_player_action(
                    "bob",
                    {
                        "type": "COMPLETE_TASK",
                        "task_id": "t_seed_herbs",
                        "outcome": "SUCCESS",
                        "rationale": "kończę",
                    },
                )
                assert condition.status == "rejected"
                assert condition.reason == ErrorCode.E_TASK_REQUIREMENT_UNMET.value
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    assert (
                        await _scalar(
                            conn.driver, "MATCH (t:Task {key:'t_seed_herbs'}) RETURN t.status"
                        )
                        == "in_progress"
                    )
                assert condition.reason == ErrorCode.E_TASK_REQUIREMENT_UNMET.value
                assert co_loc.reason == ErrorCode.E_NOT_CO_LOCATED.value

                # Agent parity: the same invalid actions through normal agent turns are refused
                # with the same typed code and write nothing.
                engine.submit_external_event(
                    summary="obudź kaela", actor_id="kael", target_ids=("kael",)
                )
                tick1 = await engine.step()
                assert tick1.tick_id == 1
                kael_report = next(a for a in tick1.agents if a.agent_id == "kael")
                assert kael_report.degraded is True
                kael_code = str(kael_report.fallback_reason).split(":", 1)[0]
                assert kael_code == ErrorCode.E_SELF_TARGET.value
                assert self_target.reason == kael_code
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    assert await _dialogue_rows(conn.driver, "sam do siebie") == []
                    task_before = (
                        await _rows(
                            conn.driver,
                            "MATCH (t:Task {key: 't_seed_herbs'}) RETURN properties(t) AS props",
                        )
                    )[0]["props"]

                engine.submit_external_event(
                    summary="obudź martę", actor_id="marta", target_ids=("marta",)
                )
                tick2 = await engine.step()
                assert tick2.tick_id == 2
                marta_report = next(a for a in tick2.agents if a.agent_id == "marta")
                assert marta_report.degraded is True
                marta_code = str(marta_report.fallback_reason).split(":", 1)[0]
                assert marta_code == ErrorCode.E_TASK_REQUIREMENT_UNMET.value
                assert condition.reason == marta_code
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    task_after = (
                        await _rows(
                            conn.driver,
                            "MATCH (t:Task {key: 't_seed_herbs'}) RETURN properties(t) AS props",
                        )
                    )[0]["props"]
                    assert task_after == task_before
                    assert task_after["status"] == "in_progress"
                    assert (
                        await _scalar(
                            conn.driver,
                            "MATCH (e:Event) WHERE e.kind = 'task_update' AND e.summary CONTAINS 'ukończone pomyślnie' RETURN count(e)",
                        )
                        == 0
                    )
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_private_speech_suppresses_witnesses_stimulus_and_third_party_visibility(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            conn = Neo4jConnection(uri, "neo4j", "testpass")
            async with conn:
                await _move_agent(conn.driver, "marta", "karczma", 0)
            inference = _RecordingInference()
            trace_path = tmp_path / "private.jsonl"
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=trace_path,
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                secret = "Sekret dla Barrisa: hasło to żubr."
                receipt = await engine.submit_player_message(
                    "alice", "barris", secret, private=True
                )
                assert receipt.status == "accepted"
                report = await engine.step()
                assert report.player_outcomes[0].status == "accepted"
                # Host trace remains authoritative and discloses the private line (A7).
                assert any(
                    c.action.type == "SPEAK_TO" and c.action.dialogue == secret
                    for c in report.commands
                )
                trace_row = json.loads(trace_path.read_text(encoding="utf-8").splitlines()[0])
                assert any(
                    command["action"].get("type") == "SPEAK_TO"
                    and command["action"].get("dialogue") == secret
                    for command in trace_row["commands"]
                )

                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    events = await _dialogue_rows(conn.driver, secret)
                    assert len(events) == 1
                    event = events[0]
                    assert event["visibility"] == "PRIVATE"
                    assert event["owner_id"] == "barris"
                    assert event["actor_key"] == player_key_for("alice")
                    edges = await _participant_edges(conn.driver, str(event["key"]))
                    assert edges == {
                        (player_key_for("alice"), ("Entity", "Player"), "actor"),
                        ("barris", ("Entity", "Agent"), "listener"),
                    }
                    assert "marta" not in await _participant_agents(conn.driver, str(event["key"]))
                    # Listener sees the line; non-participants' slices/prompts never do.
                    repo = GraphRepository(conn.driver)
                    barris_prompt, barris_keys = await _prompt_for(repo, "barris", 1)
                    assert str(event["key"]) in barris_keys
                    assert secret in barris_prompt
                    for outsider in ("marta", "kael"):
                        prompt, keys = await _prompt_for(repo, outsider, 1)
                        assert str(event["key"]) not in keys
                        assert secret not in prompt
                    check = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
                    assert check.ok, check.failing_rules
                assert secret in inference.prompts[(0, "barris")]
                assert secret not in "\n".join(
                    text
                    for (tick, agent), text in inference.prompts.items()
                    if agent != "barris" or tick != 0
                )

                # Next-tick stimulus reaches the listener only (no witness stimulus).
                stimuli = await engine.tick_engine.event_queue.freeze(1)
                assert len(stimuli) == 1
                assert stimuli[0].kind == "AGENT_SPEECH"
                assert stimuli[0].actor_id == player_key_for("alice")
                assert stimuli[0].target_ids == ("barris",)
                assert stimuli[0].payload == {"summary": secret[:200]}

                # Private possession SPEAK_TO uses the same suppression on T2 (agent actor).
                private_possession = "Cichy przekaz Kaela do Barrisa."
                action_receipt = await engine.submit_player_action(
                    "alice",
                    {
                        "type": "SPEAK_TO",
                        "target_agent_id": "a:barris",
                        "dialogue": private_possession,
                        "rationale": "mówię cicho",
                    },
                    private=True,
                )
                assert action_receipt.status == "accepted"
                second = await engine.step()
                assert second.tick_id == 1
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    events2 = await _dialogue_rows(conn.driver, private_possession)
                    assert len(events2) == 1
                    event2 = events2[0]
                    assert event2["visibility"] == "PRIVATE"
                    assert event2["owner_id"] == "barris"
                    assert event2["actor_key"] == "kael"
                    assert await _participant_agents(conn.driver, str(event2["key"])) == {
                        "kael": "actor",
                        "barris": "listener",
                    }
                    assert "marta" not in await _participant_agents(conn.driver, str(event2["key"]))
                    repo = GraphRepository(conn.driver)
                    for outsider in ("marta",):
                        prompt, keys = await _prompt_for(repo, outsider, 2)
                        assert str(event2["key"]) not in keys
                        assert private_possession not in prompt
                    # C12 now explicitly catches PRIVATE without owner_id.
                    async with conn.driver.session() as session:
                        await session.run(
                            "CREATE (:Entity:Event {key: 'e_d59_bad_private', id: 'bad_private', "
                            "label: 'Event', kind: 'dialogue', tick: 2, summary: 'x', "
                            "actor_key: 'kael', visibility: 'PRIVATE', version: 1, "
                            "created_tick: 2, updated_tick: 2})"
                        )
                    bad = await repo.run_check("C12_visibility_null")
                    assert any(row.get("problem") == "missing_owner_id" for row in bad)
                    async with conn.driver.session() as session:
                        await session.run("MATCH (e {key: 'e_d59_bad_private'}) DETACH DELETE e")
                    check = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
                    assert check.ok, check.failing_rules
                stimuli2 = await engine.tick_engine.event_queue.freeze(2)
                assert len(stimuli2) == 1
                assert stimuli2[0].target_ids == ("barris",)

                # Public talk still has witnesses (existing witness model unchanged).
                public = "Publiczna wiadomość do Barrisa."
                await engine.submit_player_message("alice", "barris", public)
                await engine.step()
                conn = Neo4jConnection(uri, "neo4j", "testpass")
                async with conn:
                    pub = (await _dialogue_rows(conn.driver, public))[0]
                    assert pub["visibility"] == "PUBLIC"
                    assert await _participant_agents(conn.driver, str(pub["key"])) == {
                        "barris": "listener",
                        "kael": "witness",
                        "marta": "witness",
                    }
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())


def test_spectator_reads_full_trace_but_has_no_participant_write_path(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uri = neo4j_container.get_connection_url()
    settings = _settings(uri, tmp_path)

    async def _run() -> None:
        await _reseed(uri)
        try:
            inference = _RecordingInference()
            trace_path = tmp_path / "spectator.jsonl"
            engine = await create_engine(
                settings=settings,
                adapter="null",
                inference=inference,
                scenario="demo",
                seed=42,
                trace_path=trace_path,
                mock=True,
                batch_size=1,
                interactive=True,
            )
            try:
                engine.bind_client("alice", "kael")
                secret = "Prywatna linia widoczna w host trace."
                await engine.submit_player_message("alice", "barris", secret, private=True)
                first = await engine.step()

                # Unbound client is a spectator: no Player, no possession/talk, no write path.
                assert engine.player_for_client("spectator") is None
                denied_talk = await engine.submit_player_message("spectator", "barris", "hi")
                denied_action = await engine.submit_player_action(
                    "spectator", {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"}
                )
                assert denied_talk.status == "rejected"
                assert denied_talk.reason == "unbound_client"
                assert denied_action.status == "rejected"
                assert denied_action.reason == "unbound_client"
                # The D54/D58 ingress remains the only client write and stays receipted.
                ingress = engine.submit_external_event(
                    summary="spectator signal", client_id="spectator"
                )
                assert ingress.status == "accepted"
                second = await engine.step()
                assert [r.client_id for r in second.external_events] == ["spectator"]

                with TraceView(trace_path, session_id=engine.session_id) as view:
                    page = view.read_after(TraceCursor(engine.session_id, -1), limit=10)
                    assert [row.tick_id for row in page.rows] == [0, 1]
                    first_row = page.rows[0]
                    assert first_row.deterministic_digest() == first.deterministic_digest()
                    # Spectator sees the full authoritative trace, private content included.
                    assert any(
                        c.action.type == "SPEAK_TO" and c.action.dialogue == secret
                        for c in first_row.commands
                    )
                    assert view.world_state().tick == 1
            finally:
                await engine.close()
        finally:
            await _cleanup(uri)

    asyncio.run(_run())
