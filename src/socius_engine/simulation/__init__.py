"""Simulation seam: environment adapter contract, deterministic RNG, reference worlds."""

from __future__ import annotations

from .adapter import (
    AbstractEnvironmentAdapter,
    ActionType,
    AdapterCapabilities,
    AdapterError,
    AdapterNotInitialized,
    AgentId,
    AlreadyInitialized,
    BaseEnvironmentAdapter,
    CapabilityError,
    CommandRejected,
    LocationId,
    NullAdapter,
    Observation,
    SnapshotUnavailable,
    StaleTickError,
    Tick,
    UnknownAgentError,
    WorldCommand,
    WorldSnapshot,
)
from .rng import derive_seed, deterministic_uuid, make_rng, monotonic_ms, rand_key, utc_now
from .scripted import DEFAULT_SCRIPT, DEMO_AGENTS, DEMO_LOCATIONS, ScriptedAdapter
from .worldgen import generate_fixture

__all__ = [
    "AbstractEnvironmentAdapter",
    "ActionType",
    "AdapterCapabilities",
    "AdapterError",
    "AdapterNotInitialized",
    "AgentId",
    "AlreadyInitialized",
    "BaseEnvironmentAdapter",
    "CapabilityError",
    "CommandRejected",
    "LocationId",
    "NullAdapter",
    "Observation",
    "SnapshotUnavailable",
    "StaleTickError",
    "Tick",
    "UnknownAgentError",
    "WorldCommand",
    "WorldSnapshot",
    "ScriptedAdapter",
    "DEMO_AGENTS",
    "DEMO_LOCATIONS",
    "DEFAULT_SCRIPT",
    "generate_fixture",
    "derive_seed",
    "deterministic_uuid",
    "make_rng",
    "monotonic_ms",
    "rand_key",
    "utc_now",
]
