"""D64 property-based tests for the pure domain (D64-T1, D1).

Behaviour-neutral, deterministic (derandomized, no example database, explicit bounded examples)
properties over the pure domain modules: settlement arithmetic, character dynamics, the day
clock and daily planner, and the ``TickReport.deterministic_digest()`` exclude/cover contract.
Each property names the invariant(s) it proves in its docstring. No network, no I/O, no wall
clock.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from socius_engine.domain.actions import SpeakTo, WaitAction
from socius_engine.domain.character import character_needs_tick, character_tick
from socius_engine.domain.day_clock import (
    DAILY_ARCHETYPES,
    PHASES,
    PLANNER_MAX_OPEN,
    daily_task_key,
    day_end_tick,
    day_for,
    phase_for,
    phase_window,
    plan_daily_task,
    validate_ticks_per_day,
)
from socius_engine.domain.decision import (
    AdapterFailure,
    AgentTurnReport,
    DispatchCommand,
    ExternalEventReceipt,
    ExternalEventRecord,
    IngressReason,
    PlayerReceipt,
    TickReport,
)
from socius_engine.domain.diagnostics import (
    TURN_DIAGNOSTIC_FIELDS,
    RejectedAttempt,
    TurnDiagnostics,
)
from socius_engine.domain.enums import CognitiveState
from socius_engine.domain.routine import ROUTINE_KINDS, RoutineRecord
from socius_engine.domain.settlement import Debt, payment_for, resolve_give_recipient, settle
from socius_engine.simulation.rng import derive_seed, make_rng

_VALID_TPD = st.integers(min_value=4, max_value=240).filter(lambda value: value % 4 == 0)
_VALID_DPY = st.integers(min_value=4, max_value=400).filter(lambda value: value % 4 == 0)
_AGENT_NAMES = ("kael", "barris", "marta", "ilse")
_LOCATION_NAMES = ("karczma", "rynek", "las")
_FIXTURE_REFS = st.fixed_dictionaries(
    {
        "agents": st.lists(st.sampled_from(_AGENT_NAMES), max_size=4),
        "locations": st.lists(st.sampled_from(_LOCATION_NAMES), max_size=3),
    }
)


# --------------------------------------------------------------------------- settlement


_DEBT_KEYS = ("f_a", "f_b", "f_c", "f_d", "f_e")
_DEBT_SPEC = st.tuples(
    st.sampled_from(("kael", "barris", "marta")),
    st.sampled_from(("kael", "barris", "marta")),
    st.integers(min_value=0, max_value=50),
    st.one_of(st.none(), st.sampled_from(["t_a", "t_b"])),
)


def _debts_from_mapping(mapping: dict[str, tuple[object, object, int, object]]) -> list[Debt]:
    return [
        Debt(
            fact_key=key,
            debtor=debtor,  # type: ignore[arg-type]
            creditor=creditor,  # type: ignore[arg-type]
            amount=amount,
            task_key=task_key,  # type: ignore[arg-type]
        )
        for key, (debtor, creditor, amount, task_key) in mapping.items()
    ]


# ``st.dictionaries`` keeps fact keys unique, matching the graph-key contract of one debt fact.
_DEBTS = st.dictionaries(st.sampled_from(_DEBT_KEYS), _DEBT_SPEC, max_size=4).map(
    _debts_from_mapping
)


@settings(derandomize=True, database=None, deadline=None, max_examples=60)
@given(
    amount=st.integers(min_value=0, max_value=10_000),
    value=st.integers(min_value=0, max_value=10_000),
)
def test_settle_conserves_total_and_clamps(amount: int, value: int) -> None:
    """INV-SETTLE-1: for non-negative amounts/value, paid >= 0, amount_after >= 0,
    paid + amount_after == amount, paid == min(amount, value) and
    amount_after == max(0, amount - value)."""
    paid, amount_after = settle(amount, value)
    assert paid >= 0
    assert amount_after >= 0
    assert paid + amount_after == amount
    assert paid == min(amount, value)
    assert amount_after == max(0, amount - value)


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(
    amount=st.integers(min_value=-1000, max_value=1000),
    value=st.integers(min_value=-1000, max_value=1000),
)
def test_settle_rejects_negative_amount_or_value(amount: int, value: int) -> None:
    """INV-SETTLE-2: any negative debt amount or payment value raises ValueError (never a
    negative payment or negative remainder); non-negative inputs stay total."""
    if amount < 0 or value < 0:
        with pytest.raises(ValueError):
            settle(amount, value)
        return
    paid, amount_after = settle(amount, value)
    assert paid == min(amount, value)
    assert amount_after == amount - paid


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(
    debts=_DEBTS,
    debtor=st.sampled_from(("kael", "barris", "marta")),
    creditor=st.sampled_from(("kael", "barris", "marta")),
    value=st.integers(min_value=0, max_value=80),
)
def test_payment_for_matched_debt_amount_and_determinism(
    debts: list[Debt], debtor: str, creditor: str, value: int
) -> None:
    """INV-PAY-1: ``payment_for`` returns None when no matching active positive debt exists or
    when value is zero; otherwise it selects the lowest ``fact_key`` independently of input
    order, pays 0 < paid <= debt.amount, sets amount_after == debt.amount - paid, and
    closed == (amount_after == 0); repeated and reordered calls are identical."""
    matching = sorted(
        (
            debt
            for debt in debts
            if debt.debtor == debtor and debt.creditor == creditor and debt.amount > 0
        ),
        key=lambda debt: debt.fact_key,
    )
    payment = payment_for(debts, debtor=debtor, creditor=creditor, value=value)

    if not matching or value == 0:
        assert payment is None
        return

    assert payment is not None
    selected = matching[0]
    assert payment.debt.fact_key == selected.fact_key
    assert payment.paid > 0
    assert payment.paid == min(selected.amount, value)
    assert payment.paid <= payment.debt.amount
    assert payment.amount_after == payment.debt.amount - payment.paid
    assert payment.closed == (payment.amount_after == 0)

    # Deterministic, order-independent and duplicate-safe.
    assert payment_for(debts, debtor=debtor, creditor=creditor, value=value) == payment
    assert (
        payment_for(list(reversed(debts)), debtor=debtor, creditor=creditor, value=value) == payment
    )
    rotated = debts[1:] + debts[:1]
    assert payment_for(rotated, debtor=debtor, creditor=creditor, value=value) == payment


@settings(derandomize=True, database=None, deadline=None, max_examples=60)
@given(
    actor=st.sampled_from(("kael", "barris", "marta")),
    co_located=st.lists(st.sampled_from(("kael", "barris", "marta", "ilse", "")), max_size=6),
    creditors=st.lists(st.sampled_from(("kael", "barris", "marta", "ilse", "")), max_size=4),
)
def test_resolve_give_recipient_is_unambiguous_deterministic_and_order_independent(
    actor: str, co_located: list[str], creditors: list[str]
) -> None:
    """INV-GIVE-1: ``resolve_give_recipient`` returns None or a non-actor co-located agent; a
    sole preferred debt creditor wins; otherwise a sole other co-located candidate wins; zero
    or >= 2 ambiguous candidates return None; the result is independent of input order and
    duplicate entries."""
    candidates = sorted({agent for agent in co_located if agent and agent != actor})
    preferred = sorted(set(candidates) & {agent for agent in creditors if agent})
    result = resolve_give_recipient(actor, co_located, creditors)

    if len(preferred) == 1:
        assert result == preferred[0]
    elif len(candidates) == 1:
        assert result == candidates[0]
    else:
        assert result is None

    assert result is None or (result != actor and result in candidates)

    # Deterministic and order/duplicate-insensitive.
    assert resolve_give_recipient(actor, co_located, creditors) == result
    assert (
        resolve_give_recipient(actor, list(reversed(co_located)), list(reversed(creditors)))
        == result
    )
    assert resolve_give_recipient(actor, co_located + co_located, creditors + creditors) == result


# --------------------------------------------------------------------------- character


_MOOD = st.floats(min_value=-3.0, max_value=3.0, allow_nan=False, allow_infinity=False)
_UNIT = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)


@settings(derandomize=True, database=None, deadline=None, max_examples=80)
@given(
    mood=_MOOD,
    energy=_UNIT,
    was_active=st.booleans(),
    spoke_target_of_agent=st.booleans(),
    completed_task_by_agent=st.booleans(),
)
def test_character_tick_is_bounded_rounded_and_deterministic(
    mood: float,
    energy: float,
    was_active: bool,
    spoke_target_of_agent: bool,
    completed_task_by_agent: bool,
) -> None:
    """INV-CHAR-1: for finite state (energy in [0,1]) ``character_tick`` keeps mood' in [-1,1]
    and energy' in [0,1], rounds every return value to 4 decimals, normalises -0.0 to 0.0, is
    deterministic, never raises energy for an active agent, never lowers energy for a resting
    agent, and keeps mood_delta consistent with mood' - mood within 4-decimal rounding
    (abs((mood + delta) - mood') <= 1e-4)."""
    args = dict(
        was_active=was_active,
        spoke_target_of_agent=spoke_target_of_agent,
        completed_task_by_agent=completed_task_by_agent,
    )
    mood_prime, energy_prime, mood_delta = character_tick(mood, energy, **args)

    assert -1.0 <= mood_prime <= 1.0
    assert 0.0 <= energy_prime <= 1.0
    for value in (mood_prime, energy_prime, mood_delta):
        assert value == round(value, 4)
        assert str(value) != "-0.0"

    if was_active:
        assert energy_prime <= energy
    else:
        assert energy_prime >= energy

    assert abs((mood + mood_delta) - mood_prime) <= 1e-4
    assert character_tick(mood, energy, **args) == (mood_prime, energy_prime, mood_delta)


@settings(derandomize=True, database=None, deadline=None, max_examples=60)
@given(
    mood=_MOOD,
    energy=_UNIT,
    social=_UNIT,
    purpose=_UNIT,
    was_active=st.booleans(),
    spoke_target_of_agent=st.booleans(),
    completed_task_by_agent=st.booleans(),
    spoke_involved=st.booleans(),
    began_task=st.booleans(),
    completed_task=st.booleans(),
)
def test_character_needs_tick_extends_character_tick_with_bounded_needs(
    mood: float,
    energy: float,
    social: float,
    purpose: float,
    was_active: bool,
    spoke_target_of_agent: bool,
    completed_task_by_agent: bool,
    spoke_involved: bool,
    began_task: bool,
    completed_task: bool,
) -> None:
    """INV-CHAR-2: ``character_needs_tick`` returns mood'/energy'/mood_delta exactly equal to
    ``character_tick`` for the same args, keeps social' and purpose' in [0,1], rounds all five
    values to 4 decimals, normalises -0.0 to 0.0, and is deterministic."""
    tick_args = dict(
        was_active=was_active,
        spoke_target_of_agent=spoke_target_of_agent,
        completed_task_by_agent=completed_task_by_agent,
    )
    needs_args = dict(
        **tick_args,
        spoke_involved=spoke_involved,
        began_task=began_task,
        completed_task=completed_task,
    )
    result = character_needs_tick(mood, energy, social, purpose, **needs_args)
    assert len(result) == 5
    mood_prime, energy_prime, mood_delta, social_prime, purpose_prime = result

    assert (mood_prime, energy_prime, mood_delta) == character_tick(mood, energy, **tick_args)
    assert 0.0 <= social_prime <= 1.0
    assert 0.0 <= purpose_prime <= 1.0
    for value in result:
        assert value == round(value, 4)
        assert str(value) != "-0.0"

    assert character_needs_tick(mood, energy, social, purpose, **needs_args) == result


# --------------------------------------------------------------------------- day clock


_PHASE_INDEX = {phase: index for index, phase in enumerate(PHASES)}


def _absolute_phase_ordinal(tick: int, tpd: int) -> int:
    day = day_for(tick, ticks_per_day=tpd)
    phase = phase_for(tick, ticks_per_day=tpd)
    return day * 4 + _PHASE_INDEX[phase]


@settings(derandomize=True, database=None, deadline=None, max_examples=80)
@given(tpd=_VALID_TPD, tick=st.integers(min_value=0, max_value=5000))
def test_day_clock_is_total_and_phase_window_contains_tick(tpd: int, tick: int) -> None:
    """INV-CLOCK-1: for every valid ``ticks_per_day`` (4..240, divisible by 4) and tick >= 0,
    day_for >= 1, phase_for is in PHASES, the inclusive phase_window satisfies
    start <= tick <= end, has length ticks_per_day // 4 and lies entirely in the same day."""
    day = day_for(tick, ticks_per_day=tpd)
    phase = phase_for(tick, ticks_per_day=tpd)
    start, end = phase_window(tick, ticks_per_day=tpd)

    assert day >= 1
    assert phase in PHASES
    assert start <= tick <= end
    assert end - start + 1 == tpd // 4
    assert day_for(start, ticks_per_day=tpd) == day
    assert day_for(end, ticks_per_day=tpd) == day


@settings(derandomize=True, database=None, deadline=None, max_examples=60)
@given(
    tpd=_VALID_TPD,
    tick=st.integers(min_value=0, max_value=5000),
    step=st.integers(min_value=0, max_value=500),
)
def test_day_clock_day_and_phase_ordinal_are_monotonic(tpd: int, tick: int, step: int) -> None:
    """INV-CLOCK-2: ``day_for`` is monotonically nondecreasing with the absolute tick, and the
    absolute phase ordinal (day * 4 + phase index) is monotonically nondecreasing as well."""
    later = tick + step
    assert day_for(later, ticks_per_day=tpd) >= day_for(tick, ticks_per_day=tpd)
    assert _absolute_phase_ordinal(later, tpd) >= _absolute_phase_ordinal(tick, tpd)


@settings(derandomize=True, database=None, deadline=None, max_examples=60)
@given(tpd=_VALID_TPD, day=st.integers(min_value=1, max_value=300))
def test_day_end_tick_is_inclusive_and_adjacent_to_next_day(tpd: int, day: int) -> None:
    """INV-CLOCK-3: ``day_end_tick(day)`` equals (day-1)*tpd + tpd - 1, has day_for == day and
    phase == the last phase, and ``day_end_tick(day) + 1`` starts day ``day + 1`` in the first
    phase."""
    end = day_end_tick(day, ticks_per_day=tpd)
    assert end == (day - 1) * tpd + tpd - 1
    assert day_for(end, ticks_per_day=tpd) == day
    assert phase_for(end, ticks_per_day=tpd) == PHASES[-1]
    assert day_for(end + 1, ticks_per_day=tpd) == day + 1
    assert phase_for(end + 1, ticks_per_day=tpd) == PHASES[0]


_INVALID_TICKS = st.one_of(
    st.integers(min_value=-1000, max_value=-1),
    st.booleans(),
    st.sampled_from(["0", 1.5, None]),
)
_INVALID_DAYS = st.one_of(
    st.integers(min_value=-1000, max_value=0),
    st.booleans(),
    st.sampled_from(["1", 1.5, None]),
)
_INVALID_TPD = st.one_of(
    st.integers(min_value=-40, max_value=3),
    st.integers(min_value=5, max_value=239).filter(lambda value: value % 4 != 0),
    st.integers(min_value=241, max_value=400),
    st.booleans(),
    st.sampled_from([2.0, "20", None]),
)


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(tick=_INVALID_TICKS)
def test_day_clock_rejects_invalid_ticks_with_value_error(tick: object) -> None:
    """INV-CLOCK-4a: negative, non-int and bool ticks raise ValueError in day_for, phase_for
    and phase_window (bool is rejected even though it is an int subclass)."""
    for func in (day_for, phase_for, phase_window):
        with pytest.raises(ValueError):
            func(tick)  # type: ignore[arg-type]


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(day=_INVALID_DAYS)
def test_day_clock_rejects_invalid_days_with_value_error(day: object) -> None:
    """INV-CLOCK-4b: days that are non-int, bool or < 1 raise ValueError in day_end_tick,
    daily_task_key and plan_daily_task."""
    with pytest.raises(ValueError):
        day_end_tick(day)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        daily_task_key(day, "kael")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        plan_daily_task(0, day, "kael", None)  # type: ignore[arg-type]


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(tpd=_INVALID_TPD)
def test_day_clock_rejects_invalid_ticks_per_day_with_value_error(tpd: object) -> None:
    """INV-CLOCK-4c: non-int, bool, out-of-range or non-divisible-by-4 ``ticks_per_day`` values
    raise ValueError in validate_ticks_per_day and in every clock/planner helper."""
    with pytest.raises(ValueError):
        validate_ticks_per_day(tpd)
    for func in (day_for, phase_for, phase_window):
        with pytest.raises(ValueError):
            func(0, ticks_per_day=tpd)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        day_end_tick(1, ticks_per_day=tpd)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        plan_daily_task(0, 1, "kael", None, ticks_per_day=tpd)  # type: ignore[arg-type]


@settings(derandomize=True, database=None, deadline=None, max_examples=80)
@given(
    tpd=_VALID_TPD,
    dpy=_VALID_DPY,
    tick=st.integers(min_value=0, max_value=100_000),
)
def test_calendar_year_day_of_year_and_season_invariants(tpd: int, dpy: int, tick: int) -> None:
    """INV-CLOCK-5: for valid day/year lengths and any non-negative tick, year_for >= 1,
    1 <= day_of_year <= days_per_year, season_for is one of SEASONS in a four-equal-quarter
    mapping, ``(year-1)*dpy + day_of_year == day_for``, and one year later moves exactly one
    year forward with the same day-of-year."""
    from socius_engine.domain.day_clock import (
        SEASONS,
        day_of_year,
        season_for,
        validate_days_per_year,
        year_for,
    )

    assert validate_days_per_year(dpy) == dpy
    year = year_for(tick, ticks_per_day=tpd, days_per_year=dpy)
    doy = day_of_year(tick, ticks_per_day=tpd, days_per_year=dpy)
    season = season_for(tick, ticks_per_day=tpd, days_per_year=dpy)
    assert year >= 1
    assert 1 <= doy <= dpy
    assert season in SEASONS
    assert season == SEASONS[(doy - 1) // (dpy // 4)]
    assert (year - 1) * dpy + doy == day_for(tick, ticks_per_day=tpd)
    year_ticks = dpy * tpd
    assert year_for(tick + year_ticks, ticks_per_day=tpd, days_per_year=dpy) == year + 1
    assert day_of_year(tick + year_ticks, ticks_per_day=tpd, days_per_year=dpy) == doy
    assert season_for(tick + year_ticks, ticks_per_day=tpd, days_per_year=dpy) == season


@settings(derandomize=True, database=None, deadline=None, max_examples=80)
@given(tick=st.integers(min_value=0, max_value=10_000), tpd=_VALID_TPD)
def test_calendar_hour_and_night_are_total(tick: int, tpd: int) -> None:
    """INV-CLOCK-6: hour_of_day is always an int in 0..23, periodic within a day, and
    is_night returns a bool for every valid tick/config (including midnight-wrapping windows)."""
    from socius_engine.domain.day_clock import hour_of_day, is_night

    hour = hour_of_day(tick, ticks_per_day=tpd)
    assert isinstance(hour, int) and not isinstance(hour, bool)
    assert 0 <= hour <= 23
    assert hour_of_day(tick + tpd, ticks_per_day=tpd) == hour
    for start, end in ((21, 5), (0, 6), (22, 3)):
        assert isinstance(
            is_night(tick, ticks_per_day=tpd, night_start_hour=start, night_end_hour=end), bool
        )


@settings(derandomize=True, database=None, deadline=None, max_examples=80)
@given(
    session_seed=st.integers(min_value=-1_000_000, max_value=1_000_000),
    day=st.integers(min_value=1, max_value=50),
    agent=st.sampled_from(_AGENT_NAMES),
    refs=_FIXTURE_REFS,
    tpd=_VALID_TPD,
)
def test_plan_daily_task_is_deterministic_and_well_formed(
    session_seed: int, day: int, agent: str, refs: dict[str, list[str]], tpd: int
) -> None:
    """INV-PLAN-1: ``plan_daily_task`` is deterministic for the same inputs; the free archetype
    and missing talk/visit targets yield None; any returned plan has
    task_key == daily_task_key(day, agent), assignee == agent, day == day,
    due_tick == day_end_tick(day, ticks_per_day=tpd), a non-free archetype in DAILY_ARCHETYPES
    and a target drawn from the fixture refs (talk never targets the agent itself)."""
    plan = plan_daily_task(session_seed, day, agent, refs, ticks_per_day=tpd)
    assert plan_daily_task(session_seed, day, agent, refs, ticks_per_day=tpd) == plan

    expected_archetype = make_rng(derive_seed(session_seed, day, agent)).choice(DAILY_ARCHETYPES)
    coerced_agents = sorted(set(refs["agents"]))
    coerced_locations = sorted(set(refs["locations"]))
    talk_eligible = [name for name in coerced_agents if name != agent]

    if expected_archetype == "free":
        assert plan is None
        return
    if expected_archetype == "talk" and not talk_eligible:
        assert plan is None
        return
    if expected_archetype == "visit" and not coerced_locations:
        assert plan is None
        return

    assert plan is not None
    assert plan.task_key == daily_task_key(day, agent)
    assert plan.assignee == agent
    assert plan.day == day
    assert plan.due_tick == day_end_tick(day, ticks_per_day=tpd)
    assert plan.archetype in DAILY_ARCHETYPES
    assert plan.archetype == expected_archetype
    assert plan.archetype != "free"
    assert plan.target is not None
    if plan.archetype == "talk":
        assert plan.target in coerced_agents
        assert plan.target != agent
    else:
        assert plan.target in coerced_locations


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(
    session_seed=st.integers(min_value=-1_000_000, max_value=1_000_000),
    day=st.integers(min_value=1, max_value=50),
    agent=st.sampled_from(_AGENT_NAMES),
    refs=_FIXTURE_REFS,
    tpd=_VALID_TPD,
    open_planner_tasks=st.integers(min_value=PLANNER_MAX_OPEN, max_value=PLANNER_MAX_OPEN + 5),
)
def test_plan_daily_task_is_none_when_key_exists_or_open_cap_reached(
    session_seed: int,
    day: int,
    agent: str,
    refs: dict[str, list[str]],
    tpd: int,
    open_planner_tasks: int,
) -> None:
    """INV-PLAN-2: an already-present daily task key yields None (idempotent) and
    open_planner_tasks >= PLANNER_MAX_OPEN yields None (cap); an unrelated existing key does
    not suppress an otherwise valid plan."""
    key = daily_task_key(day, agent)
    assert (
        plan_daily_task(session_seed, day, agent, refs, existing_keys=[key], ticks_per_day=tpd)
        is None
    )
    assert (
        plan_daily_task(
            session_seed,
            day,
            agent,
            refs,
            existing_keys=("t_other", key),
            ticks_per_day=tpd,
        )
        is None
    )
    assert (
        plan_daily_task(
            session_seed,
            day,
            agent,
            refs,
            open_planner_tasks=open_planner_tasks,
            ticks_per_day=tpd,
        )
        is None
    )

    plain = plan_daily_task(session_seed, day, agent, refs, ticks_per_day=tpd)
    if plain is not None:
        assert (
            plan_daily_task(
                session_seed,
                day,
                agent,
                refs,
                existing_keys=("t_other",),
                ticks_per_day=tpd,
            )
            == plain
        )


# --------------------------------------------------------------------------- deterministic digest


_NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
_EPOCH = datetime(2020, 1, 1, tzinfo=UTC)
_DATETIMES = st.integers(min_value=0, max_value=400_000_000).map(
    lambda seconds: _EPOCH + timedelta(seconds=seconds)
)
_SHA256 = st.text(alphabet="0123456789abcdef", min_size=64, max_size=64)
_COUNTER_DICT = st.dictionaries(
    st.sampled_from(["observe", "activate", "turns", "commit", "dispatch", "G3", "node_cas"]),
    st.integers(min_value=0, max_value=500),
    max_size=5,
)
_JSON_SCALAR = st.one_of(
    st.integers(min_value=-100, max_value=100),
    st.text(alphabet="abc", max_size=8),
    st.booleans(),
)
_JSON_DICT = st.dictionaries(
    st.sampled_from(["verb", "target", "amount"]), _JSON_SCALAR, max_size=3
)


def _as_tuple(strategy: st.SearchStrategy[object]) -> st.SearchStrategy[tuple[object, ...]]:
    return st.lists(strategy, max_size=3).map(tuple)


_REJECTED_ATTEMPT = st.builds(
    RejectedAttempt,
    attempt=st.integers(min_value=1, max_value=5),
    error_code=st.sampled_from(["E_SCHEMA_TYPE", "E_PARSE"]),
    error_detail=st.text(alphabet="abc 012", min_size=1, max_size=40),
    payload_sha256=st.one_of(st.none(), _SHA256),
    payload_bytes=st.integers(min_value=0, max_value=1000),
    payload_excerpt=st.one_of(st.none(), st.text(alphabet="abc", min_size=1, max_size=20)),
    truncated=st.booleans(),
    payload_source=st.sampled_from(["raw", "normalised"]),
    finish_reason=st.one_of(st.none(), st.sampled_from(["stop", "length"])),
    guard=st.one_of(st.none(), st.sampled_from(["G3", "G4", "node_cas"])),
    node=st.one_of(st.none(), st.sampled_from(["graph_version", "node_key"])),
    expected=st.one_of(
        st.none(), st.integers(0, 100), st.text(alphabet="abc", min_size=1, max_size=8)
    ),
    actual=st.one_of(
        st.none(), st.integers(0, 100), st.text(alphabet="abc", min_size=1, max_size=8)
    ),
    holder=st.one_of(st.none(), st.text(alphabet="abc", min_size=1, max_size=20)),
)
_EXTERNAL_EVENT = st.builds(
    ExternalEventRecord,
    ordinal=st.integers(min_value=0, max_value=50),
    event_id=st.uuids(),
    tick_id=st.integers(min_value=0, max_value=1000),
    occurred_at=_DATETIMES,
    actor_id=st.one_of(st.none(), st.sampled_from(["kael", "barris"])),
    target_ids=st.lists(st.sampled_from(["kael", "barris", "marta"]), max_size=2).map(tuple),
    location_id=st.one_of(st.none(), st.sampled_from(["rynek", "karczma"])),
    payload=_JSON_DICT,
    payload_sha256=st.one_of(st.none(), _SHA256),
    payload_bytes=st.integers(min_value=0, max_value=1000),
    truncated=st.booleans(),
    client_id=st.one_of(st.none(), st.sampled_from(["cli", "web"])),
    idempotency_key=st.one_of(st.none(), st.text(alphabet="abc", min_size=1, max_size=10)),
)
_INGRESS_OUTCOME = st.builds(
    ExternalEventReceipt,
    status=st.sampled_from(["accepted", "duplicate", "rejected", "deferred"]),
    client_id=st.one_of(st.none(), st.sampled_from(["cli", "web"])),
    idempotency_key=st.one_of(st.none(), st.text(alphabet="abc", min_size=1, max_size=10)),
    reason=st.one_of(st.none(), st.sampled_from(list(IngressReason))),
    event_id=st.one_of(st.none(), st.uuids()),
    tick_id=st.one_of(st.none(), st.integers(min_value=0, max_value=1000)),
    queue_depth=st.one_of(st.none(), st.integers(min_value=0, max_value=1000)),
)
_PLAYER_OUTCOME = st.builds(
    PlayerReceipt,
    kind=st.sampled_from(["dialogue", "action"]),
    player_id=st.sampled_from(["p1", "p2"]),
    agent_id=st.sampled_from(["", "kael", "barris"]),
    status=st.sampled_from(["accepted", "queued", "rejected", "deferred", "duplicate"]),
    queued=st.booleans(),
    reason=st.one_of(st.none(), st.sampled_from(["E_SCHEMA", "queue_full"])),
    detail=st.one_of(st.none(), st.text(alphabet="abc ", min_size=1, max_size=30)),
    target_tick=st.one_of(st.none(), st.integers(min_value=0, max_value=1000)),
    decision_id=st.one_of(st.none(), st.uuids()),
    context_id=st.one_of(st.none(), st.uuids()),
    turn_id=st.one_of(st.none(), st.text(alphabet="abc", min_size=1, max_size=10)),
    event_key=st.one_of(st.none(), st.text(alphabet="abc", min_size=1, max_size=10)),
)
_ADAPTER_FAILURE = st.builds(
    AdapterFailure,
    phase=st.sampled_from(
        [
            "drain_external_events",
            "get_observations",
            "apply_actions",
            "get_world_snapshot",
            "on_tick_end",
        ]
    ),
    error_type=st.sampled_from(["RuntimeError", "TimeoutError"]),
    reason=st.text(alphabet="abc ", min_size=1, max_size=40),
    timeout=st.booleans(),
)


def _command(**update: object) -> DispatchCommand:
    command = DispatchCommand(
        command_id=UUID("00000000-0000-4000-8000-000000000002"),
        tick_id=7,
        session_id="d64",
        agent_id="kael",
        decision_id=UUID("00000000-0000-4000-8000-000000000003"),
        action=WaitAction(type="WAIT", rationale="czekam", duration_ticks=1),
        commit_tx_id="d64:tick:7:commit",
        graph_version=4,
        issued_at=_NOW,
        idempotency_key="0" * 64,
    )
    return command.model_copy(update=update) if update else command


def _agent(**update: object) -> AgentTurnReport:
    report = AgentTurnReport(
        agent_id="kael",
        decision_id=None,
        cognitive_state=CognitiveState.ACTIVE,
        attempts=1,
        degraded=False,
        errors=(),
        action_type="WAIT",
        diagnostics=TurnDiagnostics(),
    )
    return report.model_copy(update=update) if update else report


def _routine(**update: object) -> RoutineRecord:
    record = RoutineRecord(tick_id=7, agent_id="kael", routine_kind="rest")
    return record.model_copy(update=update) if update else record


def _base_report(**update: object) -> TickReport:
    report = TickReport(
        session_id="d64",
        tick_id=7,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=3,
        graph_version_after=4,
        agents=(_agent(),),
        routine=(_routine(),),
        commands=(_command(),),
        trace_id="d64:tick:7",
        started_at=_NOW,
        finished_at=_NOW,
    )
    return report.model_copy(update=update) if update else report


def _set_field(field: str):
    def mutate(report: TickReport, value: object) -> TickReport:
        return report.model_copy(update={field: value})

    return mutate


def _mutate_issued_at(report: TickReport, value: object) -> TickReport:
    command = report.commands[0].model_copy(update={"issued_at": value})
    return report.model_copy(update={"commands": (command,)})


def _assert_mutations_keep_digest(data: st.DataObject, mutations: list) -> None:
    base_report = _base_report()
    base_digest = base_report.deterministic_digest()
    for label, strategy, mutate in mutations:
        value = data.draw(strategy, label=label)
        changed = mutate(base_report, value)
        assert changed.deterministic_digest() == base_digest, label


def _diagnostics_mutator(field: str):
    def mutate(report: TickReport, value: object) -> TickReport:
        agent = report.agents[0]
        diagnostics = agent.diagnostics.model_copy(update={field: value})
        changed_agent = agent.model_copy(update={"diagnostics": diagnostics})
        return report.model_copy(update={"agents": (changed_agent,)})

    return mutate


_DIAGNOSTIC_STRATEGIES = {
    "attempted_action_type": st.one_of(st.none(), st.sampled_from(["SPEAK_TO", "WAIT", "MOVE_TO"])),
    "raw_intent": st.one_of(st.none(), _JSON_DICT),
    "resolved_action": st.one_of(st.none(), _JSON_DICT),
    "rejected_attempts": _as_tuple(_REJECTED_ATTEMPT),
    "dropped_keys": st.integers(min_value=0, max_value=50),
    "dropped_key_histogram": _COUNTER_DICT,
    "hoisted_keys": st.integers(min_value=0, max_value=50),
    "hoisted_key_histogram": _COUNTER_DICT,
    "repetitions_blocked": st.integers(min_value=0, max_value=50),
    "aliased_key_histogram": _COUNTER_DICT,
    "inferred_type_histogram": _COUNTER_DICT,
    "unwrapped_action_wrapper": _COUNTER_DICT,
    "tone_unknown": st.integers(min_value=0, max_value=50),
    "dropped_proposals": st.integers(min_value=0, max_value=50),
    "dropped_proposal_reasons": _COUNTER_DICT,
    "transport_cause": st.one_of(st.none(), st.text(alphabet="abc :", min_size=1, max_size=40)),
    "finish_reason": st.one_of(st.none(), st.sampled_from(["stop", "length"])),
    "conflict_retry": st.integers(min_value=0, max_value=5),
    "repair_applications": _COUNTER_DICT,
    "target_name_repairs": st.integers(min_value=0, max_value=50),
    "appended_speech": st.dictionaries(
        st.text(alphabet="ae0123456789:", min_size=1, max_size=16),
        st.text(alphabet="abcąćę ", min_size=1, max_size=20),
        max_size=3,
    ),
}


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(data=st.data())
def test_digest_ignores_wall_clock_trace_and_tick_observability(data: st.DataObject) -> None:
    """INV-DIGEST-1: ``deterministic_digest`` is invariant to started_at, finished_at,
    trace_id, tick_duration_ms, stage_ms, conflicts, commit_tx_id, ticks_per_day, the D96
    clock-view fields (day, year, day_of_year, season, holiday, phase, hour_of_day, is_night),
    recorded_digest, arrival_errors, batch_ids and commands[*].issued_at."""
    clock_fields = (
        "day",
        "year",
        "day_of_year",
        "season",
        "holiday",
        "phase",
        "hour_of_day",
        "is_night",
    )
    for field in clock_fields:
        assert field in TickReport.model_fields, field
    mutations = [
        ("started_at", _DATETIMES, _set_field("started_at")),
        ("finished_at", _DATETIMES, _set_field("finished_at")),
        (
            "trace_id",
            st.text(alphabet="abc0123: ", min_size=1, max_size=24),
            _set_field("trace_id"),
        ),
        (
            "tick_duration_ms",
            st.integers(min_value=0, max_value=100_000),
            _set_field("tick_duration_ms"),
        ),
        ("stage_ms", _COUNTER_DICT, _set_field("stage_ms")),
        ("conflicts", _COUNTER_DICT, _set_field("conflicts")),
        (
            "commit_tx_id",
            st.one_of(st.none(), st.text(alphabet="abc0123: ", min_size=1, max_size=24)),
            _set_field("commit_tx_id"),
        ),
        ("ticks_per_day", _VALID_TPD, _set_field("ticks_per_day")),
        ("day", st.integers(min_value=1, max_value=10_000), _set_field("day")),
        ("year", st.integers(min_value=1, max_value=10_000), _set_field("year")),
        ("day_of_year", st.integers(min_value=1, max_value=400), _set_field("day_of_year")),
        (
            "season",
            st.sampled_from(["wiosna", "lato", "jesien", "zima"]),
            _set_field("season"),
        ),
        (
            "holiday",
            st.one_of(st.none(), st.sampled_from(["boze_narodzenie"])),
            _set_field("holiday"),
        ),
        (
            "phase",
            st.sampled_from(["rano", "poludnie", "wieczor", "noc"]),
            _set_field("phase"),
        ),
        ("hour_of_day", st.integers(min_value=0, max_value=23), _set_field("hour_of_day")),
        ("is_night", st.booleans(), _set_field("is_night")),
        ("recorded_digest", st.one_of(st.none(), _SHA256), _set_field("recorded_digest")),
        ("arrival_errors", st.integers(min_value=0, max_value=100), _set_field("arrival_errors")),
        (
            "batch_ids",
            st.lists(
                st.text(alphabet="ab012-", min_size=1, max_size=8), min_size=1, max_size=4
            ).map(tuple),
            _set_field("batch_ids"),
        ),
        ("commands.issued_at", _DATETIMES, _mutate_issued_at),
    ]
    _assert_mutations_keep_digest(data, mutations)


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(data=st.data())
def test_digest_ignores_system2_arrival_ingress_player_and_adapter_observability(
    data: st.DataObject,
) -> None:
    """INV-DIGEST-2: ``deterministic_digest`` is invariant to the System 2 counters, last
    error/committed/rejection reason and last rejected attempt, external events (and skipped
    count), ingress outcomes (and suppressed count), player outcomes and adapter failures."""
    mutations = [
        (
            "system2_last_rejection",
            st.one_of(st.none(), _REJECTED_ATTEMPT),
            _set_field("system2_last_rejection"),
        ),
        ("system2_rejection_reasons", _COUNTER_DICT, _set_field("system2_rejection_reasons")),
        (
            "system2_last_error",
            st.one_of(st.none(), st.text(alphabet="abc ", min_size=1, max_size=40)),
            _set_field("system2_last_error"),
        ),
        (
            "system2_last_committed",
            st.one_of(st.none(), st.text(alphabet="abc ", min_size=1, max_size=40)),
            _set_field("system2_last_committed"),
        ),
        ("external_events", _as_tuple(_EXTERNAL_EVENT), _set_field("external_events")),
        ("external_events_skipped", st.integers(0, 100), _set_field("external_events_skipped")),
        ("ingress_outcomes", _as_tuple(_INGRESS_OUTCOME), _set_field("ingress_outcomes")),
        (
            "ingress_outcomes_suppressed",
            st.integers(0, 100),
            _set_field("ingress_outcomes_suppressed"),
        ),
        ("player_outcomes", _as_tuple(_PLAYER_OUTCOME), _set_field("player_outcomes")),
        ("adapter_failures", _as_tuple(_ADAPTER_FAILURE), _set_field("adapter_failures")),
    ]
    for field in (
        "system2_calls",
        "system2_committed",
        "system2_rejected",
        "system2_errors",
        "system2_skipped",
        "system2_replayed",
    ):
        mutations.append((field, st.integers(0, 500), _set_field(field)))
    _assert_mutations_keep_digest(data, mutations)


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(data=st.data())
def test_digest_ignores_every_turn_diagnostic_field(data: st.DataObject) -> None:
    """INV-DIGEST-3: all ``TurnDiagnostics`` fields (including D95's repair_applications,
    target_name_repairs and appended_speech) are excluded as one unit from
    ``deterministic_digest``."""
    assert set(_DIAGNOSTIC_STRATEGIES) == set(TURN_DIAGNOSTIC_FIELDS)
    mutations = [
        (name, _DIAGNOSTIC_STRATEGIES[name], _diagnostics_mutator(name))
        for name in TURN_DIAGNOSTIC_FIELDS
    ]
    _assert_mutations_keep_digest(data, mutations)


_REPORT_COVERED_STRATEGIES = [
    ("status", st.sampled_from(["COMMIT", "FAILED"])),
    ("graph_version_before", st.integers(min_value=0, max_value=10_000)),
    ("graph_version_after", st.one_of(st.none(), st.integers(min_value=0, max_value=10_000))),
    ("tick_id", st.integers(min_value=0, max_value=10_000)),
    ("rng_seed", st.integers(min_value=-10_000, max_value=10_000)),
    ("degraded", st.booleans()),
    ("session_id", st.text(alphabet="abcd012", min_size=1, max_size=12)),
]


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(data=st.data())
def test_digest_is_sensitive_to_status_and_report_state(data: st.DataObject) -> None:
    """INV-DIGEST-4: ``deterministic_digest`` is sensitive to covered report state: changing
    status, graph_version_before, graph_version_after, tick_id, rng_seed, degraded or
    session_id changes the digest, while an unchanged value leaves it identical."""
    base_report = _base_report()
    base_digest = base_report.deterministic_digest()
    for field, strategy in _REPORT_COVERED_STRATEGIES:
        value = data.draw(strategy, label=field)
        changed = base_report.model_copy(update={field: value})
        if changed == base_report:
            assert changed.deterministic_digest() == base_digest, field
        else:
            assert changed.deterministic_digest() != base_digest, field


_AGENT_COVERED_STRATEGIES = [
    ("agent_id", st.text(alphabet="abcxyz", min_size=1, max_size=10)),
    (
        "action_type",
        st.one_of(st.none(), st.sampled_from(["WAIT", "SPEAK_TO", "MOVE_TO", "IMPROVISE"])),
    ),
    ("decision_id", st.one_of(st.none(), st.uuids())),
    ("cognitive_state", st.sampled_from(list(CognitiveState))),
    ("attempts", st.integers(min_value=1, max_value=6)),
    ("degraded", st.booleans()),
    ("errors", st.lists(st.text(alphabet="abc", min_size=1, max_size=10), max_size=2).map(tuple)),
    ("ttft_ms", st.one_of(st.none(), st.integers(min_value=0, max_value=10_000))),
    ("total_ms", st.one_of(st.none(), st.integers(min_value=0, max_value=10_000))),
    ("context_tokens", st.integers(min_value=0, max_value=4096)),
    (
        "structured_mode",
        st.one_of(st.none(), st.sampled_from(["json_schema", "json_object", "grammar", "none"])),
    ),
    ("prompt_hash", st.one_of(st.none(), _SHA256)),
    ("context_truncated", st.booleans()),
    ("last_error", st.one_of(st.none(), st.text(alphabet="abc ", min_size=1, max_size=20))),
]


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(data=st.data())
def test_digest_is_sensitive_to_agent_covered_fields(data: st.DataObject) -> None:
    """INV-DIGEST-5: every ``AgentTurnReport`` field outside the digest-excluded diagnostics
    sub-model is covered: changing agent_id, action_type, decision_id, cognitive_state,
    attempts, degraded, errors, timings, context_tokens, structured_mode, prompt_hash,
    context_truncated or last_error changes the digest; the action payload/diagnostics remain
    excluded (INV-DIGEST-3)."""
    base_report = _base_report()
    base_digest = base_report.deterministic_digest()
    base_agent = base_report.agents[0]
    for field, strategy in _AGENT_COVERED_STRATEGIES:
        value = data.draw(strategy, label=field)
        changed_agent = base_agent.model_copy(update={field: value})
        changed_report = base_report.model_copy(update={"agents": (changed_agent,)})
        if changed_agent == base_agent:
            assert changed_report.deterministic_digest() == base_digest, field
        else:
            assert changed_report.deterministic_digest() != base_digest, field


_ROUTINE_STRATEGIES = [
    ("tick_id", st.integers(min_value=0, max_value=1000)),
    ("agent_id", st.text(alphabet="abcxyz", min_size=1, max_size=10)),
    ("routine_kind", st.sampled_from(ROUTINE_KINDS)),
]


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(data=st.data())
def test_digest_is_sensitive_to_routine_record_content(data: st.DataObject) -> None:
    """INV-DIGEST-6: the off-stage ``routine`` records are replay state covered by
    ``deterministic_digest``: changing tick_id, agent_id or routine_kind changes the digest."""
    base_report = _base_report()
    base_digest = base_report.deterministic_digest()
    base_record = base_report.routine[0]
    for field, strategy in _ROUTINE_STRATEGIES:
        value = data.draw(strategy, label=field)
        changed_record = base_record.model_copy(update={field: value})
        changed_report = base_report.model_copy(update={"routine": (changed_record,)})
        if changed_record == base_record:
            assert changed_report.deterministic_digest() == base_digest, field
        else:
            assert changed_report.deterministic_digest() != base_digest, field


_COMMAND_FIELD_STRATEGIES = [
    ("command_id", st.uuids()),
    ("tick_id", st.integers(min_value=0, max_value=1000)),
    ("session_id", st.text(alphabet="abcxyz", min_size=1, max_size=10)),
    ("agent_id", st.text(alphabet="abcxyz", min_size=1, max_size=10)),
    ("decision_id", st.uuids()),
    (
        "action",
        st.one_of(
            st.builds(
                WaitAction,
                type=st.just("WAIT"),
                rationale=st.text(alphabet="abc", min_size=1, max_size=8),
                duration_ticks=st.integers(min_value=1, max_value=10),
            ),
            st.builds(
                SpeakTo,
                type=st.just("SPEAK_TO"),
                rationale=st.text(alphabet="abc", min_size=1, max_size=8),
                target_agent_id=st.text(alphabet="abc", min_size=1, max_size=8),
                dialogue=st.text(alphabet="abc ", min_size=1, max_size=20),
            ),
        ),
    ),
    ("commit_tx_id", st.text(alphabet="abcxyz", min_size=1, max_size=10)),
    ("graph_version", st.integers(min_value=0, max_value=1000)),
    ("idempotency_key", st.text(alphabet="0123456789abcdef", min_size=64, max_size=64)),
]


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(data=st.data())
def test_digest_is_sensitive_to_command_fields_other_than_issued_at(data: st.DataObject) -> None:
    """INV-DIGEST-7: every ``DispatchCommand`` field except issued_at is covered by
    ``deterministic_digest``: changing command_id, tick_id, session_id, agent_id, decision_id,
    action, commit_tx_id, graph_version or idempotency_key changes the digest."""
    base_report = _base_report()
    base_digest = base_report.deterministic_digest()
    base_command = base_report.commands[0]
    for field, strategy in _COMMAND_FIELD_STRATEGIES:
        value = data.draw(strategy, label=field)
        changed_command = base_command.model_copy(update={field: value})
        changed_report = base_report.model_copy(update={"commands": (changed_command,)})
        if changed_command == base_command:
            assert changed_report.deterministic_digest() == base_digest, field
        else:
            assert changed_report.deterministic_digest() != base_digest, field
