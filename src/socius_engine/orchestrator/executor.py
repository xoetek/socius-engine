"""ActionExecutor — validated decision → dispatch command → environment command (B §7, D §4.1).

Command ids and idempotency keys are content-derived (deterministic), so replay reproduces
identical ``DispatchCommand`` payloads and the adapter can dedupe on ``idempotency_key``.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from ..domain import (
    AgentDecision,
    BeginTask,
    CompleteTask,
    DispatchCommand,
    InteractWith,
    MoveTo,
    PayGold,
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
        action_type, target_id, payload = self._map_action(action)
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
    def _map_action(action: Any) -> tuple[ActionType, str | None, dict[str, Any]]:
        if isinstance(action, MoveTo):
            return "MOVE", action.target_location_id, {"rationale": action.rationale}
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
        if isinstance(action, WaitAction):
            return (
                "WAIT",
                None,
                {"duration_ticks": action.duration_ticks, "rationale": action.rationale},
            )
        raise ValueError(f"unmappable action type {type(action).__name__}")
