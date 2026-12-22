"""Reference adapter demonstrating adapter-owned geometry (D60).

Geometry belongs to the host, not to the kernel: ``Location.key`` stays authoritative and
coordinates are adapter-private ephemera. This adapter maps location keys to 3D points, tracks a
per-agent position privately, and handles ``MOVE`` against its own points. Coordinates never enter
observations, snapshots, checksums or any core type.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from numbers import Real
from typing import Any

from .adapter import (
    AdapterCapabilities,
    Tick,
    WorldCommand,
    WorldSnapshot,
)
from .scripted import DEFAULT_SCRIPT, ScriptedAdapter

__all__ = ["CoordinateReferenceAdapter", "DEMO_COORDINATES"]

Point = tuple[float, float, float]

DEMO_COORDINATES: dict[str, tuple[float, float, float]] = {
    "karczma": (0.0, 0.0, 0.0),
    "rynek": (12.0, 0.0, 0.0),
}


def _strip_location_prefix(location_key: str) -> str:
    """Strip the optional ``l:`` node prefix from a location reference."""
    if location_key.startswith("l:"):
        return location_key[2:]
    return location_key


def _coerce_point(value: Any) -> Point:
    """Return a finite 3-float tuple, or raise ``ValueError`` when malformed."""
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError("coordinate must be a sequence of three finite numbers")
    if len(value) != 3:
        raise ValueError("coordinate must have exactly three components")
    parts: list[float] = []
    for component in value:
        if isinstance(component, bool) or not isinstance(component, Real):
            raise ValueError(f"invalid coordinate component: {component!r}")
        try:
            number = float(component)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"invalid coordinate component: {component!r}") from exc
        if not math.isfinite(number):
            raise ValueError("coordinate components must be finite")
        parts.append(number)
    return (parts[0], parts[1], parts[2])


def _point_or_none(value: Any) -> Point | None:
    """Return a finite 3-float tuple, or ``None`` when malformed."""
    try:
        return _coerce_point(value)
    except ValueError:
        return None


class CoordinateReferenceAdapter(ScriptedAdapter):
    """Deterministic reference world that carries adapter-private 3D geometry (D60)."""

    capabilities = AdapterCapabilities(
        supports_world_snapshot=True,
        supports_external_events=True,
        supports_coordinates=True,
        max_agents=None,
    )

    def __init__(
        self,
        *,
        script: Sequence[tuple[int, str, str, str]] = DEFAULT_SCRIPT,
        coordinates: Mapping[str, Sequence[float]] | None = None,
    ) -> None:
        super().__init__(script=script)
        source = DEMO_COORDINATES if coordinates is None else coordinates
        normalised: dict[str, Point] = {}
        for key, value in source.items():
            if not isinstance(key, str):
                raise ValueError(f"coordinate key must be a str, got {key!r}")
            try:
                normalised[key] = _coerce_point(value)
            except ValueError as exc:
                raise ValueError(f"invalid coordinate for location {key!r}: {exc}") from exc
        self._coordinates = normalised
        self._positions: dict[str, Point | None] = {}

    # -- geometry contract -----------------------------------------------------

    def location_coordinates(self, location_key: str) -> Point | None:
        """Return the mapped ``(x, y, z)`` for a location key, or ``None`` when unmapped."""
        if not isinstance(location_key, str):
            return None
        return self._coordinates.get(_strip_location_prefix(location_key))

    def location_key_for_position(self, position: Sequence[float]) -> str | None:
        """Return the location key matching an exact 3-float point, or ``None``."""
        point = _point_or_none(position)
        if point is None:
            return None
        for key in sorted(self._coordinates):
            if self._coordinates[key] == point:
                return key
        return None

    def agent_position(self, agent_id: str) -> Point | None:
        """Return the adapter-private position currently tracked for an agent, or ``None``."""
        return self._positions.get(agent_id)

    # -- adapter hooks ---------------------------------------------------------

    async def _initialize(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot:
        snapshot = await super()._initialize(world, seed=seed)
        self._positions = {
            key: self.location_coordinates(str(agent["location"]))
            for key, agent in sorted(self._agents.items())
        }
        return snapshot

    async def _apply_commands(self, tick: Tick, commands: Sequence[WorldCommand]) -> Sequence[str]:
        applied: list[str] = []
        for command in commands:
            agent = self._agents.get(command.agent_id)
            if agent is None:
                raise ValueError(f"unknown agent {command.agent_id!r}")
            if command.action_type == "MOVE":
                target_key = (
                    _strip_location_prefix(command.target_id)
                    if command.target_id is not None
                    else None
                )
                if target_key is not None and target_key in self._locations:
                    agent["location"] = target_key
                    supplied: Point | None = None
                    if "target_position" in command.payload:
                        supplied = _point_or_none(command.payload.get("target_position"))
                    self._positions[command.agent_id] = (
                        supplied if supplied is not None else self.location_coordinates(target_key)
                    )
            elif command.action_type == "TRADE" and command.target_id:
                agent["gold"] = max(0, int(agent["gold"]) - 1)
            applied.append(command.correlation_id or f"{tick}:{command.agent_id}")
        self._tick = tick
        return applied
