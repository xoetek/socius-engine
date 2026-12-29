"""Idempotent world seeding (``socius init-world`` / ``socius db init``).

Loads a :class:`~socius_engine.domain.ontology.WorldFixture` in a single transaction. Re-running
is a no-op: every node and relationship is ``MERGE``d on its unique key, and the ``id`` is set
``ON CREATE`` only so UUIDs stay stable across resets. This is the *seed path* (``source=world_init``),
separate from the turn mutation path in ``graph/writer.py`` (INV-07).
"""

from __future__ import annotations

from typing import Any

from neo4j import AsyncDriver

from ..domain import (
    AgentSeed,
    EventSeed,
    FactSeed,
    ItemSeed,
    LocationSeed,
    TaskSeed,
    WorldFixture,
    is_whitelisted,
    uuid7,
)
from ..domain.enums import Visibility
from ..domain.predicates import MA_DLUG

__all__ = ["SeedResult", "load_fixture"]


class SeedResult:
    def __init__(self) -> None:
        self.agents = 0
        self.locations = 0
        self.facts = 0
        self.tasks = 0
        self.events = 0
        self.items = 0
        self.edges = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "agents": self.agents,
            "locations": self.locations,
            "facts": self.facts,
            "tasks": self.tasks,
            "events": self.events,
            "items": self.items,
            "edges": self.edges,
        }


def _agent_row(a: AgentSeed) -> dict[str, Any]:
    return {
        "key": a.key,
        "id": uuid7(),
        "name": a.name,
        "kind": a.kind,
        "role": a.role,
        "mood": a.mood,
        "energy": a.energy,
        "gold": a.gold,
        "traits": a.traits,
        "gender": a.gender.value,
        "birth_tick": a.birth_tick,
        "status": "alive",
        "cognitive_state": "ACTIVE",
        "next_think_tick": 0,
        "source": "world_init",
        "confidence": 1.0,
        "visibility": "PUBLIC",
        "schema_version": 1,
    }


def _location_row(location: LocationSeed) -> dict[str, Any]:
    return {
        "key": location.key,
        "id": uuid7(),
        "name": location.name,
        "kind": location.kind,
        "region": location.region,
        "description": location.description,
        "capacity": location.capacity,
        "discovered": location.discovered,
        "source": "world_init",
        "confidence": 1.0,
        "visibility": "PUBLIC",
        "schema_version": 1,
    }


def _fact_row(f: FactSeed, tick: int) -> dict[str, Any]:
    if not is_whitelisted(f.predicate):
        raise ValueError(f"predicate not whitelisted: {f.predicate!r}")
    return {
        "key": f.key,
        "id": uuid7(),
        "subject_key": f.subject,
        "predicate": f.predicate,
        "object_key": f.object,
        "object_literal": None,
        "amount": f.amount,
        "statement": f.statement,
        "confidence": f.confidence,
        "observed_tick": tick,
        "valid_from_tick": tick,
        "valid_to_tick": None,
        "status": "active",
        "truth": "objective",
        "visibility": f.visibility,
        "owner_id": f.owner,
        "discovered_tick": tick,
        "origin": "world_init",
        "source": "world_init",
        "schema_version": 1,
    }


def _task_row(t: TaskSeed) -> dict[str, Any]:
    cond = t.effective_condition()
    return {
        "key": t.key,
        "id": uuid7(),
        "title": t.title,
        "description": t.description,
        "status": "open",
        "priority": t.priority,
        "assignee_key": t.assignee,
        "created_by": t.created_by,
        "due_tick": t.due_tick,
        "progress": 0.0,
        "location_key": t.location,
        "deliver_item": t.deliver_item,
        "condition_kind": cond.kind if cond is not None else None,
        "condition_agent": cond.agent if cond is not None else None,
        "condition_item": cond.item if cond is not None else None,
        "condition_location": cond.location if cond is not None else None,
        "condition_fact": cond.fact if cond is not None else None,
        "condition_amount": cond.amount if cond is not None else None,
        "source": "world_init",
        "confidence": 1.0,
        "visibility": "PUBLIC",
        "schema_version": 1,
    }


def _event_row(e: EventSeed) -> dict[str, Any]:
    return {
        "key": e.key,
        "id": uuid7(),
        "kind": e.kind,
        "tick": e.tick,
        "summary": e.summary,
        "actor_key": e.actor,
        "location_key": e.location,
        "source": e.source,
        "dispatch_state": "dispatched",  # seed events are historical, already delivered
        "visibility": "PUBLIC",
        "schema_version": 1,
    }


def _item_row(i: ItemSeed) -> dict[str, Any]:
    owned = i.owner is not None
    return {
        "key": i.key,
        "id": uuid7(),
        "name": i.name,
        "kind": i.kind,
        "value": i.value,
        "portable": i.portable,
        "description": i.description,
        "owner_key": i.owner,
        "source": "world_init",
        "confidence": 1.0,
        "visibility": Visibility.OWNER.value if owned else Visibility.PUBLIC.value,
        "owner_id": i.owner,
        "schema_version": 1,
    }


_NODE_TEMPLATES = {
    "Agent": (
        "UNWIND $rows AS row "
        "MERGE (n:Entity:Agent {key: row.key}) "
        "ON CREATE SET n.id = row.id "
        "SET n.label = 'Agent', n.name = row.name, n.kind = row.kind, n.role = row.role, "
        "n.mood = row.mood, n.energy = row.energy, n.gold = row.gold, n.traits = row.traits, "
        "n.gender = row.gender, n.birth_tick = row.birth_tick, "
        "n.status = row.status, n.cognitive_state = row.cognitive_state, "
        "n.next_think_tick = row.next_think_tick, n.source = row.source, n.confidence = row.confidence, "
        "n.visibility = row.visibility, n.schema_version = row.schema_version, "
        "n.created_tick = 0, n.updated_tick = 0, n.version = 1"
    ),
    "Location": (
        "UNWIND $rows AS row "
        "MERGE (n:Entity:Location {key: row.key}) "
        "ON CREATE SET n.id = row.id "
        "SET n.label = 'Location', n.name = row.name, n.kind = row.kind, n.region = row.region, "
        "n.description = row.description, n.capacity = row.capacity, n.discovered = row.discovered, "
        "n.source = row.source, n.confidence = row.confidence, n.visibility = row.visibility, "
        "n.schema_version = row.schema_version, n.created_tick = 0, n.updated_tick = 0, n.version = 1"
    ),
    "Fact": (
        "UNWIND $rows AS row "
        "MERGE (n:Entity:Fact {key: row.key}) "
        "ON CREATE SET n.id = row.id "
        "SET n.label = 'Fact', n.subject_key = row.subject_key, n.predicate = row.predicate, "
        "n.object_key = row.object_key, n.object_literal = row.object_literal, n.amount = row.amount, "
        "n.statement = row.statement, n.confidence = row.confidence, n.observed_tick = row.observed_tick, "
        "n.valid_from_tick = row.valid_from_tick, n.valid_to_tick = row.valid_to_tick, "
        "n.status = row.status, n.truth = row.truth, n.visibility = row.visibility, "
        "n.owner_id = row.owner_id, n.discovered_tick = row.discovered_tick, n.origin = row.origin, "
        "n.source = row.source, n.schema_version = row.schema_version, "
        "n.created_tick = 0, n.updated_tick = 0, n.version = 1"
    ),
    "Task": (
        "UNWIND $rows AS row "
        "MERGE (n:Entity:Task {key: row.key}) "
        "ON CREATE SET n.id = row.id "
        "SET n.label = 'Task', n.title = row.title, n.description = row.description, "
        "n.status = row.status, n.priority = row.priority, n.assignee_key = row.assignee_key, "
        "n.created_by = row.created_by, n.due_tick = row.due_tick, n.progress = row.progress, "
        "n.location_key = row.location_key, n.deliver_item = row.deliver_item, "
        "n.condition_kind = row.condition_kind, n.condition_agent = row.condition_agent, "
        "n.condition_item = row.condition_item, n.condition_location = row.condition_location, "
        "n.condition_fact = row.condition_fact, n.condition_amount = row.condition_amount, "
        "n.source = row.source, n.confidence = row.confidence, "
        "n.visibility = row.visibility, n.schema_version = row.schema_version, "
        "n.created_tick = 0, n.updated_tick = 0, n.version = 1"
    ),
    "Event": (
        "UNWIND $rows AS row "
        "MERGE (n:Entity:Event {key: row.key}) "
        "ON CREATE SET n.id = row.id "
        "SET n.label = 'Event', n.kind = row.kind, n.tick = row.tick, n.summary = row.summary, "
        "n.actor_key = row.actor_key, n.location_key = row.location_key, n.source = row.source, "
        "n.dispatch_state = row.dispatch_state, n.visibility = row.visibility, "
        "n.schema_version = row.schema_version, n.created_tick = row.tick, n.version = 1"
    ),
    "Item": (
        "UNWIND $rows AS row "
        "MERGE (n:Entity:Item {key: row.key}) "
        "ON CREATE SET n.id = row.id "
        "SET n.label = 'Item', n.name = row.name, n.kind = row.kind, n.value = row.value, "
        "n.portable = row.portable, n.description = row.description, n.owner_key = row.owner_key, "
        "n.source = row.source, n.confidence = row.confidence, n.visibility = row.visibility, "
        "n.owner_id = row.owner_id, n.schema_version = row.schema_version, "
        "n.created_tick = 0, n.updated_tick = 0, n.version = 1"
    ),
}


async def load_fixture(
    driver: AsyncDriver, fixture: WorldFixture, *, database: str = "neo4j"
) -> SeedResult:
    result = SeedResult()
    tick = fixture.world.tick
    schema_version = fixture.world.schema_version

    async def do(tx: Any) -> None:
        # World state (commit marker for the seed; does not advance the tick).
        await tx.run(
            "MERGE (w:_WorldState {key: 'world'}) "
            "SET w.tick = $tick, w.seed = $seed, w.schema_version = $schema_version, "
            "w.schema_dirty = false, w.graph_version = 0, w.active_tick = NULL",
            tick=tick,
            seed=fixture.world.seed,
            schema_version=schema_version,
        )

        nodes = [
            ("Agent", [_agent_row(a) for a in fixture.agents]),
            ("Location", [_location_row(location) for location in fixture.locations]),
            ("Fact", [_fact_row(f, tick) for f in fixture.facts]),
            ("Task", [_task_row(t) for t in fixture.tasks]),
            ("Event", [_event_row(e) for e in fixture.events]),
            ("Item", [_item_row(i) for i in fixture.items]),
        ]
        for label, rows in nodes:
            if rows:
                await tx.run(_NODE_TEMPLATES[label], rows=rows)

        result.agents = len(fixture.agents)
        result.locations = len(fixture.locations)
        result.facts = len(fixture.facts)
        result.tasks = len(fixture.tasks)
        result.events = len(fixture.events)
        result.items = len(fixture.items)

        # --- relationships -----------------------------------------------------
        edges = 0

        # LOCATED_IN from the fixture edge list.
        located = [e for e in fixture.edges if e.type == "LOCATED_IN"]
        if located:
            edges += len(located)
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (a:Entity:Agent {key: row.from_key}) MATCH (l:Entity:Location {key: row.to}) "
                "MERGE (a)-[r:LOCATED_IN]->(l) "
                "SET r.since_tick = row.since_tick, r.valid_from_tick = row.since_tick, "
                "r.valid_to_tick = NULL, r.source = 'world_init', r.confidence = 1.0, r.version = 1",
                rows=[
                    {"from_key": e.from_key, "to": e.to, "since_tick": e.since_tick}
                    for e in located
                ],
            )

        # KNOWS with trust/affinity.
        knows = [e for e in fixture.edges if e.type == "KNOWS"]
        if knows:
            edges += len(knows)
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (a:Entity:Agent {key: row.from_key}) MATCH (b:Entity:Agent {key: row.to}) "
                "MERGE (a)-[r:KNOWS]->(b) "
                "SET r.trust = row.trust, r.affinity = row.affinity, r.since_tick = row.since_tick, "
                "r.valid_from_tick = row.since_tick, r.valid_to_tick = NULL, r.last_interaction_tick = 0, "
                "r.source = 'world_init', r.confidence = 1.0, r.version = 1",
                rows=[
                    {
                        "from_key": e.from_key,
                        "to": e.to,
                        "since_tick": e.since_tick,
                        "trust": e.trust if e.trust is not None else 0.0,
                        "affinity": e.affinity if e.affinity is not None else 0.5,
                    }
                    for e in knows
                ],
            )

        # Materialized MA_DŁUG edge from the active debt Facts (INV-11).
        debts = [f for f in fixture.facts if f.predicate == MA_DLUG]
        if debts:
            edges += len(debts)
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (a:Entity:Agent {key: row.subject}) MATCH (b:Entity:Agent {key: row.object}) "
                "MERGE (a)-[r:`MA_DŁUG` {fact_key: row.fact_key}]->(b) "
                "SET r.amount = row.amount, r.currency = 'grzywna', r.since_tick = 0, "
                "r.valid_from_tick = 0, r.valid_to_tick = NULL, r.source = 'world_init', r.confidence = 1.0, r.version = 1",
                rows=[
                    {
                        "subject": f.subject,
                        "object": f.object,
                        "fact_key": f.key,
                        "amount": f.amount,
                    }
                    for f in debts
                ],
            )

        # OWNS edges from items. A re-seed is a reset: close every open owner first, otherwise the
        # debtor's closed edge would be reopened next to the creditor's open one (D23 transfer).
        owned = [i for i in fixture.items if i.owner]
        if owned:
            edges += len(owned)
            await tx.run(
                "UNWIND $keys AS key "
                "MATCH (:Entity:Agent)-[o:OWNS]->(i:Entity:Item {key: key}) "
                "WHERE o.valid_to_tick IS NULL "
                "SET o.valid_to_tick = 0, o.updated_tick = 0",
                keys=[i.key for i in owned],
            )
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (a:Entity:Agent {key: row.owner}) MATCH (i:Entity:Item {key: row.key}) "
                "MERGE (a)-[r:OWNS {since_tick: 0}]->(i) "
                "SET r.since_tick = 0, r.valid_from_tick = 0, r.valid_to_tick = NULL, "
                "r.source = 'world_init', r.version = 1",
                rows=[{"owner": i.owner, "key": i.key} for i in owned],
            )

        # ASSIGNED_TO from tasks.
        assigned = [t for t in fixture.tasks if t.assignee]
        if assigned:
            edges += len(assigned)
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (a:Entity:Agent {key: row.assignee}) MATCH (t:Entity:Task {key: row.key}) "
                "MERGE (a)-[r:ASSIGNED_TO]->(t) "
                "SET r.role = 'assignee', r.assigned_tick = 0, r.valid_from_tick = 0, "
                "r.valid_to_tick = NULL, r.source = 'world_init', r.version = 1",
                rows=[{"assignee": t.assignee, "key": t.key} for t in assigned],
            )

        # CONNECTS route edges between fixture Locations (D49-K1). One stored edge is symmetric:
        # the route read traverses it undirected.
        connects = [e for e in fixture.edges if e.type == "CONNECTS"]
        if connects:
            edges += len(connects)
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (a:Entity:Location {key: row.from_key}) "
                "MATCH (b:Entity:Location {key: row.to}) "
                "MERGE (a)-[r:CONNECTS]->(b) "
                "SET r.travel_ticks = row.travel_ticks, r.since_tick = row.since_tick, "
                "r.valid_from_tick = row.since_tick, r.valid_to_tick = NULL, "
                "r.source = 'world_init', r.confidence = 1.0, r.version = 1",
                rows=[
                    {
                        "from_key": e.from_key,
                        "to": e.to,
                        "travel_ticks": e.travel_ticks,
                        "since_tick": e.since_tick,
                    }
                    for e in connects
                ],
            )

        # DEPENDS_ON from a task to the Fact it depends on (D23-T2: the settlement link). The
        # architecture schema allows Task -> Fact|Event; only the task link is materialized here.
        depends = [e for e in fixture.edges if e.type == "DEPENDS_ON"]
        if depends:
            edges += len(depends)
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (t:Entity:Task {key: row.from_key}) MATCH (f:Entity:Fact {key: row.to}) "
                "MERGE (t)-[r:DEPENDS_ON]->(f) "
                "SET r.since_tick = row.since_tick, r.valid_from_tick = row.since_tick, "
                "r.valid_to_tick = NULL, r.source = 'world_init', r.confidence = 1.0, r.version = 1",
                rows=[
                    {"from_key": e.from_key, "to": e.to, "since_tick": e.since_tick}
                    for e in depends
                ],
            )

        # OCCURRED_AT + PARTICIPATED_IN for events.
        for e in fixture.events:
            if e.location:
                edges += 1
                await tx.run(
                    "MATCH (ev:Entity:Event {key: $key}) MATCH (l:Entity:Location {key: $loc}) "
                    "MERGE (ev)-[r:OCCURRED_AT]->(l) SET r.valid_from_tick = $tick, r.version = 1",
                    key=e.key,
                    loc=e.location,
                    tick=tick,
                )
            if e.actor:
                edges += 1
                await tx.run(
                    "MATCH (a:Entity:Agent {key: $actor}) MATCH (ev:Entity:Event {key: $key}) "
                    "MERGE (a)-[r:PARTICIPATED_IN {role: 'actor'}]->(ev) "
                    "SET r.valid_from_tick = $tick",
                    actor=e.actor,
                    key=e.key,
                    tick=tick,
                )

        # KNOWS_ABOUT belief edges from each fact's known_by list (default: subject).
        beliefs = []
        for f in fixture.facts:
            known_by = f.known_by or [f.subject]
            for agent_key in known_by:
                beliefs.append({"agent": agent_key, "fact": f.key, "source": "world_init"})
        if beliefs:
            edges += len(beliefs)
            await tx.run(
                "UNWIND $rows AS row "
                "MATCH (a:Entity:Agent {key: row.agent}) MATCH (f:Entity:Fact {key: row.fact}) "
                "MERGE (a)-[r:KNOWS_ABOUT]->(f) "
                "SET r.learned_tick = 0, r.confidence = 1.0, r.weight = 1.0, "
                "r.stance = 'believe', r.source = row.source, r.origin = 'world_init', "
                "r.valid_from_tick = 0, r.valid_to_tick = NULL, r.version = 1",
                rows=beliefs,
            )

        result.edges = edges

    async with driver.session(database=database) as session:
        await session.execute_write(do)

    return result
