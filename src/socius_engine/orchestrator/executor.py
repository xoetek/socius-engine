"""ActionExecutor — validated decision → dispatch command → environment command (B §7, D §4.1).

Command ids and idempotency keys are content-derived (deterministic), so replay reproduces
identical ``DispatchCommand`` payloads and the adapter can dedupe on ``idempotency_key``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from typing import Any

from ..domain import (
    AcceptPartnership,
    AgentDecision,
    BeginTask,
    CompleteTask,
    DeclinePartnership,
    DispatchCommand,
    Improvise,
    InteractWith,
    MoveTo,
    PayGold,
    ProposePartnership,
    SpeakTo,
    WaitAction,
)
from ..simulation import ActionType, WorldCommand, deterministic_uuid, utc_now

__all__ = ["ActionExecutor"]

_ACTION_TYPE_BY_VERB: dict[str, ActionType] = {
    "TAKE": "TRADE",
    "GIVE": "TRADE",
    "OPEN": "OBSERVE",
    "READ": "OBSERVE",
    "USE": "OBSERVE",
    "DROP": "TRADE",
    "DESTROY": "TRADE",
}


class ActionExecutor:
    def __init__(self) -> None:
        # D49-K7: departure MOVE dispatch payload carries the route computed at commit time.
        self._move_routes: dict[str, tuple[int, tuple[str, ...]]] = {}

    def reset_for_replay(self) -> None:
        """D55 session rewind: drop the D49 route registry rebuilt by recorded replay."""
        self._move_routes.clear()

    def register_move_route(
        self,
        decision_id: Any,
        *,
        travel_ticks: int,
        path: Sequence[str],
    ) -> None:
        """Attach the validated D49 journey metadata to the next MOVE command for a decision."""
        self._move_routes[str(decision_id)] = (int(travel_ticks), tuple(str(item) for item in path))

    def to_command(
        self,
        decision: AgentDecision,
        *,
        commit_tx_id: str,
        graph_version: int,
    ) -> DispatchCommand:
        action = decision.action
        command_id = deterministic_uuid(
            str(decision.decision_id), str(decision.tick_id), decision.agent_id, action.type
        )
        payload_hash = hashlib.sha256(
            json.dumps(action.model_dump(mode="json"), sort_keys=True, ensure_ascii=False).encode(
                "utf-8"
            )
        ).hexdigest()
        idempotency_key = hashlib.sha256(f"{command_id}:{payload_hash}".encode()).hexdigest()

        return DispatchCommand(
            command_id=command_id,
            tick_id=decision.tick_id,
            session_id=decision.session_id,
            agent_id=decision.agent_id,
            decision_id=decision.decision_id,
            action=action,
            commit_tx_id=commit_tx_id,
            graph_version=graph_version,
            issued_at=utc_now(),
            idempotency_key=idempotency_key,
        )

    def to_world_command(self, command: DispatchCommand) -> WorldCommand:
        action = command.action
        move_route = None
        if isinstance(action, MoveTo):
            move_route = self._move_routes.get(str(command.decision_id))
        action_type, target_id, payload = self._map_action(action, move_route=move_route)
        return WorldCommand(
            tick=command.tick_id,
            agent_id=command.agent_id,
            action_type=action_type,
            target_id=target_id,
            payload=payload,
            correlation_id=str(command.decision_id),
            idempotency_key=command.idempotency_key,
        )

    @staticmethod
    def _map_action(
        action: Any,
        *,
        move_route: tuple[int, tuple[str, ...]] | None = None,
    ) -> tuple[ActionType, str | None, dict[str, Any]]:
        if isinstance(action, MoveTo):
            destination = action.target_location_id
            plain = destination[2:] if destination[:2] in ("l:", "a:") else destination
            if move_route is not None:
                travel_ticks, path = move_route
            else:
                travel_ticks, path = 1, (plain,)
            return (
                "MOVE",
                destination,
                {
                    "rationale": action.rationale,
                    "travel_ticks": travel_ticks,
                    "path": list(path),
                },
            )
        if isinstance(action, SpeakTo):
            return (
                "SPEAK",
                action.target_agent_id,
                {
                    "dialogue": action.dialogue,
                    "tone": action.tone,
                    "rationale": action.rationale,
                },
            )
        if isinstance(action, InteractWith):
            return (
                _ACTION_TYPE_BY_VERB.get(action.verb, "OBSERVE"),
                action.target_object_id,
                {
                    "verb": action.verb,
                    "rationale": action.rationale,
                },
            )
        if isinstance(action, BeginTask):
            return "ASSIGN_TASK", action.task_id, {"rationale": action.rationale}
        if isinstance(action, CompleteTask):
            return (
                "COMPLETE_TASK",
                action.task_id,
                {
                    "outcome": action.outcome,
                    "evidence": action.evidence,
                    "rationale": action.rationale,
                },
            )
        if isinstance(action, PayGold):
            return (
                "TRADE",
                action.target_agent_id,
                {"amount": action.amount, "rationale": action.rationale},
            )
        if isinstance(action, (ProposePartnership, AcceptPartnership, DeclinePartnership)):
            # D99: courtship writes are graph-only (Events + PARTNER edges); the closed
            # simulation ``ActionType`` set is unchanged, so the dispatch channel observes.
            return (
                "OBSERVE",
                action.target_agent_id,
                {"rationale": action.rationale},
            )
        if isinstance(action, Improvise):
            # D51 I2: the closed simulation ``ActionType`` set is unchanged; an improvised act
            # maps onto the neutral observation channel and never mutates world state.
            return (
                "OBSERVE",
                None,
                {"what": action.what, "rationale": action.rationale},
            )
        if isinstance(action, WaitAction):
            return (
                "WAIT",
                None,
                {"duration_ticks": action.duration_ticks, "rationale": action.rationale},
            )
        raise ValueError(f"unmappable action type {type(action).__name__}")
