"""Ontology helpers: key grammar, slugging, and the world-fixture schema.

``key`` strings are human-readable, immutable, globally-unique handles referenced by every
``*_key`` property and by the LLM via ``label:key`` handles. They are validated before anything
reaches Cypher (INV-01). Polish diacritics are stripped only for *lookup* normalisation, never
for storage.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

__all__ = [
    "KEY_RE",
    "RESERVED_PREFIXES",
    "AgentSeed",
    "AmbientBeat",
    "EdgeSeed",
    "EventSeed",
    "FactSeed",
    "ItemSeed",
    "LocationSeed",
    "TaskSeed",
    "WorldFixture",
    "WorldSpec",
    "normalize_key",
    "slug",
    "strip_diacritics",
    "validate_key",
]

# Generated keys reserve these prefixes so a seed key can never collide with a runtime key.
RESERVED_PREFIXES: tuple[str, ...] = ("f_", "t_", "e_", "i_", "x_")

KEY_RE = re.compile(r"^[a-z][a-z0-9_.:-]{2,80}$")

_PL_ASCII = str.maketrans(
    {
        "ą": "a",
        "ć": "c",
        "ę": "e",
        "ł": "l",
        "ń": "n",
        "ó": "o",
        "ś": "s",
        "ź": "z",
        "ż": "z",
        "Ą": "A",
        "Ć": "C",
        "Ę": "E",
        "Ł": "L",
        "Ń": "N",
        "Ó": "O",
        "Ś": "S",
        "Ź": "Z",
        "Ż": "Z",
    }
)


def strip_diacritics(value: str) -> str:
    return value.translate(_PL_ASCII)


def slug(name: str) -> str:
    """Deterministic, ASCII-safe key from a display name (``"Karczma"`` -> ``"karczma"``)."""
    ascii_name = strip_diacritics(name).lower()
    slugged = re.sub(r"[^a-z0-9]+", "_", ascii_name).strip("_")
    slugged = re.sub(r"_+", "_", slugged)
    return slugged or "node"


def normalize_key(key: str) -> str:
    """Normalize for lookup only (strip diacritics, lowercase)."""
    return strip_diacritics(key).lower()


def validate_key(key: str) -> str:
    """Return ``key`` if it satisfies the global key grammar, else raise ``ValueError``."""
    if not isinstance(key, str) or not KEY_RE.match(key):
        raise ValueError(f"invalid entity key: {key!r} (expected {KEY_RE.pattern})")
    return key


# --------------------------------------------------------------------------- fixture schema


class WorldSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str = "world"
    tick: int = Field(0, ge=0)
    seed: int = 1337
    schema_version: int = Field(1, ge=1)


class AgentSeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str
    name: str = Field(min_length=1, max_length=80)
    kind: Literal["npc", "player", "narrator"] = "npc"
    role: str | None = None
    mood: float = Field(0.5, ge=-1, le=1)
    energy: float = Field(1.0, ge=0, le=1)
    gold: int = Field(0, ge=0)
    traits: list[str] = Field(default_factory=list, max_length=6)

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)


class LocationSeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str
    name: str = Field(min_length=1, max_length=80)
    kind: Literal["tavern", "market", "road", "room"] = "room"
    region: str | None = None
    description: str | None = Field(None, max_length=240)
    capacity: int | None = Field(None, ge=1)
    discovered: bool = True

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)


class EdgeSeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)
    type: str
    from_key: str = Field(alias="from")
    to: str
    since_tick: int = Field(0, ge=0)
    trust: float | None = Field(None, ge=-1, le=1)
    affinity: float | None = Field(None, ge=0, le=1)
    amount: int | None = Field(None, gt=0)
    fact_key: str | None = None


class FactSeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str
    subject: str
    predicate: str
    object: str | None = None
    amount: int | None = Field(None, gt=0)
    known_by: list[str] = Field(default_factory=list)
    statement: str = Field(min_length=1, max_length=240)
    confidence: float = Field(1.0, ge=0, le=1)
    visibility: Literal["PUBLIC", "OWNER", "GROUP", "LOCATION", "SECRET"] = "PUBLIC"
    owner: str | None = None

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)

    @field_validator("predicate")
    @classmethod
    def _predicate(cls, v: str) -> str:
        from .predicates import is_whitelisted

        if not is_whitelisted(v):
            raise ValueError(f"predicate not whitelisted: {v!r}")
        return v


class TaskSeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str
    title: str = Field(min_length=1, max_length=80)
    description: str | None = Field(None, max_length=400)
    priority: int = Field(5, ge=0, le=10)
    assignee: str | None = None
    due_tick: int | None = Field(None, ge=0)
    created_by: str = "world_init"
    location: str | None = None
    deliver_item: str | None = None

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)


class AmbientBeat(BaseModel):
    """A deterministic, non-agent world beat (D46-T2, S2)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    text: str = Field(min_length=1, max_length=120)
    location: str

    @field_validator("location")
    @classmethod
    def _location(cls, v: str) -> str:
        return validate_key(v)


class EventSeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str
    kind: Literal[
        "dialogue",
        "movement",
        "trade",
        "combat",
        "observation",
        "task_update",
        "reflection",
        "ambient",
    ]
    tick: int = Field(0, ge=0)
    summary: str = Field(min_length=1, max_length=400)
    actor: str
    location: str | None = None
    source: Literal["world_init", "llm", "system"] = "world_init"

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)


class ItemSeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str
    name: str = Field(min_length=1, max_length=80)
    kind: Literal["weapon", "tool", "food", "key", "treasure"]
    value: int = Field(0, ge=0)
    portable: bool = True
    description: str | None = Field(None, max_length=240)
    owner: str | None = None

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)


class WorldFixture(BaseModel):
    """Validated shape of ``world/demo_v1.json`` (A §1.8)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    world: WorldSpec
    agents: list[AgentSeed]
    locations: list[LocationSeed]
    edges: list[EdgeSeed] = Field(default_factory=list)
    facts: list[FactSeed] = Field(default_factory=list)
    tasks: list[TaskSeed] = Field(default_factory=list)
    events: list[EventSeed] = Field(default_factory=list)
    items: list[ItemSeed] = Field(default_factory=list)
    ambient_beats: list[AmbientBeat] = Field(default_factory=list)

    @model_validator(mode="after")
    def _ambient_locations(self) -> WorldFixture:
        location_keys = {location.key for location in self.locations}
        for beat in self.ambient_beats:
            if beat.location not in location_keys:
                raise ValueError(
                    f"ambient beat location {beat.location!r} is not a fixture location"
                )
        # D48-T3/E5: fixture validation at load (never a silent seed). Task location must name
        # an existing Location; deliver_item must name an existing Item and requires Location.
        item_keys = {item.key for item in self.items}
        for task in self.tasks:
            if task.location is not None and task.location not in location_keys:
                raise ValueError(
                    f"task {task.key!r} location {task.location!r} is not a fixture location"
                )
            if task.deliver_item is not None:
                if task.deliver_item not in item_keys:
                    raise ValueError(
                        f"task {task.key!r} deliver_item {task.deliver_item!r} is not a fixture item"
                    )
                if task.location is None:
                    raise ValueError(f"task {task.key!r} deliver_item requires a location")
        return self
