"""D96 pure calendar, day/night cycle and read-only clock view tests (A1-A3/A5, no I/O).

Every helper is derived from the absolute tick and explicit configuration; no wall clock, no RNG
and no storage. The read-only view is checked on a real tick report + trace snapshot too.
"""

from __future__ import annotations

import dataclasses

import pytest

from socius_engine.api import (
    ClockConfig,
    ClockView,
    TraceView,
    age_days,
    clock_for,
    day_of_year,
    holiday_for,
    hour_of_day,
    is_night,
    life_stage_for,
    season_for,
    validate_days_per_year,
    validate_night_window,
    year_for,
)
from socius_engine.domain.day_clock import (
    ADULT_AGE_YEARS,
    DAYS_PER_YEAR,
    ELDER_AGE_YEARS,
    HOLIDAYS,
    MAX_DAYS_PER_YEAR,
    MIN_DAYS_PER_YEAR,
    NIGHT_END_HOUR,
    NIGHT_START_HOUR,
    SEASONS,
    day_for,
    phase_for,
)
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

# --------------------------------------------------------------------------- constants


def test_calendar_constants_match_gate_contract() -> None:
    assert DAYS_PER_YEAR == 20
    assert MIN_DAYS_PER_YEAR == 4
    assert MAX_DAYS_PER_YEAR == 400
    assert SEASONS == ("wiosna", "lato", "jesien", "zima")
    assert NIGHT_START_HOUR == 21
    assert NIGHT_END_HOUR == 5
    assert ADULT_AGE_YEARS == 16
    assert ELDER_AGE_YEARS == 55
    assert "boze_narodzenie" in HOLIDAYS


@pytest.mark.parametrize("value", [4, 8, 12, 20, 40, 400])
def test_validate_days_per_year_accepts_multiples_of_four(value: int) -> None:
    assert validate_days_per_year(value) == value


@pytest.mark.parametrize("value", [0, 3, 5, 401, -4, True, False, "20", 20.0, None])
def test_validate_days_per_year_refuses_bad_values(value: object) -> None:
    with pytest.raises(ValueError, match="days_per_year"):
        validate_days_per_year(value)


@pytest.mark.parametrize(
    "start,end",
    [(21, 5), (0, 6), (22, 22 - 1), (23, 0), (6, 21)],
)
def test_validate_night_window_accepts_distinct_hours(start: int, end: int) -> None:
    assert validate_night_window(start, end) == (start, end)


@pytest.mark.parametrize(
    "start,end",
    [
        (5, 5),
        (-1, 5),
        (21, 24),
        (24, 5),
        (True, 5),
        (21, False),
        ("21", 5),
        (21, "5"),
        (None, 5),
        (21, 5.0),
    ],
)
def test_validate_night_window_refuses_bad_values(start: object, end: object) -> None:
    with pytest.raises(ValueError, match="night"):
        validate_night_window(start, end)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- calendar boundaries


@pytest.mark.parametrize("days_per_year", [4, 8, 20, 40])
@pytest.mark.parametrize("ticks_per_day", [4, 8, 20, 240])
def test_year_day_of_year_and_season_boundaries(days_per_year: int, ticks_per_day: int) -> None:
    year_ticks = days_per_year * ticks_per_day
    season_length = days_per_year // 4

    assert year_for(0, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 1
    assert day_of_year(0, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 1
    assert season_for(0, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == "wiosna"

    last_year1 = year_ticks - 1
    assert year_for(last_year1, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 1
    assert (
        day_of_year(last_year1, ticks_per_day=ticks_per_day, days_per_year=days_per_year)
        == days_per_year
    )
    assert season_for(last_year1, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == (
        "zima"
    )

    first_year2 = year_ticks
    assert year_for(first_year2, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 2
    assert day_of_year(first_year2, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 1
    assert (
        season_for(first_year2, ticks_per_day=ticks_per_day, days_per_year=days_per_year)
        == "wiosna"
    )
    assert (
        year_for(
            first_year2 + 3 * year_ticks,
            ticks_per_day=ticks_per_day,
            days_per_year=days_per_year,
        )
        == 5
    )

    for day_index in range(days_per_year):
        tick = day_index * ticks_per_day + ticks_per_day - 1
        assert (
            day_of_year(tick, ticks_per_day=ticks_per_day, days_per_year=days_per_year)
            == day_index + 1
        )
        assert year_for(tick, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 1
        expected_season = SEASONS[day_index // season_length]
        assert (
            season_for(tick, ticks_per_day=ticks_per_day, days_per_year=days_per_year)
            == expected_season
        )


@pytest.mark.parametrize("days_per_year", [4, 8, 20, 40])
def test_seasons_are_four_equal_quarters(days_per_year: int) -> None:
    quarter = days_per_year // 4
    assert 4 * quarter == days_per_year
    ticks_per_day = 20
    for season_index, season in enumerate(SEASONS):
        start_day = season_index * quarter + 1
        end_day = (season_index + 1) * quarter
        for doy in range(start_day, end_day + 1):
            tick = (doy - 1) * ticks_per_day
            assert (
                season_for(tick, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == season
            )


@pytest.mark.parametrize("days_per_year", [400])
@pytest.mark.parametrize("ticks_per_day", [4, 20])
def test_large_calendar_year_boundary(days_per_year: int, ticks_per_day: int) -> None:
    last = days_per_year * ticks_per_day - 1
    assert year_for(last, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 1
    assert day_of_year(last, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == (
        days_per_year
    )
    assert year_for(last + 1, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 2
    assert day_of_year(last + 1, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == 1


# --------------------------------------------------------------------------- hour + night


def test_hour_of_day_full_24_hour_cycle_at_240_ticks_per_day() -> None:
    hours = [hour_of_day(ticks, ticks_per_day=240) for ticks in range(0, 240, 10)]
    assert hours == list(range(24))
    assert {hour_of_day(ticks, ticks_per_day=240) for ticks in range(240)} == set(range(24))


def test_hour_of_day_floor_mapping_at_20_4_and_8_ticks_per_day() -> None:
    assert [hour_of_day(ticks, ticks_per_day=20) for ticks in range(20)] == [
        0,
        1,
        2,
        3,
        4,
        6,
        7,
        8,
        9,
        10,
        12,
        13,
        14,
        15,
        16,
        18,
        19,
        20,
        21,
        22,
    ]
    assert [hour_of_day(ticks, ticks_per_day=4) for ticks in range(4)] == [0, 6, 12, 18]
    assert [hour_of_day(ticks, ticks_per_day=8) for ticks in range(8)] == [
        0,
        3,
        6,
        9,
        12,
        15,
        18,
        21,
    ]
    for tpd in (4, 8, 20, 240):
        for tick in (0, 1, tpd - 1, tpd, 1000):
            value = hour_of_day(tick, ticks_per_day=tpd)
            assert 0 <= value <= 23
    assert hour_of_day(0, ticks_per_day=20) == hour_of_day(20, ticks_per_day=20)


@pytest.mark.parametrize(
    "hour,expected",
    [(0, True), (4, True), (5, False), (20, False), (21, True), (23, True)],
)
def test_is_night_default_window_boundaries_include_start_exclude_end(
    hour: int, expected: bool
) -> None:
    assert is_night(hour, ticks_per_day=24) is expected


def test_is_night_default_20_tick_day_mapping() -> None:
    # Default day length (20) and default window [21, 5), no explicit window passed:
    # tick offsets 0-4 derive hours 0-4 and 18-19 derive hours 21-22 (night),
    # while tick offsets 5-17 derive hours 6-20 (day).
    expected = [
        True,
        True,
        True,
        True,
        True,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
        True,
    ]
    assert len(expected) == 20
    assert [is_night(tick, ticks_per_day=20) for tick in range(20)] == expected
    # The same mapping repeats on the next day (tick offsets 20..39).
    assert [is_night(20 + tick, ticks_per_day=20) for tick in range(20)] == expected


def test_is_night_custom_windows_and_midnight_wrap() -> None:
    # Wrapping window [22, 3).
    for hour in (22, 23, 0, 1, 2):
        assert is_night(hour, ticks_per_day=24, night_start_hour=22, night_end_hour=3) is True
    for hour in (3, 21, 12):
        assert is_night(hour, ticks_per_day=24, night_start_hour=22, night_end_hour=3) is False
    # Non-wrapping window [2, 6).
    for hour in (2, 3, 4, 5):
        assert is_night(hour, ticks_per_day=24, night_start_hour=2, night_end_hour=6) is True
    for hour in (0, 1, 6, 23):
        assert is_night(hour, ticks_per_day=24, night_start_hour=2, night_end_hour=6) is False
    # Coarse hours at the minimum day length: 0 => midnight (night), 6 => morning.
    assert is_night(0, ticks_per_day=4) is True
    assert is_night(1, ticks_per_day=4) is False  # hour 6


# --------------------------------------------------------------------------- holiday


@pytest.mark.parametrize("days_per_year", [4, 8, 20, 40])
def test_holiday_for_is_the_last_two_days_of_the_year(days_per_year: int) -> None:
    ticks_per_day = 20
    for doy in range(1, days_per_year + 1):
        tick = (doy - 1) * ticks_per_day + (ticks_per_day - 1)
        expected = "boze_narodzenie" if doy > days_per_year - 2 else None
        assert (
            holiday_for(tick, ticks_per_day=ticks_per_day, days_per_year=days_per_year) == expected
        )
    # The same window repeats in year 2; days 1..2 are ordinary days.
    year2_start = days_per_year * ticks_per_day
    assert (
        holiday_for(year2_start, ticks_per_day=ticks_per_day, days_per_year=days_per_year) is None
    )
    holiday_start = year2_start + (days_per_year - 2) * ticks_per_day
    assert (
        holiday_for(holiday_start, ticks_per_day=ticks_per_day, days_per_year=days_per_year)
        == "boze_narodzenie"
    )


# --------------------------------------------------------------------------- age + life stage


def test_age_days_is_floor_division_by_ticks_per_day() -> None:
    assert age_days(0, 0) == 0
    assert age_days(0, 19) == 0
    assert age_days(0, 20) == 1
    assert age_days(100, 100) == 0
    assert age_days(100, 119) == 0
    assert age_days(100, 120) == 1
    assert age_days(0, 400, ticks_per_day=8) == 50


@pytest.mark.parametrize("days_per_year", [20, 400])
def test_life_stage_thresholds_child_adult_elder(days_per_year: int) -> None:
    adult_days = ADULT_AGE_YEARS * days_per_year
    elder_days = ELDER_AGE_YEARS * days_per_year
    # 15y 364d-style boundary: one day before 16 full years is still a child; at 16y adult.
    assert life_stage_for(adult_days - 1, days_per_year=days_per_year) == "child"
    assert life_stage_for(adult_days, days_per_year=days_per_year) == "adult"
    # 54y is adult; 55y is elder.
    assert life_stage_for(elder_days - 1, days_per_year=days_per_year) == "adult"
    assert life_stage_for(elder_days, days_per_year=days_per_year) == "elder"
    assert life_stage_for(0, days_per_year=days_per_year) == "child"


def test_age_and_stage_reject_invalid_and_future_inputs() -> None:
    with pytest.raises(ValueError):
        age_days(10, 9)
    # D97-D3: birth_tick may be negative (born before the world epoch).
    assert age_days(-1, 10) == 0
    assert age_days(-20, 10) == 1
    for bad in (True, False, "0", None, 1.5):
        with pytest.raises(ValueError):
            age_days(bad, 10)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            age_days(0, bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            life_stage_for(bad)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="days_per_year"):
        life_stage_for(0, days_per_year=5)


# --------------------------------------------------------------------------- config/view


@pytest.mark.parametrize(
    "kwargs",
    [
        {"ticks_per_day": 0},
        {"ticks_per_day": 5},
        {"ticks_per_day": True},
        {"ticks_per_day": "20"},
        {"days_per_year": 0},
        {"days_per_year": 3},
        {"days_per_year": 5},
        {"days_per_year": 401},
        {"days_per_year": True},
        {"days_per_year": "20"},
        {"night_start_hour": -1, "night_end_hour": 5},
        {"night_start_hour": 21, "night_end_hour": 24},
        {"night_start_hour": 5, "night_end_hour": 5},
        {"night_start_hour": True, "night_end_hour": 5},
        {"night_start_hour": "21", "night_end_hour": 5},
    ],
)
def test_clock_config_validation_failures(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        ClockConfig(**kwargs)  # type: ignore[arg-type]


def test_clock_config_and_clock_view_are_frozen() -> None:
    config = ClockConfig()
    with pytest.raises(dataclasses.FrozenInstanceError):
        config.days_per_year = 8  # type: ignore[misc]
    view = clock_for(0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        view.day = 2  # type: ignore[misc]


@pytest.mark.parametrize("tick", [0, 7, 8, 31, 32, 39, 40, 399, 400, 1000])
def test_clock_for_matches_individual_helpers_and_is_deterministic(tick: int) -> None:
    config = ClockConfig(
        ticks_per_day=8,
        days_per_year=4,
        night_start_hour=22,
        night_end_hour=6,
    )
    view = clock_for(tick, config)
    assert view == ClockView(
        day=day_for(tick, ticks_per_day=config.ticks_per_day),
        year=year_for(tick, ticks_per_day=config.ticks_per_day, days_per_year=config.days_per_year),
        day_of_year=day_of_year(
            tick, ticks_per_day=config.ticks_per_day, days_per_year=config.days_per_year
        ),
        season=season_for(
            tick, ticks_per_day=config.ticks_per_day, days_per_year=config.days_per_year
        ),
        holiday=holiday_for(
            tick, ticks_per_day=config.ticks_per_day, days_per_year=config.days_per_year
        ),
        phase=phase_for(tick, ticks_per_day=config.ticks_per_day),
        hour_of_day=hour_of_day(tick, ticks_per_day=config.ticks_per_day),
        is_night=is_night(
            tick,
            ticks_per_day=config.ticks_per_day,
            night_start_hour=config.night_start_hour,
            night_end_hour=config.night_end_hour,
        ),
    )
    assert clock_for(tick, config) == view
    assert clock_for(tick, config) == clock_for(tick, config)


def test_clock_for_none_uses_default_config() -> None:
    assert clock_for(0) == clock_for(0, ClockConfig())
    assert clock_for(0, None) == clock_for(0, ClockConfig())
    assert clock_for(0).day == 1
    assert clock_for(0).phase == "rano"
    assert clock_for(0).is_night is True  # 00:00 is inside [21, 5)
    assert clock_for(5).phase == "poludnie"


# --------------------------------------------------------------------------- read-only view


async def test_tick_report_and_world_state_snapshot_carry_read_only_clock_view(
    tmp_path,
) -> None:
    trace_path = tmp_path / "d96-clock.jsonl"
    trace = TraceWriter(trace_path)
    config = ClockConfig(
        ticks_per_day=8,
        days_per_year=4,
        night_start_hour=21,
        night_end_hour=5,
    )
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[],
        session_id="d96:clock",
        enable_planner=False,
        ticks_per_day=config.ticks_per_day,
        days_per_year=config.days_per_year,
        night_start_hour=config.night_start_hour,
        night_end_hour=config.night_end_hour,
    )
    try:
        report = await engine.run_tick(25)
    finally:
        trace.close()

    expected = clock_for(25, config)
    assert report.day == expected.day
    assert report.year == expected.year
    assert report.day_of_year == expected.day_of_year
    assert report.season == expected.season
    assert report.holiday == expected.holiday
    assert report.phase == expected.phase
    assert report.hour_of_day == expected.hour_of_day
    assert report.is_night == expected.is_night
    assert report.day == day_for(25, ticks_per_day=config.ticks_per_day)
    assert report.phase == phase_for(25, ticks_per_day=config.ticks_per_day)

    mutated = report.model_copy(
        update={
            "day": 99,
            "year": 99,
            "day_of_year": 99,
            "season": "lato",
            "holiday": None,
            "phase": "noc",
            "hour_of_day": 23,
            "is_night": False,
        }
    )
    assert mutated.deterministic_digest() == report.deterministic_digest()

    with TraceView(trace_path, session_id="d96:clock", clock_config=config) as view:
        snapshot = view.world_state()
    assert snapshot.tick == 25
    assert snapshot.day == expected.day
    assert snapshot.year == expected.year
    assert snapshot.day_of_year == expected.day_of_year
    assert snapshot.season == expected.season
    assert snapshot.holiday == expected.holiday
    assert snapshot.phase == expected.phase
    assert snapshot.hour_of_day == expected.hour_of_day
    assert snapshot.is_night == expected.is_night


async def test_world_state_snapshot_uses_the_reports_ticks_per_day_by_default(tmp_path) -> None:
    trace_path = tmp_path / "d96-default-calendar.jsonl"
    trace = TraceWriter(trace_path)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[],
        session_id="d96:clock-default",
        enable_planner=False,
        ticks_per_day=8,
        days_per_year=DAYS_PER_YEAR,
        night_start_hour=NIGHT_START_HOUR,
        night_end_hour=NIGHT_END_HOUR,
    )
    try:
        await engine.run_tick(9)
    finally:
        trace.close()
    with TraceView(trace_path, session_id="d96:clock-default") as view:
        snapshot = view.world_state()
    expected = clock_for(9, ClockConfig(ticks_per_day=8))
    assert snapshot.day == expected.day == 2
    assert snapshot.day_of_year == expected.day_of_year
    assert snapshot.season == expected.season
    assert snapshot.phase == expected.phase
    assert snapshot.hour_of_day == expected.hour_of_day
    assert snapshot.is_night == expected.is_night
