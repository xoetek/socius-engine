"""Trust/affinity deterministic constants and acquaintance delta table (D91-D5).

Domain leaf: pure data and helpers, no I/O and no imports outside stdlib/typing.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

__all__ = [
    "ACQUAINTANCE_DELTAS",
    "AFFINITY_MAX",
    "AFFINITY_MIN",
    "COURTSHIP_WINDOW_TICKS",
    "PARTNER_MIN_AFFINITY",
    "PARTNER_MIN_TRUST",
    "TRUST_DEAL_FLOOR",
    "TRUST_MAX",
    "TRUST_MIN",
    "TRUST_SOCIAL_WEIGHT",
    "acquaintance_delta",
    "acquaintance_reason",
    "open_courtship_proposal",
]

TRUST_DEAL_FLOOR: float = 0.0
TRUST_SOCIAL_WEIGHT: float = 0.5
TRUST_MIN: float = -1.0
TRUST_MAX: float = 1.0
AFFINITY_MIN: float = 0.0
AFFINITY_MAX: float = 1.0
# D99: partnership thresholds and the pending-proposal window (ticks).
PARTNER_MIN_AFFINITY: float = 0.6
PARTNER_MIN_TRUST: float = 0.1
COURTSHIP_WINDOW_TICKS: int = 20

ACQUAINTANCE_DELTAS: dict[tuple[str, str], tuple[float, float]] = {
    ("SPEAK_TO", "neutral"): (0.05, 0.05),
    ("SPEAK_TO", "warm"): (0.10, 0.10),
    ("SPEAK_TO", "cold"): (-0.05, -0.05),
    ("SPEAK_TO", "hostile"): (-0.15, -0.15),
    ("SPEAK_TO", "pleading"): (0.02, 0.05),
    ("PAY_GOLD", ""): (0.10, 0.05),
}

_NEUTRAL_DELTA: tuple[float, float] = ACQUAINTANCE_DELTAS[("SPEAK_TO", "neutral")]


def acquaintance_delta(kind: str, tone: str | None = None) -> tuple[float, float]:
    """Deterministic (trust_delta, affinity_delta) for an action kind + tone pair."""
    if kind == "PAY_GOLD":
        return ACQUAINTANCE_DELTAS[("PAY_GOLD", "")]
    resolved = tone or "neutral"
    return ACQUAINTANCE_DELTAS.get((kind, resolved), _NEUTRAL_DELTA)


def acquaintance_reason(kind: str, tone: str | None = None) -> str:
    """Short deterministic ``last_reason`` recorded on the actor→target KNOWS edge."""
    if kind == "PAY_GOLD":
        return "pay_gold"
    return f"speak:{tone or 'neutral'}"


def _strip_agent_handle(value: object) -> str:
    raw = str(value or "").strip()
    return raw[2:] if raw.startswith("a:") else raw


def _row_actor(row: Mapping[str, Any]) -> str:
    raw = row.get("actor_key")
    if raw is None:
        raw = row.get("actor")
    return _strip_agent_handle(raw)


def _row_targets(row: Mapping[str, Any]) -> tuple[str, ...]:
    raw_items: list[Any] = []
    raw_text = row.get("target_key")
    if raw_text is None:
        raw_text = row.get("target")
    if isinstance(raw_text, str):
        raw_items.extend(raw_text.split(","))
    elif raw_text is not None:
        raw_items.append(raw_text)
    sequence = row.get("targets")
    if isinstance(sequence, (list, tuple, set, frozenset)):
        raw_items.extend(sequence)
    targets: list[str] = []
    for item in raw_items:
        key = _strip_agent_handle(item)
        if key and key != "?" and key not in targets:
            targets.append(key)
    return tuple(targets)


def _row_tick(row: Mapping[str, Any]) -> int:
    raw = row.get("tick")
    if isinstance(raw, bool):
        return 0
    try:
        return int(raw or 0)
    except (TypeError, ValueError):
        return 0


def _pair_closure_exists(
    rows: Iterable[Mapping[str, Any]],
    *,
    pair: tuple[str, str],
    proposal_tick: int,
    proposal_key: str,
) -> bool:
    first, second = pair
    for row in rows:
        kind = str(row.get("kind") or "").casefold()
        if kind not in {"partnership", "courtship_declined"}:
            continue
        if _row_tick(row) < proposal_tick:
            continue
        if str(row.get("key") or "") == proposal_key:
            continue
        actor = _row_actor(row)
        targets = _row_targets(row)
        if (actor == first and second in targets) or (actor == second and first in targets):
            return True
    return False


def open_courtship_proposal(
    events: Iterable[Mapping[str, Any]],
    *,
    actor_key: str,
    target_key: str,
    tick: int,
    window: int = COURTSHIP_WINDOW_TICKS,
) -> Mapping[str, Any] | None:
    """Return the latest open ``courtship`` proposal row addressed to ``actor_key`` (D99-D3).

    The proposal is from ``target_key`` (the accepter's target) to ``actor_key`` (the accepter),
    inside the ``[tick - window, tick]`` window, and has no later ``partnership`` or
    ``courtship_declined`` event between the same pair (either direction) at or after the
    proposal tick. Pure stdlib-only helper over context-builder-shaped event mappings.
    """
    rows = tuple(events)
    proposals: list[tuple[int, str, Mapping[str, Any]]] = []
    pair = (actor_key, target_key)
    for row in rows:
        if str(row.get("kind") or "").casefold() != "courtship":
            continue
        if _row_actor(row) != target_key:
            continue
        if actor_key not in _row_targets(row):
            continue
        row_tick = _row_tick(row)
        if row_tick < tick - window or row_tick > tick:
            continue
        row_key = str(row.get("key") or "")
        if _pair_closure_exists(
            rows,
            pair=pair,
            proposal_tick=row_tick,
            proposal_key=row_key,
        ):
            continue
        proposals.append((row_tick, row_key, row))
    if not proposals:
        return None
    proposals.sort(key=lambda item: (item[0], item[1]))
    return proposals[-1][2]
