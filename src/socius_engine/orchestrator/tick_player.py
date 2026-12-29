"""Human-participant tick handling: forced wake-ups, dialogue commits and possession turns."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..domain import (
    AgentTurnReport,
    CognitiveState,
    DispatchCommand,
    ErrorCode,
    MoveTo,
    PlayerReceipt,
    PlayerTurn,
    RejectedAttempt,
    SpeakTo,
    TurnRejected,
    ValidatedAction,
    player_key_for,
)
from ..domain.ontology import find_route
from ..simulation import deterministic_uuid
from .gatekeeper import (
    PLAYER_LEASE_OWNER,
    PLAYER_TALK_TURN_NAMESPACE,
    PLAYER_TURN_NAMESPACE,
    TransactionGatekeeper,
    strip_handle,
)
from .tick_base import _TickEngineBase
from .validators import _location_of

__all__ = ["TickPlayerMixin"]


class TickPlayerMixin(_TickEngineBase):
    def _augment_plan_with_forced(self, plan: Any, forced: set[str]) -> Any:
        """D59-D6: wake human-input targets/possessed agents at this tick (except in transit)."""
        forced = {agent for agent in forced if agent not in self._dead_agents}
        active_new = list(plan.active)
        for agent_key in sorted(forced):
            if agent_key not in active_new:
                active_new.append(agent_key)
        active_set = set(active_new)
        deferred = tuple(agent for agent in plan.deferred if agent not in active_set)
        state = dict(plan.state)
        for agent_key in active_new:
            state[agent_key] = CognitiveState.ACTIVE
        stats = dict(plan.stats)
        total = int(stats.get("total", len(self.agents)) or len(self.agents))
        stats["active"] = len(active_new)
        stats["deferred"] = len(deferred)
        stats["total"] = max(total, len(active_new))
        stats["ratio_ppm"] = (len(active_new) * 1_000_000) // max(1, stats["total"])
        reasons = dict(plan.reasons)
        for agent_key in sorted(forced):
            reasons[agent_key] = "player_input"
        return plan.model_copy(
            update={
                "state": state,
                "active": tuple(active_new),
                "deferred": deferred,
                "stats": stats,
                "reasons": reasons,
            }
        )

    @staticmethod
    def _player_location(ctx: Any, agent_key: str, tick: int) -> str | None:
        for edge in ctx.edges:
            if edge.type != "LOCATED_IN" or edge.source != agent_key:
                continue
            props = edge.props or {}
            valid_from = int(props.get("valid_from_tick") or 0)
            raw_to = props.get("valid_to_tick")
            valid_to = int(raw_to) if raw_to is not None else None
            if valid_from <= tick and (valid_to is None or valid_to > tick):
                return str(edge.target)
        return None

    def _player_gatekeeper(self) -> Any:
        runner = self.turn_runner
        gatekeeper = getattr(runner, "gatekeeper", None)
        if gatekeeper is not None and hasattr(gatekeeper, "commit_turn"):
            return gatekeeper
        if self.repository is None or self.writer is None:
            return None
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
        )

    async def _process_player_dialogues(
        self,
        tick_id: int,
        inputs: Sequence[PlayerTurn],
    ) -> tuple[list[DispatchCommand], list[PlayerReceipt], set[str]]:
        """D59-D2: commit validated human dialogue turns through gatekeeper -> Writer."""
        commands: list[DispatchCommand] = []
        outcomes: list[PlayerReceipt] = []
        targets: set[str] = set()
        if not inputs:
            return commands, outcomes, targets
        runner = self.turn_runner
        gatekeeper = self._player_gatekeeper()
        executor = getattr(runner, "executor", None)
        for record in inputs:
            validator = getattr(runner, "validate_player_dialogue", None)
            if not callable(validator) or gatekeeper is None or executor is None:
                outcomes.append(
                    PlayerReceipt(
                        kind="dialogue",
                        player_id=record.player_id,
                        agent_id=record.agent_id,
                        status="rejected",
                        reason="validator_unavailable",
                        target_tick=tick_id,
                        decision_id=record.decision_id,
                        context_id=record.context_id,
                    )
                )
                continue
            introduces_as = getattr(record.action, "introduces_as", None)
            validation = await validator(
                agent_id=record.agent_id,
                tick_id=tick_id,
                player_id=record.player_id,
                target_agent_id=record.action.target_agent_id,  # type: ignore[union-attr]
                message=record.action.dialogue,  # type: ignore[union-attr]
                decision_id=record.decision_id,
                context_id=record.context_id,
                private=record.private,
                introduces_as=introduces_as,
            )
            if validation.decision is None or validation.ctx is None:
                outcomes.append(
                    PlayerReceipt(
                        kind="dialogue",
                        player_id=record.player_id,
                        agent_id=record.agent_id,
                        status="rejected",
                        reason=validation.code or ErrorCode.E_SCHEMA_TYPE.value,
                        detail=validation.detail,
                        target_tick=tick_id,
                        decision_id=record.decision_id,
                        context_id=record.context_id,
                    )
                )
                continue
            decision = validation.decision
            action = decision.action
            target_key = strip_handle(action.target_agent_id)
            player_key = player_key_for(record.player_id)
            visibility = "PRIVATE" if record.private else "PUBLIC"
            params: dict[str, Any] = {
                "player_key": player_key,
                "player_name": record.player_id,
                "player_id": deterministic_uuid(self.session_id, "player", player_key),
                "target_key": target_key,
                "bound_agent_key": record.agent_id,
                "targets": [target_key],
                "summary": (validation.dialogue or action.dialogue)[:400],
                "location_key": self._player_location(validation.ctx, record.agent_id, tick_id),
                "private": record.private,
                "visibility": visibility,
                "owner_id": target_key if record.private else None,
                "source": "system",
            }
            namespace = f"{PLAYER_TALK_TURN_NAMESPACE}:{record.decision_id.hex[:8]}"
            write_actions = [ValidatedAction(kind="player_speak", params=params)]
            # D94-D2: an introduced name writes the Player's per-observer CALLS claims in the
            # same turn commit (T27); never a relation_note (D94-D5 trust-neutral).
            claimed_name = getattr(action, "introduces_as", None)
            if isinstance(claimed_name, str) and claimed_name.strip():
                write_actions.append(
                    ValidatedAction(
                        kind="player_introduce",
                        params={
                            "player_key": player_key,
                            "introduces_as": claimed_name.strip(),
                        },
                    )
                )
            try:
                committed = await gatekeeper.commit_turn(
                    validation.ctx,
                    decision,
                    actions=tuple(write_actions),
                    strict_graph_version=True,
                    turn_namespace=namespace,
                    lease_owner=PLAYER_LEASE_OWNER,
                )
            except TurnRejected as exc:
                self._note_conflict(exc)
                detail = f"{exc.message} {exc.describe()}" if exc.guard else exc.message
                outcomes.append(
                    PlayerReceipt(
                        kind="dialogue",
                        player_id=record.player_id,
                        agent_id=record.agent_id,
                        status="rejected",
                        reason=exc.code.value,
                        detail=detail[:400],
                        target_tick=tick_id,
                        decision_id=record.decision_id,
                        context_id=record.context_id,
                    )
                )
                continue
            turn_id = committed.outcome.turn_id
            event_key = f"e_{turn_id}:speak:0"
            if not committed.outcome.replayed:
                command = executor.to_command(
                    decision,
                    commit_tx_id=turn_id,
                    graph_version=committed.outcome.graph_version_after,
                )
                commands.append(command)
            outcomes.append(
                PlayerReceipt(
                    kind="dialogue",
                    player_id=record.player_id,
                    agent_id=record.agent_id,
                    status="accepted",
                    queued=False,
                    target_tick=tick_id,
                    decision_id=record.decision_id,
                    context_id=record.context_id,
                    turn_id=turn_id,
                    event_key=event_key,
                )
            )
            if target_key in self.agents and target_key not in self._dead_agents:
                targets.add(target_key)
        return commands, outcomes, targets

    async def _run_player_action_turn(
        self,
        record: PlayerTurn,
        tick_id: int,
        *,
        replay: bool,
    ) -> tuple[AgentTurnReport, DispatchCommand | None, PlayerReceipt]:
        """D59-D3: validate + commit one possession action as the bound agent's turn."""
        del replay  # live and replayed turns use the same deterministic validation/commit path
        runner = self.turn_runner
        gatekeeper = self._player_gatekeeper()
        validator = getattr(runner, "validate_player_action", None)
        if not callable(validator) or gatekeeper is None:
            code = "validator_unavailable"
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=record.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(code,),
                action_type=record.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
            )
            return report, None, receipt
        validation = await validator(
            agent_id=record.agent_id,
            tick_id=tick_id,
            action=record.action,
            decision_id=record.decision_id,
            context_id=record.context_id,
            private=record.private,
        )
        if validation.decision is None or validation.ctx is None:
            code = validation.code or ErrorCode.E_SCHEMA_TYPE.value
            detail = validation.detail or code
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                detail=detail[:400],
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=record.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(f"{code}:{detail}",),
                action_type=record.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
            )
            return report, None, receipt
        decision = validation.decision
        if record.private and not isinstance(decision.action, SpeakTo):
            code = ErrorCode.E_SCHEMA_TYPE.value
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                detail="private scope requires SPEAK_TO",
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=record.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(f"{code}: private scope requires SPEAK_TO",),
                action_type=record.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
            )
            return report, None, receipt
        try:
            committed = await gatekeeper.commit_turn(
                validation.ctx,
                decision,
                strict_graph_version=True,
                turn_namespace=PLAYER_TURN_NAMESPACE,
                lease_owner=PLAYER_LEASE_OWNER,
                routes=validation.routes,
                private=record.private,
            )
        except TurnRejected as exc:
            code = exc.code.value
            conflict_detail = exc.describe()
            receipt_detail = f"{exc.message} {conflict_detail}" if exc.guard else exc.message
            receipt = PlayerReceipt(
                kind="action",
                player_id=record.player_id,
                agent_id=record.agent_id,
                status="rejected",
                reason=code,
                detail=receipt_detail[:400],
                target_tick=tick_id,
                decision_id=record.decision_id,
                context_id=record.context_id,
            )
            report = AgentTurnReport(
                agent_id=record.agent_id,
                decision_id=decision.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason=code,
                errors=(f"{code}:{conflict_detail}",),
                action_type=decision.action.type,
                attempted_action_type=record.action.type,
                inference_attempts=0,
                # D62-D2: structured conflict diagnostics; the report scan counts it once.
                rejected_attempts=(
                    RejectedAttempt(
                        attempt=1,
                        error_code=code,
                        error_detail=conflict_detail[:400],
                        guard=exc.guard,
                        node=exc.node,
                        expected=exc.expected,
                        actual=exc.actual,
                        holder=exc.holder,
                    ),
                ),
            )
            return report, None, receipt
        turn_id = committed.outcome.turn_id
        command: DispatchCommand | None = None
        executor = getattr(runner, "executor", None)
        if not committed.outcome.replayed and executor is not None:
            if isinstance(decision.action, MoveTo):
                register = getattr(executor, "register_move_route", None)
                if callable(register):
                    destination = strip_handle(decision.action.target_location_id)
                    origin = _location_of(validation.ctx, record.agent_id)
                    route = (
                        find_route(validation.routes, origin, destination)
                        if origin is not None
                        else None
                    )
                    if route is not None:
                        register(
                            decision.decision_id,
                            travel_ticks=route.travel_ticks,
                            path=route.path,
                        )
            command = executor.to_command(
                decision,
                commit_tx_id=turn_id,
                graph_version=committed.outcome.graph_version_after,
            )
        event_key = f"e_{turn_id}:speak:0" if isinstance(decision.action, SpeakTo) else None
        receipt = PlayerReceipt(
            kind="action",
            player_id=record.player_id,
            agent_id=record.agent_id,
            status="accepted",
            queued=False,
            target_tick=tick_id,
            decision_id=decision.decision_id,
            context_id=decision.context_id,
            turn_id=turn_id,
            event_key=event_key,
        )
        report = AgentTurnReport(
            agent_id=record.agent_id,
            decision_id=decision.decision_id,
            cognitive_state=CognitiveState.ACTIVE,
            attempts=1,
            degraded=False,
            errors=(),
            action_type=decision.action.type,
            attempted_action_type=record.action.type,
            inference_attempts=0,
        )
        return report, command, receipt
