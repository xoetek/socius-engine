"""Validated write contracts.

The gatekeeper reduces a validated ``AgentDecision`` into a :class:`ValidatedTurn` of
:class:`ValidatedAction` instances: whitelisted action kinds, *resolved* ``(label, key)``
references (INV-01), and ``expected_version`` values copied from the retrieval snapshot's
``lock_tokens`` (A §1.6, §1.3.1). Nothing in here is free-form; every value is bound to a static
write template in ``graph/cypher/write``.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "ValidatedAction",
    "ValidatedTurn",
    "WriteActionKind",
    "WriteOutcome",
]

WriteActionKind = Literal[
    "move",
    "arrive",
    "speak",
    "player_speak",
    "introduce",
    "player_introduce",
    "improv",
    "knows_about",
    "assert_fact",
    "promote_fact",
    "retract_fact",
    "update_task",
    "create_task",
    "transfer_item",
    "settle_debt",
    "task_claim",
    "item_claim",
    "drop_item",
    "use_item",
    "transfer_gold",
    "change_relation",
    "relation_note",
    "idle",
    "reflect",
    "character_tick",
    "ambient_beat",
    # D98-D1: engine-driven old-age death write (T28_death).
    "death",
    # D99: courtship handshake writes (T29_partner, T30_propose_partnership, T31_decline).
    "propose_partnership",
    "accept_partnership",
    "decline_partnership",
]


class ValidatedAction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: WriteActionKind
    params: dict[str, Any] = Field(default_factory=dict)  # resolved, whitelisted values


class ValidatedTurn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    turn_id: str = Field(min_length=1, max_length=120)
    session_id: str = Field(min_length=1, max_length=80)
    tick: int = Field(ge=0)
    agent_key: str = Field(min_length=1, max_length=80)
    graph_version: int = Field(ge=0)
    expected_versions: dict[str, int] = Field(default_factory=dict)  # "{label}:{key}" -> version
    think_every: int = Field(5, ge=1)  # ticks until this agent is due again (next_think_tick)
    # True = the graph_version must match exactly (the tick's first commit);
    # False = later turns of the same tick share the tick's snapshot, so >= is enough.
    # Correctness is still guarded per node by expected_versions (CAS).
    strict_graph_version: bool = True
    actions: tuple[ValidatedAction, ...] = Field(default_factory=tuple)

    def expected_version(self, label: str, key: str) -> int:
        return self.expected_versions.get(f"{label}:{key}", 0)


class WriteOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    turn_id: str
    replayed: bool = False
    graph_version_after: int
    events_created: int = 0
