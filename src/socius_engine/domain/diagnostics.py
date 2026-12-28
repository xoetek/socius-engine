"""Bounded, redacted diagnostics for rejected model attempts (X2-T2b).

A rejection without evidence is not diagnosable: "59 rejected" tells you nothing. Each failed attempt
is recorded as a :class:`RejectedAttempt` with the error, a hash and byte count of the **raw** payload,
and — only when explicitly enabled — a redacted, truncated excerpt.

Defaults are deliberately conservative: no excerpt, secrets never stored, and every diagnostic field
is excluded from ``TickReport.deterministic_digest()`` so replay stability is unaffected.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .enums import JsonValue

__all__ = [
    "RejectedAttempt",
    "TurnDiagnostics",
    "redact",
    "payload_digest",
    "summarise_payload",
    "DEFAULT_EXCERPT_CHARS",
    "MAX_EXCERPT_CHARS",
]

DEFAULT_EXCERPT_CHARS = 2048
MAX_EXCERPT_CHARS = 8192

# Anything that could carry a credential. Redaction runs before truncation, on raw text only.
_REDACTIONS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{8,}"), "Bearer [REDACTED]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{8,}"), "sk-[REDACTED]"),
    (re.compile(r"\bAKIA[0-9A-Z]{12,}\b"), "[REDACTED-AWS-KEY]"),
    (
        re.compile(
            r"(?i)\b(api[_-]?key|token|secret|password|authorization)\b\s*[:=]\s*[\"']?[^\s\"',}]{4,}"
        ),
        r"\1=[REDACTED]",
    ),
)


def redact(text: str) -> str:
    """Remove credential-shaped substrings from an excerpt."""
    redacted = text
    for pattern, replacement in _REDACTIONS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def payload_digest(text: str) -> tuple[str, int]:
    """SHA-256 and byte count of the **raw** payload (never of the redacted excerpt)."""
    raw = text.encode("utf-8", errors="replace")
    return hashlib.sha256(raw).hexdigest(), len(raw)


def summarise_payload(text: str | None, *, excerpt_chars: int) -> dict[str, Any]:
    """Build the diagnostic fields for one raw payload.

    ``excerpt_chars=0`` (the default) stores no excerpt at all; the hash and byte count always
    describe the raw content so a payload can be identified without storing it.
    """
    if not text:
        return {
            "payload_sha256": None,
            "payload_bytes": 0,
            "payload_excerpt": None,
            "truncated": False,
        }
    digest, size = payload_digest(text)
    if excerpt_chars <= 0:
        return {
            "payload_sha256": digest,
            "payload_bytes": size,
            "payload_excerpt": None,
            "truncated": size > 0,
        }
    bounded = max(0, min(int(excerpt_chars), MAX_EXCERPT_CHARS))
    excerpt = redact(text[:bounded])
    return {
        "payload_sha256": digest,
        "payload_bytes": size,
        "payload_excerpt": excerpt,
        "truncated": size > bounded,
    }


class RejectedAttempt(BaseModel):
    """One failed model attempt (parse, validation, transport or gatekeeper rejection)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    attempt: int = Field(ge=1)
    error_code: str
    error_detail: str = Field(max_length=400)
    payload_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    payload_bytes: int = Field(default=0, ge=0)
    payload_excerpt: str | None = None
    truncated: bool = False
    # "raw" = provider content, "normalised" = server-side rewrite (X2-T2d)
    payload_source: str = "raw"
    finish_reason: str | None = None
    # D62-D2: structured commit-conflict detail carried from the underlying Conflict /
    # TurnRejected (guard/node/expected/actual/holder). Diagnostic only; excluded from the
    # deterministic digest with the rest of ``rejected_attempts``.
    guard: str | None = None
    node: str | None = Field(default=None, max_length=400)
    expected: int | str | None = None
    actual: int | str | None = None
    holder: str | None = Field(default=None, max_length=400)


class TurnDiagnostics(BaseModel):
    """Observability-only telemetry attached to one :class:`AgentTurnReport`.

    Every field here is diagnostic (never replay state). ``TickReport.deterministic_digest()``
    excludes this whole sub-model through the single ``diagnostics`` field, so any field added
    here is excluded by construction without touching the digest exclude list.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    # Action type the model attempted before normalisation/degradation (diagnostic only).
    attempted_action_type: str | None = None
    # Raw structured intent and the resolved typed action from the accepted attempt.
    raw_intent: dict[str, JsonValue] | None = None
    resolved_action: dict[str, JsonValue] | None = None
    # Bounded, redacted diagnostics for each failed attempt; not replay state.
    rejected_attempts: tuple[RejectedAttempt, ...] = ()
    # Envelope normalisation telemetry (dropped keys, hoists, repairs).
    dropped_keys: int = Field(0, ge=0)
    dropped_key_histogram: dict[str, int] = Field(default_factory=dict)
    hoisted_keys: int = Field(0, ge=0)
    hoisted_key_histogram: dict[str, int] = Field(default_factory=dict)
    repetitions_blocked: int = Field(0, ge=0)
    aliased_key_histogram: dict[str, int] = Field(default_factory=dict)
    inferred_type_histogram: dict[str, int] = Field(default_factory=dict)
    unwrapped_action_wrapper: dict[str, int] = Field(default_factory=dict)
    tone_unknown: int = Field(0, ge=0)
    # Invalid memory_proposals dropped at mapping time.
    dropped_proposals: int = Field(0, ge=0)
    dropped_proposal_reasons: dict[str, int] = Field(default_factory=dict)
    # Transport cause class + bounded redacted message (timeout vs 429 vs 5xx).
    transport_cause: str | None = Field(None, max_length=400)
    # Provider stop reason of the last accepted/failed attempt (``stop`` / ``length``).
    finish_reason: str | None = Field(None, max_length=40)
    # In-turn regenerations after a REGENERATE-class commit conflict (0 or 1).
    conflict_retry: int = Field(0, ge=0)
    # D95-D3.1: deterministic residual-shape repair applications by rule name
    # (e.g. ``empty_speak_to``, ``dialogue_overridden``, ``blank_dialogue_dropped``).
    repair_applications: dict[str, int] = Field(default_factory=dict)
    # D95-D3.3: unambiguous display-name/claim -> agent-key target repairs (count).
    target_name_repairs: int = Field(0, ge=0)
    # D95-D2.2: committed dialogue-on-action speech writes: event key -> spoken text (<=400).
    # The key shape is ``e_<turn>:speak:<idx>`` (T2_speak); empty when the decision carried no
    # decision-level dialogue on a non-SPEAK_TO action.
    appended_speech: dict[str, str] = Field(default_factory=dict)


TURN_DIAGNOSTIC_FIELDS: tuple[str, ...] = tuple(TurnDiagnostics.model_fields)
