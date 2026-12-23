"""Validation-repair diagnostics and text for failed System 1 attempts.

Pure formatting helpers: transport-cause classification, empty-response detection, parse/conflict
details, conflict repair note and the repair instruction that names the offending field.
"""

from __future__ import annotations

import json

from ..domain import TurnRejected, redact
from ..domain.prompts_pl import (
    CONFLICT_REPAIR_NOTE_TEMPLATE,
    EMPTY_RESPONSE_DETAIL_TEMPLATE,
    EMPTY_RESPONSE_RETRY_TEMPLATE,
    PARSE_FAILURE_DETAIL_TEMPLATE,
    REPAIR_ATTEMPT_PREFIX_TEMPLATE,
    REPAIR_DETAIL_TEMPLATE,
    REPAIR_FIELDS_TEMPLATE,
    TRANSPORT_CAUSE_TEMPLATE,
)
from ..inference.errors import RetryableError
from .turn_constants import MAX_ATTEMPTS, TRANSPORT_CAUSE_CHARS
from .turn_envelope import action_field_names

__all__ = [
    "EMPTY_RESPONSE_DETAIL_TEMPLATE",
    "EMPTY_RESPONSE_RETRY_TEMPLATE",
    "_conflict_detail",
    "_conflict_repair_note",
    "_is_empty_response",
    "_parse_failure_detail",
    "_repair_instruction",
    "transport_cause_text",
]


def transport_cause_text(exc: BaseException) -> str:
    """``<CauseClass>: <bounded redacted message>`` for the trace.

    ``InferenceClientError`` carries the last provider-side failure in ``cause``; without one the
    exception itself is the cause (``CapabilityError``). Timeout vs 429 vs 5xx must be
    distinguishable from the trace alone, so the message is redacted and truncated.
    """
    cause = getattr(exc, "cause", None)
    if not isinstance(cause, BaseException):
        cause = exc
    name = type(cause).__name__
    message = redact(str(cause)).strip()[:TRANSPORT_CAUSE_CHARS]
    return TRANSPORT_CAUSE_TEMPLATE % {"name": name, "message": message} if message else name


def _is_empty_response(exc: BaseException) -> bool:
    """True when the provider produced no content at all.

    The client retries an empty stream internally and then raises ``InferenceClientError`` with
    ``cause=RetryableError("empty response")``; that cause is a budget/latency symptom, not a
    network failure, so the turn gives it one larger-budget retry before naming it.
    """
    cause = getattr(exc, "cause", None)
    return isinstance(cause, RetryableError) and "empty response" in str(cause).lower()


def _parse_failure_detail(exc: json.JSONDecodeError, outcome: object) -> str:
    """``<json error> (finish_reason=…, completion_tokens=…)`` for an ``E_JSON_PARSE`` record.

    A cut payload must be attributable from the trace alone. ``length`` means the provider stopped
    at the token budget; ``stop``/absent with broken JSON is a model formatting failure. Neither
    value is invented when the provider did not report it.
    """
    reason = getattr(outcome, "finish_reason", None) or "none"
    tokens = getattr(outcome, "completion_tokens", None)
    tokens_text = str(tokens) if tokens is not None else "unknown"
    return PARSE_FAILURE_DETAIL_TEMPLATE % {
        "exc": exc,
        "reason": reason,
        "tokens": tokens_text,
    }


def _conflict_detail(exc: TurnRejected) -> str:
    """The rejection detail carried from the commit ``Conflict``.

    Names the guard that fired, the node key and expected/actual so the rejection record is
    actionable instead of a generic "gatekeeper rejected the turn". Delegates to
    :meth:`TurnRejected.describe` so turn and engine/S2 refusal paths share one format.
    """
    return exc.describe()


def _conflict_repair_note(detail: str) -> str:
    """The repair note appended to a regenerated turn after a REGENERATE conflict."""
    return CONFLICT_REPAIR_NOTE_TEMPLATE % {"detail": detail}


def _repair_instruction(
    attempt: int,
    report: object,
    action_type: str | None,
    max_attempts: int = MAX_ATTEMPTS,
) -> str:
    """The repair message: error code, offending JSON pointer and the action's field list.

    The pointer and the field names are what the second attempt needs to aim at; the field list
    comes from the action model itself (``action_field_names``), never from a hand-written copy.
    ``max_attempts`` defaults to ``MAX_ATTEMPTS`` so the default repair text is byte-identical
    (the interactive profile passes the smaller interactive cap).
    """
    code = getattr(getattr(report, "code", None), "value", "unknown")
    pointer = getattr(report, "json_pointer", "") or "/"
    hint = getattr(report, "repair_hint", "")
    parts = [
        REPAIR_ATTEMPT_PREFIX_TEMPLATE
        % {"attempt_number": attempt + 1, "max_attempts": max_attempts},
        REPAIR_DETAIL_TEMPLATE % {"code": code, "pointer": pointer, "hint": hint},
    ]
    fields = action_field_names(action_type)
    if fields:
        parts.append(
            REPAIR_FIELDS_TEMPLATE % {"action_type": action_type, "fields": ", ".join(fields)}
        )
    return " ".join(parts)
