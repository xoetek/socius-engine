"""Selective cognitive activation (B §3.2).

M2 ships the deterministic classifier skeleton: events and due wake-ups make an agent ``ACTIVE``;
otherwise the agent keeps its current state. The full proximity/task/dialogue heuristics and the
``next_think_tick`` scheduling land in M6. The classifier is pure and side-effect-free, so a
1000-agent pass costs nothing until an agent actually needs cognition.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..domain import ActivationPlan, CognitiveState, ObservationEvent

__all__ = ["ActivationScheduler"]


class ActivationScheduler:
    def __init__(self, *, default_state: CognitiveState = CognitiveState.ACTIVE) -> None:
        self.default_state = default_state

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[ObservationEvent],
        tick: int,
    ) -> ActivationPlan:
        """Classify every agent; ``ACTIVE`` agents get an LLM turn this tick."""
        current = dict(states or {})
        event_agents = {event.actor_id for event in events if event.actor_id} | {
            target for event in events for target in event.target_ids
        }

        active: list[str] = []
        deferred: list[str] = []
        next_state: dict[str, CognitiveState] = {}

        for agent in sorted(agents):
            state = current.get(agent, self.default_state)
            if agent in event_agents:
                state = CognitiveState.ACTIVE
            if state is CognitiveState.ACTIVE:
                active.append(agent)
            else:
                deferred.append(agent)
            next_state[agent] = state

        return ActivationPlan(
            state=next_state,
            active=tuple(active),
            deferred=tuple(deferred),
            stats={"active": len(active), "deferred": len(deferred), "total": len(agents)},
        )
