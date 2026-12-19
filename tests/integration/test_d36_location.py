"""D36-T3: ``LOCATION`` visibility is decided by the agent's open ``LOCATED_IN`` edge.

The query admits a ``LOCATION`` node iff the root agent has a tick-valid ``LOCATED_IN`` edge to a
``Location`` whose key equals the node's ``location_key``. ``LOCATION`` is exclusive: an
off-location node is not admitted through ``$allowed_visibility`` or a belief edge. The tests use
the seeded demo world (kael starts in karczma, marta in rynek) and create location-scoped fixtures
directly in the graph; the ``seeded`` fixture removes every node after each test.
"""

from __future__ import annotations

from socius_engine.graph import GraphRepository
from socius_engine.orchestrator import ContextBuilder

KARCZMA_KEYS = ("f_loc_karczma", "i_loc_karczma")
RYNEK_KEYS = ("f_loc_rynek", "i_loc_rynek")


async def _keys(context) -> set[str]:
    return {node.key for node in context.nodes}


async def _create_location_scoped_nodes(driver) -> None:
    """Create LOCATION-scoped facts/items on both sides of kael's current location.

    The facts carry a root ``KNOWS_ABOUT`` edge so the test proves that the exclusive LOCATION
    branch rejects an off-location node even when a belief edge would otherwise admit it. The
    items are reachable through hop-1 ``OWNS`` edges (a non-belief edge), so they also exercise
    the Fact/Item guard change.
    """

    async with driver.session() as session:
        await session.run(
            """
            CREATE (fk:Entity:Fact {
                key: 'f_loc_karczma', id: 'test_f_loc_karczma', label: 'Fact',
                visibility: 'LOCATION', location_key: 'karczma',
                status: 'active', observed_tick: 0, valid_from_tick: 0,
                truth: 'objective', subject_key: 'kael', predicate: 'LUBI',
                object_literal: 'x', statement: 'Kael lubi x w karczmie',
                confidence: 0.5, source: 'world_init', created_tick: 0, version: 1
            })
            CREATE (fr:Entity:Fact {
                key: 'f_loc_rynek', id: 'test_f_loc_rynek', label: 'Fact',
                visibility: 'LOCATION', location_key: 'rynek',
                status: 'active', observed_tick: 0, valid_from_tick: 0,
                truth: 'objective', subject_key: 'kael', predicate: 'LUBI',
                object_literal: 'y', statement: 'Kael lubi y na rynku',
                confidence: 0.5, source: 'world_init', created_tick: 0, version: 1
            })
            CREATE (ik:Entity:Item {
                key: 'i_loc_karczma', id: 'test_i_loc_karczma', label: 'Item',
                name: 'kubek', kind: 'tool', value: 1, portable: true,
                owner_key: 'kael', visibility: 'LOCATION', location_key: 'karczma',
                source: 'world_init', confidence: 1.0, created_tick: 0, updated_tick: 0,
                version: 1
            })
            CREATE (ir:Entity:Item {
                key: 'i_loc_rynek', id: 'test_i_loc_rynek', label: 'Item',
                name: 'koszyk', kind: 'tool', value: 2, portable: true,
                owner_key: 'kael', visibility: 'LOCATION', location_key: 'rynek',
                source: 'world_init', confidence: 1.0, created_tick: 0, updated_tick: 0,
                version: 1
            })
            WITH fk, fr, ik, ir
            MATCH (kael:Entity:Agent {key: 'kael'})
            CREATE (kael)-[:KNOWS_ABOUT {
                learned_tick: 0, confidence: 1.0, source: 'world_init'
            }]->(fk)
            CREATE (kael)-[:KNOWS_ABOUT {
                learned_tick: 0, confidence: 1.0, source: 'world_init'
            }]->(fr)
            CREATE (kael)-[:OWNS {
                valid_from_tick: 0, since_tick: 0, source: 'world_init'
            }]->(ik)
            CREATE (kael)-[:OWNS {
                valid_from_tick: 0, since_tick: 0, source: 'world_init'
            }]->(ir)
            """
        )
        await session.run(
            "MATCH (f:Fact) WHERE f.key IN ['f_loc_karczma', 'f_loc_rynek'] "
            "SET f.valid_to_tick = NULL"
        )


async def _create_hop2_chain(driver, *, child_location: str) -> None:
    """Create parent (PUBLIC) -[:SUPERSEDES]-> child (LOCATION) at hop 2."""

    async with driver.session() as session:
        await session.run(
            """
            CREATE (parent:Entity:Fact {
                key: 'f_loc_parent', id: 'test_f_loc_parent', label: 'Fact',
                visibility: 'PUBLIC', status: 'active', observed_tick: 0,
                valid_from_tick: 0, truth: 'objective', subject_key: 'kael',
                predicate: 'LUBI', object_literal: 'parent',
                statement: 'Kael lubi parent', confidence: 0.5, source: 'world_init',
                created_tick: 0, version: 1
            })
            CREATE (child:Entity:Fact {
                key: 'f_loc_child', id: 'test_f_loc_child', label: 'Fact',
                visibility: 'LOCATION', location_key: $child_location,
                status: 'active', observed_tick: 0, valid_from_tick: 0,
                truth: 'objective', subject_key: 'kael', predicate: 'LUBI',
                object_literal: 'child', statement: 'Kael lubi child',
                confidence: 0.5, source: 'world_init', created_tick: 0, version: 1
            })
            CREATE (parent)-[:SUPERSEDES {
                valid_from_tick: 0, source: 'world_init'
            }]->(child)
            WITH parent
            MATCH (kael:Entity:Agent {key: 'kael'})
            CREATE (kael)-[:KNOWS_ABOUT {
                learned_tick: 0, confidence: 1.0, source: 'world_init'
            }]->(parent)
            """,
            child_location=child_location,
        )
        await session.run(
            "MATCH (f:Fact) WHERE f.key IN ['f_loc_parent', 'f_loc_child'] "
            "SET f.valid_to_tick = NULL"
        )


async def _move_kael(driver, *, to_location: str, tick: int) -> None:
    """Close kael's old LOCATED_IN at ``tick`` and open a new one at the same boundary."""

    async with driver.session() as session:
        await session.run(
            "MATCH (:Agent {key: 'kael'})-[r:LOCATED_IN]->() SET r.valid_to_tick = $tick",
            tick=tick,
        )
        await session.run(
            "MATCH (a:Agent {key: 'kael'}), (l:Location {key: $location}) "
            "CREATE (a)-[r:LOCATED_IN {valid_from_tick: $tick, since_tick: $tick, "
            "source: 'world_init'}]->(l)",
            tick=tick,
            location=to_location,
        )


async def test_location_scope_admits_on_location_and_rejects_off_location(seeded):
    await _create_location_scoped_nodes(seeded)
    repo = GraphRepository(seeded)

    ctx = await repo.ego_subgraph("kael", 0, depth=2, allowed_visibility=["PUBLIC"])
    keys = await _keys(ctx)
    assert set(KARCZMA_KEYS) <= keys
    assert not (set(RYNEK_KEYS) & keys)

    prompt = ContextBuilder().build(ctx, agent_key="kael").text
    for key in KARCZMA_KEYS:
        assert key in prompt
    for key in RYNEK_KEYS:
        assert key not in prompt


async def test_moving_agent_hides_old_location_and_renders_only_new_location(seeded):
    await _create_location_scoped_nodes(seeded)
    await _move_kael(seeded, to_location="rynek", tick=5)
    repo = GraphRepository(seeded)

    ctx = await repo.ego_subgraph("kael", 5, depth=2, allowed_visibility=["PUBLIC"])
    keys = await _keys(ctx)
    assert set(RYNEK_KEYS) <= keys
    assert not (set(KARCZMA_KEYS) & keys)

    prompt = ContextBuilder().build(ctx, agent_key="kael").text
    for key in RYNEK_KEYS:
        assert key in prompt
    for key in KARCZMA_KEYS:
        assert key not in prompt


async def test_location_validity_boundary_switches_at_the_matching_tick(seeded):
    await _create_location_scoped_nodes(seeded)
    await _move_kael(seeded, to_location="rynek", tick=5)
    repo = GraphRepository(seeded)

    before = await repo.ego_subgraph("kael", 4, depth=2, allowed_visibility=["PUBLIC"])
    keys_before = await _keys(before)
    assert set(KARCZMA_KEYS) <= keys_before
    assert not (set(RYNEK_KEYS) & keys_before)

    at_tick = await repo.ego_subgraph("kael", 5, depth=2, allowed_visibility=["PUBLIC"])
    keys_at = await _keys(at_tick)
    assert set(RYNEK_KEYS) <= keys_at
    assert not (set(KARCZMA_KEYS) & keys_at)


async def test_missing_located_in_hides_every_location_scoped_node(seeded):
    await _create_location_scoped_nodes(seeded)
    async with seeded.session() as session:
        await session.run("MATCH (:Agent {key: 'kael'})-[r:LOCATED_IN]->() DELETE r")
    repo = GraphRepository(seeded)

    ctx = await repo.ego_subgraph("kael", 0, depth=2, allowed_visibility=["PUBLIC"])
    keys = await _keys(ctx)
    assert not ((set(KARCZMA_KEYS) | set(RYNEK_KEYS)) & keys)


async def test_hop2_location_scope_is_enforced_on_the_second_hop(seeded):
    await _create_hop2_chain(seeded, child_location="karczma")
    repo = GraphRepository(seeded)

    depth1 = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    assert "f_loc_child" not in await _keys(depth1)

    on_location = await repo.ego_subgraph("kael", 0, depth=2, allowed_visibility=["PUBLIC"])
    assert "f_loc_child" in await _keys(on_location)

    await _move_kael(seeded, to_location="rynek", tick=5)
    off_location = await repo.ego_subgraph("kael", 5, depth=2, allowed_visibility=["PUBLIC"])
    assert "f_loc_child" not in await _keys(off_location)
