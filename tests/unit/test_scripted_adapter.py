"""M7-T1: the reference world is deterministic, idempotent and scripted."""

from __future__ import annotations

import pytest

from socius_engine.simulation import ScriptedAdapter, WorldCommand


async def _init(seed: int = 42) -> ScriptedAdapter:
    adapter = ScriptedAdapter()
    await adapter.initialize_world({}, seed=seed)
    return adapter


async def test_same_seed_same_observations():
    a, b = await _init(42), await _init(42)
    obs_a = await a.get_observations(0)
    obs_b = await b.get_observations(0)
    assert [o.meta for o in obs_a] == [o.meta for o in obs_b]
    assert [o.percepts for o in obs_a] == [o.percepts for o in obs_b]


async def test_different_seed_differs():
    a, b = await _init(42), await _init(7)
    assert [o.meta for o in await a.get_observations(0)] != [
        o.meta for o in await b.get_observations(0)
    ]


async def test_snapshot_checksum_is_stable():
    a, b = await _init(42), await _init(42)
    assert (await a.get_world_snapshot()).checksum == (await b.get_world_snapshot()).checksum


async def test_scripted_events_fire_on_their_tick():
    adapter = await _init()
    assert await adapter.drain_external_events(9) == []
    events = await adapter.drain_external_events(10)
    assert len(events) == 1 and events[0]["agent_id"] == "marta"
    assert await adapter.drain_external_events(20)


async def test_move_command_relocates_agent():
    adapter = await _init()
    await adapter.apply_actions(
        0,
        [
            WorldCommand(
                tick=0,
                agent_id="marta",
                action_type="MOVE",
                target_id="karczma",
                correlation_id="c0",
            )
        ],
    )
    snapshot = await adapter.get_world_snapshot()
    assert snapshot.agents["marta"]["location"] == "karczma"
    obs = await adapter.get_observations(0, agent_ids=["marta"])
    assert obs[0].location_id == "karczma"


async def test_unknown_agent_rejected():
    adapter = await _init()
    with pytest.raises(ValueError):
        await adapter.apply_actions(0, [WorldCommand(tick=0, agent_id="ghost", action_type="WAIT")])


async def test_co_location_is_observed():
    adapter = await _init()
    obs = {o.agent_id: o for o in await adapter.get_observations(0)}
    assert "barris" in obs["kael"].visible_agents
