"""Validation result and error report contracts (B §6)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .decision import AgentDecision
from .enums import JsonValue
from .errors import ErrorCode, ValidationStage

__all__ = ["ValidationErrorReport", "ValidationResult"]


class ValidationErrorReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    stage: ValidationStage
    code: ErrorCode
    message: str
    json_pointer: str | None = None
    offending_value: JsonValue = None
    repair_hint: str = Field(max_length=300)
    retryable: bool = True
    attempt: int = Field(1, ge=1, le=3)
    agent_id: str | None = None


class ValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ok: bool
    decision: AgentDecision | None = None
    report: ValidationErrorReport | None = None

    @classmethod
    def pass_(cls, decision: AgentDecision) -> ValidationResult:
        return cls(ok=True, decision=decision)

    @classmethod
    def fail(
        cls,
        *,
        stage: ValidationStage,
        code: ErrorCode,
        message: str,
        json_pointer: str | None = None,
        offending_value: Any = None,
        repair_hint: str = "",
        retryable: bool = True,
        attempt: int = 1,
        agent_id: str | None = None,
    ) -> ValidationResult:
        return cls(
            ok=False,
            report=ValidationErrorReport(
                stage=stage,
                code=code,
                message=message,
                json_pointer=json_pointer,
                offending_value=offending_value,
                repair_hint=repair_hint,
                retryable=retryable,
                attempt=attempt,
                agent_id=agent_id,
            ),
        )
