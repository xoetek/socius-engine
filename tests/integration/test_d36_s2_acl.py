"""D36-T4: S2's snapshot is never wider than the reflecting agent's slice (real Neo4j)."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.inference import MockInference
from socius_engine.orchestrator import MemorySynthesizer


async def _create_location_nodes(driver) -> None:
    async with driver.session() as session:
        await session.run(
            """
            CREATE (on:Entity:Fact {
                key: 'f_s2_loc_on', id: 'test_f_s2_loc_on', label: 'Fact',
                visibility: 'LOCATION', location_key: 'karczma',
                status: 'active', observed_tick: 0, valid_from_tick: 0,
                valid_to_tick: NULL, truth: 'objective', subject_key: 'kael',
                predicate: 'LUBI', object_literal: 'on', statement: 'on location',
                confidence: 0.5, source: 'world_init', created_tick: 0, version: 1
            })
            CREATE (off:Entity:Fact {
                key: 'f_s2_loc_off', id: 'test_f_s2_loc_off', label: 'Fact',
                visibility: 'LOCATION', location_key: 'rynek',
                status: 'active', observed_tick: 0, valid_from_tick: 0,
                valid_to_tick: NULL, truth: 'objective', subject_key: 'kael',
                predicate: 'LUBI', object_literal: 'off', statement: 'off location',
                confidence: 0.5, source: 'world_init', created_tick: 0, version: 1
            })
            WITH on, off
            MATCH (kael:Entity:Agent {key: 'kael'})
            CREATE (kael)-[:KNOWS_ABOUT {learned_tick: 0, confidence: 1.0}]->(on)
            CREATE (kael)-[:KNOWS_ABOUT {learned_tick: 0, confidence: 1.0}]->(off)
            """
        )


class _SpyRepo:
    def __init__(self, inner: GraphRepository) -> None:
        self.inner = inner
        self.kwargs: dict[str, Any] = {}
        self.last_ctx: Any = None

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    async def ego_subgraph(self, *args: Any, **kwargs: Any) -> Any:
        self.kwargs = dict(kwargs)
        ctx = await self.inner.ego_subgraph(*args, **kwargs)
        self.last_ctx = ctx
        return ctx


class _Gate:
    async def commit_turn(self, ctx: Any, decision: Any, **kw: Any) -> Any:
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=False, turn_id="t", graph_version_after=1)
        )


async def test_s2_slice_is_subset_of_reflecting_agent_slice(seeded):
    await _create_location_nodes(seeded)
    inner = GraphRepository(seeded)
    spy = _SpyRepo(inner)

    s1_ctx = await GraphRAGRetriever(inner).retrieve(
        "kael", 0, depth=2, allowed_visibility=("PUBLIC",)
    )
    s1_keys = {n.key for n in s1_ctx.nodes}

    synth = MemorySynthesizer(
        repository=spy,  # type: ignore[arg-type]
        gatekeeper=_Gate(),  # type: ignore[arg-type]
        inference=MockInference([json.dumps({"kind": "REFLECTION", "summary": "x"})]),
        session_id="s2",
        every_n_ticks=1,
    )
    await synth.run(0, agent_key="kael")

    s2_keys = {n.key for n in spy.last_ctx.nodes}
    assert s2_keys <= s1_keys
    assert "f_s2_loc_on" in s2_keys
    assert "f_s2_loc_off" not in s2_keys
    assert "f_s2_loc_off" not in s1_keys
    assert tuple(spy.kwargs["allowed_visibility"]) == ("PUBLIC",)
    assert tuple(spy.kwargs["group_keys"]) == ()
