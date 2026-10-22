"""TickEngine — deterministic tick state machine (B §2.1, §2.2).

M2 ships the OBSERVE → ACTIVATE → (turn loop) → seal skeleton with a ``WAIT`` fallback when no
inference port is wired. Retrieval/commit against the graph, System 2 and real dispatch land in
M3–M5; the loop structure, RNG and trace format are established and deterministic here.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..domain import (
    ActivationPlan,
    AgentTurnReport,
    CognitiveState,
    TickReport,
)
from ..simulation import BaseEnvironmentAdapter, derive_seed, monotonic_ms, rand_key, utc_now
from ..telemetry import TraceWriter
from .activation import ActivationScheduler
from .event_queue import EventQueue

__all__ = ["TickEngine"]


class TickEngine:
    def __init__(
        self,
        *,
        adapter: BaseEnvironmentAdapter,
        event_queue: EventQueue,
        trace: TraceWriter,
        session_seed: int,
        agents: Sequence[str] = (),
        scheduler: ActivationScheduler | None = None,
        inference: object | None = None,  # InferenceClient lands in M4
        repository: object | None = None,  # GraphRepository for graph_version
        writer: object | None = None,  # Writer for seal_tick
        session_id: str | None = None,
    ) -> None:
        self.adapter = adapter
        self.event_queue = event_queue
        self.trace = trace
        self.session_seed = session_seed
        self.session_id = session_id or f"run:{session_seed}"
        self.agents = list(agents)
        self.scheduler = scheduler or ActivationScheduler()
        self.inference = inference
        self.repository = repository
        self.writer = writer

    async def run(self, start_tick: int = 0, num_ticks: int = 1) -> list[TickReport]:
        return [await self.run_tick(tick) for tick in range(start_tick, start_tick + num_ticks)]

    async def run_tick(self, tick_id: int, *, deadline_ms: int = 5000) -> TickReport:
        started_at = utc_now()
        t0 = monotonic_ms()
        rng_seed = derive_seed(self.session_seed, tick_id)

        # OBSERVE
        events = await self.event_queue.freeze(tick_id)

        # ACTIVATE (deterministic, no LLM)
        plan = self.scheduler.activate(self.agents, None, events, tick_id)
        turn_order = sorted(plan.active, key=lambda agent: rand_key(rng_seed, agent))

        graph_version_before = await self._graph_version()

        # Per-agent turn loop (deterministic order)
        reports: list[AgentTurnReport] = []
        for agent_id in turn_order:
            reports.append(await self._turn(agent_id, tick_id, plan))

        # COMMIT: seal the tick cursor if a writer is wired (per-turn commits are M3).
        if self.writer is not None:
            await self.writer.seal_tick(tick_id)  # type: ignore[attr-defined]

        graph_version_after = await self._graph_version()
        tick_duration_ms = monotonic_ms() - t0
        degraded = any(r.degraded for r in reports)

        report = TickReport(
            session_id=self.session_id,
            tick_id=tick_id,
            status="COMMIT",
            degraded=degraded,
            rng_seed=rng_seed,
            graph_version_before=graph_version_before,
            graph_version_after=graph_version_after,
            agents=tuple(reports),
            stage_ms={},
            conflicts={},
            cognitive_active=len(turn_order),
            deferred_turns=len(plan.deferred),
            batch_partial_failures=0,
            batch_ids=(),
            tick_duration_ms=tick_duration_ms,
            commands=(),
            commit_tx_id=None,
            failure=None,
            trace_id=f"{self.session_id}:tick:{tick_id}",
            started_at=started_at,
            finished_at=utc_now(),
        )
        self.trace.write(report)
        return report

    async def _turn(self, agent_id: str, tick_id: int, plan: ActivationPlan) -> AgentTurnReport:
        state = plan.state.get(agent_id, CognitiveState.ACTIVE)
        if state is not CognitiveState.ACTIVE:
            return AgentTurnReport(
                agent_id=agent_id,
                cognitive_state=state,
                attempts=1,
                degraded=False,
                action_type="ROUTINE",
            )
        if self.inference is None:
            # No inference port → deterministic WAIT fallback (degraded).
            return AgentTurnReport(
                agent_id=agent_id,
                decision_id=None,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=True,
                fallback_reason="inference_unavailable",
                action_type="WAIT",
            )
        raise NotImplementedError("inference-backed turns land in M4/M5")

    async def _graph_version(self) -> int:
        if self.repository is None:
            return 0
        state = await self.repository.world_state()  # type: ignore[attr-defined]
        return int(state["graph_version"])
