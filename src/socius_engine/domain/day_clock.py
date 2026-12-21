"""Deterministic day clock and daily plan template (D44-T2, A1-A3).

Pure, zero-I/O helpers: the day number and phase are *derived* from the absolute tick
(never stored on a node), and the daily planner is a deterministic function of
``(session_seed, day, agent, fixture_refs)``. The only randomness comes from
``derive_seed``/``make_rng`` in :mod:`socius_engine.simulation.rng` (imported lazily inside
:func:`plan_daily_task` to avoid a domain/simulation import cycle); no wall clock, no provider,
no I/O.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

__all__ = [
    "DAILY_ARCHETYPES",
    "PHASES",
    "PHASE_LENGTH",
    "NARRATOR_CREATED_BY",
    "NARRATOR_MAX_OPEN",
    "PLANNER_CREATED_BY",
    "PLANNER_MAX_OPEN",
    "PLANNER_PRIORITY",
    "TICKS_PER_DAY",
    "DailyPlan",
    "FixtureRefs",
    "coerce_fixture_refs",
    "daily_task_key",
    "day_for",
    "is_open_narrator_task",
    "is_open_planner_task",
    "phase_for",
    "phase_window",
    "plan_daily_task",
]

TICKS_PER_DAY = 20
PHASE_LENGTH = 5
PHASES = ("rano", "poludnie", "wieczor", "noc")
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


def day_for(tick: int) -> int:
    """Return the 1-based day for an absolute tick (day 1 at tick 0..19)."""
    t = _require_tick(tick)
    return t // TICKS_PER_DAY + 1


def phase_for(tick: int) -> str:
    """Return the phase name for an absolute tick.

    Each day has four 5-tick phases: ``rano`` 0-4, ``poludnie`` 5-9, ``wieczor`` 10-14,
    ``noc`` 15-19 within the day.
    """
    t = _require_tick(tick)
    index = (t % TICKS_PER_DAY) // PHASE_LENGTH
    return PHASES[index]


def phase_window(tick: int) -> tuple[int, int]:
    """Return the inclusive ``(start, end)`` absolute tick window of ``tick``'s phase.

    The window is expressed in absolute ticks (not day-relative): tick 0 -> (0, 4),
    tick 5 -> (5, 9), tick 19 -> (15, 19), tick 20 -> (20, 24), tick 39 -> (35, 39),
    tick 40 -> (40, 44).
    """
    t = _require_tick(tick)
    day_start = (t // TICKS_PER_DAY) * TICKS_PER_DAY
    phase_index = (t % TICKS_PER_DAY) // PHASE_LENGTH
    start = day_start + phase_index * PHASE_LENGTH
    return (start, start + PHASE_LENGTH - 1)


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
    """Normalised fixture references available to the planner."""

    agents: tuple[str, ...] = ()
    locations: tuple[str, ...] = ()


def _extract_key(item: object) -> str:
    if isinstance(item, str):
        return item
    key: object = getattr(item, "key", None)
    if isinstance(key, str):
        return key
    if isinstance(item, Mapping):
        mapping_key = item.get("key")
        if isinstance(mapping_key, str):
            return mapping_key
    raise TypeError(f"fixture ref item has no string key: {item!r}")


def _normalise_refs(items: object) -> tuple[str, ...]:
    if items is None:
        return ()
    if isinstance(items, (str, bytes)):
        raise TypeError(f"fixture ref sequence expected, got {items!r}")
    if not isinstance(items, Iterable):
        raise TypeError(f"fixture ref sequence expected, got {items!r}")
    return tuple(sorted({_extract_key(item) for item in items}))


def coerce_fixture_refs(refs: object | None) -> FixtureRefs:
    """Normalise fixture refs into sorted unique ``(agents, locations)`` key tuples.

    Accepts a :class:`FixtureRefs`, a mapping with ``agents``/``locations``, or an object
    exposing ``.agents``/``.locations`` (e.g. a ``WorldFixture`` of seeds). Each item may be
    a string or an object/mapping with a ``key`` attribute/field. ``None`` -> empty refs.
    """
    if refs is None:
        return FixtureRefs()
    if isinstance(refs, FixtureRefs):
        return FixtureRefs(
            agents=tuple(sorted(set(refs.agents))),
            locations=tuple(sorted(set(refs.locations))),
        )
    if isinstance(refs, Mapping):
        raw_agents = refs.get("agents", ())
        raw_locations = refs.get("locations", ())
    else:
        raw_agents = getattr(refs, "agents", ())
        raw_locations = getattr(refs, "locations", ())
    return FixtureRefs(
        agents=_normalise_refs(raw_agents),
        locations=_normalise_refs(raw_locations),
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
) -> DailyPlan | None:
    """Return the deterministic daily plan for ``(session_seed, day, agent)`` or ``None``.

    - ``existing_keys`` containing ``daily:<day>:<agent>:0`` -> ``None`` (idempotent).
    - ``open_planner_tasks >= PLANNER_MAX_OPEN`` -> ``None`` (cap).
    - Archetype ``free`` -> ``None``; ``talk``/``visit`` pick a deterministic fixture target
      (``talk`` excludes the agent itself) or ``None`` when no eligible target exists.
    """
    if not isinstance(day, int) or isinstance(day, bool) or day < 1:
        raise ValueError(f"day must be an int >= 1, got {day!r}")
    if not isinstance(agent, str) or not agent:
        raise ValueError(f"agent must be a non-empty str, got {agent!r}")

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
        target: str | None = rng.choice(eligible)
        title = f"Porozmawiaj z {target}"
    else:  # visit
        if not refs.locations:
            return None
        target = rng.choice(refs.locations)
        title = f"Odwiedź {target}"

    return DailyPlan(
        task_key=task_key,
        title=title,
        assignee=agent,
        archetype=archetype,
        target=target,
        day=day,
        due_tick=(day - 1) * TICKS_PER_DAY + TICKS_PER_DAY - 1,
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
