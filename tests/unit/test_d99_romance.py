"""D99 unit tests: courtship actions, eligibility gates, pending window, affordances, C19.

Pure unit tests (no Neo4j, no network, no provider). Covers the action/write/enum/error
additions, the trust constants and Event-derived pending-proposal helper, validator and
gatekeeper refusals (condition-naming hints), writer param binding, affordance lines, the
prompt/hint surface and the C19/INV-20 registration.
"""

from __future__ import annotations

import re
from typing import Any, get_args
from uuid import UUID

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    AcceptPartnership,
    AgentAction,
    AgentDecision,
    DeclinePartnership,
    ProposePartnership,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WriteActionKind,
    open_courtship_proposal,
)
from socius_engine.domain.enums import EventKind
from socius_engine.domain.errors import REPAIR_HINTS, ErrorCode
from socius_engine.domain.invariants import CHECK_BY_INVARIANT, CHECKS, INVARIANTS
from socius_engine.domain.predicates import HOP1_TYPES
from socius_engine.domain.prompts_pl import (
    AFFORDANCE_LEGEND,
    EVENT_SUMMARY_TEMPLATES,
    STRUCTURED_HINT_TEXT,
    SYSTEM_PROMPT,
)
from socius_engine.domain.prompts_pl import (
    HOP1_TYPES as PROMPT_HOP1_TYPES,
)
from socius_engine.domain.trust import (
    COURTSHIP_WINDOW_TICKS,
    PARTNER_MIN_AFFINITY,
    PARTNER_MIN_TRUST,
)
from socius_engine.graph.queries import CHECK_QUERIES, WRITE_QUERIES, write_query
from socius_engine.graph.serializer import TYPE_RANK
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.graph.writer import (
    _GUARD_BY_KIND,
    _LEASE_GUARDED,
    _VERSION_GUARDED,
    TEMPLATE_BY_KIND,
    Writer,
)
from socius_engine.orchestrator import ContextBuilder
from socius_engine.orchestrator.consistency import RULES
from socius_engine.orchestrator.executor import ActionExecutor
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.turn_envelope import (
    _ACTION_FIELDS,
    _ALIASES,
    _TARGET_FIELD_BY_TYPE,
    action_field_names,
    normalise_action_envelope,
)
from socius_engine.orchestrator.validators import KNOWN_ACTION_TYPES, SemanticValidator

CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")
DECISION_ID = UUID("00000000-0000-4000-8000-000000000001")
TICK = 100


def _agent(key: str, **props: Any) -> GraphNode:
    base: dict[str, Any] = {
        "name": key.title(),
        "visibility": "PUBLIC",
        "status": "alive",
        "birth_tick": -16000,
    }
    base.update(props)
    return GraphNode(key=key, label="Agent", props=base)


def _loc(key: str) -> GraphNode:
    return GraphNode(key=key, label="Location", props={"name": key.title(), "visibility": "PUBLIC"})


def _edge(kind: str, source: str, target: str, **props: Any) -> GraphEdge:
    base: dict[str, Any] = {"valid_from_tick": 0, "valid_to_tick": None, "version": 1}
    base.update(props)
    return GraphEdge(type=kind, source=source, target=target, props=base)


def _ctx(
    *,
    actor_props: dict[str, Any] | None = None,
    target_props: dict[str, Any] | None = None,
    marta_props: dict[str, Any] | None = None,
    actor_at: str | None = "karczma",
    target_at: str | None = "karczma",
    knows: tuple[float, float] | None = (0.5, 0.7),
    pending_tick: int | None = None,
    pending_actor: str = "barris",
    extra_nodes: tuple[GraphNode, ...] = (),
    extra_edges: tuple[GraphEdge, ...] = (),
    tick: int = TICK,
) -> GraphContext:
    nodes: list[GraphNode] = [
        _agent("kael", **{"gold": 14, **(actor_props or {})}),
        _agent("barris", **(target_props or {})),
        _agent("marta", **(marta_props or {})),
        _loc("karczma"),
        _loc("rynek"),
    ]
    edges: list[GraphEdge] = []
    if actor_at is not None:
        edges.append(
            GraphEdge(
                type="LOCATED_IN",
                source="kael",
                target=actor_at,
                props={"valid_from_tick": 0, "valid_to_tick": None, "version": 1},
            )
        )
    if target_at is not None:
        edges.append(
            GraphEdge(
                type="LOCATED_IN",
                source="barris",
                target=target_at,
                props={"valid_from_tick": 0, "valid_to_tick": None, "version": 1},
            )
        )
    if knows is not None:
        trust, affinity = knows
        edges.append(_edge("KNOWS", "kael", "barris", trust=trust, affinity=affinity))
    # D93: the observer knows the co-located agents' display names (test fixtures).
    edges.append(
        GraphEdge(
            type="CALLS",
            source="kael",
            target="barris",
            props={"name": "Barris", "learned_tick": 0},
        )
    )
    edges.append(
        GraphEdge(
            type="CALLS",
            source="kael",
            target="marta",
            props={"name": "Marta", "learned_tick": 0},
        )
    )
    if pending_tick is not None:
        nodes.append(
            GraphNode(
                key="e_prop",
                label="Event",
                props={
                    "kind": "courtship",
                    "tick": pending_tick,
                    "actor_key": pending_actor,
                    "target_key": "kael",
                    "summary": "proponuje partnerstwo",
                    "visibility": "PUBLIC",
                },
            )
        )
        edges.append(_edge("PARTICIPATED_IN", pending_actor, "e_prop", role="actor"))
        edges.append(
            _edge(
                "PARTICIPATED_IN",
                "kael" if pending_actor != "kael" else "barris",
                "e_prop",
                role="target",
            )
        )
    nodes.extend(extra_nodes)
    edges.extend(extra_edges)
    return GraphContext(
        root_key="kael",
        tick=tick,
        depth=2,
        graph_version=1,
        nodes=tuple(nodes),
        edges=tuple(edges),
    )


def _decision(action: Any, *, agent: str = "kael", tick: int = TICK) -> AgentDecision:
    return AgentDecision(
        decision_id=DECISION_ID,
        session_id="d99:unit",
        tick_id=tick,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        rationale="działanie",
    )


def _propose(target: str = "a:barris") -> ProposePartnership:
    return ProposePartnership(
        type="PROPOSE_PARTNERSHIP", target_agent_id=target, rationale="zaloty"
    )


def _accept(target: str = "a:barris") -> AcceptPartnership:
    return AcceptPartnership(
        type="ACCEPT_PARTNERSHIP", target_agent_id=target, rationale="przyjmuję"
    )


def _decline(target: str = "a:barris") -> DeclinePartnership:
    return DeclinePartnership(
        type="DECLINE_PARTNERSHIP", target_agent_id=target, rationale="odrzucam"
    )


class _DriverStub:
    pass


# --------------------------------------------------------------------------- A1 surface


def test_action_models_union_and_closed_sets() -> None:
    for model, literal in (
        (ProposePartnership, "PROPOSE_PARTNERSHIP"),
        (AcceptPartnership, "ACCEPT_PARTNERSHIP"),
        (DeclinePartnership, "DECLINE_PARTNERSHIP"),
    ):
        assert set(model.model_fields) == {"rationale", "type", "target_agent_id"}
        action = model(type=literal, target_agent_id="a:barris", rationale="r")
        assert action.type == literal
        with pytest.raises(ValidationError):
            model(type=literal, target_agent_id="", rationale="r")  # type: ignore[arg-type]
        with pytest.raises(ValidationError):
            model(type=literal, target_agent_id="a:barris", rationale="r", extra=1)  # type: ignore[call-arg]

    annotation = get_args(AgentAction)
    assert {ProposePartnership, AcceptPartnership, DeclinePartnership} <= set(
        get_args(annotation[0])
    )
    for action in (_propose(), _accept(), _decline()):
        decision = _decision(action)
        assert decision.action.type == action.type

    kinds = get_args(WriteActionKind)
    assert {"propose_partnership", "accept_partnership", "decline_partnership"} <= set(kinds)
    assert {
        "PROPOSE_PARTNERSHIP",
        "ACCEPT_PARTNERSHIP",
        "DECLINE_PARTNERSHIP",
    } <= KNOWN_ACTION_TYPES
    assert action_field_names("PROPOSE_PARTNERSHIP") == ("rationale", "target_agent_id", "type")
    assert action_field_names("ACCEPT_PARTNERSHIP") == ("rationale", "target_agent_id", "type")
    assert action_field_names("DECLINE_PARTNERSHIP") == ("rationale", "target_agent_id", "type")
    assert set(_ACTION_FIELDS) >= {
        "PROPOSE_PARTNERSHIP",
        "ACCEPT_PARTNERSHIP",
        "DECLINE_PARTNERSHIP",
    }
    for action_type in ("PROPOSE_PARTNERSHIP", "ACCEPT_PARTNERSHIP", "DECLINE_PARTNERSHIP"):
        assert _TARGET_FIELD_BY_TYPE[action_type] == "target_agent_id"
    for alias, canonical in (
        ("PROPOSE", "PROPOSE_PARTNERSHIP"),
        ("ACCEPT", "ACCEPT_PARTNERSHIP"),
        ("DECLINE", "DECLINE_PARTNERSHIP"),
    ):
        assert _ALIASES[alias] == canonical

    # Alias rename inside a typed action (target -> target_agent_id), value-preserving.
    cleaned, _dropped = normalise_action_envelope(
        {"action": {"type": "PROPOSE_PARTNERSHIP", "target": "a:barris", "rationale": "r"}}
    )
    assert cleaned["action"]["target_agent_id"] == "a:barris"
    assert "target" not in cleaned["action"]


def test_event_kind_and_error_code_additions() -> None:
    assert EventKind.COURTSHIP.value == "courtship"
    assert EventKind.PARTNERSHIP.value == "partnership"
    assert EventKind.COURTSHIP_DECLINED.value == "courtship_declined"
    values = [kind.value for kind in EventKind]
    for kind in ("courtship", "partnership", "courtship_declined"):
        assert values.count(kind) == 1
    assert ErrorCode.E_COURTSHIP_INELIGIBLE.value == "E_COURTSHIP_INELIGIBLE"
    assert ErrorCode.E_NO_PROPOSAL.value == "E_NO_PROPOSAL"
    assert REPAIR_HINTS[ErrorCode.E_COURTSHIP_INELIGIBLE].strip()
    assert REPAIR_HINTS[ErrorCode.E_NO_PROPOSAL].strip()


def test_trust_constants_are_pinned() -> None:
    assert PARTNER_MIN_AFFINITY == 0.6
    assert PARTNER_MIN_TRUST == 0.1
    assert COURTSHIP_WINDOW_TICKS == 20


def test_writer_wiring_and_template_static_clauses() -> None:
    assert TEMPLATE_BY_KIND["propose_partnership"] == "T30_propose_partnership"
    assert TEMPLATE_BY_KIND["accept_partnership"] == "T29_partner"
    assert TEMPLATE_BY_KIND["decline_partnership"] == "T31_decline_partnership"
    for kind in ("propose_partnership", "accept_partnership", "decline_partnership"):
        assert kind in _VERSION_GUARDED
        assert kind in _LEASE_GUARDED
        assert _GUARD_BY_KIND[kind] == ("Agent", "agent")
    for name in ("T29_partner", "T30_propose_partnership", "T31_decline_partnership"):
        assert name in WRITE_QUERIES

    accept = write_query("T29_partner")
    assert "(a)-[p1:PARTNER]->(b)" in accept
    assert "(b)-[p2:PARTNER]->(a)" in accept
    assert "p1.since_tick = $tick" in accept and "p2.since_tick = $tick" in accept
    assert "e.kind = 'partnership'" in accept
    assert "e.target_key = $target_key" in accept
    assert "PARTICIPATED_IN {role: 'actor'}" in accept
    assert "PARTICIPATED_IN {role: 'target'}" in accept
    assert "PARTICIPATED_IN {role: 'witness'}" in accept
    assert "OCCURRED_AT" in accept
    assert "E_NO_PROPOSAL" in accept and "$courtship_window_ticks" in accept
    assert "E_COURTSHIP_INELIGIBLE:already_partnered" in accept
    assert "$adult_age_days * $ticks_per_day" in accept
    assert "E_AGENT_DEAD" in accept and "E_NOT_CO_LOCATED" in accept
    assert "a.version = $expected_version + 1 AND b.version = $to_expected_version + 1" in accept
    assert "e.kind = 'partnership'" in accept

    propose = write_query("T30_propose_partnership")
    assert "e.kind = 'courtship'" in propose
    assert "e.target_key = $target_key" in propose
    assert "$partner_min_affinity" in propose and "$partner_min_trust" in propose
    assert "E_COURTSHIP_INELIGIBLE:affinity" in propose
    assert "E_COURTSHIP_INELIGIBLE:trust" in propose
    assert "E_COURTSHIP_INELIGIBLE:child" in propose
    assert "E_COURTSHIP_INELIGIBLE:already_partnered" in propose
    assert "E_NOT_CO_LOCATED" in propose and "E_AGENT_DEAD" in propose
    assert ":PARTNER]->" not in propose and "MERGE (a)-[p" not in propose

    decline = write_query("T31_decline_partnership")
    assert "e.kind = 'courtship_declined'" in decline
    assert "E_NO_PROPOSAL" in decline
    assert "$courtship_window_ticks" in decline
    assert ":PARTNER]->" not in decline and "MERGE (a)-[p" not in decline
    for text in (accept, propose, decline):
        assert "datetime" not in text.lower() and "now()" not in text.lower()
        assert ".format" not in text and 'f"MATCH' not in text


def test_prompt_hint_and_slice_surface() -> None:
    for token in (
        "PROPOSE_PARTNERSHIP",
        "ACCEPT_PARTNERSHIP",
        "DECLINE_PARTNERSHIP",
        "PARTNER",
    ):
        assert token in SYSTEM_PROMPT
        assert token in STRUCTURED_HINT_TEXT
        assert token in AFFORDANCE_LEGEND
    assert (
        'PROPOSE_PARTNERSHIP: {"type":"PROPOSE_PARTNERSHIP","target_agent_id":"a:..."}'
        in STRUCTURED_HINT_TEXT
    )
    assert (
        'ACCEPT_PARTNERSHIP: {"type":"ACCEPT_PARTNERSHIP","target_agent_id":"a:..."}'
        in STRUCTURED_HINT_TEXT
    )
    assert (
        'DECLINE_PARTNERSHIP: {"type":"DECLINE_PARTNERSHIP","target_agent_id":"a:..."}'
        in STRUCTURED_HINT_TEXT
    )
    assert "PARTNER" in HOP1_TYPES and HOP1_TYPES == PROMPT_HOP1_TYPES
    assert "PARTNER" in TYPE_RANK
    assert "courtship_propose" in EVENT_SUMMARY_TEMPLATES
    assert "courtship_accept" in EVENT_SUMMARY_TEMPLATES
    assert "courtship_decline" in EVENT_SUMMARY_TEMPLATES


# --------------------------------------------------------------------------- pending helper


def _proposal_row(
    key: str = "e_p1", *, tick: int = 100, actor: str = "barris", target: str = "kael"
) -> dict[str, Any]:
    return {
        "key": key,
        "kind": "courtship",
        "tick": tick,
        "actor_key": actor,
        "target_key": target,
        "targets": [target],
    }


def test_open_courtship_proposal_window_and_cancellation() -> None:
    fresh = _proposal_row(tick=100 - COURTSHIP_WINDOW_TICKS)
    assert (
        open_courtship_proposal([fresh], actor_key="kael", target_key="barris", tick=100) is fresh
    )
    stale = _proposal_row(tick=100 - COURTSHIP_WINDOW_TICKS - 1)
    assert open_courtship_proposal([stale], actor_key="kael", target_key="barris", tick=100) is None
    future = _proposal_row(tick=101)
    assert (
        open_courtship_proposal([future], actor_key="kael", target_key="barris", tick=100) is None
    )
    # Wrong direction / wrong pair is not a proposal to the actor from the target.
    assert (
        open_courtship_proposal(
            [_proposal_row(tick=99)], actor_key="barris", target_key="kael", tick=100
        )
        is None
    )
    # A later decline or partnership between the pair closes the proposal.
    declined = {
        "key": "e_d1",
        "kind": "courtship_declined",
        "tick": 95,
        "actor_key": "kael",
        "target_key": "barris",
    }
    assert (
        open_courtship_proposal(
            [_proposal_row(tick=90), declined], actor_key="kael", target_key="barris", tick=100
        )
        is None
    )
    partnership = {**declined, "key": "e_m1", "kind": "partnership"}
    assert (
        open_courtship_proposal(
            [_proposal_row(tick=90), partnership],
            actor_key="kael",
            target_key="barris",
            tick=100,
        )
        is None
    )
    # Latest open proposal wins; an older closed one does not hide a newer open one.
    newer = _proposal_row("e_p2", tick=100)
    assert (
        open_courtship_proposal(
            [_proposal_row("e_p1", tick=90), declined, newer],
            actor_key="kael",
            target_key="barris",
            tick=100,
        )
        is newer
    )


# --------------------------------------------------------------------------- A3 validator/gatekeeper


def test_validator_accepts_eligible_propose_accept_decline() -> None:
    validator = SemanticValidator()
    ok_propose = validator.validate(_decision(_propose()), _ctx(), agent_id="kael")
    assert ok_propose.ok is True, ok_propose.report
    pending_ctx = _ctx(pending_tick=99)
    assert validator.validate(_decision(_accept()), pending_ctx, agent_id="kael").ok is True
    assert validator.validate(_decision(_decline()), pending_ctx, agent_id="kael").ok is True


@pytest.mark.parametrize(
    ("action", "ctx", "code", "fragment"),
    [
        (
            _propose(),
            _ctx(target_props={"status": "dead", "died_tick": 10}),
            ErrorCode.E_AGENT_DEAD,
            "dead",
        ),
        (
            _propose(),
            _ctx(target_at="rynek"),
            ErrorCode.E_NOT_CO_LOCATED,
            "same location",
        ),
        (
            _propose(),
            _ctx(target_props={"birth_tick": -1000}),
            ErrorCode.E_COURTSHIP_INELIGIBLE,
            "child",
        ),
        (
            _propose(),
            _ctx(
                extra_edges=(_edge("PARTNER", "kael", "marta"), _edge("PARTNER", "marta", "kael"))
            ),
            ErrorCode.E_COURTSHIP_INELIGIBLE,
            "already_partnered",
        ),
        (
            _propose(),
            _ctx(knows=(0.5, 0.4)),
            ErrorCode.E_COURTSHIP_INELIGIBLE,
            "affinity",
        ),
        (
            _propose(),
            _ctx(knows=(0.0, 0.7)),
            ErrorCode.E_COURTSHIP_INELIGIBLE,
            "trust",
        ),
        (
            _propose(),
            _ctx(knows=None),
            ErrorCode.E_COURTSHIP_INELIGIBLE,
            "affinity",
        ),
        (
            _accept(),
            _ctx(),
            ErrorCode.E_NO_PROPOSAL,
            "proposal",
        ),
        (
            _accept(),
            _ctx(pending_tick=TICK - COURTSHIP_WINDOW_TICKS - 1),
            ErrorCode.E_NO_PROPOSAL,
            "proposal",
        ),
        (
            _decline(),
            _ctx(),
            ErrorCode.E_NO_PROPOSAL,
            "proposal",
        ),
    ],
)
def test_validator_courtship_refusals_and_hints(
    action: Any, ctx: GraphContext, code: ErrorCode, fragment: str
) -> None:
    result = SemanticValidator().validate(_decision(action), ctx, agent_id="kael")
    assert not result.ok and result.report is not None
    assert result.report.code is code
    assert result.report.json_pointer == "/action/target_agent_id"
    assert result.report.retryable is True
    assert fragment in result.report.repair_hint


def test_validator_self_target_and_both_threshold_hint() -> None:
    validator = SemanticValidator()
    self_result = validator.validate(_decision(_propose("a:kael")), _ctx(), agent_id="kael")
    assert not self_result.ok and self_result.report is not None
    assert self_result.report.code is ErrorCode.E_SELF_TARGET

    both = validator.validate(_decision(_propose()), _ctx(knows=(0.0, 0.4)), agent_id="kael")
    assert not both.ok and both.report is not None
    assert both.report.code is ErrorCode.E_COURTSHIP_INELIGIBLE
    assert "affinity" in both.report.repair_hint and "trust" in both.report.repair_hint

    actor_child = validator.validate(
        _decision(_propose()), _ctx(actor_props={"birth_tick": -1000}), agent_id="kael"
    )
    assert actor_child.report is not None
    assert actor_child.report.code is ErrorCode.E_COURTSHIP_INELIGIBLE
    assert "child" in actor_child.report.repair_hint


def test_validator_dead_partner_does_not_block_new_courtship() -> None:
    ctx = _ctx(
        marta_props={"status": "dead", "died_tick": 50},
        extra_edges=(
            _edge("PARTNER", "kael", "marta"),
            _edge("PARTNER", "marta", "kael"),
        ),
    )
    result = SemanticValidator().validate(_decision(_propose()), ctx, agent_id="kael")
    assert result.ok is True, result.report


def test_gatekeeper_rechecks_every_gate_and_maps_actions() -> None:
    propose_actions = to_validated_actions(_decision(_propose()), ctx=_ctx())
    assert [a.kind for a in propose_actions] == ["propose_partnership"]
    assert propose_actions[0].params["target_key"] == "barris"
    assert propose_actions[0].params["summary"] == "składa propozycję partnerstwa"

    pending_ctx = _ctx(pending_tick=99)
    accept_actions = to_validated_actions(_decision(_accept()), ctx=pending_ctx)
    assert [a.kind for a in accept_actions] == ["accept_partnership"]
    assert accept_actions[0].params["summary"] == "zawiera partnerstwo"
    decline_actions = to_validated_actions(_decision(_decline()), ctx=pending_ctx)
    assert [a.kind for a in decline_actions] == ["decline_partnership"]
    assert decline_actions[0].params["summary"] == "odrzuca propozycję partnerstwa"

    cases = [
        (
            _propose(),
            _ctx(target_props={"status": "dead", "died_tick": 10}),
            ErrorCode.E_AGENT_DEAD,
        ),
        (_propose(), _ctx(target_at="rynek"), ErrorCode.E_NOT_CO_LOCATED),
        (_propose(), _ctx(target_props={"birth_tick": -1000}), ErrorCode.E_COURTSHIP_INELIGIBLE),
        (
            _propose(),
            _ctx(
                extra_edges=(_edge("PARTNER", "kael", "marta"), _edge("PARTNER", "marta", "kael"))
            ),
            ErrorCode.E_COURTSHIP_INELIGIBLE,
        ),
        (_propose(), _ctx(knows=(0.5, 0.4)), ErrorCode.E_COURTSHIP_INELIGIBLE),
        (_propose("a:kael"), _ctx(), ErrorCode.E_SELF_TARGET),
        (_accept(), _ctx(), ErrorCode.E_NO_PROPOSAL),
        (_decline(), _ctx(), ErrorCode.E_NO_PROPOSAL),
    ]
    for action, ctx, code in cases:
        with pytest.raises(TurnRejected) as exc:
            to_validated_actions(_decision(action), ctx=ctx)
        assert exc.value.code is code


def test_gatekeeper_allows_propose_against_dead_partner() -> None:
    ctx = _ctx(
        marta_props={"status": "dead", "died_tick": 50},
        extra_edges=(_edge("PARTNER", "kael", "marta"), _edge("PARTNER", "marta", "kael")),
    )
    actions = to_validated_actions(_decision(_propose()), ctx=ctx)
    assert actions[0].kind == "propose_partnership"


# --------------------------------------------------------------------------- writer params


def _turn(actions: tuple[ValidatedAction, ...], *, tick: int = TICK) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=f"d99:unit:{tick}:kael",
        session_id="d99:unit",
        tick=tick,
        agent_key="kael",
        graph_version=0,
        expected_versions={"Agent:kael": 3, "Agent:barris": 4},
        actions=actions,
    )


@pytest.mark.parametrize(
    ("kind", "template"),
    [
        ("propose_partnership", "T30_propose_partnership"),
        ("accept_partnership", "T29_partner"),
        ("decline_partnership", "T31_decline_partnership"),
    ],
)
def test_writer_params_bind_every_template_variable(kind: str, template: str) -> None:
    writer = Writer.__new__(Writer)
    action = ValidatedAction(kind=kind, params={"target_key": "barris"})  # type: ignore[arg-type]
    turn = _turn((action,))
    params = writer._params(turn, action, 0)
    referenced = set(re.findall(r"\$([A-Za-z_][A-Za-z0-9_]*)", write_query(template)))
    assert referenced <= params.keys()
    assert params["target_key"] == "barris"
    assert params["expected_version"] == 3
    if kind == "accept_partnership":
        assert params["to_expected_version"] == 4
    assert params["partner_min_affinity"] == PARTNER_MIN_AFFINITY
    assert params["partner_min_trust"] == PARTNER_MIN_TRUST
    assert params["courtship_window_ticks"] == COURTSHIP_WINDOW_TICKS
    assert params["adult_age_days"] == 16 * 20
    assert params["ticks_per_day"] == 20
    assert params["summary"].strip()


def test_writer_courtship_params_validate_and_reject() -> None:
    turn = _turn(())
    assert Writer._courtship_params(
        turn, ValidatedAction(kind="propose_partnership", params={"target_key": "barris"})
    )["summary"].strip()  # type: ignore[arg-type]
    missing = ValidatedAction(kind="propose_partnership", params={})  # type: ignore[arg-type]
    with pytest.raises(TurnRejected) as exc:
        Writer._courtship_params(turn, missing)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD
    for bad in (123, "", "Bad Key!"):
        with pytest.raises(TurnRejected) as exc_bad:
            Writer._courtship_params(
                turn,
                ValidatedAction(kind="propose_partnership", params={"target_key": bad}),  # type: ignore[arg-type]
            )
        assert exc_bad.value.code is ErrorCode.E_SCHEMA_TYPE
    with pytest.raises(TurnRejected) as self_exc:
        Writer._courtship_params(
            turn,
            ValidatedAction(kind="propose_partnership", params={"target_key": "kael"}),  # type: ignore[arg-type]
        )
    assert self_exc.value.code is ErrorCode.E_SELF_TARGET
    for bad_summary in (5, "", "   ", "x" * 401):
        with pytest.raises(TurnRejected) as summary_exc:
            Writer._courtship_params(
                turn,
                ValidatedAction(
                    kind="decline_partnership",
                    params={"target_key": "barris", "summary": bad_summary},
                ),  # type: ignore[arg-type]
            )
        assert summary_exc.value.code is ErrorCode.E_SCHEMA_TYPE


# --------------------------------------------------------------------------- A4 affordances


def test_affordance_eligible_propose_and_pending_accept_decline_markers() -> None:
    eligible = ContextBuilder(budget_tokens=3200).build(_ctx(knows=(0.5, 0.7)), agent_key="kael")
    assert (
        "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD,PROPOSE_PARTNERSHIP"
        in eligible.sections["DOSTĘPNE"]
    )
    # No gold -> no PAY_GOLD, still the eligible courtship verb.
    broke_ctx = _ctx(knows=(0.5, 0.7), actor_props={"gold": 0})
    broke = ContextBuilder(budget_tokens=3200).build(broke_ctx, agent_key="kael")
    assert "AGENT a:barris (Barris)|SPEAK_TO,PROPOSE_PARTNERSHIP" in broke.sections["DOSTĘPNE"]

    pending = ContextBuilder(budget_tokens=3200).build(
        _ctx(knows=(0.5, 0.7), pending_tick=99), agent_key="kael"
    )
    assert (
        "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD,PROPOSE_PARTNERSHIP,"
        "ACCEPT_PARTNERSHIP,DECLINE_PARTNERSHIP|propozycja"
    ) in pending.sections["DOSTĘPNE"]
    assert "ACCEPT_PARTNERSHIP" in pending.sections["DOSTĘPNE"][0]

    # Active partner marker + already-partnered blocks PROPOSE, pending still allows DECLINE.
    partnered = ContextBuilder(budget_tokens=3200).build(
        _ctx(
            knows=(0.5, 0.7),
            pending_tick=99,
            extra_edges=(
                _edge("PARTNER", "kael", "barris"),
                _edge("PARTNER", "barris", "kael"),
            ),
        ),
        agent_key="kael",
    )
    assert (
        "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD,DECLINE_PARTNERSHIP|partner|propozycja"
    ) in partnered.sections["DOSTĘPNE"]


def test_affordance_ineligible_contexts_stay_base_and_do_not_offer_courtship() -> None:
    for ctx in (
        _ctx(knows=(0.5, 0.4)),
        _ctx(knows=(0.0, 0.7)),
        _ctx(target_props={"birth_tick": -1000}),
        _ctx(knows=None),
        _ctx(extra_edges=(_edge("PARTNER", "kael", "marta"), _edge("PARTNER", "marta", "kael"))),
    ):
        built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
        offers = built.sections["DOSTĘPNE"]
        assert offers == ("AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD",)
        assert not any("PARTNERSHIP" in line for line in offers)


# --------------------------------------------------------------------------- A5 C19 / executor


def test_c19_invariant_registration_and_static_query() -> None:
    assert "C19_partner" in CHECK_QUERIES
    c19 = CHECK_QUERIES["C19_partner"]
    for token in (
        "PARTNER",
        "since_tick",
        "died_tick",
        "two_living_partners",
        "asymmetric",
        "since_in_future",
        "endpoint_not_agent",
    ):
        assert token in c19
    assert tuple(f"C{i}" for i in range(1, 20)) == CHECKS
    assert CHECK_BY_INVARIANT["INV-20"] == "C19"
    inv20 = next(inv for inv in INVARIANTS if inv.code == "INV-20")
    assert inv20.check == "C19"
    assert "symmetric" in inv20.description.lower()
    assert "C19" in RULES and "partner" in RULES["C19"].lower()
    assert ".format" not in c19 and 'f"MATCH' not in c19


def test_executor_maps_courtship_actions_to_observe_commands() -> None:
    executor = ActionExecutor()
    for action in (_propose(), _accept(), _decline()):
        decision = _decision(action)
        cmd = executor.to_command(decision, commit_tx_id="t", graph_version=1)
        world = executor.to_world_command(cmd)
        assert world.action_type == "OBSERVE"
        assert world.target_id == "a:barris"
        assert world.payload["rationale"] == action.rationale
