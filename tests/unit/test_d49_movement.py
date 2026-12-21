"""D49 unit tests: routes, validation codes, context exits, activation and arrival wiring."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest

from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    CognitiveState,
    ErrorCode,
    InteractWith,
    MoveTo,
    PayGold,
    RouteEdge,
    TickReport,
    TurnRejected,
    WorldFixture,
    find_route,
)
from socius_engine.graph.queries import (
    check_query,
    read_query,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.graph.writer import TEMPLATE_BY_KIND, Writer
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ActivationScheduler,
    AgentSignals,
    ContextBuilder,
    EventQueue,
    SemanticValidator,
    TickEngine,
    TurnRunner,
)
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.tick_engine import (
    MOVE_LEASE_OWNER,
    MOVE_TURN_NAMESPACE,
)
from socius_engine.orchestrator.turn import SYSTEM_PROMPT
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")


def _ctx(*, transit: bool = False) -> GraphContext:
    agent_props: dict[str, Any] = {"name": "Kael", "visibility": "PUBLIC"}
    if transit:
        agent_props.update({"moving_to": "rynek", "arrival_tick": 2, "moving_from": "karczma"})
    nodes = (
        GraphNode(key="kael", label="Agent", props=agent_props),
        GraphNode(key="barris", label="Agent", props={"name": "Barris", "gold": 5}),
        GraphNode(key="marta", label="Agent", props={"name": "Marta", "gold": 5}),
        GraphNode(key="karczma", label="Location", props={"name": "Karczma"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek"}),
        GraphNode(key="i_noz", label="Item", props={"name": "nóż"}),
        GraphNode(key="t_seed_debt", label="Task", props={"status": "open"}),
    )
    edges: tuple[GraphEdge, ...] = ()
    if not transit:
        edges = (
            GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="marta", target="rynek", props={}),
            GraphEdge(type="OWNS", source="kael", target="i_noz", props={}),
        )
    return GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=1,
        nodes=nodes,
        edges=edges,
    )


def _decision(action: Any, *, agent: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000001"),
        session_id="d49",
        tick_id=1,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        rationale="ruch",
    )


def _raw_fixture() -> dict[str, Any]:
    return copy.deepcopy(json.loads(WORLD.read_text(encoding="utf-8")))


# -- A1: fixture / CONNECTS validation ----------------------------------------


def test_demo_fixture_declares_one_connects_edge_with_ticks():
    fixture = WorldFixture.model_validate(_raw_fixture())
    connects = [edge for edge in fixture.edges if edge.type == "CONNECTS"]
    assert len(connects) == 1
    edge = connects[0]
    assert {edge.from_key, edge.to} == {"karczma", "rynek"}
    assert edge.travel_ticks == 2 and edge.since_tick == 0


@pytest.mark.parametrize(
    "mutator",
    [
        lambda raw: raw["edges"][-1].pop("travel_ticks"),
        lambda raw: raw["edges"][-1].__setitem__("travel_ticks", 0),
        lambda raw: raw["edges"][-1].__setitem__("travel_ticks", 11),
        lambda raw: raw["edges"][-1].__setitem__("travel_ticks", True),
        lambda raw: raw["edges"][-1].__setitem__("travel_ticks", False),
        lambda raw: raw["edges"][-1].__setitem__("travel_ticks", "2"),
        lambda raw: raw["edges"][-1].__setitem__("from", "nowhere"),
        lambda raw: raw["edges"][-1].__setitem__("to", "nowhere"),
        lambda raw: raw["edges"][-1].__setitem__("to", "karczma"),
        lambda raw: raw["edges"][0].__setitem__("travel_ticks", 2),
    ],
)
def test_connects_edge_fixture_validation_rejects_bad_input(mutator: Any):
    raw = _raw_fixture()
    mutator(raw)
    with pytest.raises(ValueError):
        WorldFixture.model_validate(raw)


def test_connects_travel_ticks_accepts_bounds_1_and_10():
    raw = _raw_fixture()
    raw["edges"][-1]["travel_ticks"] = 1
    assert WorldFixture.model_validate(raw).edges[-1].travel_ticks == 1
    raw["edges"][-1]["travel_ticks"] = 10
    assert WorldFixture.model_validate(raw).edges[-1].travel_ticks == 10


# -- A2: deterministic route helper and typed validator refusals --------------


def test_find_route_is_symmetric_and_returns_direct_route():
    edges = (RouteEdge("karczma", "rynek", 2),)
    forward = find_route(edges, "karczma", "rynek")
    backward = find_route(edges, "rynek", "karczma")
    assert forward is not None and backward is not None
    assert forward.path == ("karczma", "rynek") and forward.travel_ticks == 2
    assert backward.path == ("rynek", "karczma") and backward.travel_ticks == 2
    assert find_route(edges, "karczma", "karczma") == find_route((), "karczma", "karczma")


def test_find_route_minimises_total_ticks_not_hop_count():
    edges = (
        RouteEdge("a", "b", 5),
        RouteEdge("b", "d", 5),
        RouteEdge("a", "c", 3),
        RouteEdge("c", "d", 4),
    )
    route = find_route(edges, "a", "d")
    assert route is not None
    assert route.path == ("a", "c", "d") and route.travel_ticks == 7


def test_find_route_breaks_equal_cost_ties_by_lexicographic_key_sequence():
    edges = (
        RouteEdge("a", "c", 2),
        RouteEdge("c", "d", 2),
        RouteEdge("a", "b", 2),
        RouteEdge("b", "d", 2),
    )
    route = find_route(edges, "a", "d")
    assert route is not None
    assert route.path == ("a", "b", "d") and route.travel_ticks == 4


def test_find_route_unreachable_returns_none():
    edges = (RouteEdge("a", "b", 2),)
    assert find_route(edges, "a", "z") is None
    assert find_route(edges, "c", "d") is None


def test_validator_location_unreachable_already_there_and_same_place():
    validator = SemanticValidator()
    ctx = _ctx()
    # No CONNECTS route between the two locations in this snapshot.
    unreachable = validator.validate(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę")),
        ctx,
        agent_id="kael",
    )
    assert unreachable.report is not None
    assert unreachable.report.code is ErrorCode.E_LOCATION_UNREACHABLE
    assert unreachable.report.retryable is True

    already = validator.validate(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:karczma", rationale="idę")),
        ctx,
        agent_id="kael",
    )
    assert already.report is not None
    assert already.report.code is ErrorCode.E_ALREADY_THERE
    assert already.report.retryable is True

    connected = ctx.model_copy(
        update={
            "edges": (
                *ctx.edges,
                GraphEdge(
                    type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}
                ),
            )
        }
    )
    ok = validator.validate(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę")),
        connected,
        agent_id="kael",
    )
    assert ok.ok is True

    unknown = validator.validate(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:nowhere", rationale="idę")),
        connected,
        agent_id="kael",
    )
    assert unknown.report is not None
    assert unknown.report.code is ErrorCode.E_REF_UNKNOWN_NODE


@pytest.mark.parametrize(
    "action",
    [
        MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę"),
        InteractWith(type="INTERACT_WITH", target_object_id="i:i_noz", verb="DROP", rationale="x"),
        InteractWith(type="INTERACT_WITH", target_object_id="i:i_noz", verb="USE", rationale="x"),
        InteractWith(type="INTERACT_WITH", target_object_id="i:i_noz", verb="GIVE", rationale="x"),
        InteractWith(type="INTERACT_WITH", target_object_id="i:i_noz", verb="TAKE", rationale="x"),
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1, rationale="płacę"),
    ],
)
def test_validator_in_transit_refusals_are_typed_and_repairable(action: Any):
    result = SemanticValidator().validate(_decision(action), _ctx(transit=True), agent_id="kael")
    assert result.ok is False
    assert result.report is not None
    assert result.report.code is ErrorCode.E_IN_TRANSIT
    assert result.report.retryable is True


def test_gatekeeper_in_transit_refuses_co_location_dependent_mapping():
    ctx = _ctx(transit=True)
    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(
            _decision(
                InteractWith(
                    type="INTERACT_WITH", target_object_id="i:i_noz", verb="GIVE", rationale="x"
                )
            ),
            ctx=ctx,
        )
    assert exc.value.code is ErrorCode.E_IN_TRANSIT


def test_gatekeeper_maps_move_with_route_ticks_and_path():
    connected = _ctx().model_copy(
        update={
            "edges": (
                *_ctx().edges,
                GraphEdge(
                    type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}
                ),
            )
        }
    )
    actions = to_validated_actions(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę")),
        ctx=connected,
        routes=(RouteEdge("karczma", "rynek", 2),),
    )
    assert [a.kind for a in actions] == ["move"]
    params = actions[0].params
    assert params["to_key"] == "rynek"
    assert params["travel_ticks"] == 2
    assert params["path"] == ["karczma", "rynek"]
    assert "kael" in params["summary"]
    assert "karczma" in params["summary"] and "rynek" in params["summary"]


def test_writer_move_and_arrive_templates_and_params():
    assert TEMPLATE_BY_KIND["move"] == "T18_move"
    assert TEMPLATE_BY_KIND["arrive"] == "T19_arrive"
    move = execute_turn_params(
        "move", {"to_key": "rynek", "travel_ticks": 2, "path": ["karczma", "rynek"]}
    )
    assert move["path"] == ["karczma", "rynek"]
    assert move["travel_ticks"] == 2
    arrive = execute_turn_params("arrive", {"to_key": "rynek", "arrival_tick": 2})
    assert arrive["arrive_event_key"] == "e_move:kael:2:arrive"
    with pytest.raises(TurnRejected) as exc:
        Writer._move_params(
            _turn_for_params(),
            __import__("socius_engine.domain", fromlist=["ValidatedAction"]).ValidatedAction(
                kind="move", params={"to_key": "rynek", "summary": "x"}
            ),
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


def _turn_for_params() -> Any:
    from socius_engine.domain import ValidatedTurn

    return ValidatedTurn(
        turn_id="d49:t:1:kael",
        session_id="d49",
        tick=1,
        agent_key="kael",
        graph_version=0,
    )


def execute_turn_params(kind: str, params: dict[str, Any]) -> dict[str, Any]:
    from socius_engine.domain import ValidatedAction

    writer = Writer.__new__(Writer)
    return writer._params(_turn_for_params(), ValidatedAction(kind=kind, params=params), 0)


# -- A6: context exits and prompt truthfulness --------------------------------


def test_context_renders_current_location_exits_in_deterministic_order():
    p = _ctx(transit=False)
    routes = (
        RouteEdge("karczma", "rynek", 2),
        RouteEdge("karczma", "brama", 1),
    )
    nodes = (
        *p.nodes,
        GraphNode(key="brama", label="Location", props={"name": "Brama", "kind": "road"}),
    )
    ctx = p.model_copy(
        update={
            "nodes": nodes,
            "edges": (
                *p.edges,
                GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
            ),
        }
    )
    built = ContextBuilder(budget_tokens=2000).build(ctx, agent_key="kael", routes=routes)
    karczma_line = next(x for x in built.text.splitlines() if x.startswith("MIEJSCE l:karczma"))
    assert karczma_line.startswith("MIEJSCE l:karczma|Karczma|None|d=1|wyjscia=brama(1),rynek(2)")

    built_rynek = ContextBuilder(budget_tokens=2000).build(
        _ctx().model_copy(update={"root_key": "marta"}),
        agent_key="marta",
        routes=(RouteEdge("karczma", "rynek", 2),),
    )
    rynek_line = next(x for x in built_rynek.text.splitlines() if x.startswith("MIEJSCE l:rynek"))
    assert "|wyjscia=karczma(2)" in rynek_line
    # The non-current location never grows an exit list.
    karczma_other = next(
        x for x in built_rynek.text.splitlines() if x.startswith("MIEJSCE l:karczma")
    )
    assert "wyjscia" not in karczma_other


def test_context_accepts_connects_edges_without_explicit_routes():
    ctx = _ctx().model_copy(
        update={
            "edges": (
                *_ctx().edges,
                GraphEdge(
                    type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}
                ),
            )
        }
    )
    built = ContextBuilder(budget_tokens=2000).build(ctx, agent_key="kael")
    line = next(x for x in built.text.splitlines() if x.startswith("MIEJSCE l:karczma"))
    assert "|wyjscia=rynek(2)" in line


async def test_prompt_and_hint_explain_move_takes_ticks_and_cannot_be_cancelled():
    assert "MOVE_TO" in SYSTEM_PROMPT
    assert "nie można jej przerwać" in SYSTEM_PROMPT
    assert "OPEN" not in SYSTEM_PROMPT and "READ" not in SYSTEM_PROMPT

    class _JsonObjectOnly(MockInference):
        async def probe(self) -> InferenceCapabilities:
            return InferenceCapabilities(
                provider="openai_compatible",
                supports_json_object=True,
                supports_json_schema=False,
            )

    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="s",
    )
    hint = await runner._structured_hint()
    assert "MOVE_TO" in hint
    assert "nie można go przerwać" in hint
    assert "ticków" in hint
    for token in ("OPEN", "READ", "DESTROY"):
        assert token not in hint


# -- A5: activation excludes in-transit agents --------------------------------


def test_scheduler_excludes_in_transit_agent_from_events_and_anti_starvation():
    scheduler = ActivationScheduler(max_silence_ticks=10)
    plan = scheduler.activate(
        ["kael", "barris"],
        {"kael": CognitiveState.ACTIVE, "barris": CognitiveState.ACTIVE},
        [],
        50,
        signals={
            "kael": AgentSignals(last_think_tick=0, in_transit=True),
            "barris": AgentSignals(last_think_tick=50, task_due_in=0, in_transit=False),
        },
    )
    assert "kael" not in plan.active
    assert plan.reasons["kael"] == "transit"
    assert plan.state["kael"] is CognitiveState.ASLEEP
    assert plan.stats["active"] == 1


def test_activation_signal_query_reports_in_transit_from_journey_props():
    q = read_query("activation_signals")
    assert "a.moving_to IS NOT NULL" in q
    assert "a.arrival_tick IS NOT NULL" in q
    assert "AS in_transit" in q


# -- A3/A4/A10: arrival pass order, namespace and digest ----------------------


class _OrderAdapter(NullAdapter):
    def __init__(self, order: list[str]) -> None:
        self.order = order

    async def drain_external_events(self, tick: int) -> list[dict[str, Any]]:
        self.order.append("observe")
        return []


class _OrderSynth:
    def __init__(self, order: list[str]) -> None:
        self.order = order
        self.calls = 0
        self.skipped = 0
        self.committed: list[object] = []
        self.rejected: list[object] = []
        self.errors: list[object] = []
        self.last_error = None
        self.rejection_reasons: dict[str, int] = {}
        self.last_rejection = None
        self.last_committed = None

    async def commit_staged(self) -> None:
        self.order.append("s2")

    def maybe_spawn(self, tick: int, *, agent_key: str) -> None:
        return None


class _OrderRepo:
    def __init__(self, order: list[str]) -> None:
        self.order = order

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 3}

    async def due_arrivals(self, tick: int) -> list[dict[str, Any]]:
        self.order.append("arrival")
        if tick != 1:
            return []
        return [
            {
                "agent": "kael",
                "to_key": "rynek",
                "from_key": "karczma",
                "arrival_tick": 1,
                "travel_ticks": 2,
                "moving_path": ["karczma", "rynek"],
                "version": 4,
                "updated_tick": 0,
            }
        ]


class _OrderWriter:
    async def seal_tick(self, tick: int) -> None:
        return None


class _OrderGate:
    def __init__(self, order: list[str]) -> None:
        self.order = order
        self.calls: list[dict[str, Any]] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.order.append("commit_arrival")
        self.calls.append({"ctx": ctx, "decision": decision, "kwargs": kwargs})
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=False, turn_id="turn", graph_version_after=4)
        )


async def test_arrival_pass_runs_after_s2_barrier_before_observe_and_uses_move_identity(
    tmp_path: Path,
):
    order: list[str] = []
    gate = _OrderGate(order)
    engine = TickEngine(
        adapter=_OrderAdapter(order),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=42,
        agents=[],
        session_id="d49:order",
        repository=_OrderRepo(order),
        writer=_OrderWriter(),
        turn_runner=SimpleNamespace(gatekeeper=gate),
        synthesizer=_OrderSynth(order),
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(1)
    finally:
        engine.trace.close()
    assert order[:4] == ["s2", "arrival", "commit_arrival", "observe"]
    assert report.status == "COMMIT"
    assert report.arrival_errors == 0
    call = gate.calls[0]
    kwargs = call["kwargs"]
    assert kwargs["lease_owner"] == MOVE_LEASE_OWNER == "move-worker"
    assert kwargs["turn_namespace"] == f"{MOVE_TURN_NAMESPACE}:kael:1" == "move:kael:1"
    assert kwargs["strict_graph_version"] is False
    actions = kwargs["actions"]
    assert [a.kind for a in actions] == ["arrive"]
    assert actions[0].params["to_key"] == "rynek"
    assert actions[0].params["arrival_tick"] == 1
    assert call["ctx"].lock_tokens["Agent:kael"].version == 4


async def test_arrival_error_is_counted_surfaced_and_never_aborts_the_tick(
    tmp_path: Path,
):
    class _FailingGate:
        async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
            raise TurnRejected(ErrorCode.E_STALE_SNAPSHOT)

    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=42,
        agents=[],
        session_id="d49:error",
        repository=_OrderRepo([]),
        writer=_OrderWriter(),
        turn_runner=SimpleNamespace(gatekeeper=_FailingGate()),
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(1)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert report.arrival_errors == 1
    assert engine.arrival_errors
    assert any("kael" in error and "E_STALE_SNAPSHOT" in error for error in engine.arrival_errors)


def test_executor_move_payload_carries_travel_ticks_and_path_at_departure():
    executor = ActionExecutor()
    decision = _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę"))
    executor.register_move_route(decision.decision_id, travel_ticks=2, path=("karczma", "rynek"))
    command = executor.to_command(decision, commit_tx_id="turn-1", graph_version=1)
    world = executor.to_world_command(command)
    assert world.action_type == "MOVE"
    assert world.target_id == "l:rynek"
    assert world.payload["travel_ticks"] == 2
    assert world.payload["path"] == ["karczma", "rynek"]


def test_c05_text_and_tick_digest_arrival_errors_exclusion():
    c05 = check_query("C05_location_cardinality")
    assert "a.moving_to IS NOT NULL AND a.arrival_tick IS NOT NULL" in c05
    assert "n = 1 AND NOT transit" in c05 and "n = 0 AND transit" in c05

    now = datetime.now(UTC)
    base: dict[str, Any] = {
        "session_id": "s",
        "tick_id": 0,
        "status": "COMMIT",
        "rng_seed": 1,
        "graph_version_before": 0,
        "graph_version_after": 0,
        "agents": (AgentTurnReport(agent_id="kael", action_type="WAIT"),),
        "trace_id": "s:tick:0",
        "started_at": now,
        "finished_at": now,
    }
    quiet = TickReport(**base)  # type: ignore[arg-type]
    noisy = TickReport(**{**base, "arrival_errors": 3})  # type: ignore[arg-type]
    assert quiet.deterministic_digest() == noisy.deterministic_digest()
    assert quiet.model_dump(mode="json")["arrival_errors"] == 0
    assert noisy.model_dump(mode="json")["arrival_errors"] == 3
