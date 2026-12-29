"""Engine-driven deterministic old-age death pass (D98-D4, D98-T3)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..domain import (
    AgentDecision,
    TurnRejected,
    ValidatedAction,
    WaitAction,
)
from ..domain.day_clock import ADULT_AGE_YEARS, ELDER_AGE_YEARS
from ..domain.mortality import old_age_death
from ..graph.snapshot import GraphContext, GraphNode, LockToken
from ..simulation import deterministic_uuid
from .gatekeeper import TransactionGatekeeper
from .tick_base import _TickEngineBase
from .tick_constants import DEATH_LEASE_OWNER, DEATH_TURN_NAMESPACE

__all__ = ["DEATH_SUMMARY", "TickDeathMixin"]

# ASCII-only string literal (repo guard forbids Polish diacritics outside prompts_pl).
DEATH_SUMMARY = "umiera z powodu starosci"


class TickDeathMixin(_TickEngineBase):
    async def _death_pass(self, tick_id: int) -> None:
        """D98-D4: commit every deterministic old-age death before arrivals/activation.

        Runs in the arrival-pass slot before OBSERVE/activation. Each death is one
        ``death`` write through the gatekeeper under the per-agent ``death:<agent>:<tick>``
        turn namespace and the ``death-worker`` lease owner; the Agent version guard and the
        deterministic Event key make replay a no-op. A failure is appended to ``death_errors``
        and never aborts the tick. A dead agent is marked in ``_dead_agents`` and never rolled
        again.
        """
        if self.repository is None:
            return
        reader = getattr(self.repository, "agent_core", None)
        if not callable(reader):
            return
        for agent_key in sorted(self.agents):
            try:
                core = await reader(agent_key)
            except Exception as exc:
                self.death_errors.append(f"{tick_id}: {agent_key}: {exc!r}")
                continue
            props = core.get("agent") if isinstance(core, Mapping) else None
            if not isinstance(props, Mapping):
                continue
            status = str(props.get("status") or "alive")
            if status != "alive":
                if status == "dead":
                    self._dead_agents.add(agent_key)
                continue
            birth = props.get("birth_tick")
            if isinstance(birth, bool) or not isinstance(birth, int):
                continue
            try:
                dies = old_age_death(
                    self.session_seed,
                    tick_id,
                    agent_key,
                    birth,
                    ticks_per_day=self.ticks_per_day,
                    days_per_year=self.days_per_year,
                )
            except Exception as exc:
                self.death_errors.append(f"{tick_id}: {agent_key}: {exc!r}")
                continue
            if not dies:
                continue
            if self.writer is None:
                continue
            gatekeeper = self._death_gatekeeper()
            if gatekeeper is None:
                continue
            namespace = f"{DEATH_TURN_NAMESPACE}:{agent_key}:{tick_id}"
            try:
                version = max(1, int(props.get("version") or 1))
                updated_tick = max(0, int(props.get("updated_tick") or 0))
                graph_version = await self._graph_version()
                ctx = GraphContext(
                    root_key=agent_key,
                    tick=tick_id,
                    depth=1,
                    graph_version=graph_version,
                    nodes=(
                        GraphNode(
                            key=agent_key,
                            label="Agent",
                            props=dict(props),
                        ),
                    ),
                    edges=(),
                    lock_tokens={
                        f"Agent:{agent_key}": LockToken(version=version, updated_tick=updated_tick)
                    },
                )
                decision = AgentDecision(
                    decision_id=deterministic_uuid(
                        self.session_id,
                        namespace,
                        str(tick_id),
                        agent_key,
                        "decision",
                    ),
                    session_id=self.session_id,
                    tick_id=tick_id,
                    agent_id=agent_key,
                    context_id=deterministic_uuid(
                        self.session_id,
                        namespace,
                        str(tick_id),
                        agent_key,
                        "context",
                    ),
                    action=WaitAction(type="WAIT", duration_ticks=1, rationale="death"),
                    rationale="death",
                )
                actions = (
                    ValidatedAction(
                        kind="death",
                        params={
                            "summary": DEATH_SUMMARY,
                            "ticks_per_day": self.ticks_per_day,
                            "adult_age_days": ADULT_AGE_YEARS * self.days_per_year,
                            "elder_age_days": ELDER_AGE_YEARS * self.days_per_year,
                        },
                    ),
                )
                await gatekeeper.commit_turn(
                    ctx,
                    decision,
                    actions=actions,
                    strict_graph_version=False,
                    turn_namespace=namespace,
                    lease_owner=DEATH_LEASE_OWNER,
                )
            except TurnRejected as exc:
                self._note_conflict(exc)
                detail = f" {exc.describe()}" if exc.guard else ""
                self.death_errors.append(f"{tick_id}: {agent_key}: {exc.code.value}{detail}")
                continue
            except Exception as exc:
                self.death_errors.append(f"{tick_id}: {agent_key}: {exc!r}")
                continue
            self._dead_agents.add(agent_key)

    def _death_gatekeeper(self) -> Any:
        runner_gatekeeper = getattr(self.turn_runner, "gatekeeper", None)
        if runner_gatekeeper is not None and hasattr(runner_gatekeeper, "commit_turn"):
            return runner_gatekeeper
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
        )
