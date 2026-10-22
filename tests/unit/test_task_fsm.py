"""Task lifecycle FSM (no resurrection, gatekeeper-validated transitions)."""

from __future__ import annotations

import pytest

from socius_engine.domain import TaskStatus, assert_transition, can_transition


def test_happy_path():
    assert can_transition(TaskStatus.OPEN, TaskStatus.IN_PROGRESS)
    assert can_transition(TaskStatus.IN_PROGRESS, TaskStatus.DONE)
    assert can_transition(TaskStatus.IN_PROGRESS, TaskStatus.FAILED)


def test_any_non_terminal_to_cancelled():
    assert can_transition(TaskStatus.OPEN, TaskStatus.CANCELLED)
    assert can_transition(TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED)
    assert can_transition(TaskStatus.BLOCKED, TaskStatus.CANCELLED)


def test_blocked_is_recoverable():
    assert can_transition(TaskStatus.IN_PROGRESS, TaskStatus.BLOCKED)
    assert can_transition(TaskStatus.BLOCKED, TaskStatus.IN_PROGRESS)


def test_no_resurrection():
    assert not can_transition(TaskStatus.DONE, TaskStatus.IN_PROGRESS)
    assert not can_transition(TaskStatus.FAILED, TaskStatus.OPEN)
    assert not can_transition(TaskStatus.CANCELLED, TaskStatus.OPEN)


def test_assert_transition_raises():
    with pytest.raises(ValueError):
        assert_transition(TaskStatus.DONE, TaskStatus.IN_PROGRESS)
    # legal transition must not raise
    assert_transition(TaskStatus.OPEN, TaskStatus.IN_PROGRESS)
