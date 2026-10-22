"""Task lifecycle state machine.

Statuses: ``open → in_progress → (done | failed)``, with ``blocked`` as a recoverable
intermediate state and ``cancelled`` reachable from any non-terminal state. Terminal states are
final: no resurrection (A §1.6). The gatekeeper — never the LLM — validates every transition.
"""

from __future__ import annotations

from .enums import TaskStatus

__all__ = ["ALLOWED_TRANSITIONS", "TERMINAL_STATES", "assert_transition", "can_transition"]

ALLOWED_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.OPEN: frozenset({TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED}),
    TaskStatus.IN_PROGRESS: frozenset(
        {TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.BLOCKED, TaskStatus.CANCELLED}
    ),
    TaskStatus.BLOCKED: frozenset({TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED}),
    TaskStatus.DONE: frozenset(),
    TaskStatus.FAILED: frozenset(),
    TaskStatus.CANCELLED: frozenset(),
}

TERMINAL_STATES: frozenset[TaskStatus] = frozenset(
    {TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED}
)


def can_transition(from_status: TaskStatus | str, to_status: TaskStatus | str) -> bool:
    """Return ``True`` iff ``from_status → to_status`` is a legal transition."""
    src = from_status if isinstance(from_status, TaskStatus) else TaskStatus(from_status)
    dst = to_status if isinstance(to_status, TaskStatus) else TaskStatus(to_status)
    return dst in ALLOWED_TRANSITIONS.get(src, frozenset())


def assert_transition(from_status: TaskStatus | str, to_status: TaskStatus | str) -> None:
    """Raise :class:`ValueError` on an illegal transition (surfaced as ``E_TASK_ILLEGAL_TRANSITION``)."""
    if not can_transition(from_status, to_status):
        raise ValueError(f"illegal task transition {from_status} -> {to_status}")
