"""Provider capability contract (B §7, D §4.1; M4 gate)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

__all__ = ["InferenceCapabilities", "CapabilityError"]


class InferenceCapabilities(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str = "unknown"
    model: str | None = None
    supports_json_schema: bool = False
    supports_grammar: bool = False
    warmup_ttft_ms: int | None = None


class CapabilityError(RuntimeError):
    """Raised when a required structured-output capability is absent (fail fast, B §7)."""
