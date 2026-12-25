"""D48 unit tests: typed world-effect contract, mapping, refusals, templates, fixture rule."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    AgentDecision,
    ErrorCode,
    InteractWith,
    PayGold,
    TurnRejected,
    WorldFixture,
)
from socius_engine.graph.queries import READ_QUERIES, WRITE_QUERIES, read_query, write_query
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator import ActionExecutor, GrammarValidator, SemanticValidator
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.turn import (
    SYSTEM_PROMPT,
    TurnRunner,
)
from socius_engine.orchestrator.validators import SUPPORTED_INTERACT_VERBS

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")


def _ctx() -> GraphContext:
    return GraphContext(
        root_key="kael",
        tick=0,
        graph_version=1,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"gold": 14, "visibility": "PUBLIC"}),
            GraphNode(key="barris", label="Agent", props={"gold": 3, "visibility": "PUBLIC"}),
            GraphNode(key="marta", label="Agent", props={"gold": 9, "visibility": "PUBLIC"}),
            GraphNode(key="karczma", label="Location", props={"visibility": "PUBLIC"}),
            GraphNode(key="rynek", label="Location", props={"visibility": "PUBLIC"}),
            GraphNode(
                key="i_noz",
                label="Item",
                props={"name": "nóż", "owner_key": "barris", "visibility": "OWNER"},
            ),
            GraphNode(
                key="i_ziola",
                label="Item",
                props={"name": "zioła", "owner_key": None, "visibility": "PUBLIC"},
            ),
        ),
        edges=(
            GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="marta", target="rynek", props={}),
            GraphEdge(type="OWNS", source="barris", target="i_noz", props={}),
            GraphEdge(type="LOCATED_IN", source="i_ziola", target="rynek", props={}),
        ),
        lock_tokens={
            "Item:i_noz": LockToken(version=1, updated_tick=0),
            "Item:i_ziola": LockToken(version=1, updated_tick=0),
        },
    )


def _decision(action: Any, *, agent: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000001"),
        session_id="s",
        tick_id=0,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        rationale="efekt świata",
    )


class _JsonObjectOnly(MockInference):
    async def probe(self):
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
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx: Any, decision: Any, **_kwargs: Any) -> Any:
        self.calls += 1
        raise AssertionError("a missing-verb decision must never reach the commit path")


class _StubExecutor:
    def to_command(self, decision: Any, *, commit_tx_id: str, graph_version: int) -> Any:
        raise AssertionError("a missing-verb decision must never dispatch")


# -- A1: output contract and truthful hints -----------------------------------


def test_supported_verbs_are_exactly_take_give_use_drop():
    assert set(SUPPORTED_INTERACT_VERBS) == {"TAKE", "GIVE", "USE", "DROP"}
    assert set(InteractWith.model_fields) == {"rationale", "type", "target_object_id", "verb"}


def test_pay_gold_schema_bounds_and_rejects_bool():
    assert (
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1, rationale="płacę").amount
        == 1
    )
    assert (
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1000, rationale="płacę").amount
        == 1000
    )
    for amount in (0, 1001, -1, True, False, "5", 1.5):
        with pytest.raises(ValidationError):
            PayGold(
                type="PAY_GOLD",
                target_agent_id="a:barris",
                amount=amount,  # type: ignore[arg-type]
                rationale="płacę",
            )
    with pytest.raises(ValidationError):
        PayGold(type="PAY_GOLD", target_agent_id="", amount=1, rationale="płacę")


async def test_prompt_and_hint_advertise_only_the_real_effects():
    assert "PAY_GOLD" in SYSTEM_PROMPT
    assert "USE" in SYSTEM_PROMPT and "DROP" in SYSTEM_PROMPT
    assert "OPEN" not in SYSTEM_PROMPT and "READ" not in SYSTEM_PROMPT
    assert "DESTROY" not in SYSTEM_PROMPT

    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="s",
    )
    hint = await runner._structured_hint()
    assert '"verb":"TAKE|GIVE|USE|DROP"' in hint
    assert "TAKE|GIVE|OPEN|READ|USE|DESTROY" not in hint
    assert 'PAY_GOLD: {"type":"PAY_GOLD","target_agent_id":"a:...","amount":1}' in hint
    for token in ("OPEN", "READ", "DESTROY"):
        assert token not in hint


# -- A1/A2: mapping and typed refusals ----------------------------------------


def test_missing_or_empty_verb_is_never_invented_and_rejected_as_missing_field():
    # D48-E11: the legacy flat shape (no verb) must not be coerced to "USE".
    flat = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": "s",
        "tick_id": 0,
        "agent_id": "kael",
        "context_id": str(CONTEXT_ID),
        "type": "INTERACT",
        "action": "INTERACT",
        "target": "i:i_noz",
        "rationale": "działam",
    }
    coerced = TurnRunner._coerce_action_shape(flat)
    assert coerced["action"]["type"] == "INTERACT_WITH"
    assert "verb" not in coerced["action"]

    def envelope(action: dict[str, Any]) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "s",
            "tick_id": 0,
            "agent_id": "kael",
            "context_id": str(CONTEXT_ID),
            "action": action,
            "rationale": "działam",
        }

    typed_missing = envelope(
        {"type": "INTERACT_WITH", "target_object_id": "i:i_noz", "rationale": "działam"}
    )
    typed_empty = envelope(
        {
            "type": "INTERACT_WITH",
            "target_object_id": "i:i_noz",
            "verb": "",
            "rationale": "działam",
        }
    )
    grammar = GrammarValidator()
    for payload in (
        envelope(coerced["action"]),
        typed_missing,
        typed_empty,
    ):
        result = grammar.validate(
            json.dumps(payload, ensure_ascii=False),
            context_id=CONTEXT_ID,
            agent_id="kael",
        )
        assert result.ok is False
        assert result.report is not None
        assert result.report.code is ErrorCode.E_SCHEMA_MISSING_FIELD
        assert result.report.json_pointer == "/action/verb"
        assert result.report.retryable is True


async def test_missing_verb_payload_degrades_without_performing_use():
    flat = json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "s",
            "tick_id": 0,
            "agent_id": "kael",
            "context_id": str(CONTEXT_ID),
            "type": "INTERACT",
            "action": "INTERACT",
            "target": "i:i_noz",
            "rationale": "działam",
        },
        ensure_ascii=False,
    )
    gate = _RecordingGate()
    runner = TurnRunner(
        retriever=_StaticRetriever(_ctx()),  # type: ignore[arg-type]
        inference=MockInference([flat, flat, flat]),
        gatekeeper=gate,  # type: ignore[arg-type]
        executor=_StubExecutor(),  # type: ignore[arg-type]
        session_id="s",
    )
    result = await runner.run("kael", 0)
    assert result.report.degraded is True
    assert result.decision is None
    assert gate.calls == 0
    assert [a.error_code for a in result.report.rejected_attempts] == [
        ErrorCode.E_SCHEMA_MISSING_FIELD.value,
        ErrorCode.E_SCHEMA_MISSING_FIELD.value,
        ErrorCode.E_SCHEMA_MISSING_FIELD.value,
    ]
    assert all("/action/verb" in a.error_detail for a in result.report.rejected_attempts)


def test_use_drop_pay_gold_map_to_expected_write_actions():
    drop = to_validated_actions(
        _decision(
            InteractWith(
                type="INTERACT_WITH",
                target_object_id="i:i_noz",
                verb="DROP",
                rationale="kładę",
            ),
            agent="barris",
        ),
        ctx=_ctx().model_copy(update={"root_key": "barris"}),
    )
    assert [a.kind for a in drop] == ["drop_item"]
    assert drop[0].params["item_key"] == "i_noz"

    use = to_validated_actions(
        _decision(
            InteractWith(
                type="INTERACT_WITH", target_object_id="i:i_noz", verb="USE", rationale="używam"
            ),
            agent="barris",
        ),
        ctx=_ctx().model_copy(update={"root_key": "barris"}),
    )
    assert [a.kind for a in use] == ["use_item"]
    assert use[0].params["item_key"] == "i_noz"

    pay = to_validated_actions(
        _decision(
            PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=5, rationale="płacę")
        ),
        ctx=_ctx(),
    )
    assert [a.kind for a in pay] == ["transfer_gold", "relation_note"]
    assert pay[0].params["to_key"] == "barris"
    assert pay[0].params["amount"] == 5
    assert pay[1].params == {
        "target_key": "barris",
        "trust_delta": 0.10,
        "affinity_delta": 0.05,
        "reason": "pay_gold",
    }


def test_drop_missing_owns_is_item_not_owned_and_wrong_location_is_not_colocated():
    ctx = _ctx()
    # kael does not own i_noz (barris does).
    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(
            _decision(
                InteractWith(
                    type="INTERACT_WITH",
                    target_object_id="i:i_noz",
                    verb="DROP",
                    rationale="kładę",
                ),
                agent="kael",
            ),
            ctx=ctx,
        )
    assert exc.value.code is ErrorCode.E_ITEM_NOT_OWNED

    # Owned but placed somewhere else than the actor: co-location refusal.
    wrong = ctx.model_copy(
        update={
            "edges": (
                *ctx.edges,
                GraphEdge(type="LOCATED_IN", source="i_noz", target="rynek", props={}),
            )
        }
    )
    with pytest.raises(TurnRejected) as exc2:
        to_validated_actions(
            _decision(
                InteractWith(
                    type="INTERACT_WITH",
                    target_object_id="i:i_noz",
                    verb="DROP",
                    rationale="kładę",
                ),
                agent="barris",
            ),
            ctx=wrong.model_copy(update={"root_key": "barris"}),
        )
    assert exc2.value.code is ErrorCode.E_NOT_CO_LOCATED


def test_use_requires_ownership_or_placement_at_actor_location():
    ctx = _ctx().model_copy(update={"root_key": "barris"})
    # barris owns/carries i_noz -> allowed
    assert (
        to_validated_actions(
            _decision(
                InteractWith(
                    type="INTERACT_WITH", target_object_id="i_noz", verb="USE", rationale="używam"
                ),
                agent="barris",
            ),
            ctx=ctx,
        )[0].kind
        == "use_item"
    )

    # placed item at rynek by agent at rynek -> allowed
    placed = _decision(
        InteractWith(
            type="INTERACT_WITH", target_object_id="i_ziola", verb="USE", rationale="używam"
        ),
        agent="marta",
    )
    assert (
        to_validated_actions(placed, ctx=_ctx().model_copy(update={"root_key": "marta"}))[0].kind
        == "use_item"
    )

    # placed item at rynek by agent at karczma -> E_NOT_CO_LOCATED
    misplaced = _decision(
        InteractWith(
            type="INTERACT_WITH", target_object_id="i_ziola", verb="USE", rationale="używam"
        ),
        agent="kael",
    )
    with pytest.raises(TurnRejected) as exc:
        to_validated_actions(misplaced, ctx=_ctx())
    assert exc.value.code is ErrorCode.E_NOT_CO_LOCATED


def test_pay_gold_semantic_preconditions_are_typed_and_repairable():
    validator = SemanticValidator()

    def check(amount: int, target: str, agent: str = "kael") -> Any:
        decision = _decision(
            PayGold(type="PAY_GOLD", target_agent_id=target, amount=amount, rationale="płacę"),
            agent=agent,
        )
        return validator.validate(
            decision, _ctx().model_copy(update={"root_key": agent}), agent_id=agent
        )

    ok = check(5, "a:barris")
    assert ok.ok is True

    self_target = check(5, "a:kael")
    assert self_target.report.code is ErrorCode.E_SELF_TARGET
    self_plain = check(5, "kael")
    assert self_plain.report.code is ErrorCode.E_SELF_TARGET

    unknown = check(5, "a:ghost")
    assert unknown.report.code is ErrorCode.E_REF_UNKNOWN_AGENT
    assert unknown.report.retryable is True

    far = check(5, "a:marta")
    assert far.report.code is ErrorCode.E_NOT_CO_LOCATED
    assert far.report.retryable is True

    broke = check(20, "a:barris")
    assert broke.report.code is ErrorCode.E_GOLD_INSUFFICIENT
    assert broke.report.retryable is True


def test_unsupported_verbs_remain_open_read_destroy():
    validator = SemanticValidator()
    for verb in ("OPEN", "READ", "DESTROY"):
        decision = _decision(
            InteractWith(
                type="INTERACT_WITH",
                target_object_id="i:i_noz",
                verb=verb,  # type: ignore[arg-type]
                rationale="x",
            ),
            agent="barris",
        )
        result = validator.validate(
            decision, _ctx().model_copy(update={"root_key": "barris"}), agent_id="barris"
        )
        assert result.report is not None
        assert result.report.code is ErrorCode.E_VERB_UNSUPPORTED
        with pytest.raises(TurnRejected) as exc:
            to_validated_actions(decision, ctx=_ctx().model_copy(update={"root_key": "barris"}))
        assert exc.value.code is ErrorCode.E_VERB_UNSUPPORTED

    for verb in ("USE", "DROP"):
        decision = _decision(
            InteractWith(
                type="INTERACT_WITH",
                target_object_id="i:i_noz",
                verb=verb,  # type: ignore[arg-type]
                rationale="x",
            ),
            agent="barris",
        )
        result = validator.validate(
            decision, _ctx().model_copy(update={"root_key": "barris"}), agent_id="barris"
        )
        assert result.ok is True, verb


# -- executor mapping ----------------------------------------------------------


def test_executor_maps_new_effects_to_trade_and_observe():
    executor = ActionExecutor()
    dec = _decision(
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=5, rationale="płacę")
    )
    cmd = executor.to_command(dec, commit_tx_id="turn-1", graph_version=2)
    wc = executor.to_world_command(cmd)
    assert wc.action_type == "TRADE"
    assert wc.target_id == "a:barris"
    assert wc.payload["amount"] == 5

    for verb, expected in (("DROP", "TRADE"), ("USE", "OBSERVE")):
        dec2 = _decision(
            InteractWith(
                type="INTERACT_WITH",
                target_object_id="i:i_noz",
                verb=verb,  # type: ignore[arg-type]
                rationale="x",
            ),
            agent="barris",
        )
        cmd2 = executor.to_command(dec2, commit_tx_id="turn-2", graph_version=2)
        wc2 = executor.to_world_command(cmd2)
        assert wc2.action_type == expected, verb


# -- A9/A10: templates, no inline Cypher, determinism --------------------------


def test_d48_templates_are_registered_and_t17_stays_reserved():
    for name in ("T18_drop_item", "T19_use_item", "T20_transfer_gold"):
        assert name in WRITE_QUERIES, name
    assert "T21_delivery_guard" in READ_QUERIES
    assert "T21_delivery_guard" not in WRITE_QUERIES
    # D51: the previously reserved T17 name is now the improvised-action write template; the
    # condition guards T22..T25 are read-only.
    assert "T17_improv_event" in WRITE_QUERIES
    assert "T17_improv_event" not in READ_QUERIES
    for name in (
        "T22_condition_at",
        "T23_condition_item_at",
        "T24_condition_item_owned",
        "T25_condition_debt_amount",
    ):
        assert name in READ_QUERIES, name
        assert name not in WRITE_QUERIES, name

    for name in ("T18_drop_item", "T19_use_item", "T20_transfer_gold"):
        text = write_query(name)
        assert "$turn_id" in text
        assert ":$tick" not in text  # keys are content-derived, never wall-clock/now()
    guard = read_query("T21_delivery_guard")
    assert "deliver_item" in guard and "LOCATED_IN" in guard
    assert "timestamp" not in guard.lower() and "datetime" not in guard.lower()


# -- A6: fixture validation and demo fixture pin -------------------------------


def test_world_fixture_validates_delivery_references():
    raw = json.loads(WORLD.read_text(encoding="utf-8"))
    fixture = WorldFixture.model_validate(raw)
    herb = next(task for task in fixture.tasks if task.key == "t_seed_herbs")
    assert herb.location == "rynek"
    assert herb.deliver_item == "i_ziola"
    item = next(i for i in fixture.items if i.key == "i_ziola")
    assert (
        item.name == "zioła" and item.kind == "food" and item.value == 3 and item.owner == "marta"
    )
    assert ("KNOWS", "marta", "kael") in [
        (edge.type, edge.from_key, edge.to) for edge in fixture.edges
    ]
    edge = next(e for e in fixture.edges if e.type == "KNOWS" and e.from_key == "marta")
    assert edge.trust == 0.2 and edge.affinity == 0.3 and edge.since_tick == 0

    # Regression: every seeded deliver_item/location reference exists in the fixture.
    item_keys = {i.key for i in fixture.items}
    location_keys = {loc.key for loc in fixture.locations}
    for task in fixture.tasks:
        if task.location is not None:
            assert task.location in location_keys, task.key
        if task.deliver_item is not None:
            assert task.deliver_item in item_keys, task.key
            assert task.location is not None, task.key


@pytest.mark.parametrize(
    "mutator",
    [
        lambda raw: raw["tasks"][1].__setitem__("deliver_item", "i_missing"),
        lambda raw: raw["tasks"][1].__setitem__("location", "nowhere"),
        lambda raw: raw["tasks"][1].pop("location"),
    ],
)
def test_world_fixture_rejects_invalid_delivery_reference(mutator):
    raw = copy.deepcopy(json.loads(WORLD.read_text(encoding="utf-8")))
    mutator(raw)
    with pytest.raises(ValidationError):
        WorldFixture.model_validate(raw)
