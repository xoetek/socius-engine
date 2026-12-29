"""Deterministic day clock and daily plan template (D44-T2, D57-T2, A1-A3/A2).

Pure, zero-I/O helpers: the day number and phase are *derived* from the absolute tick
(never stored on a node), and the daily planner is a deterministic function of
``(session_seed, day, agent, fixture_refs)``. The only randomness comes from
``derive_seed``/``make_rng`` in :mod:`socius_engine.simulation.rng` (imported lazily inside
:func:`plan_daily_task` to avoid a domain/simulation import cycle); no wall clock, no provider,
no I/O.

D57: the day length is configurable. Every derived helper takes a keyword-only
``ticks_per_day`` (default :data:`TICKS_PER_DAY` = 20, which preserves the pre-D57 behaviour
byte-for-byte) validated by :func:`validate_ticks_per_day`; the phase length is derived as
``ticks_per_day // len(PHASES)`` (5 at the default) so the four phases always fill the day.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .prompts_pl import (
    DAILY_TALK_TITLE_TEMPLATE,
    DAILY_VISIT_TITLE_TEMPLATE,
    DAY_PHASES,
)

__all__ = [
    "ADULT_AGE_YEARS",
    "DAILY_ARCHETYPES",
    "DAYS_PER_YEAR",
    "ELDER_AGE_YEARS",
    "HOLIDAYS",
    "MAX_DAYS_PER_YEAR",
    "MAX_TICKS_PER_DAY",
    "MIN_DAYS_PER_YEAR",
    "MIN_TICKS_PER_DAY",
    "NIGHT_END_HOUR",
    "NIGHT_START_HOUR",
    "PHASES",
    "PHASE_LENGTH",
    "SEASONS",
    "NARRATOR_CREATED_BY",
    "NARRATOR_MAX_OPEN",
    "PLANNER_CREATED_BY",
    "PLANNER_MAX_OPEN",
    "PLANNER_PRIORITY",
    "TICKS_PER_DAY",
    "ClockConfig",
    "ClockView",
    "DailyPlan",
    "FixtureRefs",
    "age_days",
    "clock_for",
    "coerce_fixture_refs",
    "daily_task_key",
    "day_end_tick",
    "day_for",
    "day_of_year",
    "holiday_for",
    "hour_of_day",
    "is_night",
    "is_open_narrator_task",
    "is_open_planner_task",
    "life_stage_for",
    "phase_for",
    "phase_window",
    "plan_daily_task",
    "season_for",
    "validate_days_per_year",
    "validate_night_window",
    "validate_ticks_per_day",
    "year_for",
]

TICKS_PER_DAY = 20
PHASES = DAY_PHASES
# D57: phase length is derived from the day length (5 at the default 20).
PHASE_LENGTH = TICKS_PER_DAY // len(PHASES)
# D57-D1: one validation contract for the configurable day clock (divisible by len(PHASES)).
MIN_TICKS_PER_DAY = 4
MAX_TICKS_PER_DAY = 240
# D96: the logical calendar. A year is ``days_per_year`` days (default 20 -> 400 ticks at
# 20 ticks/day); seasons are four equal quarters, spring first.
DAYS_PER_YEAR = 20
MIN_DAYS_PER_YEAR = 4
MAX_DAYS_PER_YEAR = 400
SEASONS = ("wiosna", "lato", "jesien", "zima")
NIGHT_START_HOUR = 21
NIGHT_END_HOUR = 5
# ``(name, day offsets counted back from the last day of the year)``; 0 = last day.
HOLIDAYS: dict[str, tuple[int, ...]] = {"boze_narodzenie": (0, 1)}
ADULT_AGE_YEARS = 16
ELDER_AGE_YEARS = 55
DAILY_ARCHETYPES = ("talk", "visit", "free")
PLANNER_CREATED_BY = "planner"
PLANNER_PRIORITY = 5
PLANNER_MAX_OPEN = 2
# D47-T1: the narrator may keep at most one open authored task per agent, in addition to the
# planner's two deterministic daily tasks.
NARRATOR_CREATED_BY = "narrator"
NARRATOR_MAX_OPEN = 1

_OPEN_TASK_STATUSES = frozenset({"open", "in_progress", "blocked"})


def _require_tick(tick: int) -> int:
    if not isinstance(tick, int) or isinstance(tick, bool):
        raise ValueError(f"tick must be a non-negative int, got {tick!r}")
    if tick < 0:
        raise ValueError(f"tick must be non-negative, got {tick!r}")
    return tick


def validate_ticks_per_day(value: object) -> int:
    """Validate the configurable day clock length (D57-D1) and return it as an ``int``.

    Rejects bools (``True``/``False`` are not day lengths), non-ints, values outside
    ``[MIN_TICKS_PER_DAY, MAX_TICKS_PER_DAY]`` and values not divisible by ``len(PHASES)``
    so the four phases always fill the day exactly.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"ticks_per_day must be an int, got {value!r}")
    if value < MIN_TICKS_PER_DAY or value > MAX_TICKS_PER_DAY:
        raise ValueError(
            f"ticks_per_day must be between {MIN_TICKS_PER_DAY} and "
            f"{MAX_TICKS_PER_DAY}, got {value!r}"
        )
    if value % len(PHASES) != 0:
        raise ValueError(
            f"ticks_per_day must be divisible by {len(PHASES)} (one slot per phase), got {value!r}"
        )
    return value


def validate_days_per_year(value: object) -> int:
    """Validate the configurable calendar year length (D96) and return it as ``int``.

    Rejects bools, non-ints, values outside ``[MIN_DAYS_PER_YEAR, MAX_DAYS_PER_YEAR]`` and
    values not divisible by 4 so the four seasons are equal quarters.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"days_per_year must be an int, got {value!r}")
    if value < MIN_DAYS_PER_YEAR or value > MAX_DAYS_PER_YEAR:
        raise ValueError(
            f"days_per_year must be between {MIN_DAYS_PER_YEAR} and "
            f"{MAX_DAYS_PER_YEAR}, got {value!r}"
        )
    if value % 4 != 0:
        raise ValueError(
            f"days_per_year must be divisible by 4 (four equal seasons), got {value!r}"
        )
    return value


def _validate_hour(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int in 0..23, got {value!r}")
    if value < 0 or value > 23:
        raise ValueError(f"{name} must be between 0 and 23, got {value!r}")
    return value


def validate_night_window(start: object, end: object) -> tuple[int, int]:
    """Validate the declared night window ``[start, end)`` (D96) and return ``(start, end)``.

    Both endpoints are integer clock hours in ``0..23``; ``start != end`` (the window may wrap
    midnight, e.g. the default 21 -> 5).
    """
    start_hour = _validate_hour(start, "night_start_hour")
    end_hour = _validate_hour(end, "night_end_hour")
    if start_hour == end_hour:
        raise ValueError(
            f"night window start and end hours must differ, got {start_hour!r} == {end_hour!r}"
        )
    return (start_hour, end_hour)


def day_for(tick: int, *, ticks_per_day: int = TICKS_PER_DAY) -> int:
    """Return the 1-based day for an absolute tick.

    Day 1 starts at tick 0 and ends at ``ticks_per_day - 1`` (default 20: ticks 0..19).
    """
    t = _require_tick(tick)
    tpd = validate_ticks_per_day(ticks_per_day)
    return t // tpd + 1


def year_for(
    tick: int, *, ticks_per_day: int = TICKS_PER_DAY, days_per_year: int = DAYS_PER_YEAR
) -> int:
    """Return the 1-based calendar year for an absolute tick (D96)."""
    t = _require_tick(tick)
    tpd = validate_ticks_per_day(ticks_per_day)
    dpy = validate_days_per_year(days_per_year)
    day = t // tpd + 1
    return (day - 1) // dpy + 1


def day_of_year(
    tick: int, *, ticks_per_day: int = TICKS_PER_DAY, days_per_year: int = DAYS_PER_YEAR
) -> int:
    """Return the 1-based day of the year (``1..days_per_year``) for an absolute tick (D96)."""
    t = _require_tick(tick)
    tpd = validate_ticks_per_day(ticks_per_day)
    dpy = validate_days_per_year(days_per_year)
    day = t // tpd + 1
    return (day - 1) % dpy + 1


def season_for(
    tick: int, *, ticks_per_day: int = TICKS_PER_DAY, days_per_year: int = DAYS_PER_YEAR
) -> str:
    """Return the season name for an absolute tick (D96; four equal quarters, spring first)."""
    doy = day_of_year(tick, ticks_per_day=ticks_per_day, days_per_year=days_per_year)
    season_length = days_per_year // len(SEASONS)
    return SEASONS[(doy - 1) // season_length]


def hour_of_day(tick: int, *, ticks_per_day: int = TICKS_PER_DAY) -> int:
    """Return the clock hour ``0..23`` derived from the tick (D96).

    The formula is ``(tick % ticks_per_day) * 24 // ticks_per_day``. It floors to whole hours,
    so a day with fewer than 24 ticks cannot represent every hour (at the default 20: 0..4, 6..10,
    12..16, 18..22; at 4: 0, 6, 12, 18) — always a valid hour, never a crash.
    """
    t = _require_tick(tick)
    tpd = validate_ticks_per_day(ticks_per_day)
    return (t % tpd) * 24 // tpd


def is_night(
    tick: int,
    *,
    ticks_per_day: int = TICKS_PER_DAY,
    night_start_hour: int = NIGHT_START_HOUR,
    night_end_hour: int = NIGHT_END_HOUR,
) -> bool:
    """Return whether ``tick`` falls in the declared night window ``[start, end)`` (D96)."""
    start, end = validate_night_window(night_start_hour, night_end_hour)
    hour = hour_of_day(tick, ticks_per_day=ticks_per_day)
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def holiday_for(
    tick: int, *, ticks_per_day: int = TICKS_PER_DAY, days_per_year: int = DAYS_PER_YEAR
) -> str | None:
    """Return the deterministic holiday name for an absolute tick, or ``None`` (D96).

    The default table marks ``boze_narodzenie`` on the last two days of the year
    (``day_of_year > days_per_year - 2``).
    """
    doy = day_of_year(tick, ticks_per_day=ticks_per_day, days_per_year=days_per_year)
    days_from_year_end = days_per_year - doy
    for name, offsets in HOLIDAYS.items():
        if days_from_year_end in offsets:
            return name
    return None


def age_days(birth_tick: int, tick: int, *, ticks_per_day: int = TICKS_PER_DAY) -> int:
    """Return an agent's age in whole days from ``birth_tick`` to ``tick`` (D96, D97-D3).

    ``birth_tick`` may be negative (an agent born before the world epoch) and must be a plain
    ``int`` (bools rejected); ``tick`` is a non-negative int and must not precede ``birth_tick``.
    """
    if isinstance(birth_tick, bool) or not isinstance(birth_tick, int):
        raise ValueError(f"birth_tick must be an int, got {birth_tick!r}")
    birth = birth_tick
    now = _require_tick(tick)
    tpd = validate_ticks_per_day(ticks_per_day)
    if birth > now:
        raise ValueError(f"birth_tick {birth!r} must not be greater than tick {now!r}")
    return (now - birth) // tpd


def life_stage_for(age_days: int, *, days_per_year: int = DAYS_PER_YEAR) -> str:
    """Return the life stage for an age in days: child / adult / elder (D96)."""
    if isinstance(age_days, bool) or not isinstance(age_days, int):
        raise ValueError(f"age_days must be an int, got {age_days!r}")
    if age_days < 0:
        raise ValueError(f"age_days must be non-negative, got {age_days!r}")
    dpy = validate_days_per_year(days_per_year)
    if age_days < ADULT_AGE_YEARS * dpy:
        return "child"
    if age_days < ELDER_AGE_YEARS * dpy:
        return "adult"
    return "elder"


@dataclass(frozen=True)
class ClockConfig:
    """Validated logical clock configuration (D96); pure data, no wall clock."""

    ticks_per_day: int = TICKS_PER_DAY
    days_per_year: int = DAYS_PER_YEAR
    night_start_hour: int = NIGHT_START_HOUR
    night_end_hour: int = NIGHT_END_HOUR

    def __post_init__(self) -> None:
        validate_ticks_per_day(self.ticks_per_day)
        validate_days_per_year(self.days_per_year)
        validate_night_window(self.night_start_hour, self.night_end_hour)


@dataclass(frozen=True)
class ClockView:
    """Read-only derived clock view for one absolute tick (D96)."""

    day: int
    year: int
    day_of_year: int
    season: str
    holiday: str | None
    phase: str
    hour_of_day: int
    is_night: bool


def clock_for(tick: int, config: ClockConfig | None = None) -> ClockView:
    """Derive the read-only :class:`ClockView` for ``tick`` under ``config`` (D96)."""
    resolved = ClockConfig() if config is None else config
    return ClockView(
        day=day_for(tick, ticks_per_day=resolved.ticks_per_day),
        year=year_for(
            tick,
            ticks_per_day=resolved.ticks_per_day,
            days_per_year=resolved.days_per_year,
        ),
        day_of_year=day_of_year(
            tick,
            ticks_per_day=resolved.ticks_per_day,
            days_per_year=resolved.days_per_year,
        ),
        season=season_for(
            tick,
            ticks_per_day=resolved.ticks_per_day,
            days_per_year=resolved.days_per_year,
        ),
        holiday=holiday_for(
            tick,
            ticks_per_day=resolved.ticks_per_day,
            days_per_year=resolved.days_per_year,
        ),
        phase=phase_for(tick, ticks_per_day=resolved.ticks_per_day),
        hour_of_day=hour_of_day(tick, ticks_per_day=resolved.ticks_per_day),
        is_night=is_night(
            tick,
            ticks_per_day=resolved.ticks_per_day,
            night_start_hour=resolved.night_start_hour,
            night_end_hour=resolved.night_end_hour,
        ),
    )


def phase_for(tick: int, *, ticks_per_day: int = TICKS_PER_DAY) -> str:
    """Return the phase name for an absolute tick.

    Each day has four phases of ``ticks_per_day // len(PHASES)`` ticks (default 20 -> 5-tick
    phases: ``rano`` 0-4, ``poludnie`` 5-9, ``wieczor`` 10-14, ``noc`` 15-19 within the day).
    The index is bounded because ``ticks_per_day`` is validated to be divisible by 4, so the
    phases fill the configured day exactly and no valid day length can raise ``IndexError``.
    """
    t = _require_tick(tick)
    tpd = validate_ticks_per_day(ticks_per_day)
    phase_length = tpd // len(PHASES)
    index = (t % tpd) // phase_length
    return PHASES[index]


def phase_window(tick: int, *, ticks_per_day: int = TICKS_PER_DAY) -> tuple[int, int]:
    """Return the inclusive ``(start, end)`` absolute tick window of ``tick``'s phase.

    The window is expressed in absolute ticks (not day-relative); the phase length is derived
    from ``ticks_per_day``. At the default 20: tick 0 -> (0, 4), tick 5 -> (5, 9),
    tick 19 -> (15, 19), tick 20 -> (20, 24), tick 39 -> (35, 39), tick 40 -> (40, 44).
    """
    t = _require_tick(tick)
    tpd = validate_ticks_per_day(ticks_per_day)
    phase_length = tpd // len(PHASES)
    day_start = (t // tpd) * tpd
    phase_index = (t % tpd) // phase_length
    start = day_start + phase_index * phase_length
    return (start, start + phase_length - 1)


def day_end_tick(day: int, *, ticks_per_day: int = TICKS_PER_DAY) -> int:
    """Return the absolute tick of the last tick in ``day`` (1-based day, inclusive end).

    At the default 20: day 1 -> tick 19, day 2 -> tick 39. This is the planner's ``due_tick``.
    """
    if not isinstance(day, int) or isinstance(day, bool) or day < 1:
        raise ValueError(f"day must be an int >= 1, got {day!r}")
    tpd = validate_ticks_per_day(ticks_per_day)
    return (day - 1) * tpd + tpd - 1


def daily_task_key(day: int, agent: str, slot: int = 0) -> str:
    """Return the deterministic key ``daily:<day>:<agent>:<slot>`` for a planned task."""
    if not isinstance(day, int) or isinstance(day, bool) or day < 1:
        raise ValueError(f"day must be an int >= 1, got {day!r}")
    if not isinstance(agent, str) or not agent:
        raise ValueError(f"agent must be a non-empty str, got {agent!r}")
    if not isinstance(slot, int) or isinstance(slot, bool) or slot < 0:
        raise ValueError(f"slot must be an int >= 0, got {slot!r}")
    return f"daily:{day}:{agent}:{slot}"


@dataclass(frozen=True)
class FixtureRefs:
    """Normalised fixture references available to the planner.

    ``agents``/``locations`` hold the raw keys used for deterministic target selection;
    ``agent_names``/``location_names`` hold the optional sorted ``(key, display name)`` pairs
    used only for speech-facing task titles (D80). Keys stay keys in ``DailyPlan.target``.
    """

    agents: tuple[str, ...] = ()
    locations: tuple[str, ...] = ()
    agent_names: tuple[tuple[str, str], ...] = ()
    location_names: tuple[tuple[str, str], ...] = ()


def _clean_name(value: object) -> str | None:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped:
            return stripped
    return None


def _extract_ref(item: object) -> tuple[str, str | None]:
    if isinstance(item, str):
        return item, None
    if isinstance(item, Mapping):
        key = item.get("key")
        if isinstance(key, str):
            return key, _clean_name(item.get("name"))
    else:
        key = getattr(item, "key", None)
        if isinstance(key, str):
            return key, _clean_name(getattr(item, "name", None))
    raise TypeError(f"fixture ref item has no string key: {item!r}")


def _normalise_refs(items: object) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]]:
    if items is None:
        return (), ()
    if isinstance(items, (str, bytes)):
        raise TypeError(f"fixture ref sequence expected, got {items!r}")
    if not isinstance(items, Iterable):
        raise TypeError(f"fixture ref sequence expected, got {items!r}")
    names_by_key: dict[str, set[str]] = {}
    for item in items:
        key, name = _extract_ref(item)
        bucket = names_by_key.setdefault(key, set())
        if name is not None:
            bucket.add(name)
    keys = tuple(sorted(names_by_key))
    name_pairs = tuple((key, min(names_by_key[key])) for key in keys if names_by_key[key])
    return keys, name_pairs


def _normalise_names(pairs: object) -> tuple[tuple[str, str], ...]:
    if not pairs:
        return ()
    if isinstance(pairs, (str, bytes)) or not isinstance(pairs, Iterable):
        raise TypeError(f"fixture name pairs expected, got {pairs!r}")
    names_by_key: dict[str, set[str]] = {}
    for pair in pairs:
        if isinstance(pair, (str, bytes)) or not isinstance(pair, Iterable):
            raise TypeError(f"fixture name pair expected, got {pair!r}")
        parts = tuple(pair)
        if len(parts) != 2:
            raise TypeError(f"fixture name pair expected (key, name), got {pair!r}")
        key, raw_name = parts
        if not isinstance(key, str) or not key:
            raise TypeError(f"fixture name pair has no string key: {pair!r}")
        name = _clean_name(raw_name)
        if name is not None:
            names_by_key.setdefault(key, set()).add(name)
    return tuple((key, min(names_by_key[key])) for key in sorted(names_by_key))


def coerce_fixture_refs(refs: object | None) -> FixtureRefs:
    """Normalise fixture refs into sorted unique key and optional display-name tuples.

    Accepts a :class:`FixtureRefs`, a mapping with ``agents``/``locations``, or an object
    exposing ``.agents``/``.locations`` (e.g. a ``WorldFixture`` of seeds). Each item may be
    a string or an object/mapping with a ``key`` and an optional ``name`` attribute/field
    (D80: non-empty stripped display names are collected per key). ``None`` -> empty refs.
    """
    if refs is None:
        return FixtureRefs()
    if isinstance(refs, FixtureRefs):
        return FixtureRefs(
            agents=tuple(sorted(set(refs.agents))),
            locations=tuple(sorted(set(refs.locations))),
            agent_names=_normalise_names(refs.agent_names),
            location_names=_normalise_names(refs.location_names),
        )
    if isinstance(refs, Mapping):
        raw_agents = refs.get("agents", ())
        raw_locations = refs.get("locations", ())
    else:
        raw_agents = getattr(refs, "agents", ())
        raw_locations = getattr(refs, "locations", ())
    agents, agent_names = _normalise_refs(raw_agents)
    locations, location_names = _normalise_refs(raw_locations)
    return FixtureRefs(
        agents=agents,
        locations=locations,
        agent_names=agent_names,
        location_names=location_names,
    )


@dataclass(frozen=True)
class DailyPlan:
    """A deterministic single planned task for one agent-day (A2/A3)."""

    task_key: str
    title: str
    assignee: str
    archetype: str
    target: str | None
    day: int
    due_tick: int
    priority: int = PLANNER_PRIORITY
    created_by: str = PLANNER_CREATED_BY

    def params(self, tick: int) -> dict[str, Any]:
        """Return the ``create_task`` action params for this plan.

        ``tick`` is accepted for signature symmetry with the write path; the writer binds the
        actual turn tick itself, so it does not appear in the action params.
        """
        return {
            "task_key": self.task_key,
            "assignee": self.assignee,
            "title": self.title,
            "priority": self.priority,
            "due_tick": self.due_tick,
            "created_by": self.created_by,
            "source": "system",
        }


def plan_daily_task(
    session_seed: int,
    day: int,
    agent: str,
    fixture_refs: object | None,
    *,
    open_planner_tasks: int = 0,
    existing_keys: Iterable[str] = (),
    ticks_per_day: int = TICKS_PER_DAY,
) -> DailyPlan | None:
    """Return the deterministic daily plan for ``(session_seed, day, agent)`` or ``None``.

    - ``existing_keys`` containing ``daily:<day>:<agent>:0`` -> ``None`` (idempotent).
    - ``open_planner_tasks >= PLANNER_MAX_OPEN`` -> ``None`` (cap).
    - Archetype ``free`` -> ``None``; ``talk``/``visit`` pick a deterministic fixture target
      (``talk`` excludes the agent itself) or ``None`` when no eligible target exists.
    - ``due_tick`` is the end of the configured day (``day_end_tick``), i.e. the day end for
      ``ticks_per_day`` (default 20: day ``d`` is due at ``d * 20 - 1``); the task key stays
      ``daily:<day>:<agent>:<slot>``.
    """
    if not isinstance(day, int) or isinstance(day, bool) or day < 1:
        raise ValueError(f"day must be an int >= 1, got {day!r}")
    if not isinstance(agent, str) or not agent:
        raise ValueError(f"agent must be a non-empty str, got {agent!r}")
    tpd = validate_ticks_per_day(ticks_per_day)

    task_key = daily_task_key(day, agent)
    if task_key in set(existing_keys):
        return None
    if open_planner_tasks >= PLANNER_MAX_OPEN:
        return None

    from ..simulation.rng import derive_seed, make_rng

    rng = make_rng(derive_seed(session_seed, day, agent))
    archetype = rng.choice(DAILY_ARCHETYPES)
    if archetype == "free":
        return None

    refs = coerce_fixture_refs(fixture_refs)
    if archetype == "talk":
        eligible = tuple(ref for ref in refs.agents if ref != agent)
        if not eligible:
            return None
        target = rng.choice(eligible)
        # D93-D4.4: a stored task title names no agent (display names are observer-scoped).
        title = DAILY_TALK_TITLE_TEMPLATE
    else:  # visit
        if not refs.locations:
            return None
        target = rng.choice(refs.locations)
        shown = dict(refs.location_names).get(target, target)
        title = DAILY_VISIT_TITLE_TEMPLATE % {"target": shown}

    return DailyPlan(
        task_key=task_key,
        title=title,
        assignee=agent,
        archetype=archetype,
        target=target,
        day=day,
        due_tick=day_end_tick(day, ticks_per_day=tpd),
        priority=PLANNER_PRIORITY,
        created_by=PLANNER_CREATED_BY,
    )


def _task_key(task: Mapping[str, Any]) -> str | None:
    key = task.get("task_key")
    if key is None:
        key = task.get("key")
    return key if isinstance(key, str) else None


def _is_open_authored_task(task: Mapping[str, Any], *, created_by: str, prefix: str) -> bool:
    """An open task whose stored ``created_by`` names the author (legacy key-prefix fallback).

    Open means status in ``open``/``in_progress``/``blocked`` (absent status defaults to
    ``open``). ``tasks.cypher`` returns ``created_by`` (D47-T1), so the caps use the stored
    value; the key-prefix branch exists only for hand-built/legacy rows without the field.
    """
    status = task.get("status", "open")
    if status not in _OPEN_TASK_STATUSES:
        return False
    if "created_by" in task:
        return task.get("created_by") == created_by
    key = _task_key(task)
    return isinstance(key, str) and key.startswith(prefix)


def is_open_planner_task(task: Mapping[str, Any]) -> bool:
    """Return ``True`` for an open planner-authored task mapping (D44/D47 cap accounting)."""
    return _is_open_authored_task(task, created_by=PLANNER_CREATED_BY, prefix="daily:")


def is_open_narrator_task(task: Mapping[str, Any]) -> bool:
    """Return ``True`` for an open narrator-authored task mapping (D47-T1 cap accounting)."""
    return _is_open_authored_task(task, created_by=NARRATOR_CREATED_BY, prefix="narrator:")
