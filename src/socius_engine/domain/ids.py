"""Identifier primitives.

Entity ids are RFC 9562 UUIDv7 (time-ordered, sortable by recency) so index locality is
preserved in the LPG. The LLM never sees raw UUIDs — only short ``label:key`` handles — so this
module is internal plumbing.
"""

from __future__ import annotations

import os
import time
import uuid

__all__ = ["uuid7"]


def uuid7(timestamp_ms: int | None = None) -> str:
    """Generate an RFC 9562 UUIDv7.

    The 48-bit Unix timestamp (milliseconds) gives sortable recency; the remaining bits are
    cryptographically random. This is the *only* wall-clock use in the data layer and it is
    deliberately injectable for determinism in tests and replay.
    """
    if timestamp_ms is None:
        timestamp_ms = time.time_ns() // 1_000_000
    if not 0 <= timestamp_ms < (1 << 48):
        raise ValueError("timestamp_ms out of range for UUIDv7")

    rand = os.urandom(10)
    raw = bytearray(16)
    raw[0:6] = timestamp_ms.to_bytes(6, "big")
    raw[6] = 0x70 | (rand[0] & 0x0F)  # version 7
    raw[7] = 0x80 | (rand[1] & 0x3F)  # RFC 4122 variant
    raw[8:16] = rand[2:10]
    return str(uuid.UUID(bytes=bytes(raw)))
