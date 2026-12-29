"""Deterministic character dynamics: one tick of mood/energy (D39-T2, C2) and needs (D45-T1).

Pure, zero-I/O functions: ``character_tick`` handles mood/energy (D39) and
``character_needs_tick`` (added beside it for D45) extends the same tick with the ``social``
and ``purpose`` needs. No RNG, no wall clock, no I/O; repeated calls with the same inputs
produce identical outputs. Every returned value is rounded to 4 decimals (IEEE-754 doubles) and
``-0.0`` is normalised to ``0.0``.
"""

from __future__ import annotations

__all__ = ["character_tick", "character_needs_tick"]

_ACTIVE_ENERGY_DECAY = 0.02
_RESTING_ENERGY_GAIN = 0.04
# D97-D6: pure circadian energy rule (night ticks) — sharper decay while active, double recovery
# while resting. The default ``is_night=False`` keeps every pre-D97 number identical.
_NIGHT_ACTIVE_ENERGY_DECAY = 0.03
_NIGHT_RESTING_ENERGY_GAIN = 0.06
_MOOD_DRIFT = 0.05  # fraction of mood that decays toward 0 each tick
_EVENT_MOOD_BONUS = 0.15
_MOOD_MIN = -1.0
_MOOD_MAX = 1.0
_ENERGY_MIN = 0.0
_ENERGY_MAX = 1.0
_NEED_MIN = 0.0
_NEED_MAX = 1.0
_SOCIAL_DECAY = 0.03
_SOCIAL_SPEAK_BONUS = 0.20
_PURPOSE_DECAY = 0.02
_PURPOSE_COMPLETE_BONUS = 0.30
_PURPOSE_BEGIN_BONUS = 0.15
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
    is_night: bool = False,
) -> tuple[float, float, float]:
    """Return ``(mood_prime, energy_prime, mood_delta)`` for one tick (C2, D97-D6).

    - energy: an active (turned) agent decays by 0.02 (0.03 on a night tick) floored at 0.0;
      an asleep/deferred agent recovers by 0.04 (0.06 on a night tick) capped at 1.0. The
      circadian rule is pure: ``is_night`` is passed in by the caller and defaults to
      ``False`` (pre-D97 numbers unchanged).
    - mood: drifts 5 % toward 0, gains 0.15 when the agent was the named target of a
      committed ``SPEAK_TO`` and 0.15 when it committed a ``COMPLETE_TASK``, then is
      clamped to ``[-1.0, 1.0]`` (unaffected by ``is_night``).
    - ``mood_delta = mood_prime - mood`` (computed before rounding, then rounded).
    """
    if was_active:
        decay = _NIGHT_ACTIVE_ENERGY_DECAY if is_night else _ACTIVE_ENERGY_DECAY
        energy_prime = max(_ENERGY_MIN, energy - decay)
    else:
        gain = _NIGHT_RESTING_ENERGY_GAIN if is_night else _RESTING_ENERGY_GAIN
        energy_prime = min(_ENERGY_MAX, energy + gain)

    raw_mood = mood - _MOOD_DRIFT * mood
    if spoke_target_of_agent:
        raw_mood += _EVENT_MOOD_BONUS
    if completed_task_by_agent:
        raw_mood += _EVENT_MOOD_BONUS
    mood_prime = min(_MOOD_MAX, max(_MOOD_MIN, raw_mood))
    mood_delta = mood_prime - mood

    return (_round4(mood_prime), _round4(energy_prime), _round4(mood_delta))


def character_needs_tick(
    mood: float,
    energy: float,
    social: float,
    purpose: float,
    *,
    was_active: bool,
    spoke_target_of_agent: bool,
    completed_task_by_agent: bool,
    spoke_involved: bool,
    began_task: bool,
    completed_task: bool,
    is_night: bool = False,
) -> tuple[float, float, float, float, float]:
    """Return ``(mood', energy', mood_delta, social', purpose')`` for one tick (D45-T1).

    Added beside ``character_tick`` so the D39 signature/semantics stay unchanged. Mood,
    energy and ``mood_delta`` delegate to ``character_tick`` (``is_night`` passes through to
    the D97-D6 circadian energy rule, defaulting to ``False``); needs update as:

    - social: decays 0.03 per tick, +0.20 once when the agent participated in a committed
      ``SPEAK_TO`` this tick (speaker or named target), clamped to ``[0.0, 1.0]``;
    - purpose: decays 0.02 per tick, +0.30 for a committed ``COMPLETE_TASK`` and +0.15 for a
      committed ``BEGIN_TASK``, clamped to ``[0.0, 1.0]``.
    """
    mood_prime, energy_prime, mood_delta = character_tick(
        mood,
        energy,
        was_active=was_active,
        spoke_target_of_agent=spoke_target_of_agent,
        completed_task_by_agent=completed_task_by_agent,
        is_night=is_night,
    )

    raw_social = social - _SOCIAL_DECAY + (_SOCIAL_SPEAK_BONUS if spoke_involved else 0.0)
    raw_purpose = (
        purpose
        - _PURPOSE_DECAY
        + (_PURPOSE_COMPLETE_BONUS if completed_task else 0.0)
        + (_PURPOSE_BEGIN_BONUS if began_task else 0.0)
    )
    social_prime = min(_NEED_MAX, max(_NEED_MIN, raw_social))
    purpose_prime = min(_NEED_MAX, max(_NEED_MIN, raw_purpose))

    return (
        mood_prime,
        energy_prime,
        mood_delta,
        _round4(social_prime),
        _round4(purpose_prime),
    )
