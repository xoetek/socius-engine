"""Error taxonomy.

Every failure maps to exactly one :class:`ErrorCode` and therefore exactly one validation stage
(B §5). Codes are the wire-level contract used in traces, the API, and the degradation ladder.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

__all__ = [
    "AGENT_DEAD_REPAIR_HINT",
    "ActionBudgetExceeded",
    "COURTSHIP_INELIGIBLE_REPAIR_HINT",
    "Conflict",
    "ConflictPolicy",
    "ContextOverflow",
    "CypherLeak",
    "DuplicateTurn",
    "ErrorCode",
    "InferenceError",
    "ItemTaken",
    "LeaseHeld",
    "NO_PROPOSAL_REPAIR_HINT",
    "REPAIR_HINTS",
    "SociusError",
    "StaleSnapshot",
    "TARGET_LEFT_REPAIR_HINT",
    "TaskIllegalTransition",
    "TaskTaken",
    "TruthFactForbidden",
    "TurnRejected",
    "ValidationRejected",
    "ValidationStage",
]


class ValidationStage(StrEnum):
    JSON_PARSE = "JSON_PARSE"
    SCHEMA = "SCHEMA"
    SEMANTIC = "SEMANTIC"
    POLICY = "POLICY"
    BATCH = "BATCH"
    INFERENCE = "INFERENCE"


class ConflictPolicy(StrEnum):
    """How the gatekeeper resolves an optimistic conflict (B §4.5)."""

    LAST_WRITER_WINS = "LAST_WRITER_WINS"
    DELTA_MERGE = "DELTA_MERGE"
    FIRST_VALID_CLAIM = "FIRST_VALID_CLAIM"
    REGENERATE = "REGENERATE"
    REJECT = "REJECT"


class ErrorCode(StrEnum):
    E_JSON_PARSE = "E_JSON_PARSE"
    E_SCHEMA_MISSING_FIELD = "E_SCHEMA_MISSING_FIELD"
    E_SCHEMA_TYPE = "E_SCHEMA_TYPE"
    E_SCHEMA_ENUM = "E_SCHEMA_ENUM"
    E_UNKNOWN_ACTION = "E_UNKNOWN_ACTION"
    E_UNSUPPORTED_KIND = "E_UNSUPPORTED_KIND"
    # D41-T7: the action schema allows verbs with no write mapping; reject them as validation.
    E_VERB_UNSUPPORTED = "E_VERB_UNSUPPORTED"
    E_REF_UNKNOWN_NODE = "E_REF_UNKNOWN_NODE"
    E_REF_UNKNOWN_AGENT = "E_REF_UNKNOWN_AGENT"
    E_LOCATION_UNREACHABLE = "E_LOCATION_UNREACHABLE"
    # D49: movement realism refusals (already at destination, currently in transit).
    E_ALREADY_THERE = "E_ALREADY_THERE"
    E_IN_TRANSIT = "E_IN_TRANSIT"
    # D48: typed world-effect refusals (ownership, co-location, gold balance, task requirement).
    E_ITEM_NOT_OWNED = "E_ITEM_NOT_OWNED"
    E_NOT_CO_LOCATED = "E_NOT_CO_LOCATED"
    # D93-D3: co-located SPEAK_TO whose target's LOCATED_IN stay no longer covers the event tick.
    E_TARGET_LEFT = "E_TARGET_LEFT"
    # D98-D6: an action by or targeting a dead agent is refused typed.
    E_AGENT_DEAD = "E_AGENT_DEAD"
    # D99: courtship eligibility and pending-proposal refusals.
    E_COURTSHIP_INELIGIBLE = "E_COURTSHIP_INELIGIBLE"
    E_NO_PROPOSAL = "E_NO_PROPOSAL"
    E_GOLD_INSUFFICIENT = "E_GOLD_INSUFFICIENT"
    # D91: PAY_GOLD toward a negative-trust target is refused before any write.
    E_DISTRUST = "E_DISTRUST"
    E_TASK_REQUIREMENT_UNMET = "E_TASK_REQUIREMENT_UNMET"
    E_TASK_NOT_ASSIGNED = "E_TASK_NOT_ASSIGNED"
    E_TASK_ALREADY_DONE = "E_TASK_ALREADY_DONE"
    E_PREDICATE_NOT_ALLOWED = "E_PREDICATE_NOT_ALLOWED"
    E_SELF_TARGET = "E_SELF_TARGET"
    E_CYPHER_LEAK = "E_CYPHER_LEAK"
    E_CONTEXT_STALE = "E_CONTEXT_STALE"
    E_CONTEXT_OVERFLOW = "E_CONTEXT_OVERFLOW"
    E_CONTEXT_TIMEOUT = "E_CONTEXT_TIMEOUT"
    E_INFERENCE_TIMEOUT = "E_INFERENCE_TIMEOUT"
    E_INFERENCE_UNAVAILABLE = "E_INFERENCE_UNAVAILABLE"
    # D20-T2: the provider returned no content at all (not a timeout, not a schema failure).
    E_EMPTY_RESPONSE = "E_EMPTY_RESPONSE"
    E_VALIDATOR_TIMEOUT = "E_VALIDATOR_TIMEOUT"
    E_STALE_SNAPSHOT = "E_STALE_SNAPSHOT"
    E_COMMIT_TIMEOUT = "E_COMMIT_TIMEOUT"
    E_DUPLICATE_TURN = "E_DUPLICATE_TURN"
    E_TRUTH_FACT_FORBIDDEN = "E_TRUTH_FACT_FORBIDDEN"
    E_TASK_TAKEN = "E_TASK_TAKEN"
    E_ITEM_TAKEN = "E_ITEM_TAKEN"
    E_TASK_ILLEGAL_TRANSITION = "E_TASK_ILLEGAL_TRANSITION"
    # D47-T1: narrator/planner task cap refusal (system-narrated open task already exists).
    E_TASK_CAP_EXCEEDED = "E_TASK_CAP_EXCEEDED"
    E_LEASE_HELD = "E_LEASE_HELD"
    E_BATCH_MALFORMED = "E_BATCH_MALFORMED"
    E_ACTION_BUDGET_EXCEEDED = "E_ACTION_BUDGET_EXCEEDED"
    E_BATCH_TIMEOUT = "E_BATCH_TIMEOUT"
    E_REPEATED_DIALOGUE = "E_REPEATED_DIALOGUE"
    # D52: INTENT cannot be deterministically resolved (unmapped/missing/unknown/binding).
    E_INTENT_UNSUPPORTED = "E_INTENT_UNSUPPORTED"


TARGET_LEFT_REPAIR_HINT = (
    "target left the location before your speech; choose a co-located agent or wait"
)
AGENT_DEAD_REPAIR_HINT = "this agent is dead and can no longer act; choose a living agent"
COURTSHIP_INELIGIBLE_REPAIR_HINT = (
    "courtship requires both agents living, co-located, adult, unpartnered, "
    "with enough affinity and trust"
)
NO_PROPOSAL_REPAIR_HINT = (
    "no open courtship proposal from this agent within the courtship window; "
    "ask them to propose first"
)

# D93-D3/D98-D6: repair hints keyed by typed code (semantic validation and receipts reuse it).
REPAIR_HINTS: dict[ErrorCode, str] = {
    ErrorCode.E_TARGET_LEFT: TARGET_LEFT_REPAIR_HINT,
    ErrorCode.E_AGENT_DEAD: AGENT_DEAD_REPAIR_HINT,
    ErrorCode.E_COURTSHIP_INELIGIBLE: COURTSHIP_INELIGIBLE_REPAIR_HINT,
    ErrorCode.E_NO_PROPOSAL: NO_PROPOSAL_REPAIR_HINT,
}


class SociusError(Exception):
    """Base class carrying a stable :class:`ErrorCode` and structured context."""

    code: ErrorCode
    stage: ValidationStage = ValidationStage.POLICY

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self) -> str:  # pragma: no cover - trivial
        return f"{self.code}: {self.message}"


class Conflict(SociusError):
    """Optimistic-lock / in-tx guard failure (stale version, live lease, taken resource)."""

    stage = ValidationStage.POLICY

    def __init__(
        self,
        message: str,
        *,
        code: ErrorCode = ErrorCode.E_STALE_SNAPSHOT,
        policy: ConflictPolicy = ConflictPolicy.REGENERATE,
        expected: Any = None,
        actual: Any = None,
        holder: str | None = None,
        guard: str | None = None,
        node: str | None = None,
    ) -> None:
        self.code = code
        self.policy = policy
        # D70 R-b: the guard that fired (e.g. ``G3`` graph-version equality vs ``node_cas``),
        # the node key and expected/actual. Diagnostic only; never part of replay state.
        self.guard = guard
        self.node = node
        super().__init__(
            message,
            details={
                "expected": expected,
                "actual": actual,
                "holder": holder,
                "policy": policy.value,
                "guard": guard,
                "node": node,
            },
        )


class TurnRejected(SociusError):
    """A turn could not commit and is degraded (tick still seals)."""

    def __init__(
        self,
        code: ErrorCode,
        *,
        policy: ConflictPolicy | None = None,
        expected: Any = None,
        actual: Any = None,
        holder: str | None = None,
        guard: str | None = None,
        node: str | None = None,
    ) -> None:
        self.code = code
        self.policy = policy
        # D70 R-b: rejection detail carried from the underlying ``Conflict`` (diagnostic only).
        self.expected = expected
        self.actual = actual
        self.holder = holder
        self.guard = guard
        self.node = node
        super().__init__(
            code.value,
            details={
                "policy": policy.value if policy else None,
                "expected": expected,
                "actual": actual,
                "holder": holder,
                "guard": guard,
                "node": node,
            },
        )

    def describe(self) -> str:
        """D62-D2: the D70 R-b conflict detail string (guard/node/expected/actual[/holder])."""
        parts = [
            f"guard={self.guard or 'unknown'}",
            f"node={self.node or 'graph'}",
            f"expected={self.expected if self.expected is not None else 'none'}",
            f"actual={self.actual if self.actual is not None else 'unknown'}",
        ]
        if self.holder:
            parts.append(f"holder={self.holder}")
        return " ".join(parts)


class ValidationRejected(SociusError):
    stage = ValidationStage.SEMANTIC

    def __init__(
        self, message: str, *, code: ErrorCode = ErrorCode.E_REF_UNKNOWN_NODE, **details: Any
    ) -> None:
        self.code = code
        super().__init__(message, details=details)


class LeaseHeld(Conflict):
    def __init__(self, message: str, *, holder: str | None = None) -> None:
        super().__init__(
            message, code=ErrorCode.E_LEASE_HELD, policy=ConflictPolicy.REJECT, holder=holder
        )


class StaleSnapshot(Conflict):
    def __init__(self, message: str, *, expected: Any = None, actual: Any = None) -> None:
        super().__init__(
            message,
            code=ErrorCode.E_STALE_SNAPSHOT,
            policy=ConflictPolicy.REGENERATE,
            expected=expected,
            actual=actual,
        )


class DuplicateTurn(SociusError):
    code = ErrorCode.E_DUPLICATE_TURN


class TruthFactForbidden(SociusError):
    code = ErrorCode.E_TRUTH_FACT_FORBIDDEN


class TaskTaken(Conflict):
    def __init__(self, message: str) -> None:
        super().__init__(
            message, code=ErrorCode.E_TASK_TAKEN, policy=ConflictPolicy.FIRST_VALID_CLAIM
        )


class ItemTaken(Conflict):
    def __init__(self, message: str) -> None:
        super().__init__(
            message, code=ErrorCode.E_ITEM_TAKEN, policy=ConflictPolicy.FIRST_VALID_CLAIM
        )


class TaskIllegalTransition(ValidationRejected):
    def __init__(self, message: str) -> None:
        super().__init__(message, code=ErrorCode.E_TASK_ILLEGAL_TRANSITION)


class CypherLeak(SociusError):
    code = ErrorCode.E_CYPHER_LEAK


class ActionBudgetExceeded(SociusError):
    code = ErrorCode.E_ACTION_BUDGET_EXCEEDED


class ContextOverflow(SociusError):
    code = ErrorCode.E_CONTEXT_OVERFLOW


class InferenceError(SociusError):
    stage = ValidationStage.INFERENCE

    def __init__(
        self, message: str, *, code: ErrorCode = ErrorCode.E_INFERENCE_UNAVAILABLE
    ) -> None:
        self.code = code
        super().__init__(message)
