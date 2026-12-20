"""M7-T1: the reference world is deterministic, idempotent and scripted."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.simulation import DEMO_AGENTS, DEMO_LOCATIONS, ScriptedAdapter, WorldCommand


async def _init(seed: int = 42) -> ScriptedAdapter:
    adapter = ScriptedAdapter()
    await adapter.initialize_world({}, seed=seed)
    return adapter


def _fixture_payload() -> dict[str, Any]:
    return {
        "agents": [
            {
                "key": "aga",
                "name": "Aga",
                "role": "kupiec",
                "mood": 0.25,
                "energy": 0.7,
                "gold": 11,
                "traits": ["ciekawska"],
            },
            {
                "key": "bolek",
                "name": "Bolek",
                "role": "strażnik",
                "mood": -0.4,
                "energy": 0.6,
                "gold": 2,
                "traits": [],
            },
            {
                "key": "cyryl",
                "name": "Cyryl",
                "role": "rzemieślnik",
                "mood": 0.0,
                "energy": 0.5,
                "gold": 5,
                "traits": [],
            },
        ],
        "locations": [
            {"key": "brama", "name": "Brama", "kind": "road", "region": "Przedmieście"},
            {"key": "kuznia", "name": "Kuźnia", "kind": "room", "region": "Stare Miasto"},
        ],
        "edges": [
            {"type": "LOCATED_IN", "from": "aga", "to": "kuznia", "since_tick": 0},
            {"type": "LOCATED_IN", "from_key": "bolek", "to": "brama", "since_tick": 0},
            {"type": "KNOWS", "from": "aga", "to": "bolek", "trust": 0.3},
        ],
    }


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
    obs = await adapter.get_observations(10, agent_ids=["marta"])
    assert any("plotkę" in percept for percept in obs[0].percepts)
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


async def test_empty_payload_falls_back_to_demo_world():
    adapter = ScriptedAdapter()
    snapshot = await adapter.initialize_world({}, seed=42)
    assert set(snapshot.agents) == set(DEMO_AGENTS)
    assert set(snapshot.locations) == set(DEMO_LOCATIONS)
    assert snapshot.agents["kael"]["location"] == "karczma"
    assert snapshot.agents["marta"]["location"] == "rynek"


async def test_fixture_payload_is_honoured():
    adapter = ScriptedAdapter()
    snapshot = await adapter.initialize_world(_fixture_payload(), seed=11)

    assert set(snapshot.agents) == {"aga", "bolek", "cyryl"}
    assert set(snapshot.locations) == {"brama", "kuznia"}
    assert not set(snapshot.agents) & set(DEMO_AGENTS)
    assert not set(snapshot.locations) & set(DEMO_LOCATIONS)

    # "from" and legacy "from_key" edges both place agents; an agent with no edge falls back
    # to the first location key.
    assert snapshot.agents["aga"]["location"] == "kuznia"
    assert snapshot.agents["bolek"]["location"] == "brama"
    assert snapshot.agents["cyryl"]["location"] == "brama"
    assert snapshot.agents["aga"]["gold"] == 11
    assert list(snapshot.agents["aga"]["traits"]) == ["ciekawska"]

    obs = {o.agent_id: o for o in await adapter.get_observations(0)}
    assert set(obs) == {"aga", "bolek", "cyryl"}
    assert obs["aga"].location_id == "kuznia"
    assert any("Kuźnia" in p for p in obs["aga"].percepts)
    assert any("Brama" in p for p in obs["bolek"].percepts)
    assert obs["aga"].visible_agents == ()
    assert "cyryl" in obs["bolek"].visible_agents
    all_percepts = " ".join(p for o in obs.values() for p in o.percepts)
    assert "Karczma" not in all_percepts and "Rynek" not in all_percepts

    edges = {(src, rel, dst) for src, rel, dst, _ in snapshot.edges}
    assert ("aga", "LOCATED_IN", "kuznia") in edges
    assert ("bolek", "LOCATED_IN", "brama") in edges


async def test_fixture_determinism_with_same_seed():
    a, b = ScriptedAdapter(), ScriptedAdapter()
    snap_a = await a.initialize_world(_fixture_payload(), seed=13)
    snap_b = await b.initialize_world(_fixture_payload(), seed=13)
    assert snap_a.checksum == snap_b.checksum
    assert snap_a.agents == snap_b.agents
    assert snap_a.locations == snap_b.locations
    obs_a = [(o.agent_id, o.percepts, o.meta) for o in await a.get_observations(0)]
    obs_b = [(o.agent_id, o.percepts, o.meta) for o in await b.get_observations(0)]
    assert obs_a == obs_b


async def test_world_fixture_payload_stays_compatible():
    adapter = ScriptedAdapter()
    payload = adapter.world_fixture_payload()
    snapshot = await adapter.initialize_world(payload, seed=42)
    assert set(snapshot.agents) == set(DEMO_AGENTS)
    assert set(snapshot.locations) == set(DEMO_LOCATIONS)
    assert snapshot.agents["kael"]["location"] == "karczma"


def test_scripted_deadline_events_match_task_due_ticks():
    """P0-3: an event that mentions a deadline must not contradict the task's due_tick."""
    import json
    from pathlib import Path

    from socius_engine.domain import WorldFixture

    world = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
    fixture = WorldFixture.model_validate(json.loads(world.read_text(encoding="utf-8")))
    due = {t.key: t.due_tick for t in fixture.tasks}
    from socius_engine.simulation import DEFAULT_SCRIPT

    for _tick, _agent, _loc, summary in DEFAULT_SCRIPT:
        lowered = summary.lower()
        if "termin" in lowered and "dług" in lowered:
            # the debt task is due at 60; the event may only announce it is approaching
            assert due["t_seed_debt"] == 60
            assert "zbliża" in lowered, summary
