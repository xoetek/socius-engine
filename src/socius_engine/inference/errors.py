"""Inference error taxonomy (B §7; next-gate T1)."""

from __future__ import annotations

__all__ = ["InferenceClientError", "RetryableError"]


class RetryableError(Exception):
    """Internal: the attempt should be retried (connect error, 429, 5xx, or timeout)."""


class InferenceClientError(RuntimeError):
    """Final failure after the retry budget, or a non-retryable HTTP error."""

    def __init__(self, message: str, *, attempts: int, cause: BaseException | None = None) -> None:
        super().__init__(message)
        self.attempts = attempts
        self.cause = cause
