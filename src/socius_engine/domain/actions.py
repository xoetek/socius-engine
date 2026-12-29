"""Agent action union and memory proposals.

This is the *output contract* for System 1: the LLM emits only ``AgentDecision`` JSON, never
Cypher or property names (B §7). The gatekeeper maps these actions onto the whitelisted write
templates (``graph/cypher/write``).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

__all__ = [
    "AcceptPartnership",
    "ActionBase",
    "AgentAction",
    "BeginTask",
    "CompleteTask",
    "DeclinePartnership",
    "Improvise",
    "Intent",
    "IntentAction",
    "InteractWith",
    "MemoryProposal",
    "MemoryProposalKind",
    "MoveTo",
    "NonEmpty",
    "PayGold",
    "ProposePartnership",
    "SpeakTo",
    "TaskActionStatus",
    "WaitAction",
]

NonEmpty = Annotated[str, StringConstraints(min_length=1, max_length=256)]


class ActionBase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rationale: str = Field(min_length=1, max_length=600)


class MoveTo(ActionBase):
    type: Literal["MOVE_TO"]
    target_location_id: NonEmpty


class SpeakTo(ActionBase):
    type: Literal["SPEAK_TO"]
    target_agent_id: NonEmpty
    dialogue: str = Field(min_length=1, max_length=1200)
    tone: Literal["neutral", "warm", "cold", "hostile", "pleading"] = "neutral"
    # D93-D4.1: optional in-dialogue name claim (1..40 chars, stripped non-blank); model-chosen,
    # never truth-checked. Absent/None means no name claim is written.
    introduces_as: str | None = Field(default=None, min_length=1, max_length=40)

    @field_validator("introduces_as", mode="before")
    @classmethod
    def _introduces_as_stripped(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class ProposePartnership(ActionBase):
    """D99: propose courtship through a ``courtship`` Event (no PARTNER edge)."""

    type: Literal["PROPOSE_PARTNERSHIP"]
    target_agent_id: NonEmpty


class AcceptPartnership(ActionBase):
    """D99: accept a pending proposal and write symmetric ``PARTNER`` edges."""

    type: Literal["ACCEPT_PARTNERSHIP"]
    target_agent_id: NonEmpty


class DeclinePartnership(ActionBase):
    """D99: decline a pending proposal through a ``courtship_declined`` Event."""

    type: Literal["DECLINE_PARTNERSHIP"]
    target_agent_id: NonEmpty


class InteractWith(ActionBase):
    type: Literal["INTERACT_WITH"]
    target_object_id: NonEmpty
    verb: Literal["TAKE", "GIVE", "OPEN", "READ", "USE", "DROP", "DESTROY"]


class PayGold(ActionBase):
    """D48 (D4 slice): transfer gold to a co-located agent through ``T20_transfer_gold``."""

    type: Literal["PAY_GOLD"]
    target_agent_id: NonEmpty
    amount: int = Field(ge=1, le=1000)

    @field_validator("amount", mode="before")
    @classmethod
    def _amount_not_bool(cls, value: object) -> object:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("amount must be an integer in 1..1000")
        return value


class TaskActionStatus(StrEnum):
    """What the model may ask for; the gatekeeper maps this onto the task FSM."""

    STARTED = "STARTED"
    PROGRESSED = "PROGRESSED"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ABANDONED = "ABANDONED"


class BeginTask(ActionBase):
    type: Literal["BEGIN_TASK"]
    task_id: NonEmpty
    status: TaskActionStatus = TaskActionStatus.STARTED


class CompleteTask(ActionBase):
    type: Literal["COMPLETE_TASK"]
    task_id: NonEmpty
    outcome: Literal["SUCCESS", "PARTIAL", "FAILED"]
    evidence: str | None = None
    status: TaskActionStatus = TaskActionStatus.COMPLETED


class WaitAction(ActionBase):
    type: Literal["WAIT"]
    duration_ticks: int = Field(1, ge=1, le=10)


class Improvise(ActionBase):
    """D51 (I1): an improvised act; records an action Event and nothing else."""

    type: Literal["IMPROVISE"]
    what: str = Field(min_length=1, max_length=200)

    @field_validator("what")
    @classmethod
    def _what_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("what must not be blank")
        return value


class Intent(BaseModel):
    """D52 (A2): structured intent resolved deterministically through the synonym table."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    verb: str = Field(min_length=1, max_length=40)
    object: NonEmpty | None = None
    target: NonEmpty | None = None
    quantity: int | None = Field(None, ge=1, le=1000)

    @field_validator("verb")
    @classmethod
    def _verb_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("verb must not be blank")
        return value

    @field_validator("object", "target")
    @classmethod
    def _ref_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("reference must not be blank")
        return value

    @field_validator("quantity", mode="before")
    @classmethod
    def _quantity_not_bool(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("quantity must be an integer in 1..1000")
        return value


class IntentAction(ActionBase):
    type: Literal["INTENT"]
    intent: Intent


AgentAction = Annotated[
    MoveTo
    | SpeakTo
    | InteractWith
    | BeginTask
    | CompleteTask
    | WaitAction
    | PayGold
    | ProposePartnership
    | AcceptPartnership
    | DeclinePartnership
    | Improvise
    | IntentAction,
    Field(discriminator="type"),
]


class MemoryProposalKind(StrEnum):
    BELIEF = "BELIEF"
    OBSERVATION = "OBSERVATION"
    TRUTH_FACT = "TRUTH_FACT"  # System 2 only


class MemoryProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    proposal_id: UUID
    kind: MemoryProposalKind = MemoryProposalKind.BELIEF
    predicate: NonEmpty = Field(
        description=('Only "KNOWS_ABOUT" is writable; any other predicate is dropped and recorded.')
    )
    target_id: NonEmpty
    statement: str = Field(max_length=400)
    confidence: float = Field(ge=0, le=1)
    evidence_event_id: NonEmpty | None = None

    @model_validator(mode="after")
    def _truth(self) -> MemoryProposal:
        if self.kind is MemoryProposalKind.TRUTH_FACT and self.evidence_event_id is None:
            raise ValueError("TRUTH_FACT requires evidence_event_id")
        return self
