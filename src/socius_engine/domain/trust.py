"""Trust/affinity deterministic constants and acquaintance delta table (D91-D5).

Domain leaf: pure data and helpers, no I/O and no imports outside stdlib/typing.
"""

from __future__ import annotations

__all__ = [
    "ACQUAINTANCE_DELTAS",
    "AFFINITY_MAX",
    "AFFINITY_MIN",
    "TRUST_DEAL_FLOOR",
    "TRUST_MAX",
    "TRUST_MIN",
    "TRUST_SOCIAL_WEIGHT",
    "acquaintance_delta",
    "acquaintance_reason",
]

TRUST_DEAL_FLOOR: float = 0.0
TRUST_SOCIAL_WEIGHT: float = 0.5
TRUST_MIN: float = -1.0
TRUST_MAX: float = 1.0
AFFINITY_MIN: float = 0.0
AFFINITY_MAX: float = 1.0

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
