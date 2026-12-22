"""Shared adapter conformance suite (D §4.1.3): idempotency, stale tick, atomicity.

Runs against ``NullAdapter`` now and ``ScriptedAdapter`` (M7) via parametrisation.
"""

from __future__ import annotations

import pytest

from socius_engine.simulation import (
    AdapterNotInitialized,
    AlreadyInitialized,
    NullAdapter,
    ScriptedAdapter,
    StaleTickError,
    WorldCommand,
)
from socius_engine.testing import AdapterSkeleton


@pytest.fixture(params=["null", "scripted", "skeleton"])
def adapter(request):
    if request.param == "null":
        return NullAdapter()
    if request.param == "skeleton":
        return AdapterSkeleton()
    return ScriptedAdapter()


@pytest.fixture
async def initialized(adapter):
    await adapter.initialize_world({}, seed=42)
    return adapter


async def test_calls_before_init_raise(adapter):
    with pytest.raises(AdapterNotInitialized):
        await adapter.get_observations(0)
    with pytest.raises(AdapterNotInitialized):
        await adapter.apply_actions(0, [])


async def test_double_init_raises(initialized):
    with pytest.raises(AlreadyInitialized):
        await initialized.initialize_world({}, seed=42)


async def test_stale_tick_raises(initialized):
    await initialized.apply_actions(0, [])
    with pytest.raises(StaleTickError):
        await initialized.apply_actions(0, [])
    with pytest.raises(StaleTickError):
        await initialized.apply_actions(-1, [])


async def test_apply_actions_returns_ids_in_order(initialized):
    commands = [
        WorldCommand(tick=0, agent_id="kael", action_type="WAIT", correlation_id="c0"),
        WorldCommand(tick=0, agent_id="barris", action_type="WAIT", correlation_id="c1"),
    ]
    ids = await initialized.apply_actions(0, commands)
    assert ids == ["c0", "c1"]


async def test_idempotent_replay_returns_original_id(initialized):
    cmd = WorldCommand(
        tick=0, agent_id="kael", action_type="WAIT", correlation_id="c0", idempotency_key="k1"
    )
    assert await initialized.apply_actions(0, [cmd]) == ["c0"]
    replay = WorldCommand(
        tick=1, agent_id="kael", action_type="WAIT", correlation_id="c0", idempotency_key="k1"
    )
    fresh = WorldCommand(
        tick=1, agent_id="barris", action_type="WAIT", correlation_id="c1", idempotency_key="k2"
    )
    assert await initialized.apply_actions(1, [replay, fresh]) == ["c0", "c1"]
