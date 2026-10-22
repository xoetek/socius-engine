"""Single-write-path: version guards, graph_version bump, no partial writes (M1 scaffold)."""

from __future__ import annotations

import pytest

from socius_engine.domain import Conflict, ValidatedAction, ValidatedTurn
from socius_engine.graph import GraphRepository, Writer


@pytest.fixture
def repo(seeded):
    return GraphRepository(seeded)


@pytest.fixture
def writer(seeded):
    return Writer(seeded)


async def _graph_version(repo: GraphRepository) -> int:
    return (await repo.world_state())["graph_version"]


async def _event_count(seeded) -> int:
    async with seeded.session() as session:
        result = await session.run("MATCH (e:Event) RETURN count(e) AS c")
        record = await result.single()
        return int(record["c"])


async def test_idle_commit_bumps_graph_version(repo, writer):
    snapshot = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    before = snapshot.graph_version

    turn = ValidatedTurn(
        turn_id="run:7:tick:0:kael",
        session_id="s",
        tick=0,
        agent_key="kael",
        graph_version=before,
        expected_versions={"Agent:kael": snapshot.lock_tokens["Agent:kael"].version},
        actions=(ValidatedAction(kind="idle", params={"summary": "Kael rozgląda się"}),),
    )
    outcome = await writer.commit_turn(turn)
    assert outcome.graph_version_after == before + 1
    assert await _graph_version(repo) == before + 1


async def test_stale_graph_version_conflicts(repo, writer):
    snapshot = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    turn = ValidatedTurn(
        turn_id="run:7:tick:0:kael",
        session_id="s",
        tick=0,
        agent_key="kael",
        graph_version=snapshot.graph_version + 99,  # stale
        expected_versions={"Agent:kael": snapshot.lock_tokens["Agent:kael"].version},
        actions=(ValidatedAction(kind="idle", params={"summary": "x"}),),
    )
    with pytest.raises(Conflict):
        await writer.commit_turn(turn)


async def test_no_partial_write_on_stale_agent_version(repo, writer, seeded):
    snapshot = await repo.ego_subgraph("kael", 0, depth=1, allowed_visibility=["PUBLIC"])
    events_before = await _event_count(seeded)
    gv_before = snapshot.graph_version
    turn = ValidatedTurn(
        turn_id="run:7:tick:0:kael",
        session_id="s",
        tick=0,
        agent_key="kael",
        graph_version=gv_before,
        expected_versions={"Agent:kael": 999},  # wrong version
        actions=(ValidatedAction(kind="idle", params={"summary": "x"}),),
    )
    with pytest.raises(Conflict):
        await writer.commit_turn(turn)
    assert await _event_count(seeded) == events_before
    assert await _graph_version(repo) == gv_before
