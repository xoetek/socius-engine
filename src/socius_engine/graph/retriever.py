"""GraphRAGRetriever — visibility-filtered ego retrieval + budget + serialization.

The orchestrator, never the LLM, chooses ``$allowed_visibility`` (a bound parameter; the query
text is a static file), so neither agent nor model can widen the ACL (WF_02, WN_03).
"""

from __future__ import annotations

from collections.abc import Iterable

from .budget import Budget, select
from .repository import GraphRepository
from .serializer import GraphSerializer, estimate_tokens
from .snapshot import GraphContext

__all__ = ["GraphRAGRetriever"]


class GraphRAGRetriever:
    def __init__(
        self,
        repository: GraphRepository,
        *,
        budget: Budget | None = None,
        serializer: GraphSerializer | None = None,
    ) -> None:
        self.repository = repository
        self.budget = budget or Budget()
        self.serializer = serializer or GraphSerializer()

    async def retrieve(
        self,
        agent_key: str,
        tick: int,
        *,
        depth: int = 2,
        allowed_visibility: Iterable[str] = ("PUBLIC",),
        group_keys: Iterable[str] = (),
    ) -> GraphContext:
        raw = await self.repository.ego_subgraph(
            agent_key,
            tick,
            depth=depth,
            allowed_visibility=allowed_visibility,
            group_keys=group_keys,
        )
        kept_nodes, kept_edges = select(
            list(raw.nodes), list(raw.edges), raw.root_key, tick, self.budget
        )
        truncated = len(raw.nodes) > self.budget.max_nodes or len(raw.edges) > self.budget.max_edges
        return raw.model_copy(
            update={"nodes": tuple(kept_nodes), "edges": tuple(kept_edges), "truncated": truncated}
        )

    def render(self, context: GraphContext) -> str:
        return self.serializer.render(context)

    def render_with_budget(self, context: GraphContext) -> tuple[str, float]:
        text = self.render(context)
        return text, estimate_tokens(text)
