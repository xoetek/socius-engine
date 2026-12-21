"""socius-engine: headless multi-agent orchestration over a graph SSoT.

Deterministic orchestrator given world state, events and seed; agent decisions are sampled;
runs are reproducible from the recorded decision log (byte-identical replay only in the
replay/mock profile).
"""

from __future__ import annotations

__version__ = "0.1.0"
