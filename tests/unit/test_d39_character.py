"""D39 pure character-dynamics tests (C2, no I/O)."""

from __future__ import annotations

import pytest

from socius_engine.domain.character import character_tick


def test_active_agent_decays_energy_by_002():
    mood, energy, delta = character_tick(
        0.0, 0.5, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert energy == pytest.approx(0.48)
    assert mood == 0.0 and delta == 0.0


def test_asleep_agent_gains_energy_by_004():
    mood, energy, delta = character_tick(
        0.0, 0.5, was_active=False, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert energy == pytest.approx(0.54)
    assert mood == 0.0 and delta == 0.0


def test_no_events_mood_drifts_five_percent_toward_zero():
    # Positive mood decays toward 0: 0.8 -> 0.8 - 0.04 = 0.76, delta -0.04.
    mood_up, _, delta_up = character_tick(
        0.8, 0.5, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert mood_up == pytest.approx(0.76)
    assert delta_up == pytest.approx(-0.04)

    # Negative mood drifts up toward 0: -0.8 -> -0.76, delta +0.04.
    mood_down, _, delta_down = character_tick(
        -0.8, 0.5, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert mood_down == pytest.approx(-0.76)
    assert delta_down == pytest.approx(0.04)


def test_speak_target_bonus_adds_015():
    mood, _, delta = character_tick(
        0.0, 0.5, was_active=True, spoke_target_of_agent=True, completed_task_by_agent=False
    )
    assert mood == pytest.approx(0.15)
    assert delta == pytest.approx(0.15)


def test_complete_task_bonus_adds_015():
    mood, _, delta = character_tick(
        0.0, 0.5, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=True
    )
    assert mood == pytest.approx(0.15)
    assert delta == pytest.approx(0.15)


def test_both_bonuses_apply_together():
    mood, _, delta = character_tick(
        0.0, 0.5, was_active=True, spoke_target_of_agent=True, completed_task_by_agent=True
    )
    assert mood == pytest.approx(0.30)
    assert delta == pytest.approx(0.30)


def test_mood_clamps_at_plus_one():
    mood, _, delta = character_tick(
        0.95, 0.5, was_active=True, spoke_target_of_agent=True, completed_task_by_agent=True
    )
    assert mood == 1.0
    assert delta == pytest.approx(0.05)

    high, _, _ = character_tick(
        1.5, 0.5, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert high == 1.0


def test_mood_clamps_at_minus_one():
    low, _, delta = character_tick(
        -1.5, 0.5, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert low == -1.0
    assert delta == pytest.approx(0.5)

    # A mood already at the floor never leaves the range on drift.
    floor, _, _ = character_tick(
        -1.0, 0.5, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert -1.0 <= floor <= 1.0


def test_energy_clamps_at_zero():
    _, energy, _ = character_tick(
        0.0, 0.01, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert energy == 0.0

    _, at_zero, _ = character_tick(
        0.0, 0.0, was_active=True, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert at_zero == 0.0


def test_energy_clamps_at_one():
    _, energy, _ = character_tick(
        0.0, 0.99, was_active=False, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert energy == 1.0

    _, at_one, _ = character_tick(
        0.0, 1.0, was_active=False, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    assert at_one == 1.0


def test_values_are_rounded_to_four_decimals():
    mood, energy, delta = character_tick(
        0.12345,
        0.333333,
        was_active=True,
        spoke_target_of_agent=False,
        completed_task_by_agent=False,
    )
    # mood: 0.12345 - 0.05*0.12345 = 0.1172775 -> 0.1173; delta -0.0061725 -> -0.0062.
    assert mood == 0.1173
    assert delta == -0.0062
    assert energy == 0.3133
    for value in (mood, energy, delta):
        assert value == round(value, 4)


def test_negative_zero_is_normalised_to_zero():
    mood, energy, delta = character_tick(
        -0.0, 0.0, was_active=False, spoke_target_of_agent=False, completed_task_by_agent=False
    )
    for value in (mood, delta):
        assert value == 0.0
        assert str(value) == "0.0"
    assert energy == 0.04


def test_character_tick_is_deterministic():
    args = dict(was_active=True, spoke_target_of_agent=True, completed_task_by_agent=False)
    first = character_tick(0.37, 0.62, **args)
    for _ in range(10):
        assert character_tick(0.37, 0.62, **args) == first


def test_flags_are_keyword_only():
    with pytest.raises(TypeError):
        character_tick(0.0, 0.5, True, False, False)  # type: ignore[misc]
