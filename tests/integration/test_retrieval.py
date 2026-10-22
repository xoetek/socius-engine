"""Visibility-filtered ego retrieval and budget caps (WF_02, WF_04, WN_03)."""

from __future__ import annotations

import pytest

from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.budget import Budget


@pytest.fixture
def repo(seeded):
    return GraphRepository(seeded)


async def _keys(context) -> set[str]:
    return {n.key for n in context.nodes}


async def test_ego_d1_kael_sees_public_not_secret(repo):
    ctx = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    keys = await _keys(ctx)
    assert "barris" in keys
    assert "karczma" in keys
    assert "f_seed_debt" in keys
    assert "f_seed_barris_hides_knife" not in keys  # SECRET, no belief edge for Kael
    assert "i_noz" not in keys  # OWNER(barris)


async def test_ego_d2_is_superset_of_d1(repo):
    d1 = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    d2 = await repo.ego_subgraph("kael", 0, depth=2, allowed_visibility=["PUBLIC"])
    keys1, keys2 = await _keys(d1), await _keys(d2)
    assert keys1 <= keys2  # depth-2 never drops a depth-1 node
    assert "barris" in keys2 and "karczma" in keys2 and "f_seed_debt" in keys2


async def test_knowledge_isolation_no_secret_leak(repo):
    ctx = await repo.ego_subgraph("kael", 0, depth=3, allowed_visibility=["PUBLIC"])
    keys = await _keys(ctx)
    assert "f_seed_marta_hides_letter" not in keys  # SECRET owned by Marta
    assert "f_seed_barris_hides_knife" not in keys


async def test_fact_requires_knowledge_unless_public(repo):
    # A non-public fact reachable only through someone else's belief must not appear.
    ctx = await repo.ego_subgraph("kael", 0, depth=2, allowed_visibility=["PUBLIC"])
    for node in ctx.nodes:
        if node.label == "Fact" and node.props.get("visibility") != "PUBLIC":
            # the only non-PUBLIC facts Kael can see must carry a root KNOWS_ABOUT/PERCEIVED edge
            assert any(
                e.type in {"KNOWS_ABOUT", "PERCEIVED"}
                and e.source == "kael"
                and e.target == node.key
                for e in ctx.edges
            )


async def test_edges_never_dangle(repo):
    ctx = await repo.ego_subgraph("kael", 0, depth=3, allowed_visibility=["PUBLIC"])
    keys = await _keys(ctx)
    for e in ctx.edges:
        assert e.source in keys and e.target in keys


async def test_retriever_applies_budget(repo):
    retriever = GraphRAGRetriever(repo, budget=Budget(max_nodes=3, max_edges=5))
    ctx = await retriever.retrieve("kael", 0, depth=3, allowed_visibility=["PUBLIC"])
    assert len(ctx.nodes) <= 3
    assert len(ctx.edges) <= 5
    assert ctx.truncated is True
