"""Selective cognitive activation (M6-T1; D75 per-tick pacing).

Every agent is classified each tick as ACTIVE / ROUTINE / ASLEEP from deterministic signals:
event priority, task due proximity, mood/relationship delta, proximity to other agents, and ticks
since the last decision. ``next_think_tick`` schedules the next look, an anti-starvation floor
guarantees nobody is silent forever, and ``cognitive_budget`` is the per-tick active-agent cap
(how many agents may think in one tick).

D75-D1: the cap defaults to 8 — a small deterministic per-tick budget for a 20-agent world
(``ceil(20 * 0.4) = 8``). The old 160 "village profile" never bit at 20 agents, so 15–20 agents
woke on every tick after the quiet start; 8 bounds the active set and defers the rest (deferred
agents still emit their deterministic ``RoutineRecord``, D56). The classifier is pure: same
inputs → same ACTIVE set, in the same order.

D81-D1: the ``agents`` input is a set of distinct keys. Duplicate keys are deduplicated
sorted-then-unique (``sorted(set(agents))``), so ``active``, ``deferred``, ``state``, ``reasons``
and ``stats`` carry one entry per distinct key and ``stats.total`` is never double-counted; the
same rule applies to the no-telemetry default plan and the fail-closed plan.
"""

from __future__ import annotations

import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from ..domain import ActivationPlan, CognitiveState, ObservationEvent
from ..domain.trust import TRUST_SOCIAL_WEIGHT

__all__ = [
    "AgentSignals",
    "ActivationScheduler",
    "DEFAULT_THRESHOLD",
    "NEED_WEIGHT",
    "SIGNAL_WEIGHTS",
    "TRUST_SOCIAL_WEIGHT",
]

DEFAULT_THRESHOLD = 1.0

SIGNAL_WEIGHTS: dict[str, float] = {
    "event": 2.0,  # someone spoke to / about me
    "task_due": 1.5,  # a task is due soon
    "mood_delta": 1.0,  # my mood moved
    "proximity": 0.25,  # another agent is in my location (dense worlds must not wake everyone)
    "recency": 0.5,  # I have not decided in a while
}

# D45-T4: unmet-need pressure weight (the threshold stays 1.0; a fully deprived need wakes alone).
NEED_WEIGHT = 1.0
# D45-T4 need-pressure shaping: satisfaction gate, rounded-score reason threshold and precision.
_NEED_GATE = 0.3
_NEED_REASON_THRESHOLD = 0.1
_NEED_SCORE_DECIMALS = 6


@dataclass(frozen=True)
class AgentSignals:
    """Deterministic per-agent inputs for one tick."""

    last_think_tick: int = 0
    next_think_tick: int = 0
    task_due_in: int | None = None  # ticks until the nearest due task (None = no task)
    mood_delta: float = 0.0  # |change| since last tick
    co_located: int = 0  # other agents in the same location
    event_priority: int | None = None  # 0 CRITICAL / 1 NORMAL / 2 AMBIENT (None = no event)
    social: float = 0.5  # D45 need satisfaction in [0, 1], missing defaults to 0.5
    purpose: float = 0.5  # D45 need satisfaction in [0, 1], missing defaults to 0.5
    in_transit: bool = False  # D49: travelling agents have no location and get no turn
    trusted_company: float = 0.0  # D91: mean trust of co-located known peers in [-1, 1]


@dataclass
class _Scored:
    agent: str
    score: float
    reason: str
    forced: bool = False


class ActivationScheduler:
    def __init__(
        self,
        *,
        default_state: CognitiveState = CognitiveState.ACTIVE,
        threshold: float = DEFAULT_THRESHOLD,
        cognitive_budget: int = 8,
        max_silence_ticks: int = 10,
        recency_window: int = 5,
    ) -> None:
        if isinstance(cognitive_budget, bool) or not isinstance(cognitive_budget, int):
            raise ValueError(
                "cognitive_budget must be a positive int (per-tick active cap), "
                f"got {cognitive_budget!r}"
            )
        if cognitive_budget < 1:
            raise ValueError(
                f"cognitive_budget must be >= 1 (per-tick active cap), got {cognitive_budget!r}"
            )
        self.default_state = default_state
        self.threshold = threshold
        self.cognitive_budget = cognitive_budget
        self.max_silence_ticks = max_silence_ticks
        self.recency_window = recency_window

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[ObservationEvent],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        current = dict(states or {})
        signals = dict(signals or {})
        event_agents: set[str] = {e.actor_id for e in events if e.actor_id} | {
            t for e in events for t in e.target_ids
        }

        # D81-D1: dedupe deterministically — sorted then unique (``sorted(set(...))``) — so
        # duplicate input keys never double-count ``stats.total`` or duplicate active/deferred.
        ordered = sorted(set(agents))

        if not signals:
            # No telemetry (e.g. no graph attached): degrade to the configured default state.
            return self._default_plan(ordered, current, event_agents)

        scored: list[_Scored] = []
        for agent in ordered:
            state = current.get(agent, self.default_state)
            sig0 = signals.get(agent, AgentSignals())
            if sig0.in_transit:
                # D49-K5: in transit means no location and no turn; nothing (not even an event
                # or the anti-starvation deadline) wakes a travelling agent.
                scored.append(_Scored(agent, 0.0, "transit"))
                continue
            if sig0.next_think_tick > tick and agent not in event_agents:
                # Cooldown after acting (e.g. a speech turn): stay routine until it elapses.
                scored.append(_Scored(agent, 0.0, f"cooldown_until_{sig0.next_think_tick}"))
                continue
            if state is CognitiveState.ASLEEP:
                # ASLEEP agents only wake on an anti-starvation deadline or an event.
                sig = signals.get(agent, AgentSignals())
                if (
                    agent not in event_agents
                    and tick - sig.last_think_tick < self.max_silence_ticks
                ):
                    scored.append(_Scored(agent, 0.0, "asleep"))
                    continue
            scored.append(
                self._score(agent, signals.get(agent, AgentSignals()), agent in event_agents, tick)
            )

        # Deterministic order: forced first, then score desc, then agent key.
        scored.sort(key=lambda s: (not s.forced, -s.score, s.agent))

        active: list[str] = []
        deferred: list[str] = []
        reasons: dict[str, str] = {}
        for item in scored:
            if item.forced or item.score >= self.threshold:
                if len(active) < self.cognitive_budget:
                    active.append(item.agent)
                    reasons[item.agent] = item.reason
                    continue
                # Over the per-tick active cap (D75): the lowest-priority eligible agents are
                # deferred, and the reason says so (they still emit routine records, D56).
                deferred.append(item.agent)
                reasons[item.agent] = f"budget_capped({item.reason})"
                continue
            deferred.append(item.agent)
            reasons[item.agent] = item.reason

        # D36-T6: state is real — deferred agents go ASLEEP so the ASLEEP gate engages next tick.
        next_state = {
            agent: (CognitiveState.ACTIVE if agent in active else CognitiveState.ASLEEP)
            for agent in ordered
        }

        return ActivationPlan(
            state=next_state,
            active=tuple(active),
            deferred=tuple(deferred),
            stats={
                "active": len(active),
                "deferred": len(deferred),
                "total": len(ordered),
                "ratio_ppm": (len(active) * 1_000_000) // max(1, len(ordered)),
                "threshold": int(self.threshold * 100),
            },
            reasons=reasons,
        )

    def fail_closed_plan(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None = None,
    ) -> ActivationPlan:
        """D36-T5: a signal read error wakes nobody (zero turns, explicit reason)."""
        del states  # state is forced to ASLEEP; no stale ACTIVE/ROUTINE survives a failed read
        # D81-D1: sorted then unique — one state/deferred/reason/stats entry per distinct key.
        ordered = sorted(set(agents))
        return ActivationPlan(
            state={agent: CognitiveState.ASLEEP for agent in ordered},
            active=(),
            deferred=tuple(ordered),
            stats={
                "active": 0,
                "deferred": len(ordered),
                "total": len(ordered),
                "ratio_ppm": 0,
            },
            reasons={agent: "signal_read_error" for agent in ordered},
        )

    def _stagger(self, agent: str) -> int:
        return zlib.crc32(agent.encode("utf-8")) % max(1, self.max_silence_ticks)

    def _default_plan(
        self,
        agents: Sequence[str],
        current: Mapping[str, CognitiveState],
        event_agents: set[str],
    ) -> ActivationPlan:
        event_set = event_agents
        # D81-D1: sorted then unique — one entry per distinct key in active/deferred/state/reasons.
        ordered = sorted(set(agents))
        active = [
            a
            for a in ordered
            if a in event_agents or current.get(a, self.default_state) is CognitiveState.ACTIVE
        ]
        deferred = [a for a in ordered if a not in active]
        return ActivationPlan(
            state={
                a: (CognitiveState.ACTIVE if a in active else current.get(a, self.default_state))
                for a in ordered
            },
            active=tuple(active),
            deferred=tuple(deferred),
            stats={
                "active": len(active),
                "deferred": len(deferred),
                "total": len(ordered),
                "ratio_ppm": (len(active) * 1_000_000) // max(1, len(ordered)),
            },
            reasons={a: ("event" if a in event_set else "default") for a in ordered},
        )

    def _score(self, agent: str, sig: AgentSignals, has_event: bool, tick: int) -> _Scored:
        score = 0.0
        reasons: list[str] = []

        priority = sig.event_priority
        if has_event and priority is None:
            priority = 1
        if priority is not None:
            weight = SIGNAL_WEIGHTS["event"] * (1.0 if priority <= 1 else 0.5)
            score += weight
            reasons.append(f"event{priority}")

        if sig.task_due_in is not None and sig.task_due_in <= 3:
            score += SIGNAL_WEIGHTS["task_due"] * (1.0 - max(0, sig.task_due_in) / 3.0)
            reasons.append(f"task_due{sig.task_due_in}")

        if abs(sig.mood_delta) >= 0.1:
            score += SIGNAL_WEIGHTS["mood_delta"] * min(1.0, abs(sig.mood_delta))
            reasons.append("mood")

        # D45-T4: need pressure below the 0.3 satisfaction gate. Round to the score precision so
        # boundary deficits (e.g. social=0.27 -> 0.1) are stable against IEEE-754 noise.
        # D91-D5.4: trusted company scales only the social pressure (clamped factor, default
        # trusted_company=0.0 -> factor 1.0 -> byte-identical score and reason).
        social_pressure = max(0.0, (_NEED_GATE - sig.social) / _NEED_GATE)
        purpose_pressure = max(0.0, (_NEED_GATE - sig.purpose) / _NEED_GATE)
        factor = min(1.5, max(0.5, 1.0 + TRUST_SOCIAL_WEIGHT * sig.trusted_company))
        need_pressure = min(1.0, max(social_pressure * factor, purpose_pressure))
        need_contribution = round(NEED_WEIGHT * need_pressure, _NEED_SCORE_DECIMALS)
        score += need_contribution
        if need_contribution >= _NEED_REASON_THRESHOLD:
            need_reason = "needs"
            if (
                factor != 1.0
                and social_pressure > 0
                and social_pressure * factor >= purpose_pressure
            ):
                need_reason += "+trusted" if factor > 1.0 else "+distrusted"
            reasons.append(need_reason)

        if sig.co_located > 0:
            score += SIGNAL_WEIGHTS["proximity"] * min(1.0, sig.co_located / 4.0)
            reasons.append(f"proximity{sig.co_located}")

        silence = tick - sig.last_think_tick
        if silence >= self.recency_window:
            score += SIGNAL_WEIGHTS["recency"] * min(1.0, silence / max(1, self.recency_window * 2))
            reasons.append(f"silence{silence}")

        # Anti-starvation with a deterministic per-agent stagger, so wake-ups spread across ticks
        # instead of every silent agent firing on the same one.
        deadline = self.max_silence_ticks + self._stagger(agent)
        forced = silence >= deadline
        if forced:
            reasons.append(f"anti_starvation{silence}")

        return _Scored(agent, round(score, 6), "+".join(reasons) or "idle", forced)
