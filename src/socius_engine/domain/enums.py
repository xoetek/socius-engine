"""Closed vocabulary enums shared by entity models and the decision contract.

Values are the exact strings persisted in Neo4j / exchanged with the LLM, so they must stay in
sync with the migrations and the JSON schema.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

__all__ = [
    "AgentKind",
    "AgentStatus",
    "CognitiveState",
    "ContradictionKind",
    "ContradictionStatus",
    "DispatchState",
    "EventKind",
    "FactStatus",
    "Gender",
    "ItemKind",
    "JsonValue",
    "LocationKind",
    "Origin",
    "Source",
    "TaskStatus",
    "Truth",
    "Visibility",
]


class _StrEnum(StrEnum):
    """``str``-subclass Enum so ``json.dumps``/Pydantic emit the bare value."""

    def __str__(self) -> str:
        return self.value


# JSON payload leaf values (recursive container handled via ``Any``).
JsonValue = Any


class Visibility(_StrEnum):
    PUBLIC = "PUBLIC"
    OWNER = "OWNER"
    GROUP = "GROUP"
    LOCATION = "LOCATION"
    SECRET = "SECRET"
    PRIVATE = "PRIVATE"


class Truth(_StrEnum):
    OBJECTIVE = "objective"
    CLAIM = "claim"
    REFUTED = "refuted"


class CognitiveState(_StrEnum):
    ACTIVE = "ACTIVE"
    ROUTINE = "ROUTINE"
    ASLEEP = "ASLEEP"


class AgentStatus(_StrEnum):
    ALIVE = "alive"
    DEAD = "dead"
    ABSENT = "absent"


class AgentKind(_StrEnum):
    NPC = "npc"
    # D59-D1: inert/reserved fixture value; D59 human players are not Agents and no live code
    # gates on this kind.
    PLAYER = "player"
    NARRATOR = "narrator"


class Gender(_StrEnum):
    FEMALE = "female"
    MALE = "male"


class LocationKind(_StrEnum):
    TAVERN = "tavern"
    MARKET = "market"
    ROAD = "road"
    ROOM = "room"


class ItemKind(_StrEnum):
    WEAPON = "weapon"
    TOOL = "tool"
    FOOD = "food"
    KEY = "key"
    TREASURE = "treasure"


class TaskStatus(_StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FactStatus(_StrEnum):
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    RETRACTED = "retracted"


class EventKind(_StrEnum):
    DIALOGUE = "dialogue"
    ACTION = "action"
    AMBIENT = "ambient"
    MOVEMENT = "movement"
    TRADE = "trade"
    COMBAT = "combat"
    OBSERVATION = "observation"
    TASK_UPDATE = "task_update"
    REFLECTION = "reflection"
    # D98-D1: old-age death Event (the only death cause in this gate).
    DEATH = "death"
    # D99: courtship handshake Events (proposal, partnership formed, decline).
    COURTSHIP = "courtship"
    PARTNERSHIP = "partnership"
    COURTSHIP_DECLINED = "courtship_declined"


class DispatchState(_StrEnum):
    PENDING = "pending"
    DISPATCHED = "dispatched"
    FAILED = "failed"


class Source(_StrEnum):
    """Causal class of a write (``origin`` names the writer; ``source`` names the model)."""

    WORLD_INIT = "world_init"
    LLM = "llm"
    SFT = "sft"
    SYSTEM = "system"


class Origin(_StrEnum):
    WORLD_INIT = "world_init"
    LLM_CLAIM = "llm_claim"
    SYSTEM_RULE = "system_rule"
    NARRATOR = "narrator"
    DERIVED = "derived"


class ContradictionKind(_StrEnum):
    BELIEF_VS_TRUTH = "belief_vs_truth"
    BELIEF_VS_BELIEF = "belief_vs_belief"
    CLAIM_VS_CLAIM = "claim_vs_claim"


class ContradictionStatus(_StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"
