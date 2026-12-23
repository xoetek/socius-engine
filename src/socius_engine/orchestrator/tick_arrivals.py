"""Deterministic journey-arrival pass (due arrivals committed before activation)."""

from __future__ import annotations

from typing import Any

from ..domain import (
    AgentDecision,
    TurnRejected,
    ValidatedAction,
    WaitAction,
)
from ..graph.snapshot import GraphContext, GraphNode, LockToken
from ..simulation import deterministic_uuid
from .gatekeeper import TransactionGatekeeper
from .tick_base import _TickEngineBase
from .tick_constants import MOVE_LEASE_OWNER, MOVE_TURN_NAMESPACE
from .tick_prompts import arrival_summary

__all__ = ["TickArrivalMixin"]


class TickArrivalMixin(_TickEngineBase):
    async def _arrival_pass(self, tick_id: int) -> None:
        """D49-K4: commit every due journey arrival through the gatekeeper (idempotent).

        Runs before OBSERVE/activation. Each arrival commit uses the ``move-worker`` lease owner
        and a per-agent ``move:<agent>:<arrival_tick>`` turn namespace; the Agent version guard
        (plus the fixed Event key in T19_arrive) makes replay a no-op. A failure is appended to
        ``arrival_errors`` and reported on the TickReport; it never aborts the tick and the
        travelling agent remains in transit for a retry on the next tick.
        """
        if self.repository is None or self.writer is None:
            return
        try:
            rows = await self._due_arrivals(tick_id)
        except Exception as exc:
            self.arrival_errors.append(f"{tick_id}: {exc!r}")
            return
        if not rows:
            return
        gatekeeper = self._move_gatekeeper()
        if gatekeeper is None:
            return
        for row in sorted(
            rows, key=lambda item: str(item.get("agent") or item.get("agent_key") or "")
        ):
            agent_key = str(row.get("agent") or row.get("agent_key") or "")
            to_key = str(row.get("to_key") or row.get("moving_to") or "")
            raw_arrival = row.get("arrival_tick")
            if not agent_key or not to_key or raw_arrival is None:
                continue
            try:
                scheduled = int(raw_arrival)
                if scheduled > tick_id:
                    continue
                version = max(1, int(row.get("version") or 1))
                updated_tick = max(0, int(row.get("updated_tick") or 0))
                raw_path = row.get("moving_path")
                path = (
                    [str(item) for item in raw_path] if isinstance(raw_path, (list, tuple)) else []
                )
                moving_from = row.get("from_key") or row.get("moving_from")
                raw_agent_name = row.get("agent_name")
                agent_label = (
                    raw_agent_name.strip()
                    if isinstance(raw_agent_name, str) and raw_agent_name.strip()
                    else agent_key
                )
                raw_to_name = row.get("to_name")
                to_label = (
                    raw_to_name.strip()
                    if isinstance(raw_to_name, str) and raw_to_name.strip()
                    else to_key
                )
                raw_from_name = row.get("from_name")
                from_label = (
                    raw_from_name.strip()
                    if isinstance(raw_from_name, str) and raw_from_name.strip()
                    else (str(moving_from) if moving_from else "")
                )
                raw_path_names = row.get("path_names")
                path_names = (
                    [str(item) for item in raw_path_names if item is not None and str(item).strip()]
                    if isinstance(raw_path_names, (list, tuple))
                    else []
                )
                if path_names:
                    route_text = " -> ".join(path_names)
                else:
                    legs = [leg for leg in (from_label, to_label) if leg]
                    route_text = " -> ".join(legs) if legs else to_key
                summary = arrival_summary(agent_label, to_label, route_text)
                namespace = f"{MOVE_TURN_NAMESPACE}:{agent_key}:{scheduled}"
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
                            props={
                                "key": agent_key,
                                "version": version,
                                "updated_tick": updated_tick,
                                "moving_to": to_key,
                                "arrival_tick": scheduled,
                            },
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
                    action=WaitAction(type="WAIT", duration_ticks=1, rationale="arrival"),
                    rationale="arrival",
                )
                actions = (
                    ValidatedAction(
                        kind="arrive",
                        params={
                            "to_key": to_key,
                            "summary": summary,
                            "arrival_tick": scheduled,
                            "from_key": moving_from,
                            "path": path,
                        },
                    ),
                )
                await gatekeeper.commit_turn(
                    ctx,
                    decision,
                    actions=actions,
                    strict_graph_version=False,
                    turn_namespace=namespace,
                    lease_owner=MOVE_LEASE_OWNER,
                )
            except TurnRejected as exc:
                self._note_conflict(exc)
                detail = f" {exc.describe()}" if exc.guard else ""
                self.arrival_errors.append(f"{tick_id}: {agent_key}: {exc.code.value}{detail}")
            except Exception as exc:
                self.arrival_errors.append(f"{tick_id}: {agent_key}: {exc!r}")

    async def _due_arrivals(self, tick_id: int) -> list[dict[str, Any]]:
        reader = getattr(self.repository, "due_arrivals", None)
        if not callable(reader):
            return []
        raw_rows: Any = await reader(tick_id)
        out: list[dict[str, Any]] = []
        for row in raw_rows:
            out.append(dict(row))
        return out

    def _move_gatekeeper(self) -> Any:
        runner_gatekeeper = getattr(self.turn_runner, "gatekeeper", None)
        if runner_gatekeeper is not None and hasattr(runner_gatekeeper, "commit_turn"):
            return runner_gatekeeper
        return TransactionGatekeeper(
            self.repository,  # type: ignore[arg-type]
            self.writer,  # type: ignore[arg-type]
        )
