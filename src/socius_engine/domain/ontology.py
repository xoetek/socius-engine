"""Ontology helpers: key grammar, slugging, and the world-fixture schema.

``key`` strings are human-readable, immutable, globally-unique handles referenced by every
``*_key`` property and by the LLM via ``label:key`` handles. They are validated before anything
reaches Cypher (INV-01). Polish diacritics are stripped only for *lookup* normalisation, never
for storage.
"""

from __future__ import annotations

import hashlib
import heapq
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .conditions import TaskCondition
from .enums import Gender
from .intent import IntentRule
from .prompts_pl import POLISH_DIACRITICS_ASCII

__all__ = [
    "KEY_RE",
    "RESERVED_PREFIXES",
    "AgentSeed",
    "AmbientBeat",
    "EdgeSeed",
    "EventSeed",
    "FactSeed",
    "IntentRule",
    "ItemSeed",
    "LocationSeed",
    "Route",
    "RouteEdge",
    "TaskCondition",
    "TaskSeed",
    "WorldFixture",
    "WorldSpec",
    "find_route",
    "is_player_key",
    "normalize_key",
    "player_key_for",
    "route_edges_from_graph_edges",
    "slug",
    "strip_diacritics",
    "validate_key",
]

# Generated keys reserve these prefixes so a seed key can never collide with a runtime key.
RESERVED_PREFIXES: tuple[str, ...] = ("f_", "t_", "e_", "i_", "x_")

KEY_RE = re.compile(r"^[a-z][a-z0-9_.:-]{2,80}$")

_PL_ASCII = str.maketrans(POLISH_DIACRITICS_ASCII)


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


_SIMPLE_PLAYER_ID_RE = re.compile(r"^[a-z][a-z0-9_.:-]{0,62}$")


def player_key_for(client_id: str) -> str:
    """Deterministic valid graph key for a human player derived from ``client_id``."""
    if not isinstance(client_id, str) or not client_id.strip() or len(client_id) > 128:
        raise ValueError("client_id must be a non-blank string of at most 128 characters")
    if _SIMPLE_PLAYER_ID_RE.fullmatch(client_id):
        candidate = f"player:{client_id}"
    else:
        slug = client_id.lower()
        slug = re.sub(r"[^a-z0-9_.:-]+", "-", slug).strip("-._:")[:48]
        if not slug or not ("a" <= slug[0] <= "z"):
            slug = f"p{slug}"
        digest = hashlib.sha256(client_id.encode("utf-8")).hexdigest()[:8]
        candidate = f"player:{slug}:{digest}"
    return validate_key(candidate)


def is_player_key(value: object) -> bool:
    """D94: True when ``value`` is a Player graph key (``player:<id>`` namespace)."""
    return str(value or "").startswith("player:")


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
    gender: Gender
    birth_tick: int

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)

    @field_validator("birth_tick", mode="before")
    @classmethod
    def _birth_tick(cls, value: object) -> object:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("birth_tick must be an int")
        return value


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
    # D49-K1: a CONNECTS route carries its travel time in ticks (1..10). Non-CONNECTS edges
    # must not carry it; bool is never accepted as an int.
    travel_ticks: int | None = None

    @field_validator("travel_ticks", mode="before")
    @classmethod
    def _travel_ticks_type(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("travel_ticks must be an integer in 1..10")
        return value

    @model_validator(mode="after")
    def _connect_rules(self) -> EdgeSeed:
        if self.type == "CONNECTS":
            if self.travel_ticks is None:
                raise ValueError("CONNECTS edge requires travel_ticks")
            if not 1 <= self.travel_ticks <= 10:
                raise ValueError("CONNECTS edge travel_ticks must be in 1..10")
            if self.from_key == self.to:
                raise ValueError("CONNECTS edge cannot be a self-loop")
            validate_key(self.from_key)
            validate_key(self.to)
        elif self.travel_ticks is not None:
            raise ValueError("travel_ticks is only valid on CONNECTS edges")
        return self


@dataclass(frozen=True)
class RouteEdge:
    """One undirected route segment between two fixture Locations (D49-K1)."""

    from_key: str
    to_key: str
    travel_ticks: int


@dataclass(frozen=True)
class Route:
    """A deterministic minimum-tick path (``path`` includes origin and destination)."""

    path: tuple[str, ...]
    travel_ticks: int


def find_route(edges: Iterable[RouteEdge], origin: str, destination: str) -> Route | None:
    """Deterministic min-tick route: Dijkstra, ties by lexicographically smallest key path.

    ``CONNECTS`` is symmetric, so each stored edge is traversed in both directions. Returns
    ``None`` when no route exists. ``origin == destination`` is the zero-tick path.
    """
    if origin == destination:
        return Route(path=(origin,), travel_ticks=0)
    adjacency: dict[str, list[tuple[str, int]]] = {}
    for edge in edges:
        if edge.from_key == edge.to_key or edge.travel_ticks <= 0:
            continue
        weight = int(edge.travel_ticks)
        adjacency.setdefault(edge.from_key, []).append((edge.to_key, weight))
        adjacency.setdefault(edge.to_key, []).append((edge.from_key, weight))
    if origin not in adjacency or destination not in adjacency:
        return None
    for neighbours in adjacency.values():
        neighbours.sort(key=lambda item: (item[0], item[1]))
    # State ordering is (total ticks, full key-sequence path, node), so equal-cost paths tie by
    # the lexicographically smallest location-key sequence.
    heap: list[tuple[int, tuple[str, ...], str]] = [(0, (origin,), origin)]
    best: dict[str, tuple[int, tuple[str, ...]]] = {origin: (0, (origin,))}
    while heap:
        cost, path, node = heapq.heappop(heap)
        if best.get(node) != (cost, path):
            continue
        if node == destination:
            return Route(path=path, travel_ticks=cost)
        for neighbour, weight in adjacency.get(node, []):
            if neighbour in path:
                continue
            candidate = (cost + weight, (*path, neighbour))
            current = best.get(neighbour)
            if current is None or candidate < current:
                best[neighbour] = candidate
                heapq.heappush(heap, (candidate[0], candidate[1], neighbour))
    return None


def route_edges_from_graph_edges(edges: Sequence[Any]) -> tuple[RouteEdge, ...]:
    """Extract ``CONNECTS`` route edges from GraphContext-style edges (unit/test surfaces)."""
    out: list[RouteEdge] = []
    for edge in edges:
        if getattr(edge, "type", None) != "CONNECTS":
            continue
        props = getattr(edge, "props", {}) or {}
        raw = props.get("travel_ticks")
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            continue
        travel_ticks = int(raw)
        if travel_ticks < 1:
            continue
        source = str(getattr(edge, "source", ""))
        target = str(getattr(edge, "target", ""))
        if not source or not target or source == target:
            continue
        out.append(RouteEdge(source, target, travel_ticks))
    return tuple(out)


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
    visibility: Literal["PUBLIC", "OWNER", "GROUP", "LOCATION", "SECRET", "PRIVATE"] = "PUBLIC"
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
    # D51 I5: declarative condition; legacy deliver_item/location compile to item_at.
    condition: TaskCondition | None = None

    @field_validator("key")
    @classmethod
    def _key(cls, v: str) -> str:
        return validate_key(v)

    def effective_condition(self) -> TaskCondition | None:
        if self.condition is not None:
            return self.condition
        if self.deliver_item is not None and self.location is not None:
            return TaskCondition(kind="item_at", item=self.deliver_item, location=self.location)
        return None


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
    # D52 (A3): deterministic per-world intent synonym table.
    intent_synonyms: list[IntentRule] = Field(default_factory=list)

    @model_validator(mode="after")
    def _ambient_locations(self) -> WorldFixture:
        # D52 (A3): synonym verbs are unique after normalization (IntentRule normalizes them).
        seen_verbs: set[str] = set()
        for rule in self.intent_synonyms:
            verb = rule.verb.strip().lower()
            if verb in seen_verbs:
                raise ValueError(f"duplicate intent synonym verb {verb!r}")
            seen_verbs.add(verb)
        location_keys = {location.key for location in self.locations}
        # D49-K1: CONNECTS endpoints must both be fixture Locations (load-time ValueError).
        for edge in self.edges:
            if edge.type != "CONNECTS":
                continue
            for endpoint in (edge.from_key, edge.to):
                if endpoint not in location_keys:
                    raise ValueError(
                        f"CONNECTS edge endpoint {endpoint!r} is not a fixture location"
                    )
        for beat in self.ambient_beats:
            if beat.location not in location_keys:
                raise ValueError(
                    f"ambient beat location {beat.location!r} is not a fixture location"
                )
        # D48-T3/E5: fixture validation at load (never a silent seed). Task location must name
        # an existing Location; deliver_item must name an existing Item and requires Location.
        item_keys = {item.key for item in self.items}
        agent_keys = {agent.key for agent in self.agents}
        fact_keys = {fact.key for fact in self.facts}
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
            # D51 I5: declarative condition references must resolve in the fixture (load-time
            # ValueError, never a silent seed). Legacy deliver_item compiles to item_at.
            cond = task.effective_condition()
            if cond is None:
                continue
            if cond.kind == "at":
                if cond.agent not in agent_keys:
                    raise ValueError(
                        f"task {task.key!r} condition agent {cond.agent!r} is not a fixture agent"
                    )
                if cond.location not in location_keys:
                    raise ValueError(
                        f"task {task.key!r} condition location {cond.location!r} "
                        "is not a fixture location"
                    )
            elif cond.kind == "item_at":
                if cond.item not in item_keys:
                    raise ValueError(
                        f"task {task.key!r} condition item {cond.item!r} is not a fixture item"
                    )
                if cond.location not in location_keys:
                    raise ValueError(
                        f"task {task.key!r} condition location {cond.location!r} "
                        "is not a fixture location"
                    )
            elif cond.kind == "item_owned":
                if cond.item not in item_keys:
                    raise ValueError(
                        f"task {task.key!r} condition item {cond.item!r} is not a fixture item"
                    )
                if cond.agent not in agent_keys:
                    raise ValueError(
                        f"task {task.key!r} condition agent {cond.agent!r} is not a fixture agent"
                    )
            elif cond.kind == "debt_amount" and cond.fact not in fact_keys:
                raise ValueError(
                    f"task {task.key!r} condition fact {cond.fact!r} is not a fixture fact"
                )
        return self
