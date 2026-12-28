"""D52 unit tests: affordances, INTENT resolution, replay diagnostics and metrics."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from benchmarks.harness.metrics import evaluation_from_reports, metrics_from_reports
from pydantic import ValidationError

from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    BeginTask,
    CompleteTask,
    ErrorCode,
    Intent,
    IntentAction,
    IntentRule,
    IntentUnsupported,
    InteractWith,
    MoveTo,
    PayGold,
    RejectedAttempt,
    TickReport,
    TurnRejected,
    WorldFixture,
    resolve_intent,
)
from socius_engine.domain.intent import IntentUnsupported as ResolverUnsupported
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    GrammarValidator,
    SemanticValidator,
    TickEngine,
    TurnRunner,
)
from socius_engine.orchestrator.context_builder import AFFORDANCE_LEGEND, SECTION_ORDER
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.turn import SYSTEM_PROMPT, action_field_names
from socius_engine.orchestrator.validators import KNOWN_ACTION_TYPES
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"
CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
SESSION = "d52:unit"


def _ctx(
    *,
    kael_gold: int = 14,
    kael_at: str = "karczma",
    barris_at: str | None = "karczma",
    marta_at: str | None = "rynek",
    extras: tuple[GraphNode, ...] = (),
    extra_edges: tuple[GraphEdge, ...] = (),
    transit: bool = False,
) -> GraphContext:
    agent_props: dict[str, Any] = {
        "name": "Kael",
        "visibility": "PUBLIC",
        "gold": kael_gold,
    }
    if transit:
        agent_props.update({"moving_to": "rynek", "arrival_tick": 2, "moving_from": "karczma"})
    nodes: list[GraphNode] = [
        GraphNode(key="kael", label="Agent", props=agent_props),
        GraphNode(key="barris", label="Agent", props={"name": "Barris", "gold": 3}),
        GraphNode(key="marta", label="Agent", props={"name": "Marta", "gold": 9}),
        GraphNode(key="karczma", label="Location", props={"name": "Karczma"}),
        GraphNode(key="rynek", label="Location", props={"name": "Rynek"}),
    ]
    edges: list[GraphEdge] = []
    if not transit and kael_at:
        edges.append(GraphEdge(type="LOCATED_IN", source="kael", target=kael_at, props={}))
    if barris_at:
        edges.append(GraphEdge(type="LOCATED_IN", source="barris", target=barris_at, props={}))
    if marta_at:
        edges.append(GraphEdge(type="LOCATED_IN", source="marta", target=marta_at, props={}))
    # D93: the observer already introduced/learned the co-located agents' names.
    if kael_at == "karczma" and barris_at == "karczma":
        edges.append(
            GraphEdge(
                type="CALLS",
                source="kael",
                target="barris",
                props={"name": "Barris", "learned_tick": 0},
            )
        )
    if kael_at == "karczma" and marta_at == "karczma":
        edges.append(
            GraphEdge(
                type="CALLS",
                source="kael",
                target="marta",
                props={"name": "Marta", "learned_tick": 0},
            )
        )
    nodes.extend(extras)
    edges.extend(extra_edges)
    return GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=1,
        nodes=tuple(nodes),
        edges=tuple(edges),
        lock_tokens={"Agent:kael": LockToken(version=1, updated_tick=0)},
    )


def _decision(action: Any, *, agent: str = "kael", task_ref: Any = None) -> AgentDecision:
    return AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000001"),
        session_id=SESSION,
        tick_id=1,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        task_ref=task_ref,
        rationale="działanie",
    )


def _intent_decision(
    intent: dict[str, Any], *, agent: str = "kael", rationale: str = "chcę działać"
) -> AgentDecision:
    return _decision(
        IntentAction(type="INTENT", intent=Intent.model_validate(intent), rationale=rationale),
        agent=agent,
    )


def _payload(agent: str, action: dict[str, Any], *, tick: int = 1) -> str:
    data: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": tick,
        "agent_id": agent,
        "context_id": str(CONTEXT_ID),
        "action": action,
        "rationale": "działanie",
    }
    return json.dumps(data, ensure_ascii=False)


def _intent_payload(agent: str, intent: dict[str, Any], *, tick: int = 1) -> str:
    return _payload(agent, {"type": "INTENT", "intent": intent, "rationale": "chcę"}, tick=tick)


def _fixture_rules() -> list[IntentRule]:
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    return list(fixture.intent_synonyms)


def _visible_nodes() -> tuple[SimpleNamespace, ...]:
    return (
        SimpleNamespace(key="kael", label="Agent"),
        SimpleNamespace(key="barris", label="Agent"),
        SimpleNamespace(key="marta", label="Agent"),
        SimpleNamespace(key="karczma", label="Location"),
        SimpleNamespace(key="rynek", label="Location"),
        SimpleNamespace(key="i_noz", label="Item"),
        SimpleNamespace(key="i_ziola", label="Item"),
        SimpleNamespace(key="t_seed_herbs", label="Task"),
    )


class _JsonObjectOnly(MockInference):
    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(
            provider="openai_compatible", supports_json_object=True, supports_json_schema=False
        )


class _EmptyRepo:
    async def open_tasks(self, *_args: Any, **_kwargs: Any) -> list[Any]:
        return []

    async def recent_events(self, *_args: Any, **_kwargs: Any) -> list[Any]:
        return []


class _StaticRetriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _EmptyRepo()
        self._ctx = ctx

    async def retrieve(self, *_args: Any, **_kwargs: Any) -> GraphContext:
        return self._ctx


class _RecordingGate:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.calls: list[tuple[Any, Any, dict[str, Any]]] = []
        self.error = error

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append((ctx, decision, kwargs))
        if self.error is not None:
            raise self.error
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id=f"{decision.session_id}:{decision.tick_id}:{decision.agent_id}",
                graph_version_after=2,
            ),
            dropped_proposals=(),
        )


class _StubExecutor:
    def __init__(self) -> None:
        self.real = ActionExecutor()

    def to_command(self, decision: Any, *, commit_tx_id: str, graph_version: int) -> Any:
        return self.real.to_command(
            decision, commit_tx_id=commit_tx_id, graph_version=graph_version
        )


# -- A1: affordance rendering --------------------------------------------------


def test_affordance_items_take_owned_verbs_and_give_co_location() -> None:
    ctx = _ctx(
        extras=(
            GraphNode(key="i_ground", label="Item", props={"name": "kubek"}),
            GraphNode(key="i_far", label="Item", props={"name": "koszyk"}),
            GraphNode(key="i_mine", label="Item", props={"name": "nóż"}),
        ),
        extra_edges=(
            GraphEdge(type="LOCATED_IN", source="i_ground", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="i_far", target="rynek", props={}),
            GraphEdge(type="OWNS", source="kael", target="i_mine", props={}),
        ),
    )
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert built.sections["DOSTĘPNE"] == (
        "PRZEDMIOT i:i_ground|kubek|TAKE",
        "PRZEDMIOT i:i_mine|nóż|DROP,USE,GIVE",
        "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD",
    )
    assert "PRZEDMIOT i:i_far" not in built.text
    assert "MOVE_TO" not in "\n".join(built.sections["DOSTĘPNE"])

    # Owned item without a co-located agent offers DROP,USE but no GIVE.
    alone_ctx = _ctx(
        barris_at=None,
        marta_at=None,
        extras=(GraphNode(key="i_mine", label="Item", props={"name": "nóż"}),),
        extra_edges=(GraphEdge(type="OWNS", source="kael", target="i_mine", props={}),),
    )
    alone = ContextBuilder(budget_tokens=3200).build(alone_ctx, agent_key="kael")
    assert alone.sections["DOSTĘPNE"] == ("PRZEDMIOT i:i_mine|nóż|DROP,USE",)

    # An item owned by someone else is not offered TAKE even when present in the slice.
    other_owner_ctx = _ctx(
        barris_at=None,
        marta_at=None,
        extras=(GraphNode(key="i_theirs", label="Item", props={"name": "ich"}),),
        extra_edges=(
            GraphEdge(type="LOCATED_IN", source="i_theirs", target="karczma", props={}),
            GraphEdge(type="OWNS", source="barris", target="i_theirs", props={}),
        ),
    )
    other = ContextBuilder(budget_tokens=3200).build(other_owner_ctx, agent_key="kael")
    assert other.sections["DOSTĘPNE"] == ()

    # An owned item with no actor location (in transit) has no snapshot action precondition.
    transit_ctx = _ctx(
        transit=True,
        extras=(GraphNode(key="i_mine", label="Item", props={"name": "nóż"}),),
        extra_edges=(GraphEdge(type="OWNS", source="kael", target="i_mine", props={}),),
    )
    transit = ContextBuilder(budget_tokens=3200).build(transit_ctx, agent_key="kael")
    assert transit.sections["DOSTĘPNE"] == ()


def test_affordance_agents_exclude_self_far_and_gate_pay_gold_on_gold() -> None:
    rich = ContextBuilder(budget_tokens=3200).build(_ctx(kael_gold=14), agent_key="kael")
    assert rich.sections["DOSTĘPNE"] == ("AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD",)
    assert "AGENT a:kael" not in "\n".join(rich.sections["DOSTĘPNE"])
    assert "a:marta" not in "\n".join(rich.sections["DOSTĘPNE"])

    broke = ContextBuilder(budget_tokens=3200).build(_ctx(kael_gold=0), agent_key="kael")
    assert broke.sections["DOSTĘPNE"] == ("AGENT a:barris (Barris)|SPEAK_TO",)


def test_affordance_tasks_gate_complete_task_on_snapshot_condition() -> None:
    extras = (
        GraphNode(key="i_ziola", label="Item", props={"name": "zioła"}),
        GraphNode(key="t_open", label="Task", props={"title": "Otwarte", "status": "open"}),
        GraphNode(
            key="t_met",
            label="Task",
            props={
                "title": "Met",
                "status": "in_progress",
                "condition_kind": "item_at",
                "condition_item": "i_ziola",
                "condition_location": "rynek",
            },
        ),
        GraphNode(
            key="t_unmet",
            label="Task",
            props={
                "title": "Unmet",
                "status": "in_progress",
                "condition_kind": "item_at",
                "condition_item": "i_ziola",
                "condition_location": "karczma",
            },
        ),
        GraphNode(
            key="t_unknown",
            label="Task",
            props={
                "title": "Unknown",
                "status": "in_progress",
                "condition_kind": "item_at",
                "condition_item": "i_missing",
                "condition_location": "rynek",
            },
        ),
        GraphNode(key="t_blocked", label="Task", props={"title": "Blocked", "status": "blocked"}),
    )
    edge_items = (GraphEdge(type="LOCATED_IN", source="i_ziola", target="rynek", props={}),)
    ctx = _ctx(extras=extras, extra_edges=edge_items)
    tasks = [
        {"key": "t_open", "title": "Otwarte", "status": "open"},
        {"key": "t_met", "title": "Met", "status": "in_progress", **extras[2].props},
        {"key": "t_unmet", "title": "Unmet", "status": "in_progress", **extras[3].props},
        {"key": "t_unknown", "title": "Unknown", "status": "in_progress", **extras[4].props},
        {"key": "t_blocked", "title": "Blocked", "status": "blocked"},
    ]
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael", tasks=tasks)
    assert built.sections["DOSTĘPNE"] == (
        "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD",
        "ZADANIE t_met|COMPLETE_TASK",
        "ZADANIE t_open|BEGIN_TASK",
    )
    for hidden in ("t_unmet", "t_unknown", "t_blocked"):
        assert not any(line.startswith(f"ZADANIE {hidden}|") for line in built.sections["DOSTĘPNE"])

    # Tasks without a condition are offered as today when in_progress; open tasks stay BEGIN only.
    plain_ctx = _ctx(
        extras=(
            GraphNode(
                key="t_plain", label="Task", props={"title": "Plain", "status": "in_progress"}
            ),
            GraphNode(key="t_open_cond", label="Task", props={"title": "Open", "status": "open"}),
        )
    )
    plain = ContextBuilder(budget_tokens=3200).build(
        plain_ctx,
        agent_key="kael",
        tasks=[
            {"key": "t_plain", "title": "Plain", "status": "in_progress"},
            {"key": "t_open_cond", "title": "Open", "status": "open"},
        ],
    )
    assert plain.sections["DOSTĘPNE"] == (
        "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD",
        "ZADANIE t_open_cond|BEGIN_TASK",
        "ZADANIE t_plain|COMPLETE_TASK",
    )


def test_affordance_empty_renders_nothing_and_snapshot_is_deterministic() -> None:
    empty = ContextBuilder(budget_tokens=3200).build(
        _ctx(barris_at=None, marta_at=None), agent_key="kael"
    )
    assert empty.sections["DOSTĘPNE"] == ()
    assert "DOSTĘPNE" not in empty.text
    assert AFFORDANCE_LEGEND not in empty.text


def _snapshot_ctx() -> GraphContext:
    return _ctx(
        extras=(
            GraphNode(key="i_ground", label="Item", props={"name": "kubek"}),
            GraphNode(key="i_mine", label="Item", props={"name": "nóż"}),
        ),
        extra_edges=(
            GraphEdge(type="LOCATED_IN", source="i_ground", target="karczma", props={}),
            GraphEdge(type="OWNS", source="kael", target="i_mine", props={}),
            GraphEdge(type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}),
        ),
    )


def test_context_snapshot_affordances_and_legend() -> None:
    ctx = _snapshot_ctx()
    tasks = [{"key": "t_seed_debt", "title": "Dług", "status": "open"}]
    first = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael", tasks=tasks)
    second = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael", tasks=tasks)
    assert first.text == second.text
    assert first.prompt_hash == second.prompt_hash
    assert "DOSTĘPNE" in SECTION_ORDER
    assert first.sections["DOSTĘPNE"] == (
        "PRZEDMIOT i:i_ground|kubek|TAKE",
        "PRZEDMIOT i:i_mine|nóż|DROP,USE,GIVE",
        "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD",
        "ZADANIE t_seed_debt|BEGIN_TASK",
    )
    assert "DOSTĘPNE" in first.text
    assert AFFORDANCE_LEGEND in first.text
    assert "MOVE_TO" in AFFORDANCE_LEGEND and "MIEJSCE" in AFFORDANCE_LEGEND
    assert "INTENT" in AFFORDANCE_LEGEND
    # Exits stay only in MIEJSCE; no per-slice MOVE_TO offer line is duplicated.
    assert any(
        line.startswith("MIEJSCE l:karczma") and "wyjscia=rynek(2)" in line
        for line in first.text.splitlines()
    )
    assert not any(
        line.startswith(("PRZEDMIOT ", "AGENT a:", "ZADANIE ")) and "MOVE_TO" in line
        for line in first.text.splitlines()
    )


# -- A2: INTENT schema and prompt/hint ----------------------------------------


def test_intent_schema_bounds_and_action_registration() -> None:
    assert set(Intent.model_fields) == {"verb", "object", "target", "quantity"}
    assert set(IntentAction.model_fields) == {"rationale", "type", "intent"}
    assert action_field_names("INTENT") == ("intent", "rationale", "type")
    assert "INTENT" in KNOWN_ACTION_TYPES
    assert Intent(verb="x" * 40).verb == "x" * 40
    assert Intent(verb=" idź ", object="i:i_noz", target="a:barris", quantity=1000).quantity == 1000
    for bad in (
        {"verb": ""},
        {"verb": "   "},
        {"verb": "x" * 41},
        {"verb": "idź", "object": "   "},
        {"verb": "idź", "target": "   "},
        {"verb": "idź", "quantity": 0},
        {"verb": "idź", "quantity": 1001},
        {"verb": "idź", "quantity": True},
        {"verb": "idź", "quantity": "3"},
        {"verb": "idź", "extra": 1},
    ):
        with pytest.raises(ValidationError):
            Intent.model_validate(bad)
    with pytest.raises(ValidationError):
        IntentAction(
            type="INTENT",
            intent=Intent(verb="idź"),
            rationale="r",
            extra_key="x",  # type: ignore[call-arg]
        )

    inferred = TurnRunner._coerce_action_shape(
        {"action": {"intent": {"verb": "idź", "target": "l:rynek"}}}
    )
    assert inferred["action"]["type"] == "INTENT"
    coerced = TurnRunner._coerce_action_shape(
        {"type": "INTENT", "intent": {"verb": "idź", "target": "l:rynek"}, "rationale": "r"}
    )
    assert coerced["action"]["type"] == "INTENT"
    assert coerced["action"]["intent"]["verb"] == "idź"


async def test_prompt_and_hint_explain_affordances_and_intent() -> None:
    assert "DOSTĘPNE" in SYSTEM_PROMPT
    assert "INTENT" in SYSTEM_PROMPT
    assert "jedna akcja" in SYSTEM_PROMPT
    for token in ("OPEN", "READ", "DESTROY"):
        assert token not in SYSTEM_PROMPT
    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    hint = await runner._structured_hint()
    assert 'INTENT: {"type":"INTENT","intent":{"verb":"...","object":"i:...",' in hint
    assert "DOSTĘPNE" in hint
    assert "akcje typowane" in hint
    assert "jedna akcja" in hint
    for token in ("OPEN", "READ", "DESTROY"):
        assert token not in hint
    assert (SYSTEM_PROMPT + hint).count('"rationale":') == 1


# -- A3: fixture synonym table + validation -----------------------------------


def test_demo_fixture_intent_synonyms_cover_the_demo_verbs() -> None:
    rules = {rule.verb: rule for rule in _fixture_rules()}
    expected = {
        "zapłać": ("PAY_GOLD", {"target_agent_id": "$target", "amount": "$quantity"}, {}),
        "pay": ("PAY_GOLD", {"target_agent_id": "$target", "amount": "$quantity"}, {}),
        "daj": (
            "INTERACT_WITH",
            {"target_object_id": "$object"},
            {"verb": "GIVE"},
        ),
        "give": (
            "INTERACT_WITH",
            {"target_object_id": "$object"},
            {"verb": "GIVE"},
        ),
        "weź": ("INTERACT_WITH", {"target_object_id": "$object"}, {"verb": "TAKE"}),
        "take": ("INTERACT_WITH", {"target_object_id": "$object"}, {"verb": "TAKE"}),
        "upuść": ("INTERACT_WITH", {"target_object_id": "$object"}, {"verb": "DROP"}),
        "drop": ("INTERACT_WITH", {"target_object_id": "$object"}, {"verb": "DROP"}),
        "użyj": ("INTERACT_WITH", {"target_object_id": "$object"}, {"verb": "USE"}),
        "use": ("INTERACT_WITH", {"target_object_id": "$object"}, {"verb": "USE"}),
        "idź": ("MOVE_TO", {"target_location_id": "$target"}, {}),
        "go": ("MOVE_TO", {"target_location_id": "$target"}, {}),
        "zakończ": ("COMPLETE_TASK", {"task_id": "$target"}, {"outcome": "SUCCESS"}),
        "complete": ("COMPLETE_TASK", {"task_id": "$target"}, {"outcome": "SUCCESS"}),
        "zacznij": ("BEGIN_TASK", {"task_id": "$target"}, {"status": "STARTED"}),
        "begin": ("BEGIN_TASK", {"task_id": "$target"}, {"status": "STARTED"}),
    }
    assert set(rules) == set(expected)
    for verb, (action, bind, fixed) in expected.items():
        rule = rules[verb]
        assert (rule.action, rule.bind, rule.fixed) == (action, bind, fixed), verb
        if action == "INTERACT_WITH" and fixed.get("verb") == "GIVE":
            assert rule.require == ("$target",)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda raw: raw["intent_synonyms"].append(dict(raw["intent_synonyms"][0])),
        lambda raw: raw["intent_synonyms"].append(
            {"verb": "skacz", "action": "RUN_QUERY", "bind": {}}
        ),
        lambda raw: raw["intent_synonyms"].append(
            {
                "verb": "skacz",
                "action": "PAY_GOLD",
                "bind": {"target_agent_id": "$target", "amount": "$bogus"},
            }
        ),
        lambda raw: raw["intent_synonyms"].append(
            {"verb": "skacz", "action": "PAY_GOLD", "bind": {"amount": "$quantity"}}
        ),
        lambda raw: raw["intent_synonyms"].append(
            {"verb": "skacz", "action": "MOVE_TO", "bind": {"bogus_field": "$target"}}
        ),
        lambda raw: raw["intent_synonyms"].append(
            {
                "verb": "skacz",
                "action": "INTERACT_WITH",
                "bind": {"target_object_id": "$object"},
                "fixed": {"verb": "NOPE"},
            }
        ),
        lambda raw: raw["intent_synonyms"].append(
            {"verb": "skacz", "action": "MOVE_TO", "bind": {}, "require": ["$bogus"]}
        ),
        lambda raw: raw["intent_synonyms"].append(
            {
                "verb": "skacz",
                "action": "MOVE_TO",
                "bind": {"target_location_id": "$target"},
                "extra": "x",
            }
        ),
    ],
)
def test_fixture_intent_synonym_validation_rejects_malformed_rules(mutate: Any) -> None:
    raw = copy.deepcopy(json.loads(WORLD.read_text(encoding="utf-8")))
    mutate(raw)
    with pytest.raises(ValueError):
        WorldFixture.model_validate(raw)


def test_intent_rule_normalizes_verb_and_is_extra_forbid() -> None:
    rule = IntentRule(
        verb="  PAY  ",
        action="PAY_GOLD",
        bind={"target_agent_id": "$target", "amount": "$quantity"},
    )
    assert rule.verb == "pay"
    with pytest.raises(ValidationError):
        IntentRule(verb="pay", action="WAIT", bind={}, unknown="x")  # type: ignore[call-arg]


# -- A4: resolver and normal validation path -----------------------------------


def test_resolver_maps_every_demo_rule_deterministically() -> None:
    rules = _fixture_rules()
    visible = _visible_nodes()

    cases: list[tuple[dict[str, Any], type[Any], str, str]] = [
        ({"verb": "zapłać", "target": "a:barris", "quantity": 3}, PayGold, "PAY_GOLD", "zapłać"),
        ({"verb": "  PAY  ", "target": "a:barris", "quantity": 2}, PayGold, "PAY_GOLD", "pay"),
        (
            {"verb": "daj", "object": "i:i_noz", "target": "a:barris"},
            InteractWith,
            "INTERACT_WITH",
            "daj",
        ),
        (
            {"verb": "give", "object": "i:i_noz", "target": "a:barris"},
            InteractWith,
            "INTERACT_WITH",
            "give",
        ),
        ({"verb": "weź", "object": "i:i_noz"}, InteractWith, "INTERACT_WITH", "weź"),
        ({"verb": "take", "object": "i:i_noz"}, InteractWith, "INTERACT_WITH", "take"),
        ({"verb": "upuść", "object": "i:i_noz"}, InteractWith, "INTERACT_WITH", "upuść"),
        ({"verb": "drop", "object": "i:i_noz"}, InteractWith, "INTERACT_WITH", "drop"),
        ({"verb": "użyj", "object": "i:i_noz"}, InteractWith, "INTERACT_WITH", "użyj"),
        ({"verb": "use", "object": "i:i_noz"}, InteractWith, "INTERACT_WITH", "use"),
        ({"verb": "idź", "target": "l:rynek"}, MoveTo, "MOVE_TO", "idź"),
        ({"verb": "go", "target": "l:rynek"}, MoveTo, "MOVE_TO", "go"),
        (
            {"verb": "zakończ", "target": "t_seed_herbs"},
            CompleteTask,
            "COMPLETE_TASK",
            "zakończ",
        ),
        (
            {"verb": "complete", "target": "t_seed_herbs"},
            CompleteTask,
            "COMPLETE_TASK",
            "complete",
        ),
        (
            {"verb": "zacznij", "target": "t_seed_herbs"},
            BeginTask,
            "BEGIN_TASK",
            "zacznij",
        ),
        ({"verb": "begin", "target": "t_seed_herbs"}, BeginTask, "BEGIN_TASK", "begin"),
    ]
    for raw_intent, model, action_type, rule_id in cases:
        intent = Intent.model_validate(raw_intent)
        first = resolve_intent(intent, rationale="r", rules=rules, visible_nodes=visible)
        second = resolve_intent(intent, rationale="r", rules=rules, visible_nodes=visible)
        assert isinstance(first.action, model), raw_intent
        assert first.action_type == action_type
        assert first.rule_id == rule_id
        assert first.bound_params == second.bound_params
        assert first.raw_intent == intent.model_dump(mode="json", exclude_none=True)

    pay = resolve_intent(
        Intent(verb="zapłać", target="a:barris", quantity=3),
        rationale="r",
        rules=rules,
        visible_nodes=visible,
    )
    assert pay.bound_params == {"amount": 3, "target_agent_id": "a:barris"}
    give = resolve_intent(
        Intent(verb="daj", object="i:i_noz", target="a:barris"),
        rationale="r",
        rules=rules,
        visible_nodes=visible,
    )
    assert give.bound_params == {"target_object_id": "i:i_noz", "verb": "GIVE"}


@pytest.mark.parametrize(
    "intent",
    [
        {"verb": "sprzedaj", "object": "i:i_noz"},
        {"verb": "zapłac", "target": "a:barris", "quantity": 1},
        {"verb": "paying", "target": "a:barris", "quantity": 1},
        {"verb": "zapłać", "target": "a:barris"},
        {"verb": "zapłać", "quantity": 1},
        {"verb": "weź"},
        {"verb": "daj", "object": "i:i_noz"},
        {"verb": "daj", "target": "a:barris"},
        {"verb": "zapłać", "target": "a:ghost", "quantity": 1},
        {"verb": "weź", "object": "i:missing"},
        {"verb": "weź", "object": "i:rynek"},
        {"verb": "idź", "target": "l:barris"},
        {"verb": "weź", "object": "i:i_noz", "target": "a:barris"},
        {"verb": "weź", "object": "i:i_noz", "quantity": 2},
        {"verb": "zapłać", "target": "barris", "quantity": 1, "object": "i:i_noz"},
    ],
)
def test_resolver_rejects_unmapped_missing_unknown_and_unbound_fields(
    intent: dict[str, Any],
) -> None:
    with pytest.raises(ResolverUnsupported):
        resolve_intent(
            Intent.model_validate(intent),
            rationale="r",
            rules=_fixture_rules(),
            visible_nodes=_visible_nodes(),
        )


def test_resolver_accepts_raw_visible_key_without_prefix() -> None:
    resolved = resolve_intent(
        Intent(verb="zapłać", target="barris", quantity=1),
        rationale="r",
        rules=_fixture_rules(),
        visible_nodes=_visible_nodes(),
    )
    assert isinstance(resolved.action, PayGold)
    assert resolved.action.target_agent_id == "barris"


def test_semantic_validator_intent_refusals_and_normal_path() -> None:
    validator = SemanticValidator()
    ctx = _ctx(
        extras=(
            GraphNode(key="i_ziola", label="Item", props={"name": "zioła"}),
            GraphNode(
                key="t_seed_herbs",
                label="Task",
                props={
                    "title": "Dostarczyć zioła",
                    "status": "in_progress",
                    "condition_kind": "item_at",
                    "condition_item": "i_ziola",
                    "condition_location": "rynek",
                },
            ),
            GraphNode(key="t_open", label="Task", props={"title": "Otwarte", "status": "open"}),
        ),
        extra_edges=(
            GraphEdge(type="OWNS", source="marta", target="i_ziola", props={}),
            GraphEdge(type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}),
        ),
    )

    def fail(intent: dict[str, Any]) -> Any:
        return validator.validate(_intent_decision(intent), ctx, agent_id="kael")

    unmapped = fail({"verb": "sprzedaj", "object": "i:i_ziola"})
    assert unmapped.ok is False and unmapped.report is not None
    assert unmapped.report.code is ErrorCode.E_INTENT_UNSUPPORTED
    assert unmapped.report.json_pointer == "/action/intent"
    assert unmapped.report.retryable is True

    for bad in (
        {"verb": "zapłać", "target": "a:barris"},
        {"verb": "weź", "object": "i:missing"},
        {"verb": "zapłać", "target": "a:barris", "quantity": 1, "object": "i:i_ziola"},
    ):
        result = fail(bad)
        assert result.report is not None and result.report.code is ErrorCode.E_INTENT_UNSUPPORTED

    leaked = fail({"verb": "MATCH", "target": "a:barris"})
    assert leaked.report is not None
    assert leaked.report.code is ErrorCode.E_CYPHER_LEAK
    assert leaked.report.json_pointer == "/action/intent/verb"
    assert leaked.report.retryable is False
    leaked_target = fail({"verb": "idź", "target": "l:MATCH"})
    assert leaked_target.report is not None
    assert leaked_target.report.json_pointer == "/action/intent/target"

    paid = validator.validate(
        _intent_decision({"verb": "zapłać", "target": "a:barris", "quantity": 3}),
        ctx,
        agent_id="kael",
    )
    assert paid.ok is True and paid.decision is not None
    assert isinstance(paid.decision.action, PayGold)
    assert paid.decision.action.amount == 3

    not_colocated = fail({"verb": "zapłać", "target": "a:marta", "quantity": 1})
    assert not_colocated.report is not None
    assert not_colocated.report.code is ErrorCode.E_NOT_CO_LOCATED
    assert not_colocated.report.json_pointer == "/action/target_agent_id"

    too_much = fail({"verb": "zapłać", "target": "a:barris", "quantity": 999})
    assert too_much.report is not None and too_much.report.code is ErrorCode.E_GOLD_INSUFFICIENT

    already = fail({"verb": "idź", "target": "l:karczma"})
    assert already.report is not None and already.report.code is ErrorCode.E_ALREADY_THERE

    transit = SemanticValidator().validate(
        _intent_decision({"verb": "zapłać", "target": "a:barris", "quantity": 1}),
        _ctx(transit=True, barris_at="karczma"),
        agent_id="kael",
    )
    assert transit.report is not None and transit.report.code is ErrorCode.E_IN_TRANSIT

    unmet = fail({"verb": "zakończ", "target": "t_seed_herbs"})
    assert unmet.report is not None
    assert unmet.report.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert unmet.report.json_pointer == "/action/task_id"

    illegal = fail({"verb": "zakończ", "target": "t_open"})
    assert illegal.report is not None
    assert illegal.report.code is ErrorCode.E_TASK_ILLEGAL_TRANSITION

    begun = validator.validate(
        _intent_decision({"verb": "zacznij", "target": "t_open"}), ctx, agent_id="kael"
    )
    assert begun.ok is True and begun.decision is not None
    assert isinstance(begun.decision.action, BeginTask)
    assert begun.decision.task_ref is not None
    assert begun.decision.task_ref.task_id == "t_open"


def test_unresolved_intent_never_maps_to_a_write() -> None:
    decision = _intent_decision({"verb": "sprzedaj", "object": "i:i_noz"})
    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(decision, ctx=_ctx())
    assert exc.value.code is ErrorCode.E_INTENT_UNSUPPORTED


# -- A5: turn diagnostics, replay and digest neutrality ------------------------


async def test_turn_runner_repairs_unsupported_intent_and_records_diagnostics() -> None:
    gate = _RecordingGate()
    runner = TurnRunner(
        retriever=_StaticRetriever(_ctx()),  # type: ignore[arg-type]
        inference=MockInference(
            [
                _intent_payload("kael", {"verb": "sprzedaj", "object": "i:i_noz"}),
                _intent_payload("kael", {"verb": "zapłać", "target": "a:barris", "quantity": 3}),
            ]
        ),
        gatekeeper=gate,  # type: ignore[arg-type]
        executor=_StubExecutor(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    result = await runner.run("kael", 1)
    assert result.report.degraded is False
    assert result.report.attempts == 2
    assert result.report.action_type == "PAY_GOLD"
    assert gate.calls and gate.calls[0][1].action.type == "PAY_GOLD"
    assert result.report.raw_intent == {"verb": "zapłać", "target": "a:barris", "quantity": 3}
    assert result.report.resolved_action == {
        "type": "PAY_GOLD",
        "rule_id": "zapłać",
        "params": {"target_agent_id": "a:barris", "amount": 3},
    }
    assert [a.error_code for a in result.report.rejected_attempts] == [
        ErrorCode.E_INTENT_UNSUPPORTED.value
    ]
    assert "/action/intent" in result.report.rejected_attempts[0].error_detail

    failed_gate = _RecordingGate()
    failed_runner = TurnRunner(
        retriever=_StaticRetriever(_ctx()),  # type: ignore[arg-type]
        inference=MockInference(
            [_intent_payload("kael", {"verb": "sprzedaj", "object": "i:i_noz"})] * 3
        ),
        gatekeeper=failed_gate,  # type: ignore[arg-type]
        executor=_StubExecutor(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    failed = await failed_runner.run("kael", 1)
    assert failed.report.degraded is True
    assert failed.report.action_type == "WAIT"
    assert failed.report.attempted_action_type == "INTENT"
    assert str(failed.report.fallback_reason).startswith(ErrorCode.E_INTENT_UNSUPPORTED.value)
    assert failed.report.raw_intent == {"verb": "sprzedaj", "object": "i:i_noz"}
    assert failed.report.resolved_action is None
    assert failed_gate.calls == []


def _tick_with_report(report: AgentTurnReport) -> TickReport:
    now = datetime.now(UTC)
    return TickReport(
        session_id=SESSION,
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(report,),
        trace_id="t",
        started_at=now,
        finished_at=now,
    )


def test_intent_diagnostics_are_digest_excluded() -> None:
    base = AgentTurnReport(agent_id="kael", action_type="PAY_GOLD")
    rich = AgentTurnReport(
        agent_id="kael",
        action_type="PAY_GOLD",
        raw_intent={"verb": "zapłać", "target": "a:barris", "quantity": 3},
        resolved_action={"type": "PAY_GOLD", "rule_id": "zapłać", "params": {"amount": 3}},
    )
    other = AgentTurnReport(
        agent_id="kael",
        action_type="PAY_GOLD",
        raw_intent={"verb": "pay", "target": "a:barris", "quantity": 2},
        resolved_action={"type": "MOVE_TO", "rule_id": "pay", "params": {}},
    )
    assert (
        _tick_with_report(base).deterministic_digest()
        == _tick_with_report(rich).deterministic_digest()
    )
    assert (
        _tick_with_report(rich).deterministic_digest()
        == _tick_with_report(other).deterministic_digest()
    )
    dumped = _tick_with_report(rich).model_dump(mode="json")["agents"][0]
    assert dumped["raw_intent"]["verb"] == "zapłać"
    assert dumped["resolved_action"]["rule_id"] == "zapłać"


async def test_replay_commits_recorded_decision_without_calling_resolver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first_gate = _RecordingGate()
    first_runner = TurnRunner(
        retriever=_StaticRetriever(_ctx()),  # type: ignore[arg-type]
        inference=MockInference(
            [_intent_payload("kael", {"verb": "zapłać", "target": "a:barris", "quantity": 3})]
        ),
        gatekeeper=first_gate,  # type: ignore[arg-type]
        executor=_StubExecutor(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    first = await first_runner.run("kael", 1)
    assert first.decision is not None and first.decision.action.type == "PAY_GOLD"

    import socius_engine.domain.intent as intent_module

    def _boom(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("resolver must not be called on replay")

    monkeypatch.setattr(intent_module, "resolve_intent", _boom)
    replay_gate = _RecordingGate()
    replay_runner = TurnRunner(
        retriever=_StaticRetriever(_ctx()),  # type: ignore[arg-type]
        inference=MockInference([]),
        gatekeeper=replay_gate,  # type: ignore[arg-type]
        executor=_StubExecutor(),  # type: ignore[arg-type]
        session_id=SESSION,
    )
    replayed = await replay_runner.run_recorded("kael", 1, decision=first.decision)
    assert replayed.report.degraded is False
    assert replayed.report.action_type == "PAY_GOLD"
    assert replay_gate.calls and replay_gate.calls[0][1] == first.decision


async def test_tick_engine_recorded_decisions_replay_without_inference(
    tmp_path: Any,
) -> None:
    decision = _decision(
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1, rationale="płacę")
    )

    class _RecordedRunner:
        def __init__(self) -> None:
            self.recorded: list[Any] = []
            self.ran = 0

        async def run(self, *_args: Any, **_kwargs: Any) -> Any:
            self.ran += 1
            raise AssertionError("normal inference path must not run on recorded replay")

        async def run_recorded(self, agent_id: str, tick_id: int, *, decision: Any, **_kw: Any):
            self.recorded.append((agent_id, tick_id, decision))
            return SimpleNamespace(
                report=AgentTurnReport(
                    agent_id=agent_id, action_type=decision.action.type, degraded=False
                ),
                command=None,
            )

    runner = _RecordedRunner()
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=__import__(
            "socius_engine.orchestrator.event_queue", fromlist=["EventQueue"]
        ).EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=42,
        agents=["kael"],
        session_id=SESSION,
        turn_runner=runner,
        ambient_beats=[],
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(0, recorded_decisions={"kael": decision})
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert runner.ran == 0
    assert runner.recorded == [("kael", 0, decision)]


# -- A7: metrics ---------------------------------------------------------------


def test_metrics_count_intent_commits_unsupported_and_histograms() -> None:
    routine = AgentTurnReport(
        agent_id="kael",
        action_type="ROUTINE",
        resolved_action={"type": "PAY_GOLD", "rule_id": "zapłać", "params": {}},
    )
    reports = [
        TickReport(
            session_id=SESSION,
            tick_id=0,
            status="COMMIT",
            rng_seed=1,
            graph_version_before=0,
            graph_version_after=1,
            agents=(
                AgentTurnReport(
                    agent_id="kael",
                    action_type="PAY_GOLD",
                    raw_intent={"verb": "zapłać", "target": "a:barris", "quantity": 3},
                    resolved_action={
                        "type": "PAY_GOLD",
                        "rule_id": "zapłać",
                        "params": {"amount": 3},
                    },
                ),
                AgentTurnReport(
                    agent_id="barris",
                    action_type="MOVE_TO",
                    raw_intent={"verb": "idź", "target": "l:rynek"},
                    resolved_action={
                        "type": "MOVE_TO",
                        "rule_id": "idź",
                        "params": {"target_location_id": "l:rynek"},
                    },
                ),
                AgentTurnReport(
                    agent_id="marta",
                    action_type="PAY_GOLD",
                    attempts=2,
                    raw_intent={"verb": "pay", "target": "a:kael", "quantity": 1},
                    resolved_action={"type": "PAY_GOLD", "rule_id": "pay", "params": {}},
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_INTENT_UNSUPPORTED",
                            error_detail="E_INTENT_UNSUPPORTED [ /action/intent ]",
                        ),
                    ),
                ),
                AgentTurnReport(
                    agent_id="ghost",
                    action_type="WAIT",
                    attempted_action_type="INTENT",
                    degraded=True,
                    fallback_reason="E_INTENT_UNSUPPORTED",
                    errors=("E_INTENT_UNSUPPORTED",),
                    raw_intent={"verb": "sprzedaj", "object": "i:i_noz"},
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_INTENT_UNSUPPORTED",
                            error_detail="E_INTENT_UNSUPPORTED [ /action/intent ]",
                        ),
                    ),
                ),
                routine,
            ),
            trace_id="t",
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
        )
    ]
    metrics = metrics_from_reports(reports)
    evaluation = evaluation_from_reports(reports)
    assert metrics["intent_commits"] == 3
    assert metrics["intent_unsupported"] == {
        "repairable": 2,
        "recovered": 1,
        "degraded": 1,
    }
    assert metrics["intent_resolved_by_action"] == {"MOVE_TO": 1, "PAY_GOLD": 2}
    assert metrics["intent_resolved_by_rule"] == {"idź": 1, "pay": 1, "zapłać": 1}
    for key in (
        "intent_commits",
        "intent_unsupported",
        "intent_resolved_by_action",
        "intent_resolved_by_rule",
    ):
        assert evaluation[key] == metrics[key]

    # Old reports without the D52 fields still compute zero/empty blocks.
    old = evaluation_from_reports(
        [
            TickReport(
                session_id=SESSION,
                tick_id=0,
                status="COMMIT",
                rng_seed=1,
                graph_version_before=0,
                graph_version_after=1,
                agents=(AgentTurnReport(agent_id="kael", action_type="WAIT"),),
                trace_id="t",
                started_at=datetime.now(UTC),
                finished_at=datetime.now(UTC),
            )
        ]
    )
    assert old["intent_commits"] == 0
    assert old["intent_unsupported"] == {"repairable": 0, "recovered": 0, "degraded": 0}
    assert old["intent_resolved_by_action"] == {}
    assert old["intent_resolved_by_rule"] == {}


def test_grammar_validator_accepts_intent_shape_and_unknown_refs_are_not_guessed() -> None:
    payload = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": 1,
        "agent_id": "kael",
        "context_id": str(CONTEXT_ID),
        "action": {
            "type": "INTENT",
            "intent": {"verb": "idź", "target": "l:rynek"},
            "rationale": "idę",
        },
        "rationale": "idę",
    }
    parsed = GrammarValidator().validate(
        json.dumps(payload, ensure_ascii=False), context_id=CONTEXT_ID, agent_id="kael"
    )
    assert parsed.ok is True and parsed.decision is not None
    assert isinstance(parsed.decision.action, IntentAction)


def test_intent_unsupported_error_is_exported() -> None:
    assert IntentUnsupported is ResolverUnsupported
    assert ErrorCode.E_INTENT_UNSUPPORTED.value == "E_INTENT_UNSUPPORTED"
