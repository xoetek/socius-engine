"""Validation chain: GrammarValidator (parse + schema) and SemanticValidator (refs + policy).

Pure Python — no driver, no LLM. The same gates run for batched and serial turns, so a batched
and a serial turn produce identical ``ValidationErrorReport`` instances (B §6).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from ..domain import (
    COURTSHIP_INELIGIBLE_REPAIR_HINT,
    NO_PROPOSAL_REPAIR_HINT,
    REPAIR_HINTS,
    AcceptPartnership,
    AgentDecision,
    BeginTask,
    CompleteTask,
    DeclinePartnership,
    ErrorCode,
    Improvise,
    IntentAction,
    IntentRule,
    InteractWith,
    MemoryProposal,
    MemoryProposalKind,
    MoveTo,
    PayGold,
    ProposePartnership,
    SpeakTo,
    TaskRef,
    ValidationResult,
    ValidationStage,
    can_transition,
    condition_from_props,
    evaluate_condition,
    format_condition,
)
from ..domain import intent as intent_module
from ..domain.day_clock import (
    ADULT_AGE_YEARS,
    DAYS_PER_YEAR,
    TICKS_PER_DAY,
    age_days,
    life_stage_for,
)
from ..domain.ontology import RouteEdge, find_route, route_edges_from_graph_edges
from ..domain.prompts_pl import VALIDATOR_TASK_CONDITION_UNMET_TEMPLATE
from ..domain.trust import (
    PARTNER_MIN_AFFINITY,
    PARTNER_MIN_TRUST,
    TRUST_DEAL_FLOOR,
    open_courtship_proposal,
)
from ..graph.snapshot import GraphContext, GraphEdge, GraphNode
from .intent_rules import default_intent_rules

__all__ = [
    "CYPHER_TOKENS",
    "KNOWN_ACTION_TYPES",
    "SUPPORTED_INTERACT_VERBS",
    "GrammarValidator",
    "IntentDecisionResolution",
    "SemanticValidator",
    "memory_proposal_rejection",
    "resolve_handle",
    "resolve_intent_decision",
    "strip_task_key",
    "validate_decision_json",
]

_TRUTH_FACT_MARKER = "the LLM may propose BELIEF/OBSERVATION only"


def memory_proposal_rejection(
    proposal: MemoryProposal,
    ctx: GraphContext | None,
    *,
    index: int = 0,
) -> tuple[ErrorCode, str, str] | None:
    """Return ``(code, json_pointer, repair_hint)`` for an invalid proposal, else ``None``.

    D35-T1 (owner decisions A1/B1): only ``BELIEF``/``OBSERVATION`` proposals with the
    ``KNOWS_ABOUT`` predicate are writable, the target must be in the agent's snapshot, and
    ``evidence_event_id`` is a graph key naming an ``Event`` or ``Fact`` node (never a UUID).
    D43-M1: drop-eligible rejections are recorded and skipped at mapping time
    (``to_validated_actions``), never whole-turn failures; only ``TRUTH_FACT`` stays a semantic
    policy rejection (``E_TRUTH_FACT_FORBIDDEN``).
    """
    if proposal.kind == MemoryProposalKind.TRUTH_FACT:
        return (
            ErrorCode.E_TRUTH_FACT_FORBIDDEN,
            f"/memory_proposals/{index}/kind",
            "TRUTH_FACT is system-only; the LLM may propose BELIEF or OBSERVATION only",
        )
    if proposal.predicate != "KNOWS_ABOUT":
        return (
            ErrorCode.E_PREDICATE_NOT_ALLOWED,
            f"/memory_proposals/{index}/predicate",
            "only KNOWS_ABOUT has a belief write; FEELS_ABOUT/OWNS/WITNESSED/AT_LOCATION "
            "are refused",
        )
    target = None
    if ctx is not None:
        target = next((n for n in ctx.nodes if n.key == proposal.target_id), None)
    if target is None:
        return (
            ErrorCode.E_REF_UNKNOWN_NODE,
            f"/memory_proposals/{index}/target_id",
            "memory proposal target_id must be a node key in the EGO-SUBGRAPH; never invent ids",
        )
    evidence = proposal.evidence_event_id
    if not evidence:
        return (
            ErrorCode.E_REF_UNKNOWN_NODE,
            f"/memory_proposals/{index}/evidence_event_id",
            "evidence_event_id is required and must be an Event or Fact graph key (f_.../e_...)",
        )
    evidence_node = None
    if ctx is not None:
        evidence_node = next((n for n in ctx.nodes if n.key == evidence), None)
    if evidence_node is None or evidence_node.label not in {"Event", "Fact"}:
        return (
            ErrorCode.E_REF_UNKNOWN_NODE,
            f"/memory_proposals/{index}/evidence_event_id",
            "evidence_event_id must be an Event or Fact graph key present in the EGO-SUBGRAPH",
        )
    return None


def strip_task_key(handle: str) -> str:
    """Accept ``t_x``, ``t:t_x`` or a ``Task:t_x`` handle (D23-T3a)."""
    if handle.startswith("Task:"):
        return handle.split(":", 1)[1]
    return handle[2:] if handle.startswith("t:") else handle


def validate_decision_json(text: str) -> ValidationError | None:
    """Return the schema ``ValidationError`` for raw model output, or ``None`` if conformant.

    Reusable by ``InferenceClient.warmup(validator=...)`` so warm-up proves schema
    conformance, not merely JSON validity (next-gate T3).
    """
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return ValidationError.from_exception_data(
            "AgentDecision",
            [{"type": "value_error", "loc": ("json",), "input": text, "ctx": {"error": str(exc)}}],
        )
    try:
        AgentDecision.model_validate(data)
    except ValidationError as exc:
        return exc
    return None


KNOWN_ACTION_TYPES = frozenset(
    {
        "MOVE_TO",
        "SPEAK_TO",
        "INTERACT_WITH",
        "BEGIN_TASK",
        "COMPLETE_TASK",
        "WAIT",
        "PAY_GOLD",
        "PROPOSE_PARTNERSHIP",
        "ACCEPT_PARTNERSHIP",
        "DECLINE_PARTNERSHIP",
        "IMPROVISE",
        "INTENT",
    }
)

# D41-T7/D48: only these INTERACT_WITH verbs have a write mapping (TAKE -> item_claim,
# GIVE -> transfer_item + settle_debt, DROP -> drop_item, USE -> use_item). OPEN/READ/DESTROY
# remain repairable validation rejections, never a run-aborting NotImplementedError.
SUPPORTED_INTERACT_VERBS = frozenset({"TAKE", "GIVE", "USE", "DROP"})

CYPHER_TOKENS = (
    "MATCH",
    "MERGE",
    "SET",
    "CALL",
    "CREATE",
    "DELETE",
    "DETACH",
    "RETURN",
    "WITH",
    "UNWIND",
    "FOREACH",
    "LOAD CSV",
    "CYPHER",
)


# D23-T3a: the renderer emits ``a:``/``l:`` for agents/places and the prefixed key for items and
# tasks (``ITEM i:i_mieszec``, ``TASK t:t_seed_debt``). The normalisation is value-preserving: it
# strips exactly those four prefixes, never invents a key, and an unknown key is still rejected.
_HANDLE_PREFIXES = ("a:", "l:", "i:", "t:")
_HANDLE_LABELS = {"a:": "Agent", "l:": "Location"}


def resolve_handle(handle: str, ctx: GraphContext) -> GraphNode | None:
    """Resolve a rendered handle (``a:kael``, ``l:karczma``, ``i:i_noz``, ``t:t_seed_debt``)."""
    label = _HANDLE_LABELS.get(handle[:2])
    key = handle[2:] if handle[:2] in _HANDLE_PREFIXES else handle
    for node in ctx.nodes:
        if node.key == key and (label is None or node.label == label):
            return node
    return None


def _active_edge(edge: Any, tick: int) -> bool:
    """True when an edge is open at ``tick`` (valid_from<=tick<valid_to or valid_to null)."""
    props = getattr(edge, "props", {}) or {}

    def _int(value: Any, default: int) -> int:
        if value is None:
            return default
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    if _int(props.get("valid_from_tick"), 0) > tick:
        return False
    valid_to = props.get("valid_to_tick")
    return valid_to is None or _int(valid_to, 0) > tick


def _in_transit(ctx: GraphContext, agent_key: str) -> bool:
    """True when the agent carries the D49 journey state (moving_to + arrival_tick set)."""
    agent = next(
        (node for node in ctx.nodes if node.key == agent_key and node.label == "Agent"), None
    )
    if agent is None:
        return False
    props = agent.props
    return props.get("moving_to") is not None and props.get("arrival_tick") is not None


def _agent_is_dead(ctx: GraphContext, key: str) -> bool:
    """D98-D6: True when the Agent node ``key`` carries dead status or a ``died_tick``."""
    agent_key = key[2:] if key.startswith("a:") else key
    agent = next(
        (node for node in ctx.nodes if node.key == agent_key and node.label == "Agent"), None
    )
    if agent is None:
        return False
    props = agent.props or {}
    status = props.get("status")
    if status == "dead" or getattr(status, "value", status) == "dead":
        return True
    return props.get("died_tick") is not None


def _resolve_routes(ctx: GraphContext, routes: Sequence[RouteEdge] | None) -> tuple[RouteEdge, ...]:
    if routes is not None:
        return tuple(routes)
    return route_edges_from_graph_edges(ctx.edges)


def _location_of(ctx: GraphContext, agent_key: str) -> str | None:
    # D94-D3: a Player has no LOCATED_IN of its own; its location follows the open stay of the
    # Agent bound to the client (bound_agent_key set by T23_player_speak).
    node = next((n for n in ctx.nodes if n.key == agent_key), None)
    if node is not None and node.label == "Player":
        bound = node.props.get("bound_agent_key")
        if isinstance(bound, str) and bound and bound != agent_key:
            return _location_of(ctx, bound)
        return None
    for edge in ctx.edges:
        if edge.type == "LOCATED_IN" and edge.source == agent_key and _active_edge(edge, ctx.tick):
            return edge.target
    return None


def _active_knows_trust(ctx: GraphContext, source_key: str, target_key: str) -> float | None:
    """D91: trust of the actor's active outgoing KNOWS edge, or ``None`` when absent."""
    for edge in ctx.edges:
        if (
            edge.type == "KNOWS"
            and edge.source == source_key
            and edge.target == target_key
            and edge.props.get("valid_to_tick") is None
        ):
            raw = edge.props.get("trust")
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                return float(raw)
            return 0.0
    return None


def _item_placement(ctx: GraphContext, item_key: str) -> tuple[set[str], set[str]]:
    """Return (owners with active OWNS, locations with active LOCATED_IN) for an item."""
    owners: set[str] = set()
    locations: set[str] = set()
    for edge in ctx.edges:
        if not _active_edge(edge, ctx.tick):
            continue
        if edge.type == "OWNS" and edge.target == item_key:
            owners.add(edge.source)
        elif edge.type == "LOCATED_IN" and edge.source == item_key:
            locations.add(edge.target)
    return owners, locations


# D99: courtship eligibility and pending-proposal gates (validator, gatekeeper, affordances).
_COURTSHIP_EVENT_KINDS: frozenset[str] = frozenset(
    {"courtship", "partnership", "courtship_declined"}
)
_DEFAULT_KNOWS_AFFINITY = 0.5
_DEFAULT_KNOWS_TRUST = 0.0


def _courtship_event_rows(ctx: GraphContext) -> list[dict[str, Any]]:
    """D99: derive courtship-relevant Event rows from the snapshot (no stored pending node)."""
    rows: list[dict[str, Any]] = []
    for node in ctx.nodes:
        if node.label != "Event":
            continue
        kind = str(node.props.get("kind") or "").casefold()
        if kind not in _COURTSHIP_EVENT_KINDS:
            continue
        row: dict[str, Any] = {
            "key": node.key,
            "kind": kind,
            "tick": node.props.get("tick"),
            "actor_key": node.props.get("actor_key"),
        }
        prop_target = node.props.get("target_key")
        if isinstance(prop_target, str) and prop_target:
            row["target_key"] = prop_target
        targets: list[str] = []
        for edge in ctx.edges:
            if edge.type != "PARTICIPATED_IN" or edge.target != node.key:
                continue
            role = str(edge.props.get("role") or "").casefold()
            if role in {"listener", "target"} and edge.source not in targets:
                targets.append(edge.source)
        if targets:
            row["targets"] = targets
        rows.append(row)
    return rows


def _numeric_prop(value: Any, default: float) -> float:
    """Read a float edge prop; a bool or non-number falls back to the deterministic default."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return float(value)


def _active_knows_edge(ctx: GraphContext, source_key: str, target_key: str) -> GraphEdge | None:
    """The actor's active outgoing KNOWS edge to the target, or ``None`` when absent."""
    for edge in ctx.edges:
        if (
            edge.type == "KNOWS"
            and edge.source == source_key
            and edge.target == target_key
            and _active_edge(edge, ctx.tick)
        ):
            return edge
    return None


def _has_living_partner(ctx: GraphContext, key: str) -> bool:
    """D99-D5: True when an active ``PARTNER`` edge runs to a (probably) living Agent.

    An edge to a dead partner is memory and does not block (D99-D5); an endpoint missing from
    the snapshot cannot be proven dead, so it blocks conservatively.
    """
    for edge in ctx.edges:
        if edge.type != "PARTNER" or not _active_edge(edge, ctx.tick):
            continue
        if edge.source == key:
            other = edge.target
        elif edge.target == key:
            other = edge.source
        else:
            continue
        other_node = next((n for n in ctx.nodes if n.key == other and n.label == "Agent"), None)
        if other_node is None:
            return True
        if not _agent_is_dead(ctx, other_node.key):
            return True
    return False


def _age_refusal_reason(ctx: GraphContext, key: str) -> str | None:
    """D99: ``"age"``/``"child"`` ineligibility for one Agent key, or ``None`` when adult."""
    node = next((n for n in ctx.nodes if n.key == key and n.label == "Agent"), None)
    birth_tick = node.props.get("birth_tick") if node is not None else None
    if isinstance(birth_tick, bool) or not isinstance(birth_tick, int):
        return "age"
    try:
        days = age_days(birth_tick, ctx.tick, ticks_per_day=TICKS_PER_DAY)
        stage = life_stage_for(days, days_per_year=DAYS_PER_YEAR)
    except ValueError:
        return "age"
    if stage == "child":
        return "child"
    return None


def courtship_refusal(
    ctx: GraphContext, actor_key: str, target_key: str, action_type: str
) -> tuple[ErrorCode, str] | None:
    """D99-D3: snapshot eligibility refusal for a courtship action, else ``None``.

    Shared by the semantic validator, the gatekeeper backstop and the affordance renderer so all
    three agree on the same gates: alive, co-located, adult, unpartnered among the living, and
    (for a proposal) affinity/trust thresholds; accept/decline need an open proposal from the
    target inside the courtship window.
    """
    actor = actor_key[2:] if actor_key.startswith("a:") else actor_key
    target = target_key[2:] if target_key.startswith("a:") else target_key
    actor_node = next((n for n in ctx.nodes if n.key == actor and n.label == "Agent"), None)
    target_node = next((n for n in ctx.nodes if n.key == target and n.label == "Agent"), None)
    if actor_node is None or target_node is None:
        return (ErrorCode.E_REF_UNKNOWN_AGENT, "unknown")
    if actor == target:
        return (ErrorCode.E_SELF_TARGET, "self")
    if _agent_is_dead(ctx, actor) or _agent_is_dead(ctx, target):
        return (ErrorCode.E_AGENT_DEAD, "dead")
    if action_type == "DECLINE_PARTNERSHIP":
        proposal = open_courtship_proposal(
            _courtship_event_rows(ctx),
            actor_key=actor,
            target_key=target,
            tick=ctx.tick,
        )
        if proposal is None:
            return (ErrorCode.E_NO_PROPOSAL, "no_proposal")
        return None
    if action_type not in {"PROPOSE_PARTNERSHIP", "ACCEPT_PARTNERSHIP"}:
        return None
    actor_loc = _location_of(ctx, actor)
    target_loc = _location_of(ctx, target)
    if actor_loc is None or target_loc is None or actor_loc != target_loc:
        return (ErrorCode.E_NOT_CO_LOCATED, "not_co_located")
    for key in (actor, target):
        age_reason = _age_refusal_reason(ctx, key)
        if age_reason is not None:
            return (ErrorCode.E_COURTSHIP_INELIGIBLE, age_reason)
    if _has_living_partner(ctx, actor) or _has_living_partner(ctx, target):
        return (ErrorCode.E_COURTSHIP_INELIGIBLE, "already_partnered")
    if action_type == "PROPOSE_PARTNERSHIP":
        edge = _active_knows_edge(ctx, actor, target)
        affinity = (
            _numeric_prop(edge.props.get("affinity"), _DEFAULT_KNOWS_AFFINITY)
            if edge is not None
            else _DEFAULT_KNOWS_AFFINITY
        )
        trust = (
            _numeric_prop(edge.props.get("trust"), _DEFAULT_KNOWS_TRUST)
            if edge is not None
            else _DEFAULT_KNOWS_TRUST
        )
        reasons: list[str] = []
        if affinity < PARTNER_MIN_AFFINITY:
            reasons.append("affinity")
        if trust < PARTNER_MIN_TRUST:
            reasons.append("trust")
        if reasons:
            return (ErrorCode.E_COURTSHIP_INELIGIBLE, "+".join(reasons))
        return None
    proposal = open_courtship_proposal(
        _courtship_event_rows(ctx),
        actor_key=actor,
        target_key=target,
        tick=ctx.tick,
    )
    if proposal is None:
        return (ErrorCode.E_NO_PROPOSAL, "no_proposal")
    return None


def _courtship_refusal_hint(code: ErrorCode, reason: str, ctx: GraphContext) -> str:
    """D99-D3: condition-naming repairable hint for a courtship refusal."""
    if code is ErrorCode.E_AGENT_DEAD:
        return REPAIR_HINTS[ErrorCode.E_AGENT_DEAD]
    if code is ErrorCode.E_REF_UNKNOWN_AGENT:
        return _with_visible_agent_keys(
            "every id must exist in the EGO-SUBGRAPH; use the agent id (a:<key>), "
            "not the display name",
            ctx,
        )
    if code is ErrorCode.E_NOT_CO_LOCATED:
        return "courtship requires both agents to be at the same location"
    if code is ErrorCode.E_NO_PROPOSAL:
        return NO_PROPOSAL_REPAIR_HINT
    if code is ErrorCode.E_COURTSHIP_INELIGIBLE:
        if reason == "child":
            return (
                "courtship ineligible: child (both agents must be adults, "
                f"age >= {ADULT_AGE_YEARS})"
            )
        if reason == "age":
            return (
                "courtship ineligible: age (birth_tick required for both adults, "
                f"age >= {ADULT_AGE_YEARS})"
            )
        if reason == "already_partnered":
            return "courtship ineligible: already_partnered (one living partner allowed)"
        if reason == "affinity":
            return f"courtship ineligible: affinity < {PARTNER_MIN_AFFINITY}"
        if reason == "trust":
            return f"courtship ineligible: trust < {PARTNER_MIN_TRUST}"
        if reason == "affinity+trust":
            return (
                f"courtship ineligible: affinity < {PARTNER_MIN_AFFINITY} "
                f"and trust < {PARTNER_MIN_TRUST}"
            )
        return f"courtship ineligible: {reason} ({COURTSHIP_INELIGIBLE_REPAIR_HINT})"
    return REPAIR_HINTS.get(code, reason)


def _decision_text(decision: AgentDecision) -> str:
    action = decision.action
    parts = [
        decision.rationale,
        decision.dialogue or "",
        getattr(action, "rationale", ""),
        getattr(action, "what", "") or "",
    ]
    if isinstance(action, IntentAction):
        intent = action.intent
        parts.extend(
            [
                intent.verb,
                intent.object or "",
                intent.target or "",
                "" if intent.quantity is None else str(intent.quantity),
            ]
        )
    if isinstance(action, SpeakTo):
        parts.append(action.introduces_as or "")
    parts += [p.statement for p in decision.memory_proposals]
    return "\n".join(parts)


def _contains_cypher_token(value: object) -> bool:
    """True when any D41 query-language token occurs in ``value`` (case-insensitive)."""
    text = str(value or "").upper()
    return any(token in text for token in CYPHER_TOKENS)


def _with_visible_agent_keys(hint: str, ctx: GraphContext) -> str:
    """D95-D3.3: append the visible addressable agent keys to an unknown-target hint (<=300)."""
    keys = sorted(
        f"a:{node.key}" if node.label == "Agent" else str(node.key)
        for node in ctx.nodes
        if node.label in {"Agent", "Player"}
    )
    if not keys:
        return hint
    suffix = "; visible targets: " + ", ".join(keys)
    return (hint + suffix)[:300]


def _cypher_leak_pointer(decision: AgentDecision) -> str:
    """Deterministic JSON pointer naming the first leaking field (D51 I3, D52 A4)."""
    action = decision.action
    if isinstance(action, IntentAction):
        intent = action.intent
        if _contains_cypher_token(intent.verb):
            return "/action/intent/verb"
        if _contains_cypher_token(intent.object):
            return "/action/intent/object"
        if _contains_cypher_token(intent.target):
            return "/action/intent/target"
    if _contains_cypher_token(getattr(action, "what", "")):
        return "/action/what"
    if _contains_cypher_token(decision.rationale):
        return "/rationale"
    if _contains_cypher_token(getattr(action, "rationale", "")):
        return "/action/rationale"
    if _contains_cypher_token(getattr(action, "dialogue", "")):
        return "/action/dialogue"
    if _contains_cypher_token(getattr(action, "introduces_as", "")):
        return "/action/introduces_as"
    # D95-D2.4: a leaking decision-level dialogue (on any action) points at /dialogue.
    if _contains_cypher_token(decision.dialogue):
        return "/dialogue"
    return "/rationale"


@dataclass(frozen=True)
class IntentDecisionResolution:
    """Raw intent plus resolved typed action, kept as digest-excluded diagnostics (D52 A5)."""

    decision: AgentDecision
    raw_intent: dict[str, Any]
    action_type: str
    rule_id: str
    bound_params: dict[str, Any]


def resolve_intent_decision(
    decision: AgentDecision,
    ctx: GraphContext,
    *,
    rules: Sequence[IntentRule],
    agent_id: str,
    attempt: int,
) -> tuple[AgentDecision | None, IntentDecisionResolution | None, ValidationResult | None]:
    """Resolve a structured ``INTENT`` decision onto its typed action (D52 A2-A4).

    Runs before the gatekeeper (no write): a leaking raw intent field is a non-retryable
    ``E_CYPHER_LEAK``; an unresolvable intent is a repairable ``E_INTENT_UNSUPPORTED``.
    """
    action = decision.action
    if not isinstance(action, IntentAction):
        return decision, None, None

    raw = action.intent
    raw_dict = raw.model_dump(mode="json", exclude_none=True)
    if _in_transit(ctx, agent_id):
        return (
            None,
            None,
            ValidationResult.fail(
                stage=ValidationStage.SEMANTIC,
                code=ErrorCode.E_IN_TRANSIT,
                message=ErrorCode.E_IN_TRANSIT.value,
                json_pointer="/action",
                offending_value="INTENT",
                repair_hint=(
                    "agent is in transit; it has no location and cannot act at a place until arrival"
                ),
                retryable=True,
                attempt=attempt,
                agent_id=agent_id,
            ),
        )
    for field in ("verb", "object", "target"):
        value = getattr(raw, field)
        if _contains_cypher_token(value):
            return (
                None,
                None,
                ValidationResult.fail(
                    stage=ValidationStage.SEMANTIC,
                    code=ErrorCode.E_CYPHER_LEAK,
                    message=ErrorCode.E_CYPHER_LEAK.value,
                    json_pointer=f"/action/intent/{field}",
                    offending_value=value,
                    repair_hint="no query-language tokens in any field",
                    retryable=False,
                    attempt=attempt,
                    agent_id=agent_id,
                ),
            )
    if _contains_cypher_token(getattr(action, "rationale", "")):
        return (
            None,
            None,
            ValidationResult.fail(
                stage=ValidationStage.SEMANTIC,
                code=ErrorCode.E_CYPHER_LEAK,
                message=ErrorCode.E_CYPHER_LEAK.value,
                json_pointer="/action/rationale",
                offending_value=None,
                repair_hint="no query-language tokens in any field",
                retryable=False,
                attempt=attempt,
                agent_id=agent_id,
            ),
        )
    try:
        resolved = intent_module.resolve_intent(
            raw,
            rationale=decision.rationale,
            rules=tuple(rules),
            visible_nodes=ctx.nodes,
        )
    except intent_module.IntentUnsupported as exc:
        hint = (
            "use a verb from the world synonym table with its required $object/$target/"
            f"$quantity slots and visible refs: {exc.reason}"
        )[:300]
        return (
            None,
            None,
            ValidationResult.fail(
                stage=ValidationStage.SEMANTIC,
                code=ErrorCode.E_INTENT_UNSUPPORTED,
                message=ErrorCode.E_INTENT_UNSUPPORTED.value,
                json_pointer="/action/intent",
                offending_value=raw.verb,
                repair_hint=hint,
                retryable=True,
                attempt=attempt,
                agent_id=agent_id,
            ),
        )

    task_ref = decision.task_ref
    if task_ref is None and isinstance(resolved.action, (BeginTask, CompleteTask)):
        task_key = strip_task_key(resolved.action.task_id)
        node = next((n for n in ctx.nodes if n.key == task_key), None)
        if node is not None:
            task_ref = TaskRef(
                task_id=task_key,
                title=str(node.props.get("title") or "zadanie"),
                status=str(node.props.get("status") or "open"),
            )
    resolved_decision = decision.model_copy(
        update={"action": resolved.action, "task_ref": task_ref}
    )
    resolution = IntentDecisionResolution(
        decision=resolved_decision,
        raw_intent=raw_dict,
        action_type=resolved.action_type,
        rule_id=resolved.rule_id,
        bound_params=resolved.bound_params,
    )
    return resolved_decision, resolution, None


class GrammarValidator:
    """Gate (a): UTF-8 body → exactly one JSON value → ``AgentDecision`` → context match."""

    def validate(
        self,
        text: str,
        *,
        context_id: UUID,
        agent_id: str,
        attempt: int = 1,
    ) -> ValidationResult:
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return ValidationResult.fail(
                stage=ValidationStage.JSON_PARSE,
                code=ErrorCode.E_JSON_PARSE,
                message="output is not valid JSON",
                repair_hint="emit exactly one JSON object matching the AgentDecision schema",
                attempt=attempt,
                agent_id=agent_id,
            )

        if not isinstance(data, dict):
            return ValidationResult.fail(
                stage=ValidationStage.SCHEMA,
                code=ErrorCode.E_SCHEMA_TYPE,
                message="top-level JSON value must be an object",
                repair_hint="emit a single JSON object",
                attempt=attempt,
                agent_id=agent_id,
            )

        action = data.get("action")
        action_type = action.get("type") if isinstance(action, dict) else None
        if action_type not in KNOWN_ACTION_TYPES:
            return ValidationResult.fail(
                stage=ValidationStage.SCHEMA,
                code=ErrorCode.E_UNKNOWN_ACTION,
                message=f"unknown action type {action_type!r}",
                json_pointer="/action/type",
                offending_value=action_type,
                repair_hint=(
                    "use one of MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, "
                    "WAIT, PAY_GOLD, PROPOSE_PARTNERSHIP, ACCEPT_PARTNERSHIP, "
                    "DECLINE_PARTNERSHIP, IMPROVISE, INTENT"
                ),
                attempt=attempt,
                agent_id=agent_id,
            )

        # D48-E11: a missing or empty INTERACT_WITH verb is a repairable missing-field rejection;
        # the normaliser never invents a verb, so no silent USE effect can be performed.
        if action_type == "INTERACT_WITH" and isinstance(action, dict):
            verb = action.get("verb")
            if verb is None or (isinstance(verb, str) and not verb.strip()):
                return ValidationResult.fail(
                    stage=ValidationStage.SCHEMA,
                    code=ErrorCode.E_SCHEMA_MISSING_FIELD,
                    message="action.verb is required for INTERACT_WITH",
                    json_pointer="/action/verb",
                    offending_value=verb,
                    repair_hint="include verb: TAKE, GIVE, USE or DROP",
                    attempt=attempt,
                    agent_id=agent_id,
                )

        try:
            decision = AgentDecision.model_validate(data)
        except ValidationError as exc:
            errors = exc.errors()
            first: Any = errors[0] if errors else {}
            code = ErrorCode.E_SCHEMA_TYPE
            if any(_TRUTH_FACT_MARKER in str(err.get("msg", "")) for err in errors):
                code = ErrorCode.E_TRUTH_FACT_FORBIDDEN
            elif first.get("type") == "missing":
                code = ErrorCode.E_SCHEMA_MISSING_FIELD
            elif first.get("type") in {"enum", "literal_error"}:
                code = ErrorCode.E_SCHEMA_ENUM
            return ValidationResult.fail(
                stage=ValidationStage.SCHEMA,
                code=code,
                message=str(first.get("msg", "schema validation failed")),
                json_pointer=".".join(str(p) for p in first.get("loc", ())),
                offending_value=first.get("input"),
                repair_hint="fix the reported field; all ids must exist in the EGO-SUBGRAPH",
                attempt=attempt,
                agent_id=agent_id,
            )

        if decision.context_id != context_id:
            return ValidationResult.fail(
                stage=ValidationStage.POLICY,
                code=ErrorCode.E_CONTEXT_STALE,
                message="context_id does not match the supplied AgentContext",
                json_pointer="/context_id",
                offending_value=str(decision.context_id),
                repair_hint="echo the context_id you were given",
                attempt=attempt,
                agent_id=agent_id,
            )

        return ValidationResult.pass_(decision)


class SemanticValidator:
    """Gates (b)+(c): references, self-target, Cypher leak, write-set confinement."""

    def __init__(self, *, intent_rules: Sequence[IntentRule] | None = None) -> None:
        self.intent_rules = tuple(intent_rules) if intent_rules is not None else None

    def validate(
        self,
        decision: AgentDecision,
        ctx: GraphContext,
        *,
        agent_id: str,
        actor_id: str | None = None,
        attempt: int = 1,
        expected_graph_version: int | None = None,
        routes: Sequence[RouteEdge] | None = None,
        intent_rules: Sequence[IntentRule] | None = None,
    ) -> ValidationResult:
        if isinstance(decision.action, IntentAction):
            rules = (
                intent_rules
                if intent_rules is not None
                else self.intent_rules
                if self.intent_rules is not None
                else default_intent_rules()
            )
            resolved_decision, _resolution, failure = resolve_intent_decision(
                decision,
                ctx,
                rules=rules,
                agent_id=agent_id,
                attempt=attempt,
            )
            if failure is not None:
                return failure
            assert resolved_decision is not None
            decision = resolved_decision
        action = decision.action
        # D98-D6: an actor that is dead cannot act; the bound agent anchor is checked even for a
        # Player dialogue whose actor identity is the Player key.
        if _agent_is_dead(ctx, agent_id):
            return self._fail(
                ErrorCode.E_AGENT_DEAD,
                "/action",
                action.type,
                REPAIR_HINTS[ErrorCode.E_AGENT_DEAD],
                attempt=attempt,
                agent_id=agent_id,
            )
        # D49-K5: an in-transit agent has no location and no turn; any turn that somehow arises
        # gets a repairable E_IN_TRANSIT for MOVE_TO and every co-location-dependent effect,
        # before any target lookup can turn it into a different refusal.
        if _in_transit(ctx, agent_id) and (
            isinstance(
                action,
                (
                    MoveTo,
                    PayGold,
                    Improvise,
                    ProposePartnership,
                    AcceptPartnership,
                    DeclinePartnership,
                ),
            )
            or (isinstance(action, InteractWith) and action.verb in {"DROP", "USE", "GIVE", "TAKE"})
        ):
            return self._fail(
                ErrorCode.E_IN_TRANSIT,
                "/action",
                action.type,
                "agent is in transit; it has no location and cannot act at a place until arrival",
                attempt=attempt,
                agent_id=agent_id,
            )

        # D59-D2: a human dialogue actor is a Player identity, not an Agent; self-target is
        # checked against the supplied actor when one is given (defaults to the agent itself).
        actor_key = actor_id if actor_id is not None else agent_id
        for field in self._self_target_fields(decision):
            handle = getattr(decision.action, field, None)
            if handle is not None and handle in {f"a:{actor_key}", actor_key}:
                return self._fail(
                    ErrorCode.E_SELF_TARGET,
                    f"/action/{field}",
                    f"a:{actor_key}",
                    "an agent cannot target itself",
                    attempt=attempt,
                    agent_id=agent_id,
                )

        for field, allowed_labels in self._reference_fields(decision):
            handle = getattr(decision.action, field, None)
            if handle is None:
                continue
            node = resolve_handle(handle, ctx)
            unknown_code = (
                ErrorCode.E_REF_UNKNOWN_AGENT
                if isinstance(
                    decision.action,
                    (PayGold, ProposePartnership, AcceptPartnership, DeclinePartnership),
                )
                else ErrorCode.E_REF_UNKNOWN_NODE
            )
            if node is None:
                repair_hint = (
                    "every id must exist in the EGO-SUBGRAPH; use the agent id (a:<key>), "
                    "not the display name"
                    if unknown_code is ErrorCode.E_REF_UNKNOWN_AGENT
                    else "every id must exist in the EGO-SUBGRAPH; never invent ids"
                )
                if field == "target_agent_id" and action.type in {
                    "SPEAK_TO",
                    "PAY_GOLD",
                    "PROPOSE_PARTNERSHIP",
                    "ACCEPT_PARTNERSHIP",
                    "DECLINE_PARTNERSHIP",
                }:
                    repair_hint = _with_visible_agent_keys(repair_hint, ctx)
                return self._fail(
                    unknown_code,
                    f"/action/{field}",
                    handle,
                    repair_hint,
                    attempt=attempt,
                    agent_id=agent_id,
                )
            if allowed_labels and node.label not in allowed_labels:
                expected = (
                    allowed_labels[0] if len(allowed_labels) == 1 else " or ".join(allowed_labels)
                )
                return self._fail(
                    unknown_code,
                    f"/action/{field}",
                    handle,
                    f"expected a {expected} node",
                    attempt=attempt,
                    agent_id=agent_id,
                )
            if node.label == "Agent" and _agent_is_dead(ctx, node.key):
                return self._fail(
                    ErrorCode.E_AGENT_DEAD,
                    f"/action/{field}",
                    handle,
                    REPAIR_HINTS[ErrorCode.E_AGENT_DEAD],
                    attempt=attempt,
                    agent_id=agent_id,
                )

        # D41-T7: the schema allows OPEN|READ|USE|DROP|DESTROY; supported verbs are
        # TAKE/GIVE/USE/DROP (only these four have write mappings). OPEN/READ/DESTROY remain
        # repairable validation rejections.
        if isinstance(action, InteractWith) and action.verb not in SUPPORTED_INTERACT_VERBS:
            return self._fail(
                ErrorCode.E_VERB_UNSUPPORTED,
                "/action/verb",
                action.verb,
                "INTERACT_WITH supports only the verbs TAKE, GIVE, USE and DROP",
                attempt=attempt,
                agent_id=agent_id,
            )

        # D93-D3: a SPEAK_TO target must still be co-located at the event tick; a departed
        # target is a typed repairable refusal (the commit-time T26 guard is the race backstop).
        if isinstance(action, SpeakTo):
            speak_target_key = (
                action.target_agent_id[2:]
                if action.target_agent_id.startswith("a:")
                else action.target_agent_id
            )
            actor_loc = _location_of(ctx, agent_id)
            target_loc = _location_of(ctx, speak_target_key)
            if actor_loc is None or target_loc is None or actor_loc != target_loc:
                return self._fail(
                    ErrorCode.E_TARGET_LEFT,
                    "/action/target_agent_id",
                    action.target_agent_id,
                    REPAIR_HINTS[ErrorCode.E_TARGET_LEFT],
                    attempt=attempt,
                    agent_id=agent_id,
                )

        # D49-K2: MOVE_TO is a journey over committed CONNECTS routes: same-place refusal and
        # reachability are snapshot validations (never a fixture-list lookup).
        if isinstance(action, MoveTo):
            destination = resolve_handle(action.target_location_id, ctx)
            if destination is not None:
                origin = _location_of(ctx, agent_id)
                if origin == destination.key:
                    return self._fail(
                        ErrorCode.E_ALREADY_THERE,
                        "/action/target_location_id",
                        action.target_location_id,
                        "agent is already at this location",
                        attempt=attempt,
                        agent_id=agent_id,
                    )
                route = (
                    find_route(_resolve_routes(ctx, routes), origin, destination.key)
                    if origin is not None
                    else None
                )
                if route is None:
                    return self._fail(
                        ErrorCode.E_LOCATION_UNREACHABLE,
                        "/action/target_location_id",
                        action.target_location_id,
                        "MOVE_TO requires a CONNECTS route from the agent's current location",
                        attempt=attempt,
                        agent_id=agent_id,
                    )

        # D48-T1/E6: PAY_GOLD semantic preconditions from the snapshot (repairable rejections).
        if isinstance(action, PayGold):
            target_key = resolve_handle(action.target_agent_id, ctx)
            if target_key is not None:
                actor_loc = _location_of(ctx, agent_id)
                target_loc = _location_of(ctx, target_key.key)
                if actor_loc is None or target_loc is None or actor_loc != target_loc:
                    return self._fail(
                        ErrorCode.E_NOT_CO_LOCATED,
                        "/action/target_agent_id",
                        action.target_agent_id,
                        "PAY_GOLD requires the recipient to be at the same location as the actor",
                        attempt=attempt,
                        agent_id=agent_id,
                    )
                # D91-D5.3: an active outgoing KNOWS edge below the deal floor refuses the deal
                # before any write (repairable; first contact with no edge is allowed).
                knows_trust = _active_knows_trust(ctx, agent_id, target_key.key)
                if knows_trust is not None and knows_trust < TRUST_DEAL_FLOOR:
                    return self._fail(
                        ErrorCode.E_DISTRUST,
                        "/action/target_agent_id",
                        action.target_agent_id,
                        "target has negative trust; first build trust or pay someone else",
                        attempt=attempt,
                        agent_id=agent_id,
                    )
            actor = next((n for n in ctx.nodes if n.key == agent_id), None)
            raw_gold = actor.props.get("gold", 0) if actor is not None else 0
            gold = (
                int(raw_gold)
                if isinstance(raw_gold, (int, float)) and not isinstance(raw_gold, bool)
                else 0
            )
            if gold < action.amount:
                return self._fail(
                    ErrorCode.E_GOLD_INSUFFICIENT,
                    "/action/amount",
                    action.amount,
                    "PAY_GOLD amount exceeds the actor's gold",
                    attempt=attempt,
                    agent_id=agent_id,
                )

        # D99: courtship eligibility gates from the snapshot (repairable, condition-naming hints).
        if isinstance(action, (ProposePartnership, AcceptPartnership, DeclinePartnership)):
            courtship_target = (
                action.target_agent_id[2:]
                if action.target_agent_id.startswith("a:")
                else action.target_agent_id
            )
            if any(n.key == courtship_target and n.label == "Agent" for n in ctx.nodes):
                refusal = courtship_refusal(ctx, agent_id, courtship_target, action.type)
                if refusal is not None:
                    code, reason = refusal
                    return self._fail(
                        code,
                        "/action/target_agent_id",
                        action.target_agent_id,
                        _courtship_refusal_hint(code, reason, ctx),
                        attempt=attempt,
                        agent_id=agent_id,
                    )

        # D43-M1: only TRUTH_FACT remains a semantic whole-turn refusal. Drop-eligible proposals
        # (wrong predicate / unknown target or evidence / unsupported kind) pass validation here
        # and are dropped and recorded at mapping time by ``to_validated_actions``.
        for index, proposal in enumerate(decision.memory_proposals):
            if proposal.kind is not MemoryProposalKind.TRUTH_FACT:
                continue
            rejection = memory_proposal_rejection(proposal, ctx, index=index)
            if rejection is not None:
                code, pointer, hint = rejection
                leaf = pointer.rsplit("/", 1)[-1]
                if leaf == "kind":
                    offending: Any = getattr(proposal.kind, "value", proposal.kind)
                elif leaf == "predicate":
                    offending = proposal.predicate
                elif leaf == "target_id":
                    offending = proposal.target_id
                else:
                    offending = proposal.evidence_event_id
                return self._fail(
                    code,
                    pointer,
                    offending,
                    hint,
                    attempt=attempt,
                    agent_id=agent_id,
                )

        # Task lifecycle: the model may only request a legal FSM transition (M5-T4).
        task_result = self._check_task_transition(decision, ctx, agent_id=agent_id, attempt=attempt)
        if task_result is not None:
            return task_result

        # D51 I6: a snapshot-derivable unmet task condition is a repairable precheck refusal; a
        # condition the snapshot cannot evaluate passes here and the commit-time guard is the
        # race-safe backstop. PARTIAL/FAILED closures are never prechecked.
        if isinstance(action, CompleteTask) and action.outcome == "SUCCESS":
            task = next(
                (n for n in ctx.nodes if n.key == strip_task_key(action.task_id)),
                None,
            )
            if task is not None:
                condition = condition_from_props(task.props)
                if condition is not None:
                    status = evaluate_condition(
                        condition, nodes=ctx.nodes, edges=ctx.edges, tick=ctx.tick
                    )
                    if status is False:
                        return self._fail(
                            ErrorCode.E_TASK_REQUIREMENT_UNMET,
                            "/action/task_id",
                            action.task_id,
                            VALIDATOR_TASK_CONDITION_UNMET_TEMPLATE
                            % {"condition": format_condition(condition)},
                            attempt=attempt,
                            agent_id=agent_id,
                        )

        if any(token in _decision_text(decision).upper() for token in CYPHER_TOKENS):
            return self._fail(
                ErrorCode.E_CYPHER_LEAK,
                _cypher_leak_pointer(decision),
                None,
                "no query-language tokens in any field",
                retryable=False,
                attempt=attempt,
                agent_id=agent_id,
            )

        if expected_graph_version is not None and ctx.graph_version != expected_graph_version:
            return self._fail(
                ErrorCode.E_CONTEXT_STALE,
                "/",
                ctx.graph_version,
                "graph changed since the snapshot; re-read before deciding",
                attempt=attempt,
                agent_id=agent_id,
            )

        return ValidationResult.pass_(decision)

    @staticmethod
    def _self_target_fields(decision: AgentDecision) -> tuple[str, ...]:
        action_type = decision.action.type
        if action_type in {
            "SPEAK_TO",
            "PAY_GOLD",
            "PROPOSE_PARTNERSHIP",
            "ACCEPT_PARTNERSHIP",
            "DECLINE_PARTNERSHIP",
        }:
            return ("target_agent_id",)
        return ()

    @staticmethod
    def _reference_fields(
        decision: AgentDecision,
    ) -> tuple[tuple[str, tuple[str, ...]], ...]:
        action_type = decision.action.type
        if action_type == "MOVE_TO":
            return (("target_location_id", ("Location",)),)
        if action_type == "SPEAK_TO":
            # D94-D3: a human Player is an addressable SPEAK_TO listener; PAY_GOLD stays
            # Agent-only.
            return (("target_agent_id", ("Agent", "Player")),)
        if action_type == "INTERACT_WITH":
            return (("target_object_id", ("Item",)),)
        if action_type in {
            "PAY_GOLD",
            "PROPOSE_PARTNERSHIP",
            "ACCEPT_PARTNERSHIP",
            "DECLINE_PARTNERSHIP",
        }:
            return (("target_agent_id", ("Agent",)),)
        if action_type in {"BEGIN_TASK", "COMPLETE_TASK"}:
            return (("task_id", ("Task",)),)
        return ()

    @staticmethod
    def _check_task_transition(
        decision: AgentDecision,
        ctx: GraphContext,
        *,
        agent_id: str,
        attempt: int,
    ) -> ValidationResult | None:
        """Reject illegal task transitions before any write (open -> in_progress -> done|failed)."""
        action = decision.action
        if isinstance(action, BeginTask):
            task = next((n for n in ctx.nodes if n.key == strip_task_key(action.task_id)), None)
            if task is None:
                return None  # reference check reports E_REF_UNKNOWN_NODE
            if not can_transition(task.props.get("status", "open"), "in_progress"):
                return SemanticValidator._fail(
                    ErrorCode.E_TASK_ILLEGAL_TRANSITION,
                    "/action/task_id",
                    action.task_id,
                    "a task can only be started from status 'open'",
                    attempt=attempt,
                    agent_id=agent_id,
                )
        if isinstance(action, CompleteTask):
            task = next((n for n in ctx.nodes if n.key == strip_task_key(action.task_id)), None)
            if task is None:
                return None
            target = "done" if action.outcome == "SUCCESS" else "failed"
            if not can_transition(task.props.get("status", "open"), target):
                return SemanticValidator._fail(
                    ErrorCode.E_TASK_ILLEGAL_TRANSITION,
                    "/action/task_id",
                    action.task_id,
                    f"illegal task transition to {target}",
                    attempt=attempt,
                    agent_id=agent_id,
                )
        return None

    @staticmethod
    def _fail(
        code: ErrorCode,
        pointer: str,
        value: Any,
        hint: str,
        *,
        attempt: int,
        agent_id: str,
        retryable: bool = True,
    ) -> ValidationResult:
        return ValidationResult.fail(
            stage=ValidationStage.SEMANTIC,
            code=code,
            message=code.value,
            json_pointer=pointer,
            offending_value=value,
            repair_hint=hint,
            retryable=retryable,
            attempt=attempt,
            agent_id=agent_id,
        )
