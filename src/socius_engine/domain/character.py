"""Deterministic character dynamics: one tick of mood/energy (D39-T2, C2).

A pure, zero-I/O function of ``(mood, energy, was_active, spoke_target_of_agent,
completed_task_by_agent)``. No RNG, no wall clock, no I/O; repeated calls with the same inputs
produce identical outputs. Every returned value is rounded to 4 decimals (IEEE-754 doubles) and
``-0.0`` is normalised to ``0.0``.
"""

from __future__ import annotations

__all__ = ["character_tick"]

_ACTIVE_ENERGY_DECAY = 0.02
_RESTING_ENERGY_GAIN = 0.04
_MOOD_DRIFT = 0.05  # fraction of mood that decays toward 0 each tick
_EVENT_MOOD_BONUS = 0.15
_MOOD_MIN = -1.0
_MOOD_MAX = 1.0
_ENERGY_MIN = 0.0
_ENERGY_MAX = 1.0
_ROUND_DIGITS = 4


def _round4(value: float) -> float:
    """Round to 4 decimals and normalise ``-0.0`` to ``0.0``."""
    rounded = round(value, _ROUND_DIGITS)
    return 0.0 if rounded == 0.0 else rounded


def character_tick(
    mood: float,
    energy: float,
    *,
    was_active: bool,
    spoke_target_of_agent: bool,
    completed_task_by_agent: bool,
) -> tuple[float, float, float]:
    """Return ``(mood_prime, energy_prime, mood_delta)`` for one tick (C2).

    - energy: an active (turned) agent decays by 0.02 (floored at 0.0); an
      asleep/deferred agent recovers by 0.04 (capped at 1.0).
    - mood: drifts 5 % toward 0, gains 0.15 when the agent was the named target of a
      committed ``SPEAK_TO`` and 0.15 when it committed a ``COMPLETE_TASK``, then is
      clamped to ``[-1.0, 1.0]``.
    - ``mood_delta = mood_prime - mood`` (computed before rounding, then rounded).
    """
    if was_active:
        energy_prime = max(_ENERGY_MIN, energy - _ACTIVE_ENERGY_DECAY)
    else:
        energy_prime = min(_ENERGY_MAX, energy + _RESTING_ENERGY_GAIN)

    raw_mood = mood - _MOOD_DRIFT * mood
    if spoke_target_of_agent:
        raw_mood += _EVENT_MOOD_BONUS
    if completed_task_by_agent:
        raw_mood += _EVENT_MOOD_BONUS
    mood_prime = min(_MOOD_MAX, max(_MOOD_MIN, raw_mood))
    mood_delta = mood_prime - mood

    return (_round4(mood_prime), _round4(energy_prime), _round4(mood_delta))
