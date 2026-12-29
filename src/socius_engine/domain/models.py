"""Entity models (the graph SSoT) and the decision/contract models.

``domain`` is zero-I/O: it imports no driver and never sees a session handle. These frozen
Pydantic v2 models are the single definition of what may persist in the LPG; the writer renders
them into static Cypher templates (``graph/cypher/write``) and the LLM receives only the
serialized slice (A §1.2, §1.7).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .enums import (
    AgentKind,
    AgentStatus,
    CognitiveState,
    ContradictionKind,
    ContradictionStatus,
    DispatchState,
    EventKind,
    FactStatus,
    Gender,
    ItemKind,
    LocationKind,
    Origin,
    Source,
    TaskStatus,
    Truth,
    Visibility,
)
from .ids import uuid7
from .ontology import KEY_RE, validate_key
from .predicates import is_whitelisted

__all__ = [
    "Agent",
    "Contradiction",
    "EntityBase",
    "Event",
    "Fact",
    "Item",
    "Location",
    "Migration",
    "Run",
    "Task",
    "WorldState",
]


class EntityBase(BaseModel):
    """Common fields shared by every mutable entity (A §1.3.1)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(default_factory=uuid7)
    key: str = Field(pattern=KEY_RE.pattern)
    created_tick: int = Field(0, ge=0)
    updated_tick: int = Field(0, ge=0)
    version: int = Field(1, ge=1)
    schema_version: int = 1
    source: Source = Source.WORLD_INIT
    confidence: float = Field(1.0, ge=0, le=1)
    visibility: Visibility = Visibility.PUBLIC
    owner_id: str | None = None
    writer_turn_id: str | None = None
    lease_owner: str | None = None
    lease_expires_tick: int | None = None

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)

    @model_validator(mode="after")
    def _visibility_owner(self) -> EntityBase:
        if self.visibility in {Visibility.OWNER, Visibility.GROUP, Visibility.PRIVATE} and not (
            self.owner_id
        ):
            raise ValueError("OWNER/GROUP/PRIVATE visibility requires owner_id")
        return self


class Agent(EntityBase):
    label: Literal["Agent"] = "Agent"
    name: str = Field(min_length=1, max_length=80)
    kind: AgentKind = AgentKind.NPC
    status: AgentStatus = AgentStatus.ALIVE
    role: str | None = None
    mood: float = Field(0.5, ge=-1, le=1)
    energy: float = Field(1.0, ge=0, le=1)
    gold: int = Field(0, ge=0)
    traits: tuple[str, ...] = Field(default_factory=tuple, max_length=6)
    gender: Gender
    birth_tick: int
    # D98-D1: tick at which the agent died (only set together with status='dead').
    died_tick: int | None = None
    goal_summary: str | None = Field(None, max_length=160)
    cognitive_state: CognitiveState = CognitiveState.ACTIVE
    next_think_tick: int = Field(0, ge=0)

    @field_validator("birth_tick", mode="before")
    @classmethod
    def _birth_tick(cls, value: object) -> object:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("birth_tick must be an int")
        return value

    @field_validator("died_tick", mode="before")
    @classmethod
    def _died_tick(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("died_tick must be an int or None")
        return value


class Location(EntityBase):
    label: Literal["Location"] = "Location"
    name: str = Field(min_length=1, max_length=80)
    kind: LocationKind = LocationKind.ROOM
    region: str | None = None
    description: str | None = Field(None, max_length=240)
    capacity: int | None = Field(None, ge=1)
    discovered: bool = True


class Fact(EntityBase):
    """Append-only assertion; payload fields are immutable (INV-08)."""

    label: Literal["Fact"] = "Fact"
    subject_key: str
    predicate: str
    object_key: str | None = None
    object_literal: str | None = Field(None, max_length=120)
    amount: int | None = Field(None, gt=0)
    statement: str = Field(min_length=1, max_length=240)
    confidence: float = Field(0.6, ge=0, le=1)
    source: Source = Source.LLM
    observed_tick: int = Field(0, ge=0)
    valid_from_tick: int = Field(0, ge=0)
    valid_to_tick: int | None = None
    status: FactStatus = FactStatus.ACTIVE
    turn_id: str | None = None
    evidence_event_key: str | None = None
    supersedes_key: str | None = None
    truth: Truth = Truth.OBJECTIVE
    discovered_tick: int = Field(0, ge=0)
    origin: Origin = Origin.LLM_CLAIM

    @field_validator("predicate")
    @classmethod
    def _predicate(cls, v: str) -> str:
        if not is_whitelisted(v):
            raise ValueError(f"predicate not whitelisted: {v!r}")
        return v

    @model_validator(mode="after")
    def _shape(self) -> Fact:
        if (self.object_key is None) == (self.object_literal is None):
            raise ValueError("exactly one of object_key / object_literal is required")
        if self.valid_to_tick is not None and self.valid_to_tick < self.valid_from_tick:
            raise ValueError("valid_to_tick < valid_from_tick")
        return self


class Task(EntityBase):
    label: Literal["Task"] = "Task"
    title: str = Field(min_length=1, max_length=80)
    description: str | None = Field(None, max_length=400)
    status: TaskStatus = TaskStatus.OPEN
    priority: int = Field(5, ge=0, le=10)
    assignee_key: str | None = None
    created_by: str = "world_init"
    due_tick: int | None = Field(None, ge=0)
    progress: float = Field(0.0, ge=0, le=1)
    location_key: str | None = None
    deliver_item: str | None = None


class Event(BaseModel):
    """Immutable log record (append-only; only ``dispatch_state`` changes later)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(default_factory=uuid7)
    key: str = Field(pattern=KEY_RE.pattern)
    label: Literal["Event"] = "Event"
    kind: EventKind
    tick: int = Field(ge=0)
    summary: str = Field(min_length=1, max_length=400)
    payload_json: str | None = Field(None, max_length=2048)
    actor_key: str
    location_key: str | None = None
    source: Source = Source.LLM
    dispatch_state: DispatchState = DispatchState.PENDING
    visibility: Visibility = Visibility.PUBLIC
    owner_id: str | None = None
    created_tick: int = Field(0, ge=0)
    version: int = Field(1, ge=1)

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)

    @model_validator(mode="after")
    def _visibility_owner(self) -> Event:
        if self.visibility in {Visibility.OWNER, Visibility.GROUP, Visibility.PRIVATE} and not (
            self.owner_id
        ):
            raise ValueError("OWNER/GROUP/PRIVATE visibility requires owner_id")
        return self


class Item(EntityBase):
    label: Literal["Item"] = "Item"
    name: str = Field(min_length=1, max_length=80)
    kind: ItemKind
    value: int = Field(0, ge=0)
    portable: bool = True
    description: str | None = Field(None, max_length=240)
    owner_key: str | None = None


class Contradiction(BaseModel):
    """Open review record created in the same tx as an offending claim (INV-15)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(default_factory=uuid7)
    key: str = Field(pattern=KEY_RE.pattern)
    label: Literal["Contradiction"] = "Contradiction"
    kind: ContradictionKind
    severity: int = Field(1, ge=1, le=5)
    status: ContradictionStatus = ContradictionStatus.OPEN
    detected_tick: int = Field(ge=0)
    resolved_tick: int | None = None
    resolution: str | None = None
    resolver: str | None = None

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)


class WorldState(BaseModel):
    """Singleton system node (not an :class:`Entity`)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    key: str = "world"
    tick: int = Field(0, ge=0)
    seed: int = 1337
    schema_version: int = Field(1, ge=1)
    schema_dirty: bool = False
    active_tick: int | None = None
    graph_version: int = Field(0, ge=0)  # bumps on every committed turn (C4 snapshot token)


class Migration(BaseModel):
    """Applied-migration record (``_Migration`` system node).

    ``id`` is the migration filename stem (e.g. ``"V001_constraints"``) — the stable natural
    key used for idempotency and checksum immutability.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    checksum: str = Field(pattern=r"^[0-9a-f]{64}$")
    applied_at: int = Field(ge=0)  # wall-clock ms
    duration_ms: int = Field(ge=0)
    statement_count: int = Field(ge=1)


class Run(BaseModel):
    """Run metadata (``_Run`` system node)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(default_factory=uuid7)
    seed: int = 1337
    status: Literal["running", "committed", "failed"] = "running"
    started_at: int = Field(ge=0)
    finished_at: int | None = None
