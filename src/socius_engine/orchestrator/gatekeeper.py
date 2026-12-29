"""TransactionGatekeeper — sole write path (WF_01), optimistic retry + conflict policy (B §4.3, §7).

The gatekeeper reduces a validated ``AgentDecision`` into a ``ValidatedTurn`` (resolved handles,
``expected_version`` from the snapshot's lock tokens) and commits it through :class:`Writer`
with at most one re-read/regeneration on an optimistic conflict.

D35: valid ``memory_proposals`` (``BELIEF``/``OBSERVATION`` + ``KNOWS_ABOUT`` with a snapshot
Event/Fact ``evidence_event_id``) map to ``knows_about`` belief writes (``KNOWS_ABOUT`` edges,
no Fact/Event). D43-M1: drop-eligible proposals (wrong predicate, unknown target or evidence,
unsupported kind) are dropped and recorded while the rest of the decision commits normally;
only ``TRUTH_FACT`` stays a whole-turn ``TurnRejected`` (``E_TRUTH_FACT_FORBIDDEN``).
``assert_fact`` and other template-less kinds are refused typed (``E_UNSUPPORTED_KIND``), and
System 2 only produces a ``reflect`` Event.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass

from ..domain import (
    AcceptPartnership,
    AgentDecision,
    BeginTask,
    CompleteTask,
    Conflict,
    ConflictPolicy,
    DeclinePartnership,
    ErrorCode,
    Improvise,
    IntentAction,
    InteractWith,
    MemoryProposalKind,
    MoveTo,
    PayGold,
    ProposePartnership,
    SpeakTo,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WaitAction,
    WriteOutcome,
    resolve_give_recipient,
)
from ..domain.ontology import RouteEdge, find_route, is_player_key, route_edges_from_graph_edges
from ..domain.prompts_pl import (
    EVENT_SUMMARY_TEMPLATES,
    MA_DLUG,
    TASK_OUTCOME_DEFAULT_LABEL,
    TASK_OUTCOME_LABELS,
)
from ..domain.trust import TRUST_DEAL_FLOOR, acquaintance_delta, acquaintance_reason
from ..graph.repository import GraphRepository
from ..graph.snapshot import GraphContext
from ..graph.writer import Writer
from .validators import (
    SUPPORTED_INTERACT_VERBS,
    _active_knows_trust,
    _in_transit,
    _item_placement,
    _location_of,
    courtship_refusal,
    memory_proposal_rejection,
)

__all__ = [
    "PLAYER_LEASE_OWNER",
    "PLAYER_TALK_TURN_NAMESPACE",
    "PLAYER_TURN_NAMESPACE",
    "S1_LEASE_OWNER",
    "S1_TURN_NAMESPACE",
    "S2_LEASE_OWNER",
    "S2_TURN_NAMESPACE",
    "TransactionGatekeeper",
    "TurnResult",
    "strip_handle",
    "to_validated_actions",
    "turn_id_for",
]

# D34-T1: S1 and S2 share a session/tick/agent space, so S2 needs its own turn-key namespace
# (idempotency ledger) and lease owner (no S1/S2 lease conflict on the same agent/tick).
S1_LEASE_OWNER = "worker-0"
S2_LEASE_OWNER = "s2-worker"
S1_TURN_NAMESPACE = "s1"
S2_TURN_NAMESPACE = "s2"
# D59-D2/D3: human participant turns use a distinct turn namespace + lease owner so they can
# never silently no-op against the bound agent's own S1 turn (or collide with S2).
PLAYER_TURN_NAMESPACE = "player"
PLAYER_TALK_TURN_NAMESPACE = "player-talk"
PLAYER_LEASE_OWNER = "player-worker"


@dataclass(frozen=True)
class TurnResult:
    outcome: WriteOutcome
    attempts: int
    degraded: bool = False
    # D43-M1: (proposal index, rejection code) for each dropped memory proposal.
    dropped_proposals: tuple[tuple[int, str], ...] = ()
    # D95-D2.2: committed dialogue-on-action speech event keys (``e_<turn>:speak:<idx>``).
    appended_speech: tuple[str, ...] = ()


def turn_id_for(decision: AgentDecision, *, namespace: str = S1_TURN_NAMESPACE) -> str:
    """Deterministic turn key (``_TurnAudit.turn_key`` / tenant of the idempotency ledger).

    The S1 form is byte-identical to the pre-D34 key. Another namespace inserts itself after the
    session, e.g. ``run:42:s2:0:kael`` for System 2, so the two paths can never collide while the
    same S2 turn still deduplicates on replay.
    """
    if namespace == S1_TURN_NAMESPACE:
        return f"{decision.session_id}:{decision.tick_id}:{decision.agent_id}"
    return f"{decision.session_id}:{namespace}:{decision.tick_id}:{decision.agent_id}"


def strip_handle(handle: str) -> str:
    """``a:kael``/``l:karczma``/``i:i_noz``/``t:t_seed_debt`` → the key (D23-T3a)."""
    return handle[2:] if handle[:2] in ("a:", "l:", "i:", "t:") else handle


def _display_name(ctx: GraphContext | None, key: str, *, fallback: str | None = None) -> str:
    """D73-D2: resolve a node display name from ``ctx``; strip handles and fall back to key.

    Prefers ``name`` and then ``title`` for Task nodes; returns ``fallback`` (or the stripped
    key when no fallback is given) when ``ctx`` is None or the node/name is absent.
    """
    raw_key = strip_handle(key)
    if ctx is not None:
        for node in ctx.nodes:
            if node.key != raw_key:
                continue
            name = node.props.get("name")
            if isinstance(name, str) and name.strip():
                return name.strip()
            if node.label == "Task":
                title = node.props.get("title")
                if isinstance(title, str) and title.strip():
                    return title.strip()
            break
    return fallback if fallback is not None else raw_key


def to_validated_actions(
    decision: AgentDecision,
    *,
    ctx: GraphContext | None = None,
    dropped: list[tuple[int, str]] | None = None,
    routes: Sequence[RouteEdge] | None = None,
    private: bool = False,
) -> tuple[ValidatedAction, ...]:
    """Map a validated ``AgentDecision`` onto whitelisted write actions (B §7).

    The base action mapping comes first; every valid ``memory_proposals`` entry appends one
    ``knows_about`` belief write in proposal order (D35-T1). D43-M1: a ``TRUTH_FACT`` proposal
    raises a typed ``TurnRejected`` (whole-turn policy signal); every other rejection is
    drop-eligible — the proposal is skipped and ``(index, code)`` appended to ``dropped`` when
    supplied.
    """
    actions = list(_base_actions(decision, ctx, routes=routes, private=private))
    for index, proposal in enumerate(decision.memory_proposals):
        rejection = memory_proposal_rejection(proposal, ctx, index=index)
        if rejection is not None:
            if rejection[0] is ErrorCode.E_TRUTH_FACT_FORBIDDEN:
                raise TurnRejected(rejection[0])
            if dropped is not None:
                dropped.append((index, rejection[0].value))
            continue
        stance = "believe" if proposal.kind == MemoryProposalKind.BELIEF else "observation"
        actions.append(
            ValidatedAction(
                kind="knows_about",
                params={
                    "target_key": proposal.target_id,
                    "source": "llm",
                    "confidence": proposal.confidence,
                    "stance": stance,
                },
            )
        )
    return tuple(actions)


def _base_actions(
    decision: AgentDecision,
    ctx: GraphContext | None,
    *,
    routes: Sequence[RouteEdge] | None = None,
    private: bool = False,
) -> tuple[ValidatedAction, ...]:
    """Map the decision's action onto its writes plus any appended dialogue speech (D95-D2)."""
    actions = list(_action_writes(decision, ctx, routes=routes, private=private))
    speech = _dialogue_speech_write(decision, ctx)
    if speech is not None:
        if isinstance(decision.action, MoveTo):
            # D95-D2.2/D2.3: T18_move closes the actor's origin stay at the event tick, so a
            # speak emitted after it would find no open LOCATED_IN (no OCCURRED_AT, no
            # witnesses). Speak first so T2_speak observes the pre-move origin stay and the
            # co-located witnesses at the departure tick.
            actions.insert(0, speech)
        else:
            actions.append(speech)
    return tuple(actions)


def _dialogue_speech_write(
    decision: AgentDecision, ctx: GraphContext | None
) -> ValidatedAction | None:
    """D95-D2.2: one appended public speak write for a non-SPEAK_TO decision-level dialogue.

    Listener = the action's own target agent when the action has one (``PAY_GOLD``'s
    ``target_agent_id``); otherwise no addressee (broadcast). Tone neutral, no ``relation_note``
    and public only: the words are words, trust stays with the action's own effect. The write is
    the last action of the commit (or the first action for ``MOVE_TO``, so the speech observes
    the pre-move origin stay), so its deterministic T2 event key is ``e_<turn>:speak:<idx>``.
    """
    if isinstance(decision.action, SpeakTo):
        return None
    dialogue = decision.dialogue
    if not isinstance(dialogue, str) or not dialogue.strip():
        return None
    listener = (
        strip_handle(decision.action.target_agent_id)
        if isinstance(
            decision.action,
            (PayGold, ProposePartnership, AcceptPartnership, DeclinePartnership),
        )
        else None
    )
    return ValidatedAction(
        kind="speak",
        params={
            "targets": [listener] if listener else [],
            "summary": dialogue.strip()[:400],
            "location_key": _current_location(ctx, decision.agent_id),
            "private": False,
            "visibility": "PUBLIC",
            "owner_id": None,
        },
    )


def _action_writes(  # type: ignore[return]
    decision: AgentDecision,
    ctx: GraphContext | None,
    *,
    routes: Sequence[RouteEdge] | None = None,
    private: bool = False,
) -> tuple[ValidatedAction, ...]:
    """Map the decision's single action onto its whitelisted write action(s)."""
    action = decision.action

    if (
        ctx is not None
        and _in_transit(ctx, decision.agent_id)
        and (
            isinstance(
                action,
                (
                    MoveTo,
                    PayGold,
                    Improvise,
                    IntentAction,
                    ProposePartnership,
                    AcceptPartnership,
                    DeclinePartnership,
                ),
            )
            or (isinstance(action, InteractWith) and action.verb in {"DROP", "USE", "GIVE", "TAKE"})
        )
    ):
        raise TurnRejected(ErrorCode.E_IN_TRANSIT)

    if isinstance(action, MoveTo):
        destination = strip_handle(action.target_location_id)
        if ctx is None:
            path: tuple[str, ...] = (destination,)
            travel_ticks = 1
            summary = EVENT_SUMMARY_TEMPLATES["move_depart"] % {"destination": destination}
        else:
            origin = _location_of(ctx, decision.agent_id)
            if origin is None:
                raise TurnRejected(ErrorCode.E_LOCATION_UNREACHABLE)
            if origin == destination:
                raise TurnRejected(ErrorCode.E_ALREADY_THERE)
            resolved = (
                tuple(routes) if routes is not None else route_edges_from_graph_edges(ctx.edges)
            )
            route = find_route(resolved, origin, destination)
            if route is None:
                raise TurnRejected(ErrorCode.E_LOCATION_UNREACHABLE)
            path = route.path
            travel_ticks = route.travel_ticks
            origin_name = _display_name(ctx, origin)
            destination_name = _display_name(ctx, destination)
            route_text = " -> ".join(_display_name(ctx, step) for step in path)
            summary = EVENT_SUMMARY_TEMPLATES["move_depart_route"] % {
                "origin_name": origin_name,
                "destination_name": destination_name,
                "route_text": route_text,
            }
        return (
            ValidatedAction(
                kind="move",
                params={
                    "to_key": destination,
                    "travel_ticks": travel_ticks,
                    "path": list(path),
                    "summary": summary,
                },
            ),
        )
    if isinstance(action, SpeakTo):
        listener = strip_handle(action.target_agent_id)
        params: dict[str, object] = {
            "targets": [listener],
            "summary": action.dialogue[:400],
            "location_key": _current_location(ctx, decision.agent_id),
            "private": private,
            "visibility": "PRIVATE" if private else "PUBLIC",
            "owner_id": listener if private else None,
        }
        actions = [ValidatedAction(kind="speak", params=params)]
        # D94-D5: a human Player listener is trust-neutral — only the speak action, no
        # relation_note (no KNOWS edge to a non-Agent) and no introduce (T25 observers are
        # Agents; the Player introduction path is T27 on the player speech path).
        listener_node = (
            next((n for n in ctx.nodes if n.key == listener), None) if ctx is not None else None
        )
        if is_player_key(listener) or (
            listener_node is not None and listener_node.label == "Player"
        ):
            return tuple(actions)
        # D91-D5.2: emergent acquaintance in the same turn commit, only when co-located.
        if ctx is None:
            co_located = True
        else:
            actor_loc = _location_of(ctx, decision.agent_id)
            target_loc = _location_of(ctx, listener)
            co_located = (
                actor_loc is not None and target_loc is not None and actor_loc == target_loc
            )
        if co_located and action.introduces_as is not None:
            # D93-D4.2: per-observer name claim in the same turn commit (T25).
            actions.append(
                ValidatedAction(
                    kind="introduce",
                    params={"introduces_as": action.introduces_as},
                )
            )
        if co_located:
            trust_delta, affinity_delta = acquaintance_delta("SPEAK_TO", action.tone)
            actions.append(
                ValidatedAction(
                    kind="relation_note",
                    params={
                        "target_key": listener,
                        "trust_delta": trust_delta,
                        "affinity_delta": affinity_delta,
                        "reason": acquaintance_reason("SPEAK_TO", action.tone),
                    },
                )
            )
        return tuple(actions)
    if isinstance(action, Improvise):
        # D51 I2: an improvised act writes only an ``action`` Event (no facts/items/tasks/beliefs).
        return (
            ValidatedAction(
                kind="improv",
                params={
                    "what": action.what,
                    "summary": (EVENT_SUMMARY_TEMPLATES["improv"] % {"what": action.what})[:400],
                    "location_key": _current_location(ctx, decision.agent_id),
                },
            ),
        )
    if isinstance(action, WaitAction):
        return (
            ValidatedAction(
                kind="idle",
                params={"summary": EVENT_SUMMARY_TEMPLATES["wait"]},
            ),
        )
    if isinstance(action, BeginTask):
        return (
            ValidatedAction(kind="task_claim", params={"task_key": strip_handle(action.task_id)}),
        )
    if isinstance(action, InteractWith) and action.verb not in SUPPORTED_INTERACT_VERBS:
        # D41-T7 defence-in-depth: SemanticValidator rejects this inside the attempt loop, so a
        # model decision can never raise NotImplementedError out of the turn.
        raise TurnRejected(ErrorCode.E_VERB_UNSUPPORTED)
    if isinstance(action, InteractWith) and action.verb == "TAKE":
        return (
            ValidatedAction(
                kind="item_claim", params={"item_key": strip_handle(action.target_object_id)}
            ),
        )
    if isinstance(action, InteractWith) and action.verb == "GIVE":
        # D23-T1/T2: the action carries only the item. The recipient is resolved deterministically
        # from the committed co-location (a debt creditor wins, otherwise the single neighbour);
        # an ambiguous or empty neighbourhood is rejected rather than guessed.
        recipient = _give_recipient(ctx, decision.agent_id)
        if recipient is None:
            raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)
        item_key = strip_handle(action.target_object_id)
        object_name = _display_name(ctx, item_key)
        return (
            ValidatedAction(
                kind="transfer_item",
                params={
                    "item_key": item_key,
                    "to_key": recipient,
                    "summary": EVENT_SUMMARY_TEMPLATES["give_transfer"]
                    % {"object_name": object_name},
                },
            ),
            # The settlement predicate re-reads the committed graph; it is a no-op unless this
            # transfer is a payment of an active debt.
            ValidatedAction(
                kind="settle_debt",
                params={
                    "item_key": item_key,
                    "to_key": recipient,
                    "summary": EVENT_SUMMARY_TEMPLATES["give_settle_debt"]
                    % {"object_name": object_name},
                },
            ),
        )
    if isinstance(action, InteractWith) and action.verb == "DROP":
        item_key = strip_handle(action.target_object_id)
        if ctx is not None:
            owners, locations = _item_placement(ctx, item_key)
            if decision.agent_id not in owners:
                raise TurnRejected(ErrorCode.E_ITEM_NOT_OWNED)
            actor_loc = _location_of(ctx, decision.agent_id)
            if actor_loc is None or (locations and actor_loc not in locations):
                raise TurnRejected(ErrorCode.E_NOT_CO_LOCATED)
        return (
            ValidatedAction(
                kind="drop_item",
                params={
                    "item_key": item_key,
                    "summary": EVENT_SUMMARY_TEMPLATES["drop"]
                    % {"object_name": _display_name(ctx, item_key)},
                },
            ),
        )
    if isinstance(action, InteractWith) and action.verb == "USE":
        item_key = strip_handle(action.target_object_id)
        if ctx is not None:
            owners, locations = _item_placement(ctx, item_key)
            actor_loc = _location_of(ctx, decision.agent_id)
            carried = decision.agent_id in owners
            placed_here = not owners and bool(locations) and actor_loc in locations
            if actor_loc is None or not (carried or placed_here):
                raise TurnRejected(ErrorCode.E_NOT_CO_LOCATED)
        return (
            ValidatedAction(
                kind="use_item",
                params={
                    "item_key": item_key,
                    "summary": EVENT_SUMMARY_TEMPLATES["use"]
                    % {"object_name": _display_name(ctx, item_key)},
                },
            ),
        )
    if isinstance(action, PayGold):
        to_key = strip_handle(action.target_agent_id)
        if ctx is not None:
            if to_key == decision.agent_id:
                raise TurnRejected(ErrorCode.E_SELF_TARGET)
            target = next((n for n in ctx.nodes if n.key == to_key and n.label == "Agent"), None)
            if target is None:
                raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)
            actor_loc = _location_of(ctx, decision.agent_id)
            target_loc = _location_of(ctx, to_key)
            if actor_loc is None or target_loc is None or actor_loc != target_loc:
                raise TurnRejected(ErrorCode.E_NOT_CO_LOCATED)
            # D91-D5.3 backstop: negative active trust refuses the payment before any write.
            knows_trust = _active_knows_trust(ctx, decision.agent_id, to_key)
            if knows_trust is not None and knows_trust < TRUST_DEAL_FLOOR:
                raise TurnRejected(ErrorCode.E_DISTRUST)
            actor = next((n for n in ctx.nodes if n.key == decision.agent_id), None)
            raw_gold = actor.props.get("gold", 0) if actor is not None else 0
            gold = (
                int(raw_gold)
                if isinstance(raw_gold, (int, float)) and not isinstance(raw_gold, bool)
                else 0
            )
            if gold < action.amount:
                raise TurnRejected(ErrorCode.E_GOLD_INSUFFICIENT)
        trust_delta, affinity_delta = acquaintance_delta("PAY_GOLD")
        return (
            ValidatedAction(
                kind="transfer_gold",
                params={
                    "to_key": to_key,
                    "amount": action.amount,
                    "summary": EVENT_SUMMARY_TEMPLATES["pay_gold"] % {"amount": action.amount},
                },
            ),
            ValidatedAction(
                kind="relation_note",
                params={
                    "target_key": to_key,
                    "trust_delta": trust_delta,
                    "affinity_delta": affinity_delta,
                    "reason": acquaintance_reason("PAY_GOLD"),
                },
            ),
        )
    if isinstance(action, (ProposePartnership, AcceptPartnership, DeclinePartnership)):
        # D99-D3: the courtship handshake writes one kind per action; the gatekeeper re-checks the
        # snapshot gates the validator already enforced (template backstop is the third layer).
        target_key = strip_handle(action.target_agent_id)
        if isinstance(action, ProposePartnership):
            kind = "propose_partnership"
            summary_template = EVENT_SUMMARY_TEMPLATES["courtship_propose"]
        elif isinstance(action, AcceptPartnership):
            kind = "accept_partnership"
            summary_template = EVENT_SUMMARY_TEMPLATES["courtship_accept"]
        else:
            kind = "decline_partnership"
            summary_template = EVENT_SUMMARY_TEMPLATES["courtship_decline"]
        if ctx is not None:
            if target_key == decision.agent_id:
                raise TurnRejected(ErrorCode.E_SELF_TARGET)
            refusal = courtship_refusal(ctx, decision.agent_id, target_key, action.type)
            if refusal is not None:
                code, reason = refusal
                raise TurnRejected(
                    code,
                    policy=ConflictPolicy.REJECT,
                    guard=f"courtship:{reason}",
                    node=target_key,
                    expected="eligible",
                    actual=reason,
                )
        return (
            ValidatedAction(
                kind=kind,
                params={"target_key": target_key, "summary": summary_template},
            ),
        )
    if isinstance(action, CompleteTask):
        success = action.outcome == "SUCCESS"
        outcome_label = TASK_OUTCOME_LABELS.get(str(action.outcome), TASK_OUTCOME_DEFAULT_LABEL)
        return (
            ValidatedAction(
                kind="update_task",
                params={
                    "task_key": strip_handle(action.task_id),
                    "status": "done" if success else "failed",
                    "progress": 1.0 if success else 0.0,
                    "from_status": "in_progress",
                    "to_status": "done" if success else "failed",
                    # D23-T2: only a SUCCESS closure asks the template to verify the settlement
                    # predicate; FAILED/PARTIAL keep the pre-D23 behaviour.
                    "requires_settled": success,
                    "summary": EVENT_SUMMARY_TEMPLATES["task_complete"]
                    % {"outcome_label": outcome_label},
                },
            ),
        )
    if isinstance(action, IntentAction):
        # D52 A4 defence-in-depth: an unresolved intent never reaches the gatekeeper (the
        # resolver maps it to a typed action first); refuse it typed with no write if it does.
        raise TurnRejected(ErrorCode.E_INTENT_UNSUPPORTED)


def _current_location(ctx: GraphContext | None, agent_key: str) -> str | None:
    """Resolve the agent's open LOCATED_IN target from the snapshot.

    Used by the speak template and ``_give_recipient``.
    """
    if ctx is None:
        return None
    for edge in ctx.edges:
        if edge.type == "LOCATED_IN" and edge.source == agent_key:
            return edge.target
    return None


def _give_recipient(ctx: GraphContext | None, actor: str) -> str | None:
    """Resolve ``GIVE``'s implicit recipient from the snapshot (D23-T1).

    Co-located agents are the ones sharing the actor's LOCATED_IN target in the slice. An active,
    unpaid debt names its creditor as the preferred recipient; a single other co-located agent is
    unambiguous. Anything else returns ``None`` so the caller rejects instead of guessing.
    """
    location = _current_location(ctx, actor)
    if ctx is None or location is None:
        return None
    # Filter to Agent nodes: a Location -> LOCATED_IN containment edge must never become a
    # recipient (the writer would reject it, but only after the turn reached the graph).
    agent_keys = {node.key for node in ctx.nodes if node.label == "Agent"}
    co_located = {
        edge.source
        for edge in ctx.edges
        if edge.type == "LOCATED_IN"
        and edge.target == location
        and edge.source in agent_keys
        and edge.source != actor
    }
    creditors: set[str] = set()
    for node in ctx.nodes:
        props = node.props
        if node.label != "Fact" or props.get("predicate") != MA_DLUG:
            continue
        if props.get("subject_key") != actor or props.get("status") not in (None, "active"):
            continue
        amount = props.get("amount")
        if amount is None or int(amount) <= 0:
            continue
        creditor = props.get("object_key")
        if creditor:
            creditors.add(str(creditor))
    return resolve_give_recipient(actor, co_located, creditors)


class TransactionGatekeeper:
    def __init__(
        self,
        repository: GraphRepository,
        writer: Writer,
        *,
        lease_owner: str = S1_LEASE_OWNER,
        lease_ttl_ticks: int = 2,
        tx_attempts: int = 3,
        turn_namespace: str = S1_TURN_NAMESPACE,
    ) -> None:
        self.repository = repository
        self.writer = writer
        self.lease_owner = lease_owner
        self.lease_ttl_ticks = lease_ttl_ticks
        self.tx_attempts = tx_attempts
        self.turn_namespace = turn_namespace

    async def commit_turn(
        self,
        ctx: GraphContext,
        decision: AgentDecision,
        *,
        regenerate: Callable[[], Awaitable[GraphContext]] | None = None,
        actions: tuple[ValidatedAction, ...] | None = None,
        strict_graph_version: bool = True,
        turn_namespace: str | None = None,
        lease_owner: str | None = None,
        routes: Sequence[RouteEdge] | None = None,
        private: bool = False,
    ) -> TurnResult:
        """Commit one turn.

        ``actions`` lets System 2 submit its own validated action set (a reflection event) instead
        of the System-1 mapping; both paths go through the same lease/version/idempotency guard.
        ``turn_namespace``/``lease_owner`` override the gatekeeper defaults per call (D34-T1).
        """
        namespace = turn_namespace if turn_namespace is not None else self.turn_namespace
        owner = lease_owner if lease_owner is not None else self.lease_owner
        resolved_routes = routes
        if resolved_routes is None and isinstance(decision.action, MoveTo):
            resolved_routes = await self._load_routes()
        drops: list[tuple[int, str]] = []
        turn = self._to_validated_turn(
            ctx,
            decision,
            actions=actions,
            strict_graph_version=strict_graph_version,
            namespace=namespace,
            dropped=drops if actions is None else None,
            routes=resolved_routes,
            private=private,
        )

        for attempt in range(1, self.tx_attempts + 1):
            try:
                outcome = await self.writer.commit_turn(
                    turn,
                    lease_owner=owner,
                    lease_ttl_ticks=self.lease_ttl_ticks,
                    decision_id=str(decision.decision_id),
                )
                speech_keys: tuple[str, ...] = ()
                if actions is None and not outcome.replayed:
                    speech_keys = tuple(
                        f"e_{turn.turn_id}:speak:{idx}"
                        for idx, action in enumerate(turn.actions)
                        if action.kind == "speak" and not isinstance(decision.action, SpeakTo)
                    )
                return TurnResult(
                    outcome=outcome,
                    attempts=attempt,
                    dropped_proposals=tuple(drops),
                    appended_speech=speech_keys,
                )
            except Conflict as exc:
                if (
                    exc.policy is ConflictPolicy.REGENERATE
                    and regenerate is not None
                    and attempt == 1
                ):
                    ctx = await regenerate()
                    drops = []
                    turn = self._to_validated_turn(
                        ctx,
                        decision,
                        actions=actions,
                        strict_graph_version=strict_graph_version,
                        namespace=namespace,
                        dropped=drops if actions is None else None,
                        routes=resolved_routes,
                        private=private,
                    )
                    continue
                # D70 R-b: carry the conflict detail (guard/node/expected/actual) through the
                # typed rejection so the turn report can name what fired instead of discarding it.
                raise TurnRejected(
                    exc.code,
                    policy=exc.policy,
                    expected=exc.details.get("expected"),
                    actual=exc.details.get("actual"),
                    holder=exc.details.get("holder"),
                    guard=exc.guard,
                    node=exc.node,
                ) from exc

        raise TurnRejected(ErrorCode.E_COMMIT_TIMEOUT)

    async def _load_routes(self) -> tuple[RouteEdge, ...]:
        """Read committed route edges for a direct MoveTo commit (production passes snapshot)."""
        reader = getattr(self.repository, "routes", None)
        if not callable(reader):
            return ()
        return tuple(await reader())

    async def seal_tick(self, tick: int) -> None:
        await self.writer.seal_tick(tick)

    def _to_validated_turn(
        self,
        ctx: GraphContext,
        decision: AgentDecision,
        *,
        actions: tuple[ValidatedAction, ...] | None = None,
        strict_graph_version: bool = True,
        namespace: str | None = None,
        dropped: list[tuple[int, str]] | None = None,
        routes: Sequence[RouteEdge] | None = None,
        private: bool = False,
    ) -> ValidatedTurn:
        if actions is None:
            actions = to_validated_actions(
                decision, ctx=ctx, dropped=dropped, routes=routes, private=private
            )
        expected_versions = {k: token.version for k, token in ctx.lock_tokens.items()}
        think_every = 3 if actions and actions[0].kind == "speak" else 5
        return ValidatedTurn(
            think_every=think_every,
            turn_id=turn_id_for(decision, namespace=namespace or self.turn_namespace),
            session_id=decision.session_id,
            tick=decision.tick_id,
            agent_key=decision.agent_id,
            graph_version=ctx.graph_version,
            expected_versions=expected_versions,
            actions=actions,
            strict_graph_version=strict_graph_version,
        )
