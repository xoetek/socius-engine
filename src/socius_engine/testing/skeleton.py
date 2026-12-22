"""Minimal conforming adapter skeleton (D54-R6, P3 slice).

Copy this class as the starting point for a new environment adapter. It implements every
abstract hook on :class:`AbstractEnvironmentAdapter` with deterministic, dependency-free
behaviour and satisfies :func:`socius_engine.testing.run_adapter_conformance`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..simulation import (
    AbstractEnvironmentAdapter,
    AdapterCapabilities,
    Observation,
    Tick,
    WorldCommand,
    WorldSnapshot,
)

__all__ = ["AdapterSkeleton"]


class AdapterSkeleton(AbstractEnvironmentAdapter):
    """Minimal conforming adapter: no world state, optional canned external events."""

    capabilities = AdapterCapabilities(
        supports_world_snapshot=True,
        supports_external_events=True,
    )

    def __init__(self, external_events: Sequence[Mapping[str, Any]] = ()) -> None:
        super().__init__()
        self._external_events: tuple[dict[str, Any], ...] = tuple(
            dict(row) for row in external_events
        )
        self._tick: Tick = 0
        self._last_tick_end: Tick | None = None

    async def _initialize(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot:
        self._tick = 0
        self._last_tick_end = None
        self._last_applied_tick = -1
        self._applied_keys.clear()
        return WorldSnapshot(tick=self._tick, agents={}, locations={}, edges=())

    async def _get_observations(
        self, tick: Tick, *, agent_ids: Sequence[str] | None
    ) -> Sequence[Observation]:
        return ()

    async def _apply_commands(self, tick: Tick, commands: Sequence[WorldCommand]) -> Sequence[str]:
        self._tick = tick
        return [command.correlation_id or f"{tick}:{command.agent_id}" for command in commands]

    async def _get_snapshot(self) -> WorldSnapshot:
        return WorldSnapshot(tick=self._tick, agents={}, locations={}, edges=())

    async def drain_external_events(self, tick: Tick) -> Sequence[Mapping[str, Any]]:
        return tuple(dict(row) for row in self._external_events)

    async def on_tick_end(self, tick: Tick, *, committed: Sequence[WorldCommand]) -> None:
        self._tick = tick
        self._last_tick_end = tick
