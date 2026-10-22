"""Graph snapshot and deterministic checksum.

The repository returns a :class:`GraphContext` — the visibility-filtered ego slice *plus* the
optimistic-lock tokens read from the same snapshot (A §1.3.1). The checksum is a deterministic
SHA-256 over the sorted nodes/edges/lock-tokens, so ``batched(tick) == serial(tick)`` can be
asserted byte-for-byte and replay can verify against a recorded hash.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

__all__ = ["GraphContext", "GraphEdge", "GraphNode", "LockToken"]


class LockToken(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: int = Field(ge=1)
    updated_tick: int = Field(ge=0)
    writer_turn_id: str | None = None


class GraphNode(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    key: str
    label: str
    props: dict[str, Any] = Field(default_factory=dict)

    @property
    def handle(self) -> str:
        return f"{self.label}:{self.key}"


class GraphEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    type: str
    source: str
    target: str
    props: dict[str, Any] = Field(default_factory=dict)


def _stable(value: Any) -> Any:
    """Normalize a value for deterministic JSON serialization (sets -> sorted lists)."""
    if isinstance(value, set):
        return sorted(_stable(v) for v in value)
    if isinstance(value, (list, tuple)):
        return [_stable(v) for v in value]
    if isinstance(value, dict):
        return {k: _stable(v) for k, v in sorted(value.items())}
    return value


class GraphContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    root_key: str
    tick: int = Field(ge=0)
    depth: int = Field(2, ge=1, le=3)
    graph_version: int = Field(ge=0)
    nodes: tuple[GraphNode, ...] = ()
    edges: tuple[GraphEdge, ...] = ()
    lock_tokens: dict[str, LockToken] = Field(default_factory=dict)
    truncated: bool = False

    def checksum(self) -> str:
        payload = {
            "root_key": self.root_key,
            "tick": self.tick,
            "depth": self.depth,
            "graph_version": self.graph_version,
            "nodes": sorted(
                [{"key": n.key, "label": n.label, "props": _stable(n.props)} for n in self.nodes],
                key=lambda d: d["key"],
            ),
            "edges": sorted(
                [
                    {
                        "type": e.type,
                        "source": e.source,
                        "target": e.target,
                        "props": _stable(e.props),
                    }
                    for e in self.edges
                ],
                key=lambda d: (d["type"], d["source"], d["target"]),
            ),
            "lock_tokens": {
                k: [v.version, v.updated_tick, v.writer_turn_id]
                for k, v in sorted(self.lock_tokens.items())
            },
        }
        canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
