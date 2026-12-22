"""Environment adapter contract (D §4.1).

The adapter is the **only** seam between the deterministic orchestrator and any external world.
It carries no LLM, no Cypher and no validation logic. ``AbstractEnvironmentAdapter`` supplies the
shared idempotency ledger and tick-monotonicity guard; concrete adapters implement
``_initialize`` / ``_get_observations`` / ``_apply_commands`` / ``_get_snapshot``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable

__all__ = [
    "ADAPTER_PROTOCOL_VERSION",
    "AbstractEnvironmentAdapter",
    "ActionType",
    "AdapterCapabilities",
    "AdapterError",
    "AdapterNotInitialized",
    "AdapterProtocolError",
    "AdapterProtocolVersionMismatch",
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
]

ADAPTER_PROTOCOL_VERSION = "1.0"

Tick = int
AgentId = str
LocationId = str
ActionType = Literal[
    "MOVE", "SPEAK", "TRADE", "WORK", "WAIT", "OBSERVE", "ASSIGN_TASK", "COMPLETE_TASK"
]


@dataclass(frozen=True)
class Observation:
    """Pre-filtered percept for one agent at one tick."""

    tick: Tick
    agent_id: AgentId
    location_id: LocationId | None
    percepts: tuple[str, ...]
    visible_agents: tuple[AgentId, ...]
    events: tuple[str, ...] = ()
    meta: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorldCommand:
    """Engine-facing command; never LLM-authored directly."""

    tick: Tick
    agent_id: AgentId
    action_type: ActionType
    target_id: str | None = None
    payload: Mapping[str, Any] = field(default_factory=dict)
    correlation_id: str = ""
    idempotency_key: str = ""


@dataclass(frozen=True)
class WorldSnapshot:
    tick: Tick
    agents: Mapping[AgentId, Mapping[str, Any]]
    locations: Mapping[LocationId, Mapping[str, Any]]
    edges: tuple[tuple[str, str, str, Mapping[str, Any]], ...]  # (src, rel, dst, props)
    checksum: str = ""


@dataclass(frozen=True)
class AdapterCapabilities:
    supports_partial_observation: bool = True
    supports_external_events: bool = True
    supports_world_snapshot: bool = True
    supports_rollback: bool = False
    supports_async_apply: bool = False
    deterministic_ordering: bool = True
    max_agents: int | None = None
    protocol_version: str = ADAPTER_PROTOCOL_VERSION
    supports_coordinates: bool = False


class AdapterError(Exception):
    pass


class AdapterNotInitialized(AdapterError):
    pass


class AdapterProtocolError(AdapterError):
    pass


class AdapterProtocolVersionMismatch(AdapterProtocolError):
    def __init__(self, *, expected: str, actual: str) -> None:
        super().__init__(f"adapter protocol version mismatch: expected {expected}, got {actual}")
        self.expected = expected
        self.actual = actual


class AlreadyInitialized(AdapterError):
    pass


class UnknownAgentError(AdapterError):
    pass


class StaleTickError(AdapterError):
    def __init__(self, tick: Tick, last_applied: Tick) -> None:
        super().__init__(f"tick {tick} <= last_applied_tick {last_applied}")
        self.tick = tick
        self.last_applied = last_applied


class CommandRejected(AdapterError):
    pass


class CapabilityError(AdapterError):
    pass


class SnapshotUnavailable(AdapterError):
    pass


@runtime_checkable
class BaseEnvironmentAdapter(Protocol):
    """The runtime-checkable adapter contract (D §4.1.2)."""

    @property
    def capabilities(self) -> AdapterCapabilities: ...

    async def initialize_world(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot: ...

    async def get_observations(
        self, tick: Tick, *, agent_ids: Sequence[AgentId] | None = None
    ) -> Sequence[Observation]: ...

    async def apply_actions(
        self, tick: Tick, commands: Sequence[WorldCommand]
    ) -> Sequence[str]: ...

    async def get_world_snapshot(self) -> WorldSnapshot: ...

    async def on_tick_end(self, tick: Tick, *, committed: Sequence[WorldCommand]) -> None: ...

    async def drain_external_events(self, tick: Tick) -> Sequence[Mapping[str, Any]]: ...

    async def close(self) -> None: ...


class AbstractEnvironmentAdapter(ABC):
    """Shared idempotency ledger + tick monotonicity guard + default no-ops."""

    def __init__(self) -> None:
        self._last_applied_tick: Tick = -1
        self._applied_keys: dict[str, str] = {}
        self._initialized = False

    # -- abstract ---------------------------------------------------------------

    @property
    @abstractmethod
    def capabilities(self) -> AdapterCapabilities: ...

    @abstractmethod
    async def _initialize(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot: ...

    @abstractmethod
    async def _get_observations(
        self, tick: Tick, *, agent_ids: Sequence[AgentId] | None
    ) -> Sequence[Observation]: ...

    @abstractmethod
    async def _apply_commands(
        self, tick: Tick, commands: Sequence[WorldCommand]
    ) -> Sequence[str]: ...

    @abstractmethod
    async def _get_snapshot(self) -> WorldSnapshot: ...

    # -- guarded public API -----------------------------------------------------

    def _ensure_initialized(self) -> None:
        if not self._initialized:
            raise AdapterNotInitialized("initialize_world() must be called first")

    async def initialize_world(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot:
        if self._initialized:
            raise AlreadyInitialized("world already initialised")
        snapshot = await self._initialize(world, seed=seed)
        self._initialized = True
        return snapshot

    async def get_observations(
        self, tick: Tick, *, agent_ids: Sequence[AgentId] | None = None
    ) -> Sequence[Observation]:
        self._ensure_initialized()
        return await self._get_observations(tick, agent_ids=agent_ids)

    async def apply_actions(self, tick: Tick, commands: Sequence[WorldCommand]) -> Sequence[str]:
        self._ensure_initialized()
        if tick <= self._last_applied_tick:
            raise StaleTickError(tick, self._last_applied_tick)

        result: list[str | None] = []
        fresh: list[WorldCommand] = []
        for command in commands:
            if command.idempotency_key and command.idempotency_key in self._applied_keys:
                result.append(self._applied_keys[command.idempotency_key])
            else:
                result.append(None)
                fresh.append(command)

        if fresh:
            fresh_ids = await self._apply_commands(tick, fresh)
            if len(fresh_ids) != len(fresh):
                raise AdapterError("adapter returned a mismatched number of command ids")
            for command, command_id in zip(fresh, fresh_ids, strict=True):
                if command.idempotency_key:
                    self._applied_keys[command.idempotency_key] = command_id

        iterator = iter(fresh_ids if fresh else [])
        self._last_applied_tick = tick
        return [next(iterator) if cid is None else cid for cid in result]

    async def get_world_snapshot(self) -> WorldSnapshot:
        self._ensure_initialized()
        if not self.capabilities.supports_world_snapshot:
            raise SnapshotUnavailable("adapter does not support world snapshots")
        return await self._get_snapshot()

    async def on_tick_end(self, tick: Tick, *, committed: Sequence[WorldCommand]) -> None:
        return None

    async def drain_external_events(self, tick: Tick) -> Sequence[Mapping[str, Any]]:
        return ()

    async def close(self) -> None:
        return None


class NullAdapter(AbstractEnvironmentAdapter):
    """No-op world: one location, unlimited agents, no external events (D §4.1.4)."""

    capabilities = AdapterCapabilities(
        supports_world_snapshot=False, supports_external_events=False
    )

    async def _initialize(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot:
        return WorldSnapshot(tick=0, agents={}, locations={}, edges=())

    async def _get_observations(
        self, tick: Tick, *, agent_ids: Sequence[AgentId] | None
    ) -> Sequence[Observation]:
        return ()

    async def _apply_commands(self, tick: Tick, commands: Sequence[WorldCommand]) -> Sequence[str]:
        return [
            command.correlation_id or f"{tick}:{command.agent_id}:{command.action_type}"
            for command in commands
        ]

    async def _get_snapshot(self) -> WorldSnapshot:
        return WorldSnapshot(tick=self._last_applied_tick, agents={}, locations={}, edges=())
