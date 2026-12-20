"""D45 pure needs-model tests (N1, no I/O)."""

from __future__ import annotations

import pytest

from socius_engine.domain.character import character_needs_tick, character_tick


def _tick(
    *,
    mood: float = 0.0,
    energy: float = 0.5,
    social: float = 0.5,
    purpose: float = 0.5,
    was_active: bool = True,
    spoke_target_of_agent: bool = False,
    completed_task_by_agent: bool = False,
    spoke_involved: bool = False,
    began_task: bool = False,
    completed_task: bool = False,
) -> tuple[float, float, float, float, float]:
    return character_needs_tick(
        mood,
        energy,
        social,
        purpose,
        was_active=was_active,
        spoke_target_of_agent=spoke_target_of_agent,
        completed_task_by_agent=completed_task_by_agent,
        spoke_involved=spoke_involved,
        began_task=began_task,
        completed_task=completed_task,
    )


def test_social_decays_by_003_per_tick():
    _, _, _, social, _ = _tick(social=0.5)
    assert social == pytest.approx(0.47)

    _, _, _, next_social, _ = _tick(social=social)
    assert next_social == pytest.approx(0.44)


def test_social_speak_involvement_adds_020_once_per_tick():
    # 0.5 - 0.03 + 0.20 = 0.67.
    _, _, _, social, _ = _tick(social=0.5, spoke_involved=True)
    assert social == pytest.approx(0.67)

    # A single boolean represents speaker-or-target participation, so enabling both D39
    # speech signals alongside it still grants +0.20 only once, not +0.40.
    _, _, _, both, _ = _tick(
        social=0.5,
        spoke_involved=True,
        spoke_target_of_agent=True,
        completed_task_by_agent=False,
    )
    assert both == pytest.approx(0.67)
    assert both == social


def test_purpose_decays_by_002_per_tick():
    _, _, _, _, purpose = _tick(purpose=0.5)
    assert purpose == pytest.approx(0.48)

    _, _, _, _, next_purpose = _tick(purpose=purpose)
    assert next_purpose == pytest.approx(0.46)


def test_purpose_complete_task_adds_030():
    # 0.5 - 0.02 + 0.30 = 0.78.
    _, _, _, _, purpose = _tick(purpose=0.5, completed_task=True)
    assert purpose == pytest.approx(0.78)


def test_purpose_begin_task_adds_015():
    # 0.5 - 0.02 + 0.15 = 0.63.
    _, _, _, _, purpose = _tick(purpose=0.5, began_task=True)
    assert purpose == pytest.approx(0.63)


def test_purpose_begin_and_complete_combine_to_045():
    # 0.5 - 0.02 + 0.30 + 0.15 = 0.93.
    _, _, _, _, purpose = _tick(purpose=0.5, began_task=True, completed_task=True)
    assert purpose == pytest.approx(0.93)


def test_needs_clamp_at_zero():
    _, _, _, social, _ = _tick(social=0.02)
    assert social == 0.0

    _, _, _, social_zero, _ = _tick(social=0.0)
    assert social_zero == 0.0

    _, _, _, _, purpose = _tick(purpose=0.01)
    assert purpose == 0.0

    _, _, _, _, purpose_zero = _tick(purpose=0.0)
    assert purpose_zero == 0.0


def test_needs_clamp_at_one():
    _, _, _, social, _ = _tick(social=0.99, spoke_involved=True)
    assert social == 1.0

    _, _, _, _, purpose = _tick(purpose=0.99, completed_task=True, began_task=True)
    assert purpose == 1.0


def test_needs_are_rounded_to_four_decimals():
    _, _, _, social, purpose = _tick(social=0.333333, purpose=0.777777)
    # social: 0.333333 - 0.03 = 0.303333 -> 0.3033; purpose: 0.777777 - 0.02 = 0.757777 -> 0.7578.
    assert social == 0.3033
    assert purpose == 0.7578
    assert social == round(social, 4)
    assert purpose == round(purpose, 4)


def test_negative_zero_is_normalised_to_zero():
    _, _, _, social, purpose = _tick(social=0.03, purpose=0.02)
    assert social == 0.0 and str(social) == "0.0"
    assert purpose == 0.0 and str(purpose) == "0.0"


def test_mood_and_energy_match_d39_character_tick():
    cases = [
        dict(
            mood=0.8,
            energy=0.5,
            was_active=True,
            spoke_target_of_agent=False,
            completed_task_by_agent=False,
        ),
        dict(
            mood=-0.2,
            energy=0.9,
            was_active=False,
            spoke_target_of_agent=True,
            completed_task_by_agent=False,
        ),
        dict(
            mood=0.6,
            energy=0.8,
            was_active=True,
            spoke_target_of_agent=False,
            completed_task_by_agent=True,
        ),
        dict(
            mood=0.0,
            energy=0.0,
            was_active=True,
            spoke_target_of_agent=True,
            completed_task_by_agent=True,
        ),
    ]
    for case in cases:
        d39 = character_tick(
            case["mood"],
            case["energy"],
            was_active=case["was_active"],
            spoke_target_of_agent=case["spoke_target_of_agent"],
            completed_task_by_agent=case["completed_task_by_agent"],
        )
        mood_prime, energy_prime, mood_delta, _, _ = _tick(
            mood=case["mood"],
            energy=case["energy"],
            was_active=case["was_active"],
            spoke_target_of_agent=case["spoke_target_of_agent"],
            completed_task_by_agent=case["completed_task_by_agent"],
        )
        assert (mood_prime, energy_prime, mood_delta) == d39


def test_character_needs_tick_is_deterministic():
    kwargs = dict(
        was_active=True,
        spoke_target_of_agent=True,
        completed_task_by_agent=True,
        spoke_involved=True,
        began_task=True,
        completed_task=True,
    )
    first = character_needs_tick(0.37, 0.62, 0.41, 0.53, **kwargs)
    for _ in range(10):
        assert character_needs_tick(0.37, 0.62, 0.41, 0.53, **kwargs) == first


def test_flags_are_keyword_only():
    with pytest.raises(TypeError):
        character_needs_tick(0.0, 0.5, 0.5, 0.5, True, False, False, False, False, False)  # type: ignore[misc]
