"""D56: deterministic off-stage routine records for deferred (non-active) agents.

Decision D56-D2: the off-stage routine is a deterministic engine pass, not a model call. A
deferred agent gets exactly one bounded routine micro-action per tick it was not active, chosen
from the closed :data:`ROUTINE_KINDS` set by ``derive_seed(session_seed, tick, agent_key)``.
There is no prompt or schema change, no provider call and no additional character-state write;
the record is replay state and is covered by ``TickReport.deterministic_digest()``.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .actions import NonEmpty

__all__ = ["ROUTINE_KINDS", "RoutineRecord", "routine_kind_for"]

# Closed, documented routine-kind set (D56-T1). Order is fixed and part of the deterministic
# mapping: ``derive_seed(...) % len(ROUTINE_KINDS)`` indexes this tuple, so reordering or
# extending it changes every replay's routine records.
ROUTINE_KINDS: tuple[str, ...] = ("rest", "keep", "drift", "tend")


def routine_kind_for(session_seed: int, tick: int, agent_key: str) -> str:
    """Deterministic routine kind for one deferred agent-tick.

    ``derive_seed`` is content-addressed (no sequential state), so replay from any tick is
    identical. The import is lazy to keep the domain package free of simulation imports at
    module load time (and to avoid a domain/simulation import cycle).
    """
    from ..simulation.rng import derive_seed

    seed = derive_seed(session_seed, tick, agent_key)
    return ROUTINE_KINDS[seed % len(ROUTINE_KINDS)]


class RoutineRecord(BaseModel):
    """D56: one off-stage routine record for a deferred agent on one tick."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tick_id: int = Field(ge=0)
    agent_id: NonEmpty
    routine_kind: str

    @field_validator("routine_kind")
    @classmethod
    def _routine_kind_in_closed_set(cls, value: str) -> str:
        if value not in ROUTINE_KINDS:
            raise ValueError(f"routine_kind must be one of {ROUTINE_KINDS}, got {value!r}")
        return value
