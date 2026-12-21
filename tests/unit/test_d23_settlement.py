"""D23 unit tests — the pure settlement predicate and the GIVE mapping (A1/A2/A3/A5).

The graph-level behaviour (ownership, fact amount, task closure, rejection) is covered by
``tests/integration/test_d23_settlement.py``; this file pins the deterministic arithmetic and the
decision-contract surface, so a change that widens the action schema or reinterprets the payment
fails without Docker.
"""

from __future__ import annotations

from uuid import UUID

import pytest

from socius_engine.domain import (
    AgentDecision,
    CompleteTask,
    Debt,
    InteractWith,
    MoveTo,
    Payment,
    TaskRef,
    payment_for,
    resolve_give_recipient,
    settle,
)
from socius_engine.graph import GraphContext, GraphEdge, GraphNode, LockToken
from socius_engine.orchestrator.gatekeeper import to_validated_actions

CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")


def _ctx() -> GraphContext:
    """The two Karczma agents, the debt fact, and the snapshot lock tokens."""
    return GraphContext(
        root_key="barris",
        tick=0,
        graph_version=1,
        nodes=(
            GraphNode(key="barris", label="Agent", props={}),
            GraphNode(key="kael", label="Agent", props={}),
            GraphNode(
                key="f_seed_debt",
                label="Fact",
                props={
                    "subject_key": "barris",
                    "object_key": "kael",
                    "predicate": "MA_DŁUG",
                    "amount": 20,
                    "status": "active",
                },
            ),
            GraphNode(key="i_mieszec", label="Item", props={"value": 20}),
            GraphNode(key="t_seed_debt", label="Task", props={"status": "open"}),
        ),
        edges=(
            GraphEdge(type="LOCATED_IN", source="barris", target="karczma"),
            GraphEdge(type="LOCATED_IN", source="kael", target="karczma"),
            GraphEdge(type="OWNS", source="barris", target="i_mieszec"),
            GraphEdge(type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}),
        ),
        lock_tokens={"Item:i_mieszec": LockToken(version=1, updated_tick=0)},
    )


def _decision(action: object, *, task_ref: TaskRef | None = None) -> AgentDecision:
    return AgentDecision(
        session_id="s",
        tick_id=0,
        agent_id="barris",
        context_id=CONTEXT_ID,
        decision_id=UUID("00000000-0000-4000-8000-000000000001"),
        action=action,  # type: ignore[arg-type]
        task_ref=task_ref,
        rationale="płacę dług",
    )


# --- A3: the arithmetic ----------------------------------------------------------


def test_settle_clamps_to_the_debt_and_never_goes_negative():
    assert settle(20, 20) == (20, 0)
    assert settle(20, 3) == (3, 17)
    assert settle(20, 50) == (20, 0)
    assert settle(0, 20) == (0, 0)
    assert settle(20, 0) == (0, 20)
    with pytest.raises(ValueError):
        settle(-1, 0)
    with pytest.raises(ValueError):
        settle(1, -1)


def test_payment_for_needs_a_matching_active_unpaid_debt():
    debt = Debt(fact_key="f_seed_debt", debtor="barris", creditor="kael", amount=20, task_key="t")
    payment = payment_for([debt], debtor="barris", creditor="kael", value=2)
    assert payment == Payment(debt=debt, paid=2, amount_after=18)
    assert payment is not None and payment.closed is False
    assert payment_for([debt], debtor="barris", creditor="kael", value=20) == Payment(
        debt=debt, paid=20, amount_after=0
    )
    assert payment_for([debt], debtor="barris", creditor="marta", value=20) is None
    assert payment_for([debt], debtor="kael", creditor="barris", value=20) is None
    assert payment_for([debt], debtor="barris", creditor="kael", value=0) is None
    paid = Debt(fact_key="f_seed_debt", debtor="barris", creditor="kael", amount=0)
    assert payment_for([paid], debtor="barris", creditor="kael", value=20) is None


def test_payment_order_is_deterministic_when_two_debts_match():
    first = Debt(fact_key="f_a", debtor="barris", creditor="kael", amount=5)
    second = Debt(fact_key="f_b", debtor="barris", creditor="kael", amount=9)
    for debts in ([first, second], [second, first]):
        payment = payment_for(debts, debtor="barris", creditor="kael", value=4)
        assert payment is not None and payment.debt.fact_key == "f_a"
        assert payment.amount_after == 1


# --- A1: the implicit recipient --------------------------------------------------


def test_give_recipient_is_the_debt_creditor_when_co_located():
    assert resolve_give_recipient("barris", ["kael", "marta"], ["kael"]) == "kael"


def test_give_recipient_is_the_single_neighbour():
    assert resolve_give_recipient("barris", ["kael"], []) == "kael"


def test_give_recipient_never_guesses_when_ambiguous_or_alone():
    assert resolve_give_recipient("barris", ["kael", "marta"], []) is None
    assert resolve_give_recipient("barris", ["kael", "marta"], ["kael", "marta"]) is None
    assert resolve_give_recipient("barris", [], []) is None
    assert resolve_give_recipient("barris", ["barris"], []) is None


# --- A1/A2: the decision -> write mapping ---------------------------------------


def test_give_maps_to_transfer_plus_settlement_on_the_existing_schema():
    decision = _decision(
        InteractWith(
            type="INTERACT_WITH",
            target_object_id="i_mieszec",
            verb="GIVE",
            rationale="oddaję mieszek",
        )
    )
    actions = to_validated_actions(decision, ctx=_ctx())
    assert [action.kind for action in actions] == ["transfer_item", "settle_debt"]
    assert actions[0].params["item_key"] == "i_mieszec"
    assert actions[0].params["to_key"] == "kael"
    assert actions[1].params["to_key"] == "kael"
    # A5: no new decision field and no new verb; the mapping only reads the existing ones.
    assert set(InteractWith.model_fields) == {"rationale", "type", "target_object_id", "verb"}
    assert InteractWith.model_fields["verb"].annotation is not None


def test_give_without_a_resolvable_recipient_is_rejected_before_any_write():
    from socius_engine.domain import ErrorCode, TurnRejected

    ctx = _ctx().model_copy(
        update={
            "edges": tuple(edge for edge in _ctx().edges if edge.type != "LOCATED_IN"),
        }
    )
    decision = _decision(
        InteractWith(
            type="INTERACT_WITH",
            target_object_id="i_mieszec",
            verb="GIVE",
            rationale="oddaję mieszek",
        )
    )
    with pytest.raises(TurnRejected) as excinfo:
        to_validated_actions(decision, ctx=ctx)
    assert excinfo.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


def test_complete_task_success_requires_the_settlement_predicate():
    task_ref = TaskRef(task_id="t_seed_debt", title="debt", status="open")
    decision = _decision(
        CompleteTask(
            type="COMPLETE_TASK",
            task_id="t_seed_debt",
            outcome="SUCCESS",
            rationale="dług oddany",
        ),
        task_ref=task_ref,
    )
    (action,) = to_validated_actions(decision, ctx=_ctx())
    assert action.kind == "update_task"
    assert action.params["to_status"] == "done"
    assert action.params["requires_settled"] is True

    partial = _decision(
        CompleteTask(
            type="COMPLETE_TASK",
            task_id="t_seed_debt",
            outcome="PARTIAL",
            rationale="nie wyszło",
        ),
        task_ref=task_ref,
    )
    (partial_action,) = to_validated_actions(partial, ctx=_ctx())
    assert partial_action.params["to_status"] == "failed"
    assert partial_action.params["requires_settled"] is False


# --- A14: handle-normalisation parity (D23-T3a) ---------------------------------


def test_a14_rendered_item_and_task_handles_are_normalised():
    """The renderer emits ``i:``/``t:``; the same strip path accepts them as ``a:``/``l:``."""
    from socius_engine.orchestrator.gatekeeper import strip_handle
    from socius_engine.orchestrator.validators import resolve_handle, strip_task_key

    ctx = _ctx()
    assert resolve_handle("a:kael", ctx) is not None
    assert resolve_handle("i:i_mieszec", ctx) is not None
    assert resolve_handle("i:i_mieszec", ctx).key == "i_mieszec"  # type: ignore[union-attr]
    assert resolve_handle("t:t_seed_debt", ctx).key == "t_seed_debt"  # type: ignore[union-attr]
    # Unprefixed keys are still accepted (no regression for existing traces).
    assert resolve_handle("i_mieszec", ctx).key == "i_mieszec"  # type: ignore[union-attr]
    assert resolve_handle("t_seed_debt", ctx).key == "t_seed_debt"  # type: ignore[union-attr]
    assert strip_handle("a:kael") == "kael"
    assert strip_handle("i:i_mieszec") == "i_mieszec"
    assert strip_handle("t:t_seed_debt") == "t_seed_debt"
    assert strip_handle("i_mieszec") == "i_mieszec"
    assert strip_task_key("t:t_seed_debt") == "t_seed_debt"
    assert strip_task_key("Task:t_seed_debt") == "t_seed_debt"
    assert strip_task_key("t_seed_debt") == "t_seed_debt"


def test_a14_unknown_key_is_still_unknown_after_normalisation():
    """Stripping a prefix never invents a key: the reference check still rejects it."""
    from socius_engine.domain import ErrorCode
    from socius_engine.orchestrator.validators import SemanticValidator

    decision = _decision(
        InteractWith(
            type="INTERACT_WITH",
            target_object_id="i:not_a_real_item",
            verb="GIVE",
            rationale="płacę",
        )
    )
    result = SemanticValidator().validate(decision, _ctx(), agent_id="barris")
    assert result.ok is False
    assert result.report is not None
    assert result.report.code is ErrorCode.E_REF_UNKNOWN_NODE


def test_a14_decision_contract_fields_are_unchanged():
    """The normalisation is not a decision-contract change (A14/A5)."""
    from socius_engine.domain import AgentDecision

    assert set(InteractWith.model_fields) == {"rationale", "type", "target_object_id", "verb"}
    assert set(CompleteTask.model_fields) == {
        "rationale",
        "type",
        "task_id",
        "outcome",
        "evidence",
        "status",
    }
    assert set(AgentDecision.model_fields) == {
        "schema_version",
        "decision_id",
        "session_id",
        "tick_id",
        "agent_id",
        "context_id",
        "action",
        "dialogue",
        "task_ref",
        "memory_proposals",
        "rationale",
        "confidence",
    }


def test_other_verbs_do_not_gain_a_write_path():
    from socius_engine.domain import ErrorCode, TurnRejected

    decision = _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę"))
    assert [action.kind for action in to_validated_actions(decision, ctx=_ctx())] == ["move"]
    for verb in ("OPEN", "READ", "DESTROY"):
        action = InteractWith(
            type="INTERACT_WITH",
            target_object_id="i_mieszec",
            verb=verb,  # type: ignore[arg-type]
            rationale="x",
        )
        with pytest.raises(TurnRejected) as excinfo:
            to_validated_actions(_decision(action), ctx=_ctx())
        assert excinfo.value.code is ErrorCode.E_VERB_UNSUPPORTED


def test_the_cypher_literals_match_the_pure_constants():
    """Pins the two literals duplicated between the pure module, T11 and the instrument."""
    from socius_engine.domain import MONEY_ITEM_KIND, SETTLEABLE_TASK_STATUSES
    from socius_engine.graph.queries import write_query

    text = write_query("T11_settle_debt")
    assert MONEY_ITEM_KIND == "treasure"
    assert f"i.kind = '{MONEY_ITEM_KIND}'" in text
    for status in sorted(SETTLEABLE_TASK_STATUSES):
        assert f"'{status}'" in text
    guard = write_query("T12_task_settled_guard")
    assert "DEPENDS_ON" in guard and "MA_DŁUG" in guard
