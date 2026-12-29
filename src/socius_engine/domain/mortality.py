"""Pure, deterministic old-age mortality rule (D98-D3, D98-T2).

Old age is the only death cause in gate D98. The roll is a pure function of
``(session_seed, day, agent_key)`` and the agent's age — zero I/O, no wall clock, no mutable
state, no dependence on draw order — so replay and rewind recompute identical deaths.

A roll happens once per day, only at a day boundary (``tick % ticks_per_day == 0``), and only
for agents in the ``elder`` life stage (age >= 55 years, via :func:`life_stage_for`). The
hazard table (probability of dying on a rolled day), by age in whole years:

======  ======
Age     Hazard
======  ======
55-59   0.002
60-64   0.005
65-69   0.012
70-74   0.025
75-79   0.05
80-84   0.10
85+     0.20
======  ======

The uniform draw is keyed on the 1-based day number (``day_for(tick)``) and the agent key:
``base = derive_seed(session_seed, day, "death")`` then
``draw = rand_key(base, agent_key) / float(1 << 64)``; death occurs iff ``draw < hazard``.
``derive_seed``/``rand_key`` are imported lazily inside :func:`old_age_death` to avoid a
domain/simulation import cycle (``day_clock`` does the same). No other death causes exist in
this gate.
"""

from __future__ import annotations

from .day_clock import (
    DAYS_PER_YEAR,
    TICKS_PER_DAY,
    age_days,
    day_for,
    life_stage_for,
)
from .ontology import validate_key

__all__ = ["HAZARD_TABLE", "old_age_death"]

# D98-D3: per-day hazard keyed by the lower age bound (in whole years); pinned in tests.
HAZARD_TABLE: dict[int, float] = {
    55: 0.002,
    60: 0.005,
    65: 0.012,
    70: 0.025,
    75: 0.05,
    80: 0.10,
    85: 0.20,
}


def _hazard_for_age_years(age_years: int) -> float:
    """Return the daily hazard for ``age_years`` from :data:`HAZARD_TABLE` (0 before 55)."""
    hazard = 0.0
    for min_age_years, value in sorted(HAZARD_TABLE.items()):
        if age_years >= min_age_years:
            hazard = value
    return hazard


def old_age_death(
    session_seed: int,
    tick: int,
    agent_key: str,
    birth_tick: int,
    *,
    ticks_per_day: int = TICKS_PER_DAY,
    days_per_year: int = DAYS_PER_YEAR,
) -> bool:
    """Return whether the agent dies of old age at ``tick`` (D98-D3).

    Pure and deterministic: only rolls at day boundaries for ``elder`` agents, keyed on
    ``(session_seed, day, agent_key)``. Inputs are validated through the existing clock
    helpers (bools rejected); an agent that is not an elder or a tick that is not a day
    boundary returns ``False`` without consuming any randomness.
    """
    if isinstance(session_seed, bool) or not isinstance(session_seed, int):
        raise ValueError(f"session_seed must be an int, got {session_seed!r}")
    if not isinstance(agent_key, str) or not agent_key:
        raise ValueError(f"agent_key must be a non-empty str, got {agent_key!r}")
    validate_key(agent_key)
    day = day_for(tick, ticks_per_day=ticks_per_day)
    age_in_days = age_days(birth_tick, tick, ticks_per_day=ticks_per_day)
    stage = life_stage_for(age_in_days, days_per_year=days_per_year)
    if tick % ticks_per_day != 0:
        return False
    if stage != "elder":
        return False
    age_years = age_in_days // days_per_year
    hazard = _hazard_for_age_years(age_years)
    if hazard <= 0.0:
        return False
    from ..simulation.rng import derive_seed, rand_key

    base = derive_seed(session_seed, day, "death")
    draw = rand_key(base, agent_key) / float(1 << 64)
    return draw < hazard
