"""Deterministic RNG streams and the single allowed wall-clock source.

Seeding is content-addressed, not sequential (B §2.3), so replay from any tick is bit-identical:
``derive_seed(s, t, a) = blake2b(s ‖ t ‖ a)`` and ``rand_key(seed, agent_id) = blake2b(seed ‖ agent_id)``
drive iteration order, fallback jitter and scenario tie-breaks — never temperature.

The build grep gate permits ``datetime.now(`` / ``time.time(`` / ``random.random(`` only here.
"""

from __future__ import annotations

import hashlib
import random
import struct
import time
import uuid
from datetime import UTC, datetime

__all__ = [
    "derive_seed",
    "deterministic_uuid",
    "make_rng",
    "monotonic_ms",
    "rand_key",
    "utc_now",
]


def derive_seed(session_seed: int, tick: int, agent_id: str | None = None) -> int:
    """``blake2b(session_seed ‖ tick ‖ agent_id, size=8)`` → 64-bit unsigned seed."""
    h = hashlib.blake2b(digest_size=8)
    h.update(struct.pack(">Q", session_seed & ((1 << 64) - 1)))
    h.update(struct.pack(">Q", tick & ((1 << 64) - 1)))
    h.update((agent_id if agent_id is not None else "*").encode("utf-8"))
    return int.from_bytes(h.digest(), "big")


def rand_key(seed: int, agent_id: str) -> int:
    """``blake2b(seed ‖ agent_id)`` — deterministic per-agent iteration key."""
    h = hashlib.blake2b(digest_size=8)
    h.update(struct.pack(">Q", seed & ((1 << 64) - 1)))
    h.update(agent_id.encode("utf-8"))
    return int.from_bytes(h.digest(), "big")


def make_rng(seed: int) -> random.Random:
    return random.Random(seed)


def deterministic_uuid(*parts: str) -> str:
    """Content-derived UUID (blake2b over ``parts``), so command/decision ids replay identically."""
    h = hashlib.blake2b(digest_size=16)
    for part in parts:
        h.update(part.encode("utf-8"))
    raw = bytearray(h.digest())
    raw[6] = (raw[6] & 0x0F) | 0x40  # version 4
    raw[8] = (raw[8] & 0x3F) | 0x80  # RFC 4122 variant
    return str(uuid.UUID(bytes=bytes(raw)))


def utc_now() -> datetime:
    """The single wall-clock timestamp source (trace metadata only, never graph state)."""
    return datetime.now(UTC)


def monotonic_ms() -> int:
    """Monotonic clock in milliseconds (latency accounting only)."""
    return int(time.monotonic() * 1000)
