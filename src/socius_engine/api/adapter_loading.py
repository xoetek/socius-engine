"""Environment adapter registry, loading and protocol handshake.

Adapters can be supplied in four ways, resolved in this order by :func:`load_adapter`:

1. a non-string object — an adapter instance, adapter class or zero-argument factory;
2. an explicit ``module:Class`` path (also dotted attributes, e.g. ``pkg.mod:Outer.Inner``);
3. a name registered in-process with :func:`register_adapter`;
4. an entry point named ``<name>`` in the ``socius_engine.adapters`` group;
5. the built-ins ``scripted`` (:class:`ScriptedAdapter`) and ``null`` (:class:`NullAdapter`).

An unknown, unimportable, unconstructible or protocol-incompatible adapter is always a typed
error (:class:`AdapterLoadError` or :class:`AdapterProtocolVersionMismatch`); there is never a
silent fallback. ``None`` and the empty string resolve to the ``scripted`` built-in.

Every loaded adapter is validated by :func:`validate_adapter`: it must satisfy the runtime-checkable
:class:`BaseEnvironmentAdapter` protocol, expose an :class:`AdapterCapabilities` instance and
declare ``capabilities.protocol_version == ADAPTER_PROTOCOL_VERSION``.
"""

from __future__ import annotations

import importlib
import importlib.metadata
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import cast

from ..simulation import (
    ADAPTER_PROTOCOL_VERSION,
    AdapterCapabilities,
    AdapterError,
    AdapterProtocolVersionMismatch,
    BaseEnvironmentAdapter,
    NullAdapter,
    ScriptedAdapter,
)

__all__ = [
    "ENTRY_POINT_GROUP",
    "AdapterInfo",
    "AdapterLoadError",
    "available_adapters",
    "inspect_adapter",
    "load_adapter",
    "register_adapter",
    "unregister_adapter",
    "validate_adapter",
]

ENTRY_POINT_GROUP = "socius_engine.adapters"

_BUILTINS: dict[str, type[object]] = {
    "scripted": ScriptedAdapter,
    "null": NullAdapter,
}

_REGISTRY: dict[str, object] = {}


class AdapterLoadError(AdapterError):
    """An adapter spec is unknown, broken or does not satisfy the adapter contract."""


@dataclass(frozen=True)
class AdapterInfo:
    """Resolved adapter metadata returned by :func:`inspect_adapter`.

    ``name`` is the canonical identifier used for built-ins, registry names and entry points, the
    attribute path for an explicit ``module:Class`` path, or the class name for a direct object.
    ``source`` records provenance: ``"builtin"``, ``"registered"``, ``"entry_point:<value>"``,
    the explicit ``module:Class`` spec, or ``"<module>:<qualname>"`` for a direct object.
    """

    name: str
    source: str
    protocol_version: str
    capabilities: AdapterCapabilities


def register_adapter(name: str, factory: object) -> None:
    """Register an adapter factory/class/instance under ``name`` in-process.

    ``factory`` may be a class, a zero-argument callable or an already-built adapter instance.
    A later registration with the same name replaces the earlier one.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("adapter name must be a non-empty string")
    _REGISTRY[name] = factory


def unregister_adapter(name: str) -> bool:
    """Remove a previously registered adapter name; return whether it existed."""
    return _REGISTRY.pop(name, None) is not None


def _registered_adapter_names() -> tuple[str, ...]:
    """Internal: enumerate names currently present in the in-process registry."""
    return tuple(sorted(_REGISTRY))


def _entry_points_for_group() -> tuple[importlib.metadata.EntryPoint, ...]:
    """Entry points in ``ENTRY_POINT_GROUP``; discovery failures are never fatal here."""
    raw: object
    try:
        raw = importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)
    except TypeError:
        try:
            raw = importlib.metadata.entry_points()
        except Exception:
            return ()
    except Exception:
        return ()
    return _coerce_entry_points(raw)


def _coerce_entry_points(raw: object) -> tuple[importlib.metadata.EntryPoint, ...]:
    select = getattr(raw, "select", None)
    if callable(select):
        selector = cast(Callable[..., object], select)
        try:
            selected = selector(group=ENTRY_POINT_GROUP)
            return tuple(cast(Iterable[importlib.metadata.EntryPoint], selected))
        except Exception:
            pass
    if isinstance(raw, Mapping):
        candidate = raw.get(ENTRY_POINT_GROUP, ())
        try:
            return tuple(cast(Iterable[importlib.metadata.EntryPoint], candidate))
        except Exception:
            return ()
    try:
        items = tuple(cast(Iterable[importlib.metadata.EntryPoint], raw))
    except Exception:
        return ()
    filtered: list[importlib.metadata.EntryPoint] = []
    for entry_point in items:
        try:
            group = getattr(entry_point, "group", None)
        except Exception:
            continue
        if isinstance(group, str) and group and group != ENTRY_POINT_GROUP:
            continue
        filtered.append(entry_point)
    return tuple(filtered)


def _safe_entry_point_name(entry_point: object) -> str:
    try:
        name = getattr(entry_point, "name", "")
    except Exception:
        return ""
    return name if isinstance(name, str) else ""


def available_adapters() -> tuple[str, ...]:
    """Return the sorted union of registry, entry-point and built-in adapter names."""
    names: set[str] = set(_REGISTRY) | set(_BUILTINS)
    for entry_point in _entry_points_for_group():
        name = _safe_entry_point_name(entry_point)
        if name:
            names.add(name)
    return tuple(sorted(names))


def _read_capabilities(adapter: BaseEnvironmentAdapter, *, name: str) -> AdapterCapabilities:
    try:
        capabilities = adapter.capabilities
    except Exception as exc:
        raise AdapterLoadError(f"adapter {name!r} failed to expose capabilities: {exc}") from exc
    if not isinstance(capabilities, AdapterCapabilities):
        raise AdapterLoadError(
            f"adapter {name!r} returned invalid capabilities of type "
            f"{type(capabilities).__name__!r}; expected AdapterCapabilities"
        )
    return capabilities


def validate_adapter(adapter: object, *, name: str = "<adapter>") -> BaseEnvironmentAdapter:
    """Validate an adapter's protocol surface and capabilities handshake.

    Raises :class:`AdapterLoadError` when ``adapter`` is not an object satisfying the
    runtime-checkable :class:`BaseEnvironmentAdapter` protocol or does not expose an
    :class:`AdapterCapabilities` instance, and :class:`AdapterProtocolVersionMismatch` when the
    adapter declares a protocol version other than :data:`ADAPTER_PROTOCOL_VERSION`.
    """
    if isinstance(adapter, type):
        raise AdapterLoadError(
            f"adapter {name!r} is a class, not an instance; pass an instance or a factory"
        )
    if not isinstance(adapter, BaseEnvironmentAdapter):
        raise AdapterLoadError(
            f"adapter {name!r} does not satisfy the BaseEnvironmentAdapter protocol"
        )
    capabilities = _read_capabilities(adapter, name=name)
    if capabilities.protocol_version != ADAPTER_PROTOCOL_VERSION:
        raise AdapterProtocolVersionMismatch(
            expected=ADAPTER_PROTOCOL_VERSION,
            actual=capabilities.protocol_version,
        )
    return adapter


def _instantiate(candidate: object, *, name: str) -> object:
    if isinstance(candidate, type):
        try:
            return candidate()
        except Exception as exc:
            raise AdapterLoadError(f"failed to construct adapter {name!r}: {exc}") from exc
    if isinstance(candidate, BaseEnvironmentAdapter):
        return candidate
    if callable(candidate):
        factory = cast(Callable[[], object], candidate)
        try:
            return factory()
        except Exception as exc:
            raise AdapterLoadError(f"failed to construct adapter {name!r}: {exc}") from exc
    return candidate


def _identify_instance(adapter: BaseEnvironmentAdapter) -> tuple[str, str]:
    if type(adapter) is ScriptedAdapter:
        return "scripted", "builtin"
    if type(adapter) is NullAdapter:
        return "null", "builtin"
    for registered_name, factory in sorted(_REGISTRY.items()):
        if factory is adapter:
            return registered_name, "registered"
        if isinstance(factory, type) and isinstance(adapter, factory):
            return registered_name, "registered"
    cls = type(adapter)
    return cls.__name__, f"{cls.__module__}:{cls.__qualname__}"


def _info_for_instance(adapter: BaseEnvironmentAdapter, *, name: str | None = None) -> AdapterInfo:
    identified_name, source = _identify_instance(adapter)
    resolved_name = name or identified_name
    capabilities = _read_capabilities(adapter, name=resolved_name)
    return AdapterInfo(
        name=resolved_name,
        source=source,
        protocol_version=capabilities.protocol_version,
        capabilities=capabilities,
    )


def _object_name(candidate: object) -> str:
    if isinstance(candidate, type):
        class_name = getattr(candidate, "__name__", "")
        if isinstance(class_name, str) and class_name:
            return class_name
        return "adapter"
    return type(candidate).__name__


def _find_entry_point(name: str) -> importlib.metadata.EntryPoint | None:
    for entry_point in _entry_points_for_group():
        if _safe_entry_point_name(entry_point) == name:
            return entry_point
    return None


def _load_explicit_path(spec: str) -> tuple[BaseEnvironmentAdapter, AdapterInfo]:
    module_name, separator, attribute_path = spec.partition(":")
    module_name = module_name.strip()
    attribute_path = attribute_path.strip()
    if not separator or not module_name or not attribute_path:
        raise AdapterLoadError(
            f"invalid adapter path {spec!r}: expected 'module:Class' with non-empty module "
            "and attribute"
        )
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:
        raise AdapterLoadError(
            f"failed to import adapter module {module_name!r} for {spec!r}: {exc}"
        ) from exc
    target: object = module
    for attribute in attribute_path.split("."):
        if not attribute:
            raise AdapterLoadError(f"invalid adapter path {spec!r}: empty attribute segment")
        try:
            target = getattr(target, attribute)
        except AttributeError as exc:
            raise AdapterLoadError(f"adapter path {spec!r} has no attribute {attribute!r}") from exc
        except Exception as exc:
            raise AdapterLoadError(
                f"failed to read adapter path {spec!r} at {attribute!r}: {exc}"
            ) from exc
    instance = _instantiate(target, name=spec)
    adapter = validate_adapter(instance, name=spec)
    capabilities = _read_capabilities(adapter, name=spec)
    return adapter, AdapterInfo(
        name=attribute_path,
        source=spec,
        protocol_version=capabilities.protocol_version,
        capabilities=capabilities,
    )


def _load_adapter_with_info(
    spec: str | BaseEnvironmentAdapter | type | object | None = None,
) -> tuple[BaseEnvironmentAdapter, AdapterInfo]:
    """Resolve ``spec`` to ``(adapter, info)`` using the documented resolution order."""
    if spec is None or (isinstance(spec, str) and not spec.strip()):
        spec = "scripted"

    if not isinstance(spec, str):
        display_name = _object_name(spec)
        instance = _instantiate(spec, name=display_name)
        adapter = validate_adapter(instance, name=display_name)
        return adapter, _info_for_instance(adapter)

    if ":" in spec:
        return _load_explicit_path(spec)

    if spec in _REGISTRY:
        instance = _instantiate(_REGISTRY[spec], name=spec)
        adapter = validate_adapter(instance, name=spec)
        capabilities = _read_capabilities(adapter, name=spec)
        return adapter, AdapterInfo(
            name=spec,
            source="registered",
            protocol_version=capabilities.protocol_version,
            capabilities=capabilities,
        )

    entry_point = _find_entry_point(spec)
    if entry_point is not None:
        try:
            loaded: object = cast(object, entry_point.load())
        except Exception as exc:
            raise AdapterLoadError(
                f"failed to load adapter entry point {spec!r} in group {ENTRY_POINT_GROUP!r}: {exc}"
            ) from exc
        instance = _instantiate(loaded, name=spec)
        adapter = validate_adapter(instance, name=spec)
        capabilities = _read_capabilities(adapter, name=spec)
        value = getattr(entry_point, "value", "")
        source = (
            f"entry_point:{value}"
            if isinstance(value, str) and value
            else f"entry_point:{ENTRY_POINT_GROUP}"
        )
        return adapter, AdapterInfo(
            name=spec,
            source=source,
            protocol_version=capabilities.protocol_version,
            capabilities=capabilities,
        )

    builtin = _BUILTINS.get(spec)
    if builtin is not None:
        instance = _instantiate(builtin, name=spec)
        adapter = validate_adapter(instance, name=spec)
        capabilities = _read_capabilities(adapter, name=spec)
        return adapter, AdapterInfo(
            name=spec,
            source="builtin",
            protocol_version=capabilities.protocol_version,
            capabilities=capabilities,
        )

    available = ", ".join(available_adapters())
    raise AdapterLoadError(
        f"unknown adapter {spec!r}; accepted forms: a built-in name, a registered adapter name, "
        f"an entry point in group {ENTRY_POINT_GROUP!r}, or a 'module:Class' path; "
        f"available names: {available}"
    )


def load_adapter(
    spec: str | BaseEnvironmentAdapter | type | object | None = None,
) -> BaseEnvironmentAdapter:
    """Resolve and validate an environment adapter.

    Resolution order:

    1. a non-string object (adapter instance, adapter class or zero-argument factory) is
       instantiated when needed and validated;
    2. a string containing ``:`` is an explicit ``module:Class`` path (split on the first ``:``;
       both parts must be non-empty and the attribute may be dotted). Import, attribute lookup,
       constructor and handshake errors raise :class:`AdapterLoadError` /
       :class:`AdapterProtocolVersionMismatch`; there is no silent fallback;
    3. a name registered in-process with :func:`register_adapter`;
    4. an entry point with that exact name in :data:`ENTRY_POINT_GROUP`;
    5. the built-ins ``scripted`` and ``null``;
    6. anything else raises :class:`AdapterLoadError` listing the accepted forms and available
       names.

    ``None`` and the empty string select the ``scripted`` built-in.
    """
    adapter, _ = _load_adapter_with_info(spec)
    return adapter


def inspect_adapter(
    adapter_or_spec: str | BaseEnvironmentAdapter | object,
) -> AdapterInfo:
    """Return :class:`AdapterInfo` for a spec or an already-built adapter instance.

    Specs are resolved through :func:`load_adapter` (so errors propagate); an adapter instance is
    inspected directly without re-instantiating it.
    """
    if not isinstance(adapter_or_spec, type) and isinstance(
        adapter_or_spec, BaseEnvironmentAdapter
    ):
        return _info_for_instance(adapter_or_spec)
    _, info = _load_adapter_with_info(adapter_or_spec)
    return info
