"""Adapter conformance runner (D54-R6, P3 slice).

Wraps the shared adapter contract-suite checks from ``tests/contract/test_adapter_contract.py``
in a runtime-callable, dependency-free runner so external adapter authors can certify an
adapter without importing pytest::

    report = await run_adapter_conformance(MyAdapter)
    report.raise_for_status()

The runner constructs the adapter once (or uses a supplied instance), validates the
``BaseEnvironmentAdapter`` protocol and capabilities handshake, then exercises the ordered
contract checks on that one instance. Every check is isolated: an exception becomes a
:class:`ConformanceFailure` on the report instead of propagating.
"""

from __future__ import annotations

import math
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import cast

from ..simulation import (
    ADAPTER_PROTOCOL_VERSION,
    AdapterCapabilities,
    AdapterError,
    AdapterNotInitialized,
    AlreadyInitialized,
    BaseEnvironmentAdapter,
    StaleTickError,
    WorldCommand,
)

__all__ = [
    "AdapterConformanceError",
    "ConformanceFailure",
    "ConformanceReport",
    "run_adapter_conformance",
]

AdapterFactory = Callable[[], BaseEnvironmentAdapter]


class AdapterConformanceError(AdapterError):
    """Raised by :meth:`ConformanceReport.raise_for_status` when checks failed."""

    def __init__(self, failures: Sequence[ConformanceFailure], *, adapter: str = "") -> None:
        self.adapter = adapter
        self.failures: tuple[ConformanceFailure, ...] = tuple(failures)
        listing = "; ".join(f"{failure.check}: {failure.message}" for failure in self.failures)
        prefix = f"adapter {adapter!r} failed" if adapter else "adapter conformance failed"
        super().__init__(f"{prefix} {len(self.failures)} check(s): {listing}")


@dataclass(frozen=True)
class ConformanceFailure:
    """One failed conformance check with a stable check name and readable message."""

    check: str
    message: str


@dataclass(frozen=True)
class ConformanceReport:
    """Outcome of :func:`run_adapter_conformance` for one adapter."""

    adapter: str
    checks: tuple[str, ...]
    failures: tuple[ConformanceFailure, ...]

    @property
    def passed(self) -> bool:
        """``True`` when no check failed."""
        return not self.failures

    @property
    def ok(self) -> bool:
        """Alias of :attr:`passed`."""
        return not self.failures

    def raise_for_status(self) -> None:
        """Raise :class:`AdapterConformanceError` listing every failure, if any."""
        if self.failures:
            raise AdapterConformanceError(self.failures, adapter=self.adapter)


class _CheckFailure(Exception):
    """Internal signal for a failed expectation inside a check."""


def _describe(exc: BaseException) -> str:
    if isinstance(exc, _CheckFailure):
        return str(exc)
    return f"{type(exc).__name__}: {exc}"


def _default_name(candidate: object) -> str:
    if isinstance(candidate, type):
        return candidate.__name__
    name = getattr(candidate, "__name__", None)
    if isinstance(name, str) and name:
        return name
    return type(candidate).__name__


def _construct(candidate: object) -> object:
    """Build the adapter once from a class/factory, or reuse a supplied instance."""
    if isinstance(candidate, type):
        return candidate()
    if isinstance(candidate, BaseEnvironmentAdapter):
        return candidate
    if callable(candidate):
        return cast(Callable[[], object], candidate)()
    raise _CheckFailure(
        f"expected BaseEnvironmentAdapter instance, class or zero-arg factory, "
        f"got {type(candidate).__name__}"
    )


async def _expect_raises(
    factory: Callable[[], Awaitable[object]],
    expected: type[Exception],
    context: str,
) -> None:
    try:
        await factory()
    except expected:
        return
    except Exception as exc:
        raise _CheckFailure(
            f"{context}: expected {expected.__name__}, got {type(exc).__name__}: {exc}"
        ) from exc
    raise _CheckFailure(f"{context}: expected {expected.__name__}, but no error was raised")


async def _check_calls_before_init(adapter: BaseEnvironmentAdapter) -> None:
    await _expect_raises(
        lambda: adapter.get_observations(0),
        AdapterNotInitialized,
        "get_observations(0) before initialize_world",
    )
    await _expect_raises(
        lambda: adapter.apply_actions(0, []),
        AdapterNotInitialized,
        "apply_actions(0, []) before initialize_world",
    )


async def _check_initialize_world(adapter: BaseEnvironmentAdapter) -> None:
    await adapter.initialize_world({}, seed=42)


async def _check_double_initialize(adapter: BaseEnvironmentAdapter) -> None:
    await _expect_raises(
        lambda: adapter.initialize_world({}, seed=42),
        AlreadyInitialized,
        "second initialize_world({}, seed=42)",
    )


async def _check_stale_tick(adapter: BaseEnvironmentAdapter) -> None:
    await adapter.apply_actions(0, [])
    await _expect_raises(
        lambda: adapter.apply_actions(0, []),
        StaleTickError,
        "apply_actions(0, []) after tick 0 was applied",
    )
    await _expect_raises(
        lambda: adapter.apply_actions(-1, []),
        StaleTickError,
        "apply_actions(-1, []) after tick 0 was applied",
    )


async def _check_ordered_ids(adapter: BaseEnvironmentAdapter) -> None:
    commands = [
        WorldCommand(tick=1, agent_id="kael", action_type="WAIT", correlation_id="c0"),
        WorldCommand(tick=1, agent_id="barris", action_type="WAIT", correlation_id="c1"),
    ]
    ids = await adapter.apply_actions(1, commands)
    if list(ids) != ["c0", "c1"]:
        raise _CheckFailure(f"expected ids in order ['c0', 'c1'], got {list(ids)!r}")


async def _check_idempotent_replay(adapter: BaseEnvironmentAdapter) -> None:
    original = WorldCommand(
        tick=2,
        agent_id="kael",
        action_type="WAIT",
        correlation_id="c-idem",
        idempotency_key="k-idem",
    )
    first = await adapter.apply_actions(2, [original])
    if list(first) != ["c-idem"]:
        raise _CheckFailure(f"expected original id ['c-idem'], got {list(first)!r}")
    replay = WorldCommand(
        tick=3,
        agent_id="kael",
        action_type="WAIT",
        correlation_id="c-replay",
        idempotency_key="k-idem",
    )
    fresh = WorldCommand(
        tick=3,
        agent_id="barris",
        action_type="WAIT",
        correlation_id="c-fresh",
        idempotency_key="k-fresh",
    )
    replayed = await adapter.apply_actions(3, [replay, fresh])
    if list(replayed) != ["c-idem", "c-fresh"]:
        raise _CheckFailure(f"expected replayed ids ['c-idem', 'c-fresh'], got {list(replayed)!r}")


def _coerce_point(value: object) -> tuple[float, float, float]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise _CheckFailure(f"coordinate must be a 3-number tuple, got {value!r}")
    if len(value) != 3:
        raise _CheckFailure(f"coordinate must have exactly three components, got {value!r}")
    parts: list[float] = []
    for component in value:
        if isinstance(component, bool) or not isinstance(component, (int, float)):
            raise _CheckFailure(f"coordinate component must be a number, got {component!r}")
        number = float(component)
        if not math.isfinite(number):
            raise _CheckFailure(f"coordinate component must be finite, got {component!r}")
        parts.append(number)
    return (parts[0], parts[1], parts[2])


async def _check_coordinates(
    adapter: BaseEnvironmentAdapter,
    capabilities: AdapterCapabilities,
) -> None:
    """D60: default-off capability; a True adapter must expose its coordinate mapping contract."""
    if not capabilities.supports_coordinates:
        return
    location_coordinates = getattr(adapter, "location_coordinates", None)
    location_key_for_position = getattr(adapter, "location_key_for_position", None)
    missing = [
        name
        for name, method in (
            ("location_coordinates(location_key)", location_coordinates),
            ("location_key_for_position(position)", location_key_for_position),
        )
        if not callable(method)
    ]
    if missing:
        raise _CheckFailure("supports_coordinates=True requires callable " + " and ".join(missing))
    assert callable(location_coordinates) and callable(location_key_for_position)
    unknown = location_coordinates("__d60_unmapped_location__")
    if unknown is not None:
        raise _CheckFailure(f"location_coordinates(unknown key) must return None, got {unknown!r}")
    if not capabilities.supports_world_snapshot:
        return
    snapshot = await adapter.get_world_snapshot()
    for key in sorted(snapshot.locations):
        raw = location_coordinates(key)
        if raw is None:
            raise _CheckFailure(f"location {key!r} has no adapter coordinate mapping")
        point = _coerce_point(raw)
        reverse = location_key_for_position(point)
        if reverse != key:
            raise _CheckFailure(
                f"location_key_for_position({point!r}) returned {reverse!r}, expected {key!r}"
            )


async def _run_check(
    checks: list[str],
    failures: list[ConformanceFailure],
    check: str,
    action: Callable[[], Awaitable[None]],
) -> bool:
    checks.append(check)
    try:
        await action()
    except Exception as exc:
        failures.append(ConformanceFailure(check=check, message=_describe(exc)))
        return False
    return True


async def run_adapter_conformance(
    adapter_or_factory: BaseEnvironmentAdapter | AdapterFactory | type[BaseEnvironmentAdapter],
    *,
    name: str | None = None,
) -> ConformanceReport:
    """Run the adapter contract suite against one adapter; never raises on check failure.

    Accepts an adapter instance, a zero-argument factory, or an adapter class. The adapter is
    constructed once and all checks run sequentially on that single instance.
    """
    checks: list[str] = []
    failures: list[ConformanceFailure] = []
    label = name or _default_name(adapter_or_factory)

    checks.append("construction")
    try:
        constructed = _construct(adapter_or_factory)
    except Exception as exc:
        failures.append(ConformanceFailure(check="construction", message=_describe(exc)))
        return ConformanceReport(adapter=label, checks=tuple(checks), failures=tuple(failures))

    adapter_name = name or type(constructed).__name__

    checks.append("protocol")
    if not isinstance(constructed, BaseEnvironmentAdapter):
        failures.append(
            ConformanceFailure(
                check="protocol",
                message=(
                    "object does not satisfy BaseEnvironmentAdapter: "
                    f"got {type(constructed).__name__}"
                ),
            )
        )
        return ConformanceReport(
            adapter=adapter_name, checks=tuple(checks), failures=tuple(failures)
        )
    adapter: BaseEnvironmentAdapter = constructed

    checks.append("capabilities")
    capabilities: AdapterCapabilities
    try:
        capabilities = adapter.capabilities
        if not isinstance(capabilities, AdapterCapabilities):
            raise _CheckFailure(
                f"capabilities must be AdapterCapabilities, got {type(capabilities).__name__}"
            )
        if capabilities.protocol_version != ADAPTER_PROTOCOL_VERSION:
            raise _CheckFailure(
                "protocol_version mismatch: expected "
                f"{ADAPTER_PROTOCOL_VERSION!r}, got {capabilities.protocol_version!r}"
            )
    except Exception as exc:
        failures.append(ConformanceFailure(check="capabilities", message=_describe(exc)))
        return ConformanceReport(
            adapter=adapter_name, checks=tuple(checks), failures=tuple(failures)
        )

    await _run_check(
        checks,
        failures,
        "calls_before_init",
        lambda: _check_calls_before_init(adapter),
    )
    if await _run_check(
        checks,
        failures,
        "initialize_world",
        lambda: _check_initialize_world(adapter),
    ):
        await _run_check(
            checks,
            failures,
            "double_initialize",
            lambda: _check_double_initialize(adapter),
        )
        if await _run_check(
            checks,
            failures,
            "stale_tick",
            lambda: _check_stale_tick(adapter),
        ):
            await _run_check(
                checks,
                failures,
                "ordered_ids",
                lambda: _check_ordered_ids(adapter),
            )
            await _run_check(
                checks,
                failures,
                "idempotent_replay",
                lambda: _check_idempotent_replay(adapter),
            )

    await _run_check(
        checks,
        failures,
        "coordinates",
        lambda: _check_coordinates(adapter, capabilities),
    )

    return ConformanceReport(adapter=adapter_name, checks=tuple(checks), failures=tuple(failures))
