"""Data containers shared by the turn pipeline modules."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from uuid import UUID

from ..domain import AgentDecision, AgentTurnReport, ObservationEvent
from ..domain.ontology import RouteEdge
from ..graph.snapshot import GraphContext

__all__ = ["PlayerValidation", "PreparedTurn", "TurnResult"]


@dataclass
class PreparedTurn:
    """Everything needed to ask the model, without having asked it yet (enables batching)."""

    agent_id: str
    tick_id: int
    context_id: UUID
    ctx: GraphContext
    context_tokens: int
    messages: tuple[Mapping[str, str], ...]
    prompt_hash: str = ""
    truncated: bool = False
    events_kept: int = 0
    events_dropped: int = 0
    routes: tuple[RouteEdge, ...] = ()
    # D70 R-a: observations are replayed into a fresh-snapshot regeneration of the same turn.
    observations: tuple[ObservationEvent, ...] = ()
    # D62-D3: graph version the snapshot was read at; passed to SemanticValidator.validate so a
    # stale prepared snapshot (ctx.graph_version differs) is refused with E_CONTEXT_STALE.
    expected_graph_version: int | None = None
    # D95-D3.3: world-wide key -> true-name directory for the observer-scoped display map used by
    # the unambiguous display-name -> key target repair (optional; fakes may omit it).
    agent_directory: Mapping[str, str] | None = None


@dataclass
class TurnResult:
    report: AgentTurnReport
    decision: AgentDecision | None = None
    graph_version_after: int | None = None
    command: object | None = None  # DispatchCommand


@dataclass(frozen=True)
class PlayerValidation:
    """D59-D2/D3: outcome of validating a human participant submission (no write yet)."""

    decision: AgentDecision | None
    ctx: GraphContext | None
    routes: tuple[RouteEdge, ...] = ()
    code: str | None = None
    detail: str | None = None
    dialogue: str | None = None
