"""Shared numeric constants for the turn pipeline modules."""

from __future__ import annotations

__all__ = [
    "DIALOGUE_SIMILARITY_THRESHOLD",
    "INTERACTIVE_MAX_ATTEMPTS",
    "MAX_ATTEMPTS",
    "MAX_DECISION_TOKENS",
    "REPEAT_WINDOW_TICKS",
    "TRANSPORT_CAUSE_CHARS",
]

MAX_ATTEMPTS = 3  # 1 attempt + 2 repairs
# Interactive profile: 1 initial + 1 repair (non-interactive keeps MAX_ATTEMPTS = 3).
INTERACTIVE_MAX_ATTEMPTS = 2
MAX_DECISION_TOKENS = 1600  # JSON modes can return empty/truncated content without a budget
TRANSPORT_CAUSE_CHARS = 200  # bounded cause message (redacted before truncation)

# Repeat-dialogue policy: the window and similarity threshold are deterministic and test-pinned;
# a near-duplicate of the agent's own last utterance inside the window is a loop, not a decision.
# The window widened from 5 to 18 ticks (measured repeat gaps are 12-14 ticks) and the threshold
# lowered from 0.85 to 0.65 (measured band 0.60-0.70): a restated demand with a new tick number
# stays below the threshold and passes, a near-verbatim re-send inside the window is blocked.
REPEAT_WINDOW_TICKS = 18
DIALOGUE_SIMILARITY_THRESHOLD = 0.65
