"""Provider capability contract (B §7, D §4.1; M4 gate)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

__all__ = ["InferenceCapabilities", "InferenceOutcome", "CapabilityError"]


class InferenceCapabilities(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str = "unknown"
    model: str | None = None
    supports_json_schema: bool = False
    supports_json_object: bool = False  # ``response_format={"type":"json_object"}``
    supports_grammar: bool = False
    warmup_ttft_ms: int | None = None


class InferenceOutcome(BaseModel):
    """A successful generation: content plus attempts and time-to-first-token (T1/T2)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    content: str
    attempts: int = Field(ge=1)
    ttft_ms: int | None = None
    mode: str = "none"  # json_schema | json_object | grammar | none (the mode actually used)
    # Provider stop signal and completion usage (X2-T2d): "length" means truncation, not a schema error
    finish_reason: str | None = None
    completion_tokens: int | None = None
    # D70 V5: provider-reported token usage (None when the provider did not report it; never
    # estimated). ``prompt_tokens``/``total_tokens`` travel only when the provider sent them.
    prompt_tokens: int | None = None
    total_tokens: int | None = None


class CapabilityError(RuntimeError):
    """Raised when a required structured-output capability is absent (fail fast, B §7)."""
