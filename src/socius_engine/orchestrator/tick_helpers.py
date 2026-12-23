"""Pure module-level helpers for the tick engine (ingress, ambient beats, failures)."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from ..domain import (
    MAX_EXCERPT_CHARS,
    AdapterCallPhase,
    AdapterFailure,
    AmbientBeat,
    WorldFixture,
    payload_digest,
    redact,
)
from .tick_constants import EXTERNAL_EVENT_EPOCH

__all__ = [
    "_adapter_failure",
    "_coerce_ambient_beat_list",
    "_default_ambient_beats",
    "_external_payload",
    "_fixture_ambient_beats",
    "_normalise_target_ids",
    "_tick_occurred_at",
    "_timeout_failure",
]


def _tick_occurred_at(tick_id: int) -> datetime:
    """D54-R1: deterministic ingress timestamp derived from the tick (no wall clock)."""
    return EXTERNAL_EVENT_EPOCH + timedelta(seconds=tick_id)


def _external_payload(summary: str) -> tuple[dict[str, Any], str | None, int, bool]:
    """D54-R1: bounded, redacted summary payload with the raw digest, size and truncation flag."""
    if not summary:
        return {"summary": ""}, None, 0, False
    digest, size = payload_digest(summary)
    excerpt = redact(summary[:MAX_EXCERPT_CHARS])
    return {"summary": excerpt}, digest, size, len(summary) > MAX_EXCERPT_CHARS


def _adapter_failure(phase: AdapterCallPhase, exc: BaseException) -> AdapterFailure:
    """D54-R3: a typed, bounded record for a non-timeout adapter call failure."""
    error_type = type(exc).__name__ or "Exception"
    reason = redact(str(exc))[:400] or error_type
    return AdapterFailure(
        phase=phase,
        error_type=error_type[:120],
        reason=reason,
        timeout=False,
    )


def _timeout_failure(phase: AdapterCallPhase) -> AdapterFailure:
    """D54-R4: a typed timeout record for an adapter call that exhausted the tick budget."""
    return AdapterFailure(phase=phase, error_type="TimeoutError", reason="timeout", timeout=True)


def _coerce_ambient_beat_list(raw: object | None) -> tuple[AmbientBeat, ...]:
    """Normalise an explicit ambient beat sequence (models or fixture-shaped mappings)."""
    if raw is None:
        return ()
    if isinstance(raw, (str, bytes, bytearray, Mapping)) or not isinstance(raw, Iterable):
        return ()
    beats: list[AmbientBeat] = []
    for item in raw:
        try:
            if isinstance(item, AmbientBeat):
                beats.append(item)
            elif isinstance(item, Mapping):
                beats.append(AmbientBeat.model_validate(dict(item)))
            else:
                beats.append(AmbientBeat.model_validate(item))
        except Exception:
            continue
    return tuple(beats)


def _fixture_ambient_beats(source: object | None) -> tuple[AmbientBeat, ...] | None:
    """Read ``ambient_beats`` from an explicit fixture/refs object.

    ``None`` means no explicit fixture was supplied (caller may use the tracked demo fallback);
    an explicit fixture without the field means an empty beat list, never demo leakage.
    """
    if source is None:
        return None
    if isinstance(source, Mapping):
        if "ambient_beats" not in source:
            return ()
        return _coerce_ambient_beat_list(source.get("ambient_beats"))
    try:
        raw = source.ambient_beats  # type: ignore[attr-defined]
    except AttributeError:
        return ()
    return _coerce_ambient_beat_list(raw)


def _default_ambient_beats(
    agents: Sequence[str] = (), *, fixture_path: Path | None = None
) -> tuple[AmbientBeat, ...]:
    """Tracked demo-world beats for production callers that do not pass a fixture object.

    The CLI and the benchmark harness construct ``TickEngine`` without passing a fixture; reading
    the tracked demo fixture keeps ambient beats fixture-driven there too. The fallback applies
    only to the demo roster, so a generated/custom world never receives demo-location beats. A
    missing or invalid fixture is a clean empty list (no wall clock, no RNG).
    """
    try:
        if fixture_path is None:
            return ()
        fixture = WorldFixture.model_validate(json.loads(fixture_path.read_text(encoding="utf-8")))
    except Exception:
        return ()
    if set(agents) != {agent.key for agent in fixture.agents}:
        return ()
    return tuple(fixture.ambient_beats)


def _normalise_target_ids(value: Any) -> tuple[str, ...]:
    """Accept a string or a sequence of ids; drop empty entries (D36-T6)."""
    if value is None:
        return ()
    candidates: list[Any]
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, Iterable) and not isinstance(value, (bytes, bytearray, Mapping)):
        candidates = list(value)
    else:
        candidates = [value]
    out: list[str] = []
    for candidate in candidates:
        if candidate is None:
            continue
        text = str(candidate).strip()
        if text:
            out.append(text)
    return tuple(out)
