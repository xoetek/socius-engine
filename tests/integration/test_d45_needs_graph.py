"""D45 integration: needs stored through T14 and read by activation signals (real Neo4j)."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.domain import (
    Conflict,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
)
from socius_engine.graph import GraphRepository
from socius_engine.graph.writer import Writer


async def _agent_props(driver: Any, key: str) -> dict[str, Any]:
    async with driver.session() as session:
        record = await (
            await session.run("MATCH (a:Agent {key: $key}) RETURN properties(a) AS props", key=key)
        ).single()
    assert record is not None
    return dict(record["props"])


async def _count(driver: Any, query: str) -> int:
    async with driver.session() as session:
        record = await (await session.run(query)).single()
    assert record is not None
    return int(record[0])


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


# -- (a) T14 write path through Writer ---------------------------------------


async def test_t14_writes_needs_bumps_version_and_creates_no_event_or_fact(seeded):
    writer = Writer(seeded)
    before = await _agent_props(seeded, "kael")
    events_before = await _count(seeded, "MATCH (e:Event) RETURN count(e)")
    facts_before = await _count(seeded, "MATCH (f:Fact) RETURN count(f)")
    gv_before = await _graph_version(seeded)

    turn = ValidatedTurn(
        turn_id="d45:test:t14:write",
        session_id="d45:t14",
        tick=0,
        agent_key="kael",
        graph_version=gv_before,
        expected_versions={"Agent:kael": int(before["version"])},
        actions=(
            ValidatedAction(
                kind="character_tick",
                params={
                    "mood": 0.57,
                    "energy": 0.78,
                    "mood_delta": -0.03,
                    "social": 0.67,
                    "purpose": 0.93,
                },
            ),
        ),
    )
    outcome = await writer.commit_turn(turn, lease_owner="char-worker")
    assert outcome.replayed is False
    assert await _graph_version(seeded) == gv_before + 1

    after = await _agent_props(seeded, "kael")
    assert after["mood"] == pytest.approx(0.57)
    assert after["energy"] == pytest.approx(0.78)
    assert after["mood_delta"] == pytest.approx(-0.03)
    assert after["social"] == pytest.approx(0.67)
    assert after["purpose"] == pytest.approx(0.93)
    assert after["updated_tick"] == 0
    assert after["version"] == int(before["version"]) + 1
    assert list(after["traits"]) == list(before["traits"])
    assert await _count(seeded, "MATCH (e:Event) RETURN count(e)") == events_before
    assert await _count(seeded, "MATCH (f:Fact) RETURN count(f)") == facts_before

    # Stale expected_version: version guard refuses with Conflict, no write.
    gv_now = await _graph_version(seeded)
    stale = ValidatedTurn(
        turn_id="d45:test:t14:stale",
        session_id="d45:t14",
        tick=1,
        agent_key="kael",
        graph_version=gv_now,
        expected_versions={"Agent:kael": int(before["version"])},
        actions=(
            ValidatedAction(
                kind="character_tick",
                params={
                    "mood": 0.5,
                    "energy": 0.5,
                    "mood_delta": 0.0,
                    "social": 0.5,
                    "purpose": 0.5,
                },
            ),
        ),
    )
    with pytest.raises(Conflict) as exc:
        await writer.commit_turn(stale, lease_owner="char-worker")
    assert exc.value.code is ErrorCode.E_STALE_SNAPSHOT
    assert await _agent_props(seeded, "kael") == after
    assert await _graph_version(seeded) == gv_now

    # Missing need param is a typed TurnRejected and writes nothing.
    version_now = int(after["version"])
    missing = ValidatedTurn(
        turn_id="d45:test:t14:missing",
        session_id="d45:t14",
        tick=1,
        agent_key="kael",
        graph_version=gv_now,
        expected_versions={"Agent:kael": version_now},
        actions=(
            ValidatedAction(
                kind="character_tick",
                params={"mood": 0.5, "energy": 0.5, "mood_delta": 0.0, "social": 0.5},
            ),
        ),
    )
    with pytest.raises(TurnRejected) as exc:
        await writer.commit_turn(missing, lease_owner="char-worker")
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD
    assert await _agent_props(seeded, "kael") == after
    assert await _graph_version(seeded) == gv_now

    # Non-finite/out-of-range need param is a typed TurnRejected and writes nothing.
    for bad_turn_id, field, bad in (
        ("d45:test:t14:nan", "social", float("nan")),
        ("d45:test:t14:range", "purpose", 1.5),
    ):
        params: dict[str, Any] = {
            "mood": 0.5,
            "energy": 0.5,
            "mood_delta": 0.0,
            "social": 0.5,
            "purpose": 0.5,
        }
        params[field] = bad
        bad_turn = ValidatedTurn(
            turn_id=bad_turn_id,
            session_id="d45:t14",
            tick=1,
            agent_key="kael",
            graph_version=gv_now,
            expected_versions={"Agent:kael": version_now},
            actions=(ValidatedAction(kind="character_tick", params=params),),
        )
        with pytest.raises(TurnRejected) as exc:
            await writer.commit_turn(bad_turn, lease_owner="char-worker")
        assert exc.value.code is ErrorCode.E_SCHEMA_TYPE
        assert await _agent_props(seeded, "kael") == after
        assert await _graph_version(seeded) == gv_now


# -- (b) activation_signals read path ----------------------------------------


async def test_activation_signals_returns_real_needs_and_coalesce_default(seeded):
    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key: 'kael'}) SET a.social = 0.67, a.purpose = 0.93")
        await session.run("MATCH (a:Agent {key: 'barris'}) REMOVE a.social, a.purpose")

    repo = GraphRepository(seeded)
    rows = {str(row["agent"]): row for row in await repo.activation_signals(0)}

    assert rows["kael"]["social"] == pytest.approx(0.67)
    assert rows["kael"]["purpose"] == pytest.approx(0.93)
    assert rows["barris"]["social"] == pytest.approx(0.5)
    assert rows["barris"]["purpose"] == pytest.approx(0.5)
    # Existing activation fields keep their semantics alongside the new needs.
    assert rows["kael"]["mood_delta"] == pytest.approx(0.0)
    assert "task_due_in" in rows["kael"]
    assert "co_located" in rows["kael"]
    assert "last_think_tick" in rows["kael"]
    assert "next_think_tick" in rows["kael"]
