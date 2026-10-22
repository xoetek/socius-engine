"""Clock helpers (re-exported from the single allowed clock source in ``simulation.rng``)."""

from __future__ import annotations

from ..simulation.rng import monotonic_ms, utc_now

__all__ = ["monotonic_ms", "utc_now"]
