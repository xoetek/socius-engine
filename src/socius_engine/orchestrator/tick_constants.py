"""Engine-initiated turn namespaces, lease owners and tick constants."""

from __future__ import annotations

from datetime import UTC, datetime

__all__ = [
    "AMBIENT_CADENCE",
    "AMBIENT_LEASE_OWNER",
    "AMBIENT_OFFSET",
    "AMBIENT_TURN_NAMESPACE",
    "CHARACTER_LEASE_OWNER",
    "CHARACTER_TURN_NAMESPACE",
    "DEATH_LEASE_OWNER",
    "DEATH_TURN_NAMESPACE",
    "EXTERNAL_EVENT_EPOCH",
    "MOVE_LEASE_OWNER",
    "MOVE_TURN_NAMESPACE",
    "OPEN_TASK_STATUSES",
    "PLANNER_LEASE_OWNER",
    "PLANNER_TURN_NAMESPACE",
]

# The engine-initiated character update owns its turn namespace (idempotency ledger) and lease
# owner so it can never collide with S1/S2 turns for the same agent and tick.
CHARACTER_TURN_NAMESPACE = "char"
CHARACTER_LEASE_OWNER = "char-worker"

# The day-boundary daily planner is its own engine-initiated turn namespace/lease owner.
PLANNER_TURN_NAMESPACE = "planner"
PLANNER_LEASE_OWNER = "planner-worker"

# D98-D4: the engine-driven old-age death pass owns its own lease owner and per-agent namespace.
DEATH_TURN_NAMESPACE = "death"
DEATH_LEASE_OWNER = "death-worker"

# Deterministic ambient world beats commit through the world namespace/lease owner.
AMBIENT_TURN_NAMESPACE = "world"
AMBIENT_LEASE_OWNER = "world-worker"
AMBIENT_CADENCE = 5
AMBIENT_OFFSET = 2

# The deterministic arrival pass owns its own lease owner and per-agent namespace.
MOVE_LEASE_OWNER = "move-worker"
MOVE_TURN_NAMESPACE = "move"

OPEN_TASK_STATUSES = ("open", "in_progress", "blocked", "done", "failed", "cancelled")

# Deterministic external-ingress timestamps derive from the tick, never the wall clock.
EXTERNAL_EVENT_EPOCH = datetime(2026, 1, 1, tzinfo=UTC)
