"""D60 integration: coordinate adapter parity, payload inertness and graph purity."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from socius_engine.domain import (
    DispatchCommand,
    ObservationEvent,
    WorldFixture,
)
from socius_engine.graph import GraphRAGRetriever, GraphRepository, load_fixture
from socius_engine.graph.maintenance import reset_world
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
from socius_engine.simulation import (
    CoordinateReferenceAdapter,
    ScriptedAdapter,
    WorldCommand,
)
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
SESSION = "d60"
COORDINATES: dict[str, tuple[float, float, float]] = {
    "karczma": (1.25, 2.5, 3.75),
    "rynek": (11.5, 22.5, 33.5),
}
FORBIDDEN_KEYS = {
    "position",
    "coordinates",
    "coord",
    "target_position",
    "x",
    "y",
    "z",
}


def _payload(agent: str, action: dict[str, Any]) -> str:
    return json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": SESSION,
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": action,
            "rationale": "ruch",
        },
        ensure_ascii=False,
    )


def _move(agent: str, destination: str = "l:rynek") -> str:
    return _payload(
        agent,
        {"type": "MOVE_TO", "target_location_id": destination, "rationale": "idę"},
    )


def _wait(agent: str) -> str:
    return _payload(
        agent,
        {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
    )


def _event(agent: str, tick: int) -> ObservationEvent:
    return ObservationEvent(
        event_id=UUID(int=100 + tick),
        session_id=SESSION,
        tick_id=tick,
        occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
        kind="AGENT_SPEECH",
        source="adapter",
        actor_id=agent,
    )


class _RecordingMockInference(MockInference):
    def __init__(self, responses: list[str]) -> None:
        super().__init__(responses)
        self.calls: list[list[dict[str, str]]] = []

    async def generate(self, messages: Any, **kwargs: Any) -> Any:
        self.calls.append([dict(message) for message in messages])
        return await super().generate(messages, **kwargs)


class _HostTargetPositionExecutor(ActionExecutor):
    """A host executor that enriches MOVE WorldCommands with optional host geometry payload."""

    def to_world_command(self, command: DispatchCommand) -> WorldCommand:
        world = super().to_world_command(command)
        if world.action_type != "MOVE":
            return world
        payload = dict(world.payload)
        payload["target_position"] = [77.0, 88.0, 99.0]
        payload["host_only_key"] = {"ignored": True}
        return replace(world, payload=payload)


async def _rows(driver: Any, query: str, **params: object) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _agent_props(driver: Any, agent: str) -> dict[str, Any]:
    rows = await _rows(
        driver,
        "MATCH (a:Agent {key: $agent}) RETURN properties(a) AS props",
        agent=agent,
    )
    return dict(rows[0]["props"])


async def _open_locations(driver: Any, agent: str) -> list[str]:
    rows = await _rows(
        driver,
        "MATCH (:Agent {key: $agent})-[r:LOCATED_IN]->(l:Location) "
        "WHERE r.valid_to_tick IS NULL RETURN l.key AS key ORDER BY l.key",
        agent=agent,
    )
    return [str(row["key"]) for row in rows]


async def _graph_property_keys(driver: Any) -> set[str]:
    node_keys = {
        str(row["key"])
        for row in await _rows(
            driver,
            "MATCH (n) UNWIND keys(n) AS k RETURN DISTINCT k AS key",
        )
    }
    rel_keys = {
        str(row["key"])
        for row in await _rows(
            driver,
            "MATCH ()-[r]->() UNWIND keys(r) AS k RETURN DISTINCT k AS key",
        )
    }
    return node_keys | rel_keys


async def _graph_values_text(driver: Any) -> str:
    node_rows = await _rows(driver, "MATCH (n) RETURN properties(n) AS p ORDER BY n.key")
    rel_rows = await _rows(driver, "MATCH ()-[r]->() RETURN properties(r) AS p ORDER BY r.key")
    return json.dumps(
        {
            "nodes": [row["p"] for row in node_rows],
            "rels": [row["p"] for row in rel_rows],
        },
        sort_keys=True,
        default=str,
    )


async def _run_flow(
    driver: Any,
    tmp_path: Path,
    *,
    adapter: Any,
    executor: ActionExecutor,
    trace_name: str,
) -> dict[str, Any]:
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await reset_world(driver)
    await load_fixture(driver, fixture)
    repo = GraphRepository(driver)
    inference = _RecordingMockInference([_move("kael"), _wait("kael")])
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=inference,
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=executor,
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=SESSION,
    )
    queue = EventQueue()
    queue.ingest(_event("kael", 0))
    queue.ingest(_event("kael", 2))
    await adapter.initialize_world(fixture.model_dump(mode="json", by_alias=True), seed=42)
    trace_path = tmp_path / trace_name
    trace = TraceWriter(trace_path)
    engine = TickEngine(
        adapter=adapter,
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=["kael", "barris", "marta"],
        session_id=SESSION,
        repository=repo,
        writer=Writer(driver),
        turn_runner=runner,
        enable_planner=False,
    )
    reports = []
    try:
        for tick in (0, 1, 2):
            reports.append(await engine.run_tick(tick))
    finally:
        trace.close()
    return {
        "reports": reports,
        "prompts": inference.calls,
        "digests": [report.deterministic_digest() for report in reports],
        "trace_text": trace_path.read_text(encoding="utf-8"),
        "agent_props": await _agent_props(driver, "kael"),
        "open_locations": await _open_locations(driver, "kael"),
        "graph_keys": await _graph_property_keys(driver),
        "graph_values": await _graph_values_text(driver),
        "position": (
            adapter.agent_position("kael") if hasattr(adapter, "agent_position") else None
        ),
    }


async def test_coordinate_adapter_prompt_and_digest_parity_with_scripted_adapter(
    seeded: Any, tmp_path: Path
) -> None:
    baseline = await _run_flow(
        seeded,
        tmp_path,
        adapter=ScriptedAdapter(),
        executor=ActionExecutor(),
        trace_name="baseline.jsonl",
    )
    coordinate_adapter = CoordinateReferenceAdapter(coordinates=COORDINATES)
    coordinate = await _run_flow(
        seeded,
        tmp_path,
        adapter=coordinate_adapter,
        executor=ActionExecutor(),
        trace_name="coordinate.jsonl",
    )

    # Identical prompts and digests with and without the coordinate adapter.
    assert coordinate["prompts"]
    assert coordinate["prompts"] == baseline["prompts"]
    assert coordinate["digests"] == baseline["digests"]
    assert [r.recorded_digest for r in coordinate["reports"]] == [
        r.recorded_digest for r in baseline["reports"]
    ]
    assert [r.status for r in coordinate["reports"]] == ["COMMIT", "COMMIT", "COMMIT"]
    assert all(r.adapter_failures == () for r in coordinate["reports"])
    assert all(r.dispatch_failures == 0 for r in coordinate["reports"])

    # The graph still owns movement/topology/arrival: departure at tick 0, in-transit at tick 1,
    # arrival before activation at tick 2 (unchanged by the coordinate adapter).
    depart, in_transit, arrive = coordinate["reports"]
    assert [a.action_type for a in depart.agents if a.agent_id == "kael"] == ["MOVE_TO"]
    assert [a for a in in_transit.agents if a.agent_id == "kael"] == []
    assert [a.action_type for a in arrive.agents if a.agent_id == "kael"] == ["WAIT"]
    assert coordinate["open_locations"] == baseline["open_locations"] == ["rynek"]
    assert coordinate["agent_props"].get("moving_to") is None
    assert coordinate["agent_props"].get("arrival_tick") is None
    assert coordinate["position"] == COORDINATES["rynek"]

    # Coordinates never enter the trace, reports or graph.
    for result in (baseline, coordinate):
        assert not (result["graph_keys"] & FORBIDDEN_KEYS)
    for token in ("11.5", "22.5", "33.5", "coordinates", "target_position", "position"):
        assert token not in coordinate["trace_text"]
        assert token not in coordinate["graph_values"]
    assert "11.5" not in json.dumps(
        [report.model_dump(mode="json") for report in coordinate["reports"]], sort_keys=True
    )


async def test_host_supplied_target_position_payload_is_tolerated_and_digest_inert(
    seeded: Any, tmp_path: Path
) -> None:
    normal = await _run_flow(
        seeded,
        tmp_path,
        adapter=CoordinateReferenceAdapter(coordinates=COORDINATES),
        executor=ActionExecutor(),
        trace_name="normal.jsonl",
    )
    injected = await _run_flow(
        seeded,
        tmp_path,
        adapter=CoordinateReferenceAdapter(coordinates=COORDINATES),
        executor=_HostTargetPositionExecutor(),
        trace_name="injected.jsonl",
    )

    assert injected["prompts"] == normal["prompts"]
    assert injected["digests"] == normal["digests"]

    def _command_keys(reports: list[Any]) -> list[list[tuple[Any, ...]]]:
        return [
            [
                (
                    command.command_id,
                    command.decision_id,
                    command.idempotency_key,
                    command.action,
                )
                for command in report.commands
            ]
            for report in reports
        ]

    assert _command_keys(injected["reports"]) == _command_keys(normal["reports"])
    assert injected["open_locations"] == normal["open_locations"] == ["rynek"]
    assert {k: v for k, v in injected["agent_props"].items() if k != "id"} == {
        k: v for k, v in normal["agent_props"].items() if k != "id"
    }

    # The adapter consumed the host-supplied point privately; the normal run used its own map.
    assert normal["position"] == COORDINATES["rynek"]
    assert injected["position"] == (77.0, 88.0, 99.0)

    # The payload key is inert to trace/report/graph state.
    for token in ("77.0", "88.0", "99.0", "target_position", "host_only_key"):
        assert token not in injected["trace_text"]
        assert token not in injected["graph_values"]
    assert not (injected["graph_keys"] & FORBIDDEN_KEYS)
