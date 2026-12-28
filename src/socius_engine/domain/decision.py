"""Decision and orchestration contracts (B §7, §2.1 stages).

These are the frozen envelopes exchanged between the environment, the orchestrator, the
inference port and the gatekeeper. ``AgentDecision`` is the grammar-constrained output of
System 1; ``System2Proposal`` is the narrator's proposal, which the gatekeeper validates against
world rules before any write.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializationInfo,
    SerializerFunctionWrapHandler,
    model_serializer,
    model_validator,
)

from .actions import AgentAction, MemoryProposal, NonEmpty
from .diagnostics import TURN_DIAGNOSTIC_FIELDS, RejectedAttempt, TurnDiagnostics
from .enums import CognitiveState, JsonValue
from .routine import RoutineRecord

__all__ = [
    "SCHEMA_VERSION",
    "ActivationPlan",
    "AdapterCallPhase",
    "AdapterFailure",
    "AgentContext",
    "AgentDecision",
    "AgentTurnReport",
    "BatchResult",
    "DispatchCommand",
    "ExternalEventRecord",
    "ExternalEventReceipt",
    "IngressReason",
    "IngressStatus",
    "ObservationEvent",
    "PlayerReceipt",
    "PlayerReceiptStatus",
    "PlayerTurn",
    "PlayerTurnKind",
    "RelationshipDelta",
    "RoutineRecord",
    "Subgraph",
    "SubgraphEdge",
    "SubgraphNode",
    "TurnDiagnostics",
    "System2Proposal",
    "System2Reflection",
    "TaskProposal",
    "TaskRef",
    "TickReport",
]

SCHEMA_VERSION: Literal["1.0"] = "1.0"


class ObservationEvent(BaseModel):
    """Stage 1: an environment observation accepted by the event queue."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    event_id: UUID
    session_id: NonEmpty
    tick_id: int = Field(ge=0)
    occurred_at: datetime
    kind: Literal[
        "ENV_TICK", "AGENT_SPEECH", "OBJECT_INTERACTION", "LOCATION_CHANGE", "TASK_EVENT", "SYSTEM"
    ]
    source: Literal["adapter", "system2", "api"]
    priority: Literal[0, 1, 2] = 1
    actor_id: NonEmpty | None = None
    target_ids: tuple[NonEmpty, ...] = ()
    location_id: NonEmpty | None = None
    payload: dict[str, JsonValue] = Field(default_factory=dict, max_length=32)

    @model_validator(mode="after")
    def _check(self) -> ObservationEvent:
        if self.kind == "LOCATION_CHANGE" and not self.location_id:
            raise ValueError("location_id required for LOCATION_CHANGE")
        return self


class SubgraphNode(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    node_id: NonEmpty
    label: str
    props: dict[str, JsonValue] = Field(default_factory=dict)


class SubgraphEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    edge_id: NonEmpty
    type: str
    source_id: NonEmpty
    target_id: NonEmpty
    props: dict[str, JsonValue] = Field(default_factory=dict)


class Subgraph(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    nodes: tuple[SubgraphNode, ...]
    edges: tuple[SubgraphEdge, ...]
    root_agent_id: NonEmpty
    depth: int = Field(2, ge=1, le=3)
    graph_version: int = Field(ge=0)


class TaskRef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    task_id: NonEmpty
    title: str
    status: str


class TaskProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    title: str = Field(min_length=1, max_length=80)
    description: str | None = Field(None, max_length=400)
    assignee_id: NonEmpty | None = None
    priority: int = Field(5, ge=0, le=10)


class RelationshipDelta(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: NonEmpty
    target_id: NonEmpty
    type: NonEmpty
    trust_delta: float = Field(ge=-1, le=1)
    # D38: affinity deltas travel alongside trust deltas; default keeps existing constructors valid.
    affinity_delta: float = Field(default=0.0, ge=-1, le=1)
    reason: str = Field(max_length=400)


class AgentTurnReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    agent_id: NonEmpty
    decision_id: UUID | None = None
    cognitive_state: CognitiveState = CognitiveState.ACTIVE
    attempts: int = Field(1, ge=1)
    degraded: bool = False
    fallback_reason: str | None = None
    errors: tuple[str, ...] = ()
    ttft_ms: int | None = Field(None, ge=0)
    total_ms: int | None = Field(None, ge=0)
    context_tokens: int = Field(0, ge=0)
    action_type: str | None = None
    # Structured-output mode actually used: json_schema | json_object | grammar | none.
    structured_mode: str | None = None
    # Prompt facts: hash, truncation, event accounting, transport attempts.
    prompt_hash: str | None = None
    context_truncated: bool = False
    events_kept: int = 0
    events_dropped: int = 0
    inference_attempts: int = 0
    last_error: str | None = None
    # One observability sub-model attached as a single field; excluded from the digest as a unit.
    diagnostics: TurnDiagnostics = Field(default_factory=TurnDiagnostics)

    def __init__(self, **data: Any) -> None:
        # The flat diagnostic compatibility layer accepts legacy keyword arguments; the
        # before-validator below packs them into ``diagnostics`` and Pydantic validates the rest.
        super().__init__(**data)

    @model_validator(mode="before")
    @classmethod
    def _pack_flat_diagnostics(cls, data: Any) -> Any:
        """Accept the legacy flat diagnostic kwargs and pack them into ``diagnostics``."""
        if not isinstance(data, Mapping):
            return data
        flat = {name: data[name] for name in TURN_DIAGNOSTIC_FIELDS if name in data}
        if not flat:
            return data
        packed = dict(data)
        for name in flat:
            packed.pop(name)
        existing = packed.get("diagnostics")
        if isinstance(existing, TurnDiagnostics):
            base = existing.model_dump()
        elif isinstance(existing, Mapping):
            base = dict(existing)
        elif existing is None:
            base = {}
        else:  # let pydantic report the type error for a malformed nested value
            return packed
        base.update(flat)
        packed["diagnostics"] = base
        return packed

    @model_serializer(mode="wrap")
    def _flatten_diagnostics(
        self, handler: SerializerFunctionWrapHandler, info: SerializationInfo
    ) -> dict[str, Any]:
        """Keep the serialized report flat: diagnostic keys live at the top level."""
        data: Any = handler(self)
        if not isinstance(data, dict):
            return {}
        nested = data.pop("diagnostics", None)
        if isinstance(nested, dict):
            data.update(nested)
        return data

    def model_copy(
        self, *, update: Mapping[str, Any] | None = None, deep: bool = False
    ) -> AgentTurnReport:
        """Support flat diagnostic keys in ``model_copy(update=...)`` (compat surface)."""
        if update:
            flat = {name: update[name] for name in TURN_DIAGNOSTIC_FIELDS if name in update}
            if flat:
                rest = {k: v for k, v in update.items() if k not in flat}
                rest["diagnostics"] = self.diagnostics.model_copy(update=flat, deep=deep)
                update = rest
        return super().model_copy(update=update, deep=deep)

    # Read-only compatibility properties: callers/tests keep reading report.<diagnostic>.
    @property
    def attempted_action_type(self) -> str | None:
        return self.diagnostics.attempted_action_type

    @property
    def raw_intent(self) -> dict[str, JsonValue] | None:
        return self.diagnostics.raw_intent

    @property
    def resolved_action(self) -> dict[str, JsonValue] | None:
        return self.diagnostics.resolved_action

    @property
    def rejected_attempts(self) -> tuple[RejectedAttempt, ...]:
        return self.diagnostics.rejected_attempts

    @property
    def dropped_keys(self) -> int:
        return self.diagnostics.dropped_keys

    @property
    def dropped_key_histogram(self) -> dict[str, int]:
        return self.diagnostics.dropped_key_histogram

    @property
    def hoisted_keys(self) -> int:
        return self.diagnostics.hoisted_keys

    @property
    def hoisted_key_histogram(self) -> dict[str, int]:
        return self.diagnostics.hoisted_key_histogram

    @property
    def repetitions_blocked(self) -> int:
        return self.diagnostics.repetitions_blocked

    @property
    def aliased_key_histogram(self) -> dict[str, int]:
        return self.diagnostics.aliased_key_histogram

    @property
    def inferred_type_histogram(self) -> dict[str, int]:
        return self.diagnostics.inferred_type_histogram

    @property
    def unwrapped_action_wrapper(self) -> dict[str, int]:
        return self.diagnostics.unwrapped_action_wrapper

    @property
    def tone_unknown(self) -> int:
        return self.diagnostics.tone_unknown

    @property
    def dropped_proposals(self) -> int:
        return self.diagnostics.dropped_proposals

    @property
    def dropped_proposal_reasons(self) -> dict[str, int]:
        return self.diagnostics.dropped_proposal_reasons

    @property
    def transport_cause(self) -> str | None:
        return self.diagnostics.transport_cause

    @property
    def finish_reason(self) -> str | None:
        return self.diagnostics.finish_reason

    @property
    def conflict_retry(self) -> int:
        return self.diagnostics.conflict_retry

    @property
    def repair_applications(self) -> dict[str, int]:
        return self.diagnostics.repair_applications

    @property
    def target_name_repairs(self) -> int:
        return self.diagnostics.target_name_repairs

    @property
    def appended_speech(self) -> dict[str, str]:
        return self.diagnostics.appended_speech


class ActivationPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    state: dict[str, CognitiveState] = Field(default_factory=dict)
    active: tuple[NonEmpty, ...] = ()
    deferred: tuple[NonEmpty, ...] = ()
    stats: dict[str, int] = Field(default_factory=dict)
    reasons: dict[str, str] = Field(default_factory=dict)  # why each agent is ACTIVE/deferred


class BatchResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    batch_id: NonEmpty
    items: tuple[AgentDecision, ...] = ()
    partial_failures: int = Field(0, ge=0)


class AgentContext(BaseModel):
    """Stages 2/3 → 4: the budgeted, visibility-filtered context handed to System 1."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    context_id: UUID
    session_id: NonEmpty
    tick_id: int
    agent_id: NonEmpty
    persona: dict[str, JsonValue] = Field(default_factory=dict)
    subgraph: Subgraph
    active_tasks: tuple[TaskRef, ...] = ()
    recent_observations: tuple[ObservationEvent, ...] = ()
    known_predicates: tuple[str, ...] = ()
    context_tokens: int = Field(0, ge=0)
    token_budget: int = Field(2048, ge=1)
    cognitive_state: CognitiveState = CognitiveState.ACTIVE
    last_think_tick: int = Field(0, ge=0)
    next_think_tick: int = Field(0, ge=0)
    action_budget: int = Field(2, ge=1, le=4)
    truncated: bool = False
    prompt_hash: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def _budget(self) -> AgentContext:
        if self.context_tokens > self.token_budget:
            raise ValueError("context_tokens > token_budget")  # WN_04
        if len(self.recent_observations) > 12:
            raise ValueError("recent_observations capped at 12")
        return self


class AgentDecision(BaseModel):
    """Stage 4: grammar-constrained System 1 output (a *proposal*, never a write)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    decision_id: UUID
    session_id: NonEmpty
    tick_id: int
    agent_id: NonEmpty
    context_id: UUID
    action: AgentAction
    dialogue: str | None = Field(None, max_length=1200)
    task_ref: TaskRef | None = None
    memory_proposals: tuple[MemoryProposal, ...] = ()
    rationale: str = Field(min_length=1, max_length=600)
    confidence: float = Field(0.6, ge=0, le=1)

    @model_validator(mode="after")
    def _consistency(self) -> AgentDecision:
        # D95-D2.1: the top-level ``dialogue`` is legal on any action (spoken alongside the
        # action as an appended public ``speak`` write). ``SPEAK_TO`` keeps its required
        # ``action.dialogue`` as canonical speech; ``tone``/``private``/``introduces_as`` stay
        # SPEAK_TO-only fields on the action models (extra=forbid keeps them typed errors).
        if self.action.type in {"BEGIN_TASK", "COMPLETE_TASK"} and not self.task_ref:
            raise ValueError("task_ref required for BEGIN_TASK/COMPLETE_TASK")
        from .actions import MemoryProposalKind

        if any(p.kind is MemoryProposalKind.TRUTH_FACT for p in self.memory_proposals):
            raise ValueError(
                "the LLM may propose BELIEF/OBSERVATION only"
            )  # E_TRUTH_FACT_FORBIDDEN
        if len(self.memory_proposals) > 4:
            raise ValueError("memory_proposals capped at 4")
        return self


class DispatchCommand(BaseModel):
    """Stage 7: a validated command handed to the environment adapter."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    command_id: UUID
    tick_id: int
    session_id: NonEmpty
    agent_id: NonEmpty
    decision_id: UUID
    action: AgentAction
    commit_tx_id: str
    graph_version: int
    issued_at: datetime
    idempotency_key: str = Field(pattern=r"^[0-9a-f]{64}$")


AdapterCallPhase = Literal[
    "drain_external_events",
    "get_observations",
    "apply_actions",
    "get_world_snapshot",
    "on_tick_end",
]


class ExternalEventRecord(BaseModel):
    """D54-R1: an adapter-emitted external event recorded on the tick report."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    ordinal: int = Field(ge=0)
    event_id: UUID
    tick_id: int = Field(ge=0)
    occurred_at: datetime
    actor_id: str | None = None
    target_ids: tuple[str, ...] = ()
    location_id: str | None = None
    payload: dict[str, JsonValue] = Field(default_factory=dict, max_length=32)
    payload_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    payload_bytes: int = Field(default=0, ge=0)
    truncated: bool = False
    # D58-D4: client ingress identity/idempotency carried into the recorded evidence (additive,
    # None for legacy adapter rows and legacy host callers; digest-excluded with external_events).
    client_id: str | None = None
    idempotency_key: str | None = None


IngressStatus = Literal["accepted", "duplicate", "rejected", "deferred"]


class IngressReason(StrEnum):
    """Typed reasons attached to a client-ingress outcome receipt (D58-D4)."""

    DUPLICATE_IDEMPOTENCY_KEY = "duplicate_idempotency_key"
    QUEUE_FULL = "queue_full"
    INVALID_CLIENT_ID = "invalid_client_id"
    INVALID_IDEMPOTENCY_KEY = "invalid_idempotency_key"


class ExternalEventReceipt(BaseModel):
    """D58-D4: the outcome record for one client ``submit_external_event`` submission.

    Returned synchronously by ``SociusEngine.submit_external_event`` and attached to the next
    tick report as ``TickReport.ingress_outcomes`` (digest-excluded, like all ingress evidence).
    A ``duplicate`` receipt carries the original event identity when it is known (``event_id`` /
    ``tick_id``) and never creates a second external event.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: IngressStatus
    client_id: str | None = None
    idempotency_key: str | None = None
    reason: IngressReason | None = None
    event_id: UUID | None = None
    tick_id: int | None = Field(default=None, ge=0)
    queue_depth: int | None = Field(default=None, ge=0)


class AdapterFailure(BaseModel):
    """D54-R3: a typed, bounded record of a failed adapter call during a tick."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    phase: AdapterCallPhase
    error_type: str = Field(min_length=1, max_length=120)
    reason: str = Field(max_length=400)
    timeout: bool = False


PlayerTurnKind = Literal["dialogue", "action"]
PlayerReceiptStatus = Literal["accepted", "queued", "rejected", "deferred", "duplicate"]


class PlayerReceipt(BaseModel):
    """D59-D2/D3: typed outcome for one human participant submission.

    Returned synchronously by ``submit_player_message`` / ``submit_player_action`` and attached to
    the next tick report as :attr:`TickReport.player_outcomes` (digest-excluded diagnostics).
    ``accepted``/``queued`` means the input is queued for a tick boundary (never applied mid-tick);
    ``rejected`` carries the validator/error reason code in ``reason``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: PlayerTurnKind
    player_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(default="", max_length=80)
    status: PlayerReceiptStatus
    queued: bool = False
    reason: str | None = Field(default=None, max_length=120)
    detail: str | None = Field(default=None, max_length=400)
    target_tick: int | None = Field(default=None, ge=0)
    decision_id: UUID | None = None
    context_id: UUID | None = None
    turn_id: str | None = None
    event_key: str | None = None


class PlayerTurn(BaseModel):
    """D59-D2/D3: one recorded human participant input delivered at a tick boundary.

    ``kind='dialogue'`` is human speech (action is the target ``SpeakTo``; the actor is the player
    identity, never an Agent). ``kind='action'`` is possession of the bound ``agent_id`` through
    the ordinary validated action union. Stored per tick in session bundles so replay re-commits
    the same deterministic turn.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: PlayerTurnKind
    player_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=80)
    action: AgentAction
    private: bool = False
    decision_id: UUID
    context_id: UUID


class TickReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    session_id: NonEmpty
    tick_id: int
    status: Literal["COMMIT", "FAILED"]
    degraded: bool = False
    # D57: configured day length carried as observability; excluded from deterministic_digest().
    ticks_per_day: int = 20
    # D96: read-only logical clock view derived from tick + clock config. Each field is
    # observability, excluded from the digest.
    # D96: clock day. Observability, excluded from the digest.
    day: int = 1
    # D96: clock year. Observability, excluded from the digest.
    year: int = 1
    # D96: clock day of year. Observability, excluded from the digest.
    day_of_year: int = 1
    # D96: clock season. Observability, excluded from the digest.
    season: str = "wiosna"
    # D96: clock holiday. Observability, excluded from the digest.
    holiday: str | None = None
    # D96: clock day phase. Observability, excluded from the digest.
    phase: str = "rano"
    # D96: clock hour of day. Observability, excluded from the digest.
    hour_of_day: int = 0
    # D96: clock night flag. Observability, excluded from the digest.
    is_night: bool = False
    rng_seed: int
    graph_version_before: int
    graph_version_after: int | None = None
    agents: tuple[AgentTurnReport, ...] = ()
    # D62-D1: per-tick-stage wall-clock milliseconds for the stages
    # observe/activate/turns/commit/dispatch. Observability, excluded from the digest.
    stage_ms: dict[str, int] = Field(default_factory=dict)
    # D62-D1/D2: commit-conflict counts keyed by the guard that fired on the real commit path
    # (G3/G4, lease, node_cas, task_settled_guard, condition_*, ...). Observability, excluded
    # from the digest.
    conflicts: dict[str, int] = Field(default_factory=dict)
    cognitive_active: int = 0
    deferred_turns: int = 0
    activation_ratio: float = 0.0
    batch_partial_failures: int = 0
    dispatch_failures: int = 0
    # D49-K4: cumulative count of failed engine arrival commits (diagnostics, digest-excluded).
    arrival_errors: int = 0
    # D54-R1: adapter-emitted external events recorded at OBSERVE (diagnostics, digest-excluded).
    external_events: tuple[ExternalEventRecord, ...] = ()
    external_events_skipped: int = Field(0, ge=0)
    # D58-D4: client-ingress outcome receipts since the previous tick (diagnostics, digest-excluded).
    # The evidence journal is bounded; receipts beyond the bound are counted here (never silent).
    ingress_outcomes: tuple[ExternalEventReceipt, ...] = ()
    ingress_outcomes_suppressed: int = Field(0, ge=0)
    # D59-D2/D3: human participant receipts (dialogue/possession) applied or refused this tick.
    # Diagnostics, digest-excluded like the D58 ingress outcomes.
    player_outcomes: tuple[PlayerReceipt, ...] = ()
    # D54-R3: typed adapter call failures per phase (diagnostics, digest-excluded).
    adapter_failures: tuple[AdapterFailure, ...] = ()
    # D56: off-stage routine records for deferred agents this tick. Replay state, NOT
    # digest-excluded: covered by deterministic_digest() (a tampered record changes the digest).
    routine: tuple[RoutineRecord, ...] = ()
    # System 2 (narrator) counters, cumulative for the run (X2-T1)
    system2_calls: int = 0
    system2_committed: int = 0
    system2_rejected: int = 0
    system2_errors: int = 0
    system2_skipped: int = 0
    # Count of S2 proposals whose commit replayed from the idempotency ledger (D34).
    system2_replayed: int = 0
    system2_last_error: str | None = None
    system2_rejection_reasons: dict[str, int] = Field(default_factory=dict)
    system2_last_rejection: RejectedAttempt | None = None
    # Last accepted S2 proposal: proposal_id, kind and a redacted summary excerpt (X2-T5.1).
    # Diagnostics, not replay state: excluded from the deterministic digest.
    system2_last_committed: str | None = None
    batch_ids: tuple[str, ...] = ()
    tick_duration_ms: int = 0
    commands: tuple[DispatchCommand, ...] = ()
    # D62-D1: deterministic identity of this tick's commit group/barrier:
    # ``<session_id>:tick:<tick_id>:commit``. It is NOT a driver-assigned Neo4j transaction id;
    # it is present on every COMMIT tick and stable across replay. Observability, excluded from
    # the digest.
    commit_tx_id: str | None = None
    failure: str | None = None
    trace_id: str
    started_at: datetime
    finished_at: datetime
    # Digest recorded at write time; excluded from the digest itself (see below) so replay can
    # compare the recorded value with the recomputed one (M7-T2).
    recorded_digest: str | None = None

    def deterministic_digest(self) -> str:
        """SHA-256 over the tick's deterministic fields (no wall-clock, no trace id).

        Byte-identical replay is claimed only in the ``replay`` profile (temperature 0, fixed
        seeds); this digest excludes the fields that vary by wall clock.
        """
        import hashlib
        import json

        data = self.model_dump(
            mode="json",
            exclude={
                "started_at": True,
                "finished_at": True,
                "trace_id": True,
                "tick_duration_ms": True,
                # Stage timings, guard conflict counts and the deterministic commit-group identity.
                "stage_ms": True,
                "conflicts": True,
                "commit_tx_id": True,
                # Observability, like stage_ms; day boundaries/planner keys still move the digest.
                "ticks_per_day": True,
                # D96: read-only clock view fields are observability, not replay state.
                "day": True,
                "year": True,
                "day_of_year": True,
                "season": True,
                "holiday": True,
                "phase": True,
                "hour_of_day": True,
                "is_night": True,
                "recorded_digest": True,
                # The diagnostics sub-model is excluded as one unit: any field added to
                # TurnDiagnostics is excluded automatically (no hand-maintained nested name list).
                "agents": {"__all__": {"diagnostics"}},
                # D34-T3 (option c): S2 runs asynchronously, so its cumulative counters are
                # report observability, not replay state; excluding them keeps the digest
                # independent of S2 task completion timing.
                "system2_calls": True,
                "system2_committed": True,
                "system2_rejected": True,
                "system2_errors": True,
                "system2_skipped": True,
                "system2_replayed": True,
                "system2_last_error": True,
                "system2_rejection_reasons": True,
                "system2_last_rejection": True,
                "system2_last_committed": True,
                # D49-K4: arrival failures are observability, not replay state.
                "arrival_errors": True,
                # D54-R1/R2: recorded external ingress is observability, not replay state.
                "external_events": True,
                "external_events_skipped": True,
                # D58-D4: client-ingress receipts are observability, not replay state.
                "ingress_outcomes": True,
                "ingress_outcomes_suppressed": True,
                # D59-D2/D3: player receipts are observability, not replay state.
                "player_outcomes": True,
                # D54-R3/R2: adapter failures are observability, not replay state.
                "adapter_failures": True,
                # D81-D2: batch block ids are batch-scheduling observability, not replay state.
                "batch_ids": True,
            },
        )
        # Dispatch commands carry a wall-clock ``issued_at`` (audit only); strip it so the digest is
        # a function of the simulation state, not of when it ran.
        for command in data.get("commands", []):
            if isinstance(command, dict):
                command.pop("issued_at", None)
        canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class System2Proposal(BaseModel):
    """Narrator proposal: reflection | global event | task | relationship | truth fact."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    proposal_id: UUID
    session_id: NonEmpty
    produced_at_tick: int
    model_id: str
    kind: Literal["REFLECTION", "GLOBAL_EVENT", "TASK_CREATION", "RELATIONSHIP_DELTA", "TRUTH_FACT"]
    scope: Literal["AGENT", "WORLD"]
    agent_id: NonEmpty | None = None
    confidence: float = Field(ge=0, le=1)
    summary: str = Field(max_length=2000)
    evidence_keys: tuple[NonEmpty, ...] = ()
    status: Literal["PROPOSED", "VALIDATED", "REJECTED"] = "PROPOSED"
    payload: dict[str, JsonValue] = Field(default_factory=dict, max_length=16)


class System2Reflection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    reflection_id: UUID
    session_id: NonEmpty
    produced_at_tick: int
    scope: Literal["AGENT", "WORLD"]
    agent_id: NonEmpty | None = None
    summary: str = Field(max_length=2000)
    model_id: str
    memory_proposals: tuple[MemoryProposal, ...] = ()
    new_tasks: tuple[TaskProposal, ...] = ()
    relationship_deltas: tuple[RelationshipDelta, ...] = ()
    source_subgraph_hash: str
    confidence: float = Field(ge=0, le=1)
