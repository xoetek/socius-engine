"""Event queue: dedup, deterministic ordering, freeze semantics (B §2.4).

Ordering key is ``(tick_id, priority DESC, ingest_seq ASC)``; duplicates (same ``event_id``) are
dropped; events arriving after ``freeze(t)`` roll to ``t + 1`` so a frozen tick is immutable.
"""

from __future__ import annotations

from collections import deque

from ..domain import ObservationEvent

__all__ = ["EventQueue"]

PRIORITY_ORDER = {0: 0, 1: 1, 2: 2}  # CRITICAL < NORMAL < AMBIENT


class EventQueue:
    def __init__(self) -> None:
        self._queue: deque[tuple[ObservationEvent, int]] = deque()
        self._seen: set[str] = set()
        self._ingest_seq = 0
        self._frozen_through = -1

    @property
    def depth(self) -> int:
        return len(self._queue)

    def ingest(self, event: ObservationEvent) -> bool:
        """Dedup + enqueue. Returns ``False`` for a duplicate event id."""
        event_id = str(event.event_id)
        if event_id in self._seen:
            return False
        self._seen.add(event_id)

        if event.tick_id <= self._frozen_through:
            event = event.model_copy(update={"tick_id": self._frozen_through + 1})

        self._ingest_seq += 1
        self._queue.append((event, self._ingest_seq))
        return True

    async def freeze(self, tick: int) -> list[ObservationEvent]:
        """Return all events due at ``tick``, in deterministic order; freeze them."""
        due = [(event, seq) for event, seq in self._queue if event.tick_id <= tick]
        due.sort(key=lambda item: (item[0].tick_id, PRIORITY_ORDER[item[0].priority], item[1]))
        self._queue = deque((event, seq) for event, seq in self._queue if event.tick_id > tick)
        self._frozen_through = max(self._frozen_through, tick)
        return [event for event, _ in due]
