"""D94-D7 (TD-265): per-command dispatch fault isolation in the shared adapter base.

One bad command must not void the whole batch; a batch where *every* command fails still re-raises
the original exception (the pre-D94 single-command contract) and advances the tick cursor.
"""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from socius_engine.simulation import (
    AdapterCommandFailures,
    AdapterError,
    NullAdapter,
    ScriptedAdapter,
    StaleTickError,
    WorldCommand,
)


async def _demo_adapter() -> ScriptedAdapter:
    adapter = ScriptedAdapter()
    await adapter.initialize_world({}, seed=42)
    return adapter


async def test_partial_batch_isolates_bad_command_and_applies_the_rest() -> None:
    adapter = await _demo_adapter()
    move = WorldCommand(
        tick=0, agent_id="marta", action_type="MOVE", target_id="karczma", correlation_id="c-move"
    )
    bad = WorldCommand(tick=0, agent_id="player:alice", action_type="WAIT", correlation_id="c-bad")
    trade = WorldCommand(
        tick=0, agent_id="barris", action_type="TRADE", target_id="kael", correlation_id="c-trade"
    )

    with pytest.raises(AdapterCommandFailures) as excinfo:
        await adapter.apply_actions(0, [move, bad, trade])

    exc = excinfo.value
    assert len(exc.failures) == 1
    failed_command, failed_error = exc.failures[0]
    assert failed_command is bad
    assert isinstance(failed_error, ValueError)
    assert "unknown agent 'player:alice'" in str(failed_error)
    assert exc.applied_ids == ("c-move", "c-trade")
    assert str(exc) == "adapter rejected 1 command(s): ValueError: unknown agent 'player:alice'"

    # The good commands' effects landed and the bad command did not block the later TRADE.
    snapshot = await adapter.get_world_snapshot()
    assert snapshot.agents["marta"]["location"] == "karczma"
    assert snapshot.agents["barris"]["gold"] == 2

    # The tick cursor advanced despite the partial failure.
    assert await adapter.apply_actions(
        1, [WorldCommand(tick=1, agent_id="kael", action_type="WAIT", correlation_id="c-next")]
    ) == ["c-next"]


async def test_all_failing_batch_reraises_first_original_exception() -> None:
    adapter = await _demo_adapter()
    ghost = WorldCommand(tick=0, agent_id="ghost", action_type="WAIT")
    other_ghost = WorldCommand(tick=0, agent_id="spook", action_type="MOVE", target_id="rynek")

    with pytest.raises(ValueError) as excinfo:
        await adapter.apply_actions(0, [ghost, other_ghost])

    assert not isinstance(excinfo.value, AdapterCommandFailures)
    assert str(excinfo.value) == "unknown agent 'ghost'"
    assert adapter._last_applied_tick == 0
    with pytest.raises(StaleTickError):
        await adapter.apply_actions(0, [ghost])


async def test_all_success_batch_returns_ids_in_order() -> None:
    adapter = NullAdapter()
    await adapter.initialize_world({}, seed=42)
    commands = [
        WorldCommand(tick=0, agent_id="kael", action_type="WAIT", correlation_id="c0"),
        WorldCommand(tick=0, agent_id="barris", action_type="WAIT", correlation_id="c1"),
    ]
    assert await adapter.apply_actions(0, commands) == ["c0", "c1"]


async def test_idempotent_replay_and_fresh_command_across_ticks() -> None:
    adapter = await _demo_adapter()
    first = WorldCommand(
        tick=0,
        agent_id="marta",
        action_type="MOVE",
        target_id="karczma",
        correlation_id="c-move",
        idempotency_key="k-move",
    )
    assert await adapter.apply_actions(0, [first]) == ["c-move"]
    assert (await adapter.get_world_snapshot()).agents["marta"]["location"] == "karczma"

    replay = WorldCommand(
        tick=1,
        agent_id="marta",
        action_type="MOVE",
        target_id="rynek",
        correlation_id="c-replay",
        idempotency_key="k-move",
    )
    fresh = WorldCommand(
        tick=1,
        agent_id="kael",
        action_type="WAIT",
        correlation_id="c-fresh",
        idempotency_key="k-fresh",
    )
    assert await adapter.apply_actions(1, [replay, fresh]) == ["c-move", "c-fresh"]
    # The replayed MOVE was not re-dispatched: marta stayed in the tavern.
    assert (await adapter.get_world_snapshot()).agents["marta"]["location"] == "karczma"


async def test_partial_failure_with_replayed_key_reports_replayed_ids() -> None:
    adapter = await _demo_adapter()
    original = WorldCommand(
        tick=0,
        agent_id="kael",
        action_type="WAIT",
        correlation_id="c-original",
        idempotency_key="k-original",
    )
    assert await adapter.apply_actions(0, [original]) == ["c-original"]

    replay = WorldCommand(
        tick=1,
        agent_id="kael",
        action_type="WAIT",
        correlation_id="c-replay",
        idempotency_key="k-original",
    )
    bad = WorldCommand(tick=1, agent_id="player:alice", action_type="WAIT", correlation_id="c-bad")
    fresh = WorldCommand(tick=1, agent_id="barris", action_type="WAIT", correlation_id="c-fresh")
    with pytest.raises(AdapterCommandFailures) as excinfo:
        await adapter.apply_actions(1, [replay, bad, fresh])

    exc = excinfo.value
    assert exc.applied_ids == ("c-original", "c-fresh")
    assert [cmd for cmd, _err in exc.failures] == [bad]


async def test_mismatched_id_count_is_that_commands_failure() -> None:
    class _DropOneIdAdapter(NullAdapter):
        async def _apply_commands(
            self, tick: int, commands: Sequence[WorldCommand]
        ) -> Sequence[str]:
            if any(command.agent_id == "bad" for command in commands):
                return []
            return await super()._apply_commands(tick, commands)

    adapter = _DropOneIdAdapter()
    await adapter.initialize_world({}, seed=42)
    good = WorldCommand(tick=0, agent_id="kael", action_type="WAIT", correlation_id="c-good")
    bad = WorldCommand(tick=0, agent_id="bad", action_type="WAIT", correlation_id="c-bad")

    with pytest.raises(AdapterCommandFailures) as excinfo:
        await adapter.apply_actions(0, [good, bad])

    exc = excinfo.value
    assert exc.applied_ids == ("c-good",)
    assert len(exc.failures) == 1
    failed_command, failed_error = exc.failures[0]
    assert failed_command is bad
    assert isinstance(failed_error, AdapterError)
    assert str(failed_error) == "adapter returned a mismatched number of command ids"

    # A lone mismatched command (no yielded id) re-raises that AdapterError unchanged.
    with pytest.raises(AdapterError) as single:
        await adapter.apply_actions(1, [bad])
    assert not isinstance(single.value, AdapterCommandFailures)
    assert str(single.value) == "adapter returned a mismatched number of command ids"


async def test_failed_command_is_not_recorded_in_the_idempotency_ledger() -> None:
    class _FlakyAdapter(NullAdapter):
        def __init__(self) -> None:
            super().__init__()
            self.attempts = 0

        async def _apply_commands(
            self, tick: int, commands: Sequence[WorldCommand]
        ) -> Sequence[str]:
            self.attempts += 1
            if self.attempts == 1:
                raise ValueError("transient dispatch failure")
            return await super()._apply_commands(tick, commands)

    adapter = _FlakyAdapter()
    await adapter.initialize_world({}, seed=42)
    command = WorldCommand(
        tick=0,
        agent_id="kael",
        action_type="WAIT",
        correlation_id="c-flaky",
        idempotency_key="k-flaky",
    )
    with pytest.raises(ValueError, match="transient dispatch failure"):
        await adapter.apply_actions(0, [command])

    assert await adapter.apply_actions(1, [command]) == ["c-flaky"]
    assert adapter.attempts == 2


def test_adapter_command_failures_is_exported() -> None:
    import socius_engine.simulation as simulation

    assert "AdapterCommandFailures" in simulation.__all__
    assert simulation.AdapterCommandFailures is AdapterCommandFailures
    assert issubclass(AdapterCommandFailures, AdapterError)
