"""Batched inference (M6-T2).

Collects the tick's requests, sorts them by ``agent_id``, sends them in fixed chunks and maps
results back **by request id, never by position**. A missing/duplicate id fails closed for that
item only, and a partial failure leaves every other item intact.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..inference.capabilities import CapabilityError
from ..inference.errors import InferenceClientError

__all__ = ["BatchRequest", "BatchItem", "BatchOutcome", "BatchCoordinator"]


@dataclass(frozen=True)
class BatchRequest:
    request_id: str  # "{agent_id}:{tick}" — the mapping key
    agent_id: str
    messages: tuple[Mapping[str, str], ...]
    json_schema: Mapping[str, Any] | None = None
    seed: int = 0


@dataclass(frozen=True)
class BatchItem:
    request_id: str
    agent_id: str
    content: str | None = None
    error: str | None = None
    attempts: int = 1

    @property
    def ok(self) -> bool:
        return self.content is not None and self.error is None


@dataclass
class BatchOutcome:
    batch_id: str
    items: dict[str, BatchItem] = field(default_factory=dict)  # keyed by request_id
    partial_failures: int = 0

    def get(self, request_id: str) -> BatchItem | None:
        return self.items.get(request_id)

    def ordered(self) -> list[BatchItem]:
        return [self.items[k] for k in sorted(self.items)]


class BatchCoordinator:
    def __init__(self, inference: Any, *, batch_size: int = 16) -> None:
        self.inference = inference
        self.batch_size = batch_size

    async def run(self, tick: int, requests: Sequence[BatchRequest]) -> BatchOutcome:
        """Send requests in deterministic chunks; a failure never aborts the batch."""
        ordered = sorted(requests, key=lambda r: (r.agent_id, r.request_id))
        batch_id = f"b{tick}-{len(ordered)}"
        outcome = BatchOutcome(batch_id=batch_id)

        for start in range(0, len(ordered), self.batch_size):
            chunk = ordered[start : start + self.batch_size]
            results = await asyncio.gather(
                *(self._one(req) for req in chunk), return_exceptions=True
            )
            for req, result in zip(chunk, results, strict=True):
                item = self._to_item(req, result)
                outcome.items[req.request_id] = item
                if not item.ok:
                    outcome.partial_failures += 1

        # Fail closed on malformed mapping: duplicate ids cannot happen (dict), missing ids can.
        missing = [r.request_id for r in ordered if r.request_id not in outcome.items]
        for request_id in missing:
            outcome.items[request_id] = BatchItem(
                request_id=request_id, agent_id="", error="E_BATCH_MALFORMED"
            )
            outcome.partial_failures += 1

        return outcome

    async def _one(self, request: BatchRequest) -> Any:
        return await self.inference.generate(
            list(request.messages),
            json_schema=request.json_schema,
            seed=request.seed,
        )

    @staticmethod
    def _to_item(request: BatchRequest, result: Any) -> BatchItem:
        if isinstance(result, BaseException):
            if isinstance(result, (InferenceClientError, CapabilityError)):
                return BatchItem(request.request_id, request.agent_id, error=type(result).__name__)
            return BatchItem(request.request_id, request.agent_id, error=type(result).__name__)
        return BatchItem(
            request.request_id,
            request.agent_id,
            content=getattr(result, "content", None),
            attempts=getattr(result, "attempts", 1),
        )
