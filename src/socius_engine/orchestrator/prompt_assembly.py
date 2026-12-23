"""Prompt assembly helpers for System 1 turns.

The Polish text itself lives in :mod:`socius_engine.domain.prompts_pl`; this module assembles the
byte-identical message lists used by the turn pipeline and the repeat/repair notes.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..domain.prompts_pl import (
    QUESTION_ANSWER_CLAUSE,
    REPEAT_REPAIR_HINT,
    REPEAT_REPAIR_PROMPT_TEMPLATE,
    STRUCTURED_HINT_TEXT,
    SYSTEM_PROMPT,
)

__all__ = [
    "QUESTION_ANSWER_CLAUSE",
    "REPEAT_REPAIR_HINT",
    "STRUCTURED_HINT_TEXT",
    "SYSTEM_PROMPT",
    "build_turn_messages",
    "conflict_retry_messages",
    "repeat_repair_prompt",
]


def build_turn_messages(
    system_prompt: str, hint: str, context_text: str
) -> tuple[Mapping[str, str], ...]:
    """Build the initial system + user messages for one S1 attempt."""
    return (
        {"role": "system", "content": system_prompt + hint},
        {"role": "user", "content": context_text},
    )


def repeat_repair_prompt(attempt: int, max_attempts: int, hint: str) -> str:
    """Render the inline repeat-dialogue repair instruction byte-for-byte."""
    return REPEAT_REPAIR_PROMPT_TEMPLATE % {
        "attempt_number": attempt + 1,
        "max_attempts": max_attempts,
        "code": "E_REPEATED_DIALOGUE",
        "hint": hint,
    }


def conflict_retry_messages(
    fresh_messages: Sequence[Mapping[str, str]], note: str
) -> tuple[Mapping[str, str], Mapping[str, str]]:
    """Rebuild the system + refreshed context user message with a conflict repair note."""
    return (
        fresh_messages[0],
        {
            "role": "user",
            "content": f"{fresh_messages[-1]['content']}\n\n{note}",
        },
    )
