"""TransactionGatekeeper — sole write path (WF_01), optimistic retry + conflict policy (B §4.3, §7).

M3 wires the deterministic subset: the gatekeeper reduces a validated ``AgentDecision`` into a
``ValidatedTurn`` (resolved handles, ``expected_version`` from the snapshot's lock tokens) and
commits it through :class:`Writer` with at most one re-read/regeneration on an optimistic
conflict. Memory/belief proposals and System 2 truth facts land in M5.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from ..domain import (
    AgentDecision,
    BeginTask,
    CompleteTask,
    Conflict,
    ConflictPolicy,
    ErrorCode,
    InteractWith,
    MoveTo,
    SpeakTo,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WaitAction,
    WriteOutcome,
    resolve_give_recipient,
)
from ..graph.repository import GraphRepository
from ..graph.snapshot import GraphContext
from ..graph.writer import Writer

__all__ = ["TransactionGatekeeper", "TurnResult", "strip_handle", "to_validated_actions"]


@dataclass(frozen=True)
class TurnResult:
    outcome: WriteOutcome
    attempts: int
    degraded: bool = False


def strip_handle(handle: str) -> str:
    """``a:kael``/``l:karczma``/``i:i_noz``/``t:t_seed_debt`` → the key (D23-T3a)."""
    return handle[2:] if handle[:2] in ("a:", "l:", "i:", "t:") else handle


def to_validated_actions(
    decision: AgentDecision, *, ctx: GraphContext | None = None
) -> tuple[ValidatedAction, ...]:
    """Map a validated ``AgentDecision`` onto whitelisted write actions (B §7)."""
    action = decision.action

    if isinstance(action, MoveTo):
        return (
            ValidatedAction(
                kind="move",
                params={
                    "to_key": strip_handle(action.target_location_id),
                    "summary": f"{decision.agent_id} przemieszcza się",
                },
            ),
        )
    if isinstance(action, SpeakTo):
        return (
            ValidatedAction(
                kind="speak",
                params={
                    "targets": [strip_handle(action.target_agent_id)],
                    "summary": action.dialogue[:400],
                    "location_key": _current_location(ctx, decision.agent_id),
                },
            ),
        )
    if isinstance(action, WaitAction):
        return (ValidatedAction(kind="idle", params={"summary": "czeka"}),)
    if isinstance(action, BeginTask):
        return (
            ValidatedAction(kind="task_claim", params={"task_key": strip_handle(action.task_id)}),
        )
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
        return (
            ValidatedAction(
                kind="transfer_item",
                params={
                    "item_key": item_key,
                    "to_key": recipient,
                    "summary": f"{decision.agent_id} przekazuje {item_key} do {recipient}",
                },
            ),
            # The settlement predicate re-reads the committed graph; it is a no-op unless this
            # transfer is a payment of an active debt.
            ValidatedAction(
                kind="settle_debt",
                params={
                    "item_key": item_key,
                    "to_key": recipient,
                    "summary": f"Rozliczenie długu przez {item_key}",
                },
            ),
        )
    if isinstance(action, CompleteTask):
        success = action.outcome == "SUCCESS"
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
                    "summary": f"task {action.outcome}",
                },
            ),
        )
    raise NotImplementedError(
        f"write mapping for {action.type!r} lands in M5 (memory/interact subset)"
    )


def _current_location(ctx: GraphContext | None, agent_key: str) -> str | None:
    """Resolve the agent's open LOCATED_IN target from the snapshot (used by the speak template)."""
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
        if node.label != "Fact" or props.get("predicate") != "MA_DŁUG":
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
        lease_owner: str = "worker-0",
        lease_ttl_ticks: int = 2,
        tx_attempts: int = 3,
    ) -> None:
        self.repository = repository
        self.writer = writer
        self.lease_owner = lease_owner
        self.lease_ttl_ticks = lease_ttl_ticks
        self.tx_attempts = tx_attempts

    async def commit_turn(
        self,
        ctx: GraphContext,
        decision: AgentDecision,
        *,
        regenerate: Callable[[], Awaitable[GraphContext]] | None = None,
        actions: tuple[ValidatedAction, ...] | None = None,
        strict_graph_version: bool = True,
    ) -> TurnResult:
        """Commit one turn.

        ``actions`` lets System 2 submit its own validated action set (a reflection event) instead
        of the System-1 mapping; both paths go through the same lease/version/idempotency guard.
        """
        turn = self._to_validated_turn(
            ctx, decision, actions=actions, strict_graph_version=strict_graph_version
        )

        for attempt in range(1, self.tx_attempts + 1):
            try:
                outcome = await self.writer.commit_turn(
                    turn,
                    lease_owner=self.lease_owner,
                    lease_ttl_ticks=self.lease_ttl_ticks,
                    decision_id=str(decision.decision_id),
                )
                return TurnResult(outcome=outcome, attempts=attempt)
            except Conflict as exc:
                if (
                    exc.policy is ConflictPolicy.REGENERATE
                    and regenerate is not None
                    and attempt == 1
                ):
                    ctx = await regenerate()
                    turn = self._to_validated_turn(
                        ctx, decision, actions=actions, strict_graph_version=strict_graph_version
                    )
                    continue
                raise TurnRejected(exc.code, policy=exc.policy) from exc

        raise TurnRejected(ErrorCode.E_COMMIT_TIMEOUT)

    async def seal_tick(self, tick: int) -> None:
        await self.writer.seal_tick(tick)

    def _to_validated_turn(
        self,
        ctx: GraphContext,
        decision: AgentDecision,
        *,
        actions: tuple[ValidatedAction, ...] | None = None,
        strict_graph_version: bool = True,
    ) -> ValidatedTurn:
        actions = actions if actions is not None else to_validated_actions(decision, ctx=ctx)
        expected_versions = {k: token.version for k, token in ctx.lock_tokens.items()}
        think_every = 3 if actions and actions[0].kind == "speak" else 5
        return ValidatedTurn(
            think_every=think_every,
            turn_id=f"{decision.session_id}:{decision.tick_id}:{decision.agent_id}",
            session_id=decision.session_id,
            tick=decision.tick_id,
            agent_key=decision.agent_id,
            graph_version=ctx.graph_version,
            expected_versions=expected_versions,
            actions=actions,
            strict_graph_version=strict_graph_version,
        )
