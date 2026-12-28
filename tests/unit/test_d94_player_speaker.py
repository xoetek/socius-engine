"""D94 unit tests: the human player as a distinct, contactable speaker (owner option B).

Deterministic, no Neo4j/network: observer-scoped Player refs (claim / placeholder, never an AGENT
line, no true-name leak), ``introduces_as`` on the human speech path, SPEAK_TO to ``player:*``
with bound-agent co-location, trust-neutral gatekeeper mapping, PYTANIA both ways, same-tick
attribution, and the pinned prompt/hint clause.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from socius_engine.domain import AgentDecision, ErrorCode, SpeakTo
from socius_engine.domain.prompts_pl import STRUCTURED_HINT_TEXT, SYSTEM_PROMPT
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.inference import MockInference
from socius_engine.orchestrator.context_builder import ContextBuilder
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.turn import TurnRunner
from socius_engine.orchestrator.validators import SemanticValidator

CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
DECISION_ID = UUID("00000000-0000-4000-8000-000000000001")


def _decision(action: Any, *, agent: str = "kael", tick: int = 5) -> AgentDecision:
    return AgentDecision(
        decision_id=DECISION_ID,
        session_id="d94",
        tick_id=tick,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        rationale="test",
    )


def _agent(key: str, name: str | None, **extra: Any) -> GraphNode:
    props: dict[str, Any] = {"visibility": "PUBLIC", **extra}
    if name is not None:
        props["name"] = name
    return GraphNode(key=key, label="Agent", props=props)


def _player(
    key: str = "player:alice",
    *,
    name: str = "Alicja Prawdziwa",
    bound_agent_key: str | None = "barris",
) -> GraphNode:
    props: dict[str, Any] = {"visibility": "PUBLIC", "name": name}
    if bound_agent_key is not None:
        props["bound_agent_key"] = bound_agent_key
    return GraphNode(key=key, label="Player", props=props)


def _loc(key: str = "karczma") -> GraphNode:
    return GraphNode(key=key, label="Location", props={"name": key.title(), "visibility": "PUBLIC"})


def _edge(kind: str, source: str, target: str, **props: Any) -> GraphEdge:
    return GraphEdge(type=kind, source=source, target=target, props=props)


def _ctx(
    *,
    nodes: tuple[GraphNode, ...] | None = None,
    edges: tuple[GraphEdge, ...] | None = None,
    agent_key: str = "kael",
    tick: int = 12,
) -> GraphContext:
    default_nodes = (
        _agent("kael", "Kael"),
        _agent("barris", "Barris"),
        _agent("marta", "Marta"),
        _player(),
        _loc("karczma"),
        _loc("rynek"),
    )
    default_edges = (
        _edge("LOCATED_IN", "kael", "karczma"),
        _edge("LOCATED_IN", "barris", "karczma"),
        _edge("LOCATED_IN", "marta", "rynek"),
    )
    return GraphContext(
        root_key=agent_key,
        tick=tick,
        depth=2,
        graph_version=1,
        nodes=default_nodes if nodes is None else nodes,
        edges=default_edges if edges is None else edges,
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


# -- 1. observer-scoped Player refs, claim/placeholder, no true-name leak ----


def test_player_ref_renders_claim_or_placeholder_without_agent_line_or_true_name_leak() -> None:
    events = [
        {
            "key": "e_q",
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "player:alice",
            "target_key": "kael",
            "summary": "Alicja Prawdziwa pyta: Kiedy oddasz dług?",
            "visibility": "PUBLIC",
        },
    ]
    claimed_ctx = _ctx(
        edges=(
            _edge("LOCATED_IN", "kael", "karczma"),
            _edge("LOCATED_IN", "barris", "karczma"),
            _edge("LOCATED_IN", "marta", "rynek"),
            _edge("CALLS", "kael", "player:alice", name="Maja", learned_tick=1),
        )
    )
    claimed = ContextBuilder(budget_tokens=3200).build(claimed_ctx, agent_key="kael", events=events)
    assert claimed.sections["PYTANIA"] == (
        'PYTANIE od player:alice (Maja) (czeka na odpowiedź): "Maja pyta: Kiedy oddasz dług?"',
    )
    assert 'ZDARZ t=9 player:alice (Maja) -> a:kael (Kael): "Maja pyta: Kiedy oddasz dług?"' in (
        claimed.text.splitlines()
    )
    assert any(
        line.startswith("GRACZ player:alice (Maja)|d=") for line in claimed.sections["RELACJE"]
    )
    assert not any(
        line.startswith("AGENT ") and "player:alice" in line for line in claimed.text.splitlines()
    )
    for leaked in ("Alicja", "Prawdziwa"):
        assert leaked not in claimed.text

    # No claim -> the neutral placeholder, key intact, still never an AGENT line.
    unknown_ctx = _ctx()
    unknown = ContextBuilder(budget_tokens=3200).build(unknown_ctx, agent_key="kael", events=events)
    assert unknown.sections["PYTANIA"] == (
        "PYTANIE od player:alice (nieznajomy) (czeka na odpowiedź): "
        '"nieznajomy pyta: Kiedy oddasz dług?"',
    )
    assert "ZDARZ t=9 player:alice (nieznajomy) -> a:kael (Kael):" in unknown.text
    assert any("GRACZ player:alice (nieznajomy)|d=" in line for line in unknown.sections["RELACJE"])
    assert not any(
        line.startswith("AGENT ") and "player:alice" in line for line in unknown.text.splitlines()
    )
    assert "Alicja" not in unknown.text and "Prawdziwa" not in unknown.text

    # D93-style accidental ``a:`` handle on a Player key is stripped, never ``a:player:...``.
    assert ContextBuilder._agent_ref("a:player:alice", "Maja") == "player:alice (Maja)"
    assert ContextBuilder._agent_ref("player:alice", None) == "player:alice (nieznajomy)"


# -- 2. introduces_as on the human speech validation path ----------------------


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self._ctx = ctx

    async def retrieve(self, *_args: Any, **_kwargs: Any) -> GraphContext:
        return self._ctx


def _runner(ctx: GraphContext) -> TurnRunner:
    return TurnRunner(
        retriever=_Retriever(ctx),  # type: ignore[arg-type]
        inference=MockInference([]),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="d94-player",
    )


async def test_validate_player_dialogue_accepts_and_validates_introduces_as() -> None:
    runner = _runner(_ctx())
    validation = await runner.validate_player_dialogue(
        agent_id="kael",
        tick_id=5,
        player_id="alice",
        target_agent_id="a:barris",
        message="Cześć, jestem Maja.",
        decision_id=DECISION_ID,
        context_id=CONTEXT_ID,
        introduces_as="  Maja  ",
    )
    assert validation.decision is not None
    action = validation.decision.action
    assert isinstance(action, SpeakTo)
    assert action.introduces_as == "Maja"

    for bad, expected in (
        ("x" * 41, {ErrorCode.E_SCHEMA_TYPE.value, ErrorCode.E_SCHEMA_MISSING_FIELD.value}),
        ("   ", {ErrorCode.E_SCHEMA_TYPE.value, ErrorCode.E_SCHEMA_MISSING_FIELD.value}),
        (7, {ErrorCode.E_SCHEMA_TYPE.value, ErrorCode.E_SCHEMA_MISSING_FIELD.value}),
    ):
        rejected = await runner.validate_player_dialogue(
            agent_id="kael",
            tick_id=5,
            player_id="alice",
            target_agent_id="a:barris",
            message="Cześć.",
            decision_id=DECISION_ID,
            context_id=CONTEXT_ID,
            introduces_as=bad,  # type: ignore[arg-type]
        )
        assert rejected.decision is None
        assert rejected.code in expected

    leak = await runner.validate_player_dialogue(
        agent_id="kael",
        tick_id=5,
        player_id="alice",
        target_agent_id="a:barris",
        message="Cześć.",
        decision_id=DECISION_ID,
        context_id=CONTEXT_ID,
        introduces_as="MATCH (n) RETURN n",
    )
    assert leak.decision is None
    assert leak.code == ErrorCode.E_CYPHER_LEAK.value


# -- 3. SemanticValidator SPEAK_TO player co-location and typed refusals ------


def test_semantic_speak_to_player_uses_bound_agent_location_and_typed_refusals() -> None:
    speak = SpeakTo(
        type="SPEAK_TO",
        target_agent_id="player:alice",
        dialogue="Hej, alice.",
        rationale="rozmowa",
    )
    validator = SemanticValidator()
    co_located = validator.validate(_decision(speak), _ctx(), agent_id="kael")
    assert co_located.ok is True and co_located.decision is not None

    elsewhere = _ctx(
        edges=(
            _edge("LOCATED_IN", "kael", "karczma"),
            _edge("LOCATED_IN", "barris", "rynek"),
            _edge("LOCATED_IN", "marta", "rynek"),
        )
    )
    left = validator.validate(_decision(speak), elsewhere, agent_id="kael")
    assert left.ok is False and left.report is not None
    assert left.report.code is ErrorCode.E_TARGET_LEFT
    assert left.report.json_pointer == "/action/target_agent_id"

    ghost = SpeakTo(
        type="SPEAK_TO",
        target_agent_id="player:ghost",
        dialogue="Hej.",
        rationale="rozmowa",
    )
    unknown = validator.validate(_decision(ghost), _ctx(), agent_id="kael")
    assert unknown.ok is False and unknown.report is not None
    assert unknown.report.code is ErrorCode.E_REF_UNKNOWN_NODE
    assert unknown.report.json_pointer == "/action/target_agent_id"


# -- 4. gatekeeper trust-neutral Player listener ------------------------------


def test_gatekeeper_player_speak_is_trust_neutral_and_keeps_agent_behaviour() -> None:
    player_decision = _decision(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id="player:alice",
            dialogue="Cześć, Maja.",
            introduces_as="Maja",
            rationale="rozmowa",
        )
    )
    player_actions = to_validated_actions(player_decision, ctx=_ctx())
    assert [action.kind for action in player_actions] == ["speak"]
    # Also detected by namespace alone when no node is in the slice.
    assert [a.kind for a in to_validated_actions(player_decision, ctx=None)] == ["speak"]

    agent_decision = _decision(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id="a:barris",
            dialogue="Cześć, Barris.",
            rationale="rozmowa",
        )
    )
    agent_actions = to_validated_actions(agent_decision, ctx=_ctx())
    assert [action.kind for action in agent_actions] == ["speak", "relation_note"]


# -- 5/6. PYTANIA both ways, witness scope, same-tick attribution -------------


def test_pytania_player_question_surfaces_closes_on_reply_and_witness_sees_none() -> None:
    question = {
        "key": "e_q_player",
        "kind": "dialogue",
        "tick": 9,
        "actor_key": "player:alice",
        "target_key": "kael",
        "summary": "Kiedy oddasz dług?",
        "visibility": "PUBLIC",
    }
    built = ContextBuilder(budget_tokens=3200).build(_ctx(), agent_key="kael", events=[question])
    assert built.sections["PYTANIA"] == (
        'PYTANIE od player:alice (nieznajomy) (czeka na odpowiedź): "Kiedy oddasz dług?"',
    )

    reply = {
        "key": "e_reply_player",
        "kind": "dialogue",
        "tick": 10,
        "actor_key": "kael",
        "target_key": "player:alice",
        "targets": ["player:alice"],
        "summary": "Oddam jutro.",
        "visibility": "PUBLIC",
    }
    closed = ContextBuilder(budget_tokens=3200).build(
        _ctx(), agent_key="kael", events=[question, reply]
    )
    assert closed.sections["PYTANIA"] == ()

    witness_question = {
        "key": "e_q_other",
        "kind": "dialogue",
        "tick": 9,
        "actor_key": "player:alice",
        "target_key": "barris",
        "summary": "Czy masz chleb?",
        "visibility": "PUBLIC",
    }
    witness = ContextBuilder(budget_tokens=3200).build(
        _ctx(), agent_key="kael", events=[witness_question]
    )
    assert witness.sections["PYTANIA"] == ()


def test_same_tick_player_and_agent_speeches_attribute_distinctly_and_close_selectively() -> None:
    ctx = _ctx(
        edges=(
            _edge("LOCATED_IN", "kael", "karczma"),
            _edge("LOCATED_IN", "barris", "karczma"),
            _edge("LOCATED_IN", "marta", "rynek"),
            _edge("CALLS", "kael", "player:alice", name="Alicja", learned_tick=1),
            _edge("CALLS", "kael", "barris", name="Barris", learned_tick=1),
        )
    )
    rows = [
        {
            "key": "e_q_player",
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "player:alice",
            "target_key": "kael",
            "summary": "Kiedy oddasz dług?",
            "visibility": "PUBLIC",
        },
        {
            "key": "e_q_agent",
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "barris",
            "target_key": "kael",
            "summary": "Czy masz chleb?",
            "visibility": "PUBLIC",
        },
        {
            "key": "e_reply_player",
            "kind": "dialogue",
            "tick": 10,
            "actor_key": "kael",
            "target_key": "player:alice",
            "targets": ["player:alice"],
            "summary": "Oddam jutro.",
            "visibility": "PUBLIC",
        },
    ]
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael", events=rows)
    zdarz = built.sections["ZDARZENIA"]
    assert 'ZDARZ t=9 player:alice (Alicja) -> a:kael (Kael): "Kiedy oddasz dług?"' in zdarz
    assert 'ZDARZ t=9 a:barris (Barris) -> a:kael (Kael): "Czy masz chleb?"' in zdarz
    # The reply to player:alice closes only the player's question; the agent's stays open.
    assert built.sections["PYTANIA"] == (
        'PYTANIE od a:barris (Barris) (czeka na odpowiedź): "Czy masz chleb?"',
    )


# -- 7. pinned human-participant / trust-neutral prompt clause ----------------


def test_prompts_carry_human_participant_and_trust_neutral_clause() -> None:
    assert "player:" in SYSTEM_PROMPT
    assert "SPEAK_TO.introduces_as" in SYSTEM_PROMPT
    assert "KNOWS" in SYSTEM_PROMPT
    assert "trust/aff" in SYSTEM_PROMPT
    assert "uczestnik-człowiek" in SYSTEM_PROMPT
    assert "player:..." in STRUCTURED_HINT_TEXT
    assert 'target_agent_id":"a:...|player:...' in STRUCTURED_HINT_TEXT
    assert "introduces_as" in STRUCTURED_HINT_TEXT
    assert "KNOWS" in STRUCTURED_HINT_TEXT
    assert "neutralne dla zaufania" in STRUCTURED_HINT_TEXT


# -- 8. harness answerhood counts Player targets like Agent targets (D94-D4) --


def test_answerhood_metrics_count_player_target_questions_and_replies() -> None:
    from datetime import UTC, datetime
    from uuid import uuid4

    from benchmarks.harness.metrics import answerhood_from_reports

    from socius_engine.domain import (
        AgentDecision,
        AgentTurnReport,
        DispatchCommand,
        SpeakTo,
        TickReport,
    )

    now = datetime(2026, 1, 1, tzinfo=UTC)

    def report(tick: int, actor: str, dialogue: str, target: str) -> TickReport:
        decision = AgentDecision(
            decision_id=uuid4(),
            session_id="d94:metrics",
            tick_id=tick,
            agent_id=actor,
            context_id=uuid4(),
            action=SpeakTo(
                type="SPEAK_TO", target_agent_id=target, dialogue=dialogue, rationale="r"
            ),
            rationale="r",
        )
        command = DispatchCommand(
            command_id=uuid4(),
            tick_id=tick,
            session_id="d94:metrics",
            agent_id=actor,
            decision_id=decision.decision_id,
            action=decision.action,
            commit_tx_id=f"d94:metrics:tick:{tick}:commit",
            graph_version=tick + 1,
            issued_at=now,
            idempotency_key=f"{tick:064x}",
        )
        return TickReport(
            session_id="d94:metrics",
            tick_id=tick,
            status="COMMIT",
            rng_seed=42,
            graph_version_before=tick,
            graph_version_after=tick + 1,
            agents=(AgentTurnReport(agent_id=actor, action_type="SPEAK_TO", attempts=1),),
            tick_duration_ms=1,
            commands=(command,),
            trace_id=f"d94:metrics:tick:{tick}",
            started_at=now,
            finished_at=now,
        )

    answered = answerhood_from_reports(
        [
            report(0, "player:alice", "Czy oddasz dług?", "a:barris"),
            report(1, "barris", "Tak, oddam dług.", "player:alice"),
        ]
    )
    assert answered["questions"] == 1
    assert answered["answered_any"]["5"]["count"] == 1
    assert answered["answered_lexical"]["5"]["count"] == 1

    unanswered = answerhood_from_reports(
        [
            report(0, "player:alice", "Czy oddasz dług?", "a:barris"),
            report(1, "barris", "Tak, oddam dług.", "a:kael"),
        ]
    )
    assert unanswered["questions"] == 1
    assert unanswered["answered_any"]["5"]["count"] == 0
    assert unanswered["answered_lexical"]["5"]["count"] == 0


# -- 9. engine dispatch isolates one bad adapter command (D94-D7) --------------


async def test_tick_engine_isolates_one_bad_adapter_command_and_keeps_good_ones(
    tmp_path: Any,
) -> None:
    from types import SimpleNamespace
    from uuid import uuid4

    from socius_engine.domain import AgentTurnReport, WaitAction
    from socius_engine.orchestrator import ActionExecutor, EventQueue, TickEngine
    from socius_engine.simulation import ScriptedAdapter
    from socius_engine.telemetry import TraceWriter

    class _RecordingScripted(ScriptedAdapter):
        def __init__(self) -> None:
            super().__init__()
            self.applied: list[Any] = []

        async def _apply_commands(self, tick: int, commands: Any) -> Any:
            ids = await super()._apply_commands(tick, commands)
            self.applied.extend(commands)
            return ids

    class _TwoCommandRunner:
        def __init__(self) -> None:
            self.executor = ActionExecutor()

        async def run(self, agent_id: str, tick_id: int, *, observations: Any = ()) -> Any:
            del observations
            decision = AgentDecision(
                decision_id=uuid4(),
                session_id="d94:isolation",
                tick_id=tick_id,
                agent_id=agent_id,
                context_id=uuid4(),
                action=WaitAction(type="WAIT", duration_ticks=1, rationale="r"),
                rationale="r",
            )
            command = self.executor.to_command(decision, commit_tx_id="tx", graph_version=0)
            return SimpleNamespace(
                report=AgentTurnReport(
                    agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT"
                ),
                command=command,
            )

    adapter = _RecordingScripted()
    await adapter.initialize_world({}, seed=42)
    engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "isolation.jsonl"),
        session_seed=42,
        agents=["kael", "ghost"],
        session_id="d94:isolation",
        turn_runner=_TwoCommandRunner(),
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert [c.agent_id for c in report.commands] == sorted(["kael", "ghost"]) or {
        c.agent_id for c in report.commands
    } == {"kael", "ghost"}
    # The good command was applied, the bad unknown-agent command was isolated (count 1).
    assert [c.agent_id for c in adapter.applied] == ["kael"]
    assert report.dispatch_failures == 1
    assert report.degraded is True
    failure = next(f for f in report.adapter_failures if f.phase == "apply_actions")
    assert failure.error_type == "ValueError"
    assert "unknown agent 'ghost'" in failure.reason
    assert failure.timeout is False
