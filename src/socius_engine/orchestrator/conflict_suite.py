"""Concurrency race suite (M3): the six scenarios of B §4.5.

Each scenario runs against a freshly seeded demo world and returns a failure count (0 = pass).
``asyncio.gather`` drives genuinely concurrent ``Writer.commit_turn`` calls; the optimistic
version + ``graph_version`` guards are what make exactly-one-commit hold.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from neo4j import AsyncDriver

from ..domain import (
    Conflict,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
    WriteOutcome,
)
from ..graph import GraphRepository, Writer, load_fixture
from ..graph.maintenance import reset_world, run_admin_query

_Fixture = WorldFixture

__all__ = ["SCENARIOS", "run_suite"]


def _turn(
    turn_id: str,
    agent_key: str,
    gv: int,
    expected_versions: dict[str, int],
    *actions: ValidatedAction,
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=turn_id,
        session_id="s",
        tick=0,
        agent_key=agent_key,
        graph_version=gv,
        expected_versions=expected_versions,
        actions=tuple(actions),
    )


async def _reset_and_seed(driver: AsyncDriver, fixture: _Fixture) -> None:
    await reset_world(driver)
    await load_fixture(driver, fixture)


async def _snapshot(driver: AsyncDriver, agent_key: str) -> tuple[GraphRepository, Any]:
    repo = GraphRepository(driver)
    ctx = await repo.ego_subgraph(agent_key, 0, depth=1, allowed_visibility=["PUBLIC"])
    return repo, ctx


async def move_lww(driver: AsyncDriver) -> int:
    """Two moves of one agent — exactly one commit wins (LAST_WRITER_WINS)."""
    writer = Writer(driver)
    _, snap = await _snapshot(driver, "kael")
    gv = snap.graph_version
    v = snap.lock_tokens["Agent:kael"].version

    route = {"to_key": "rynek", "travel_ticks": 2, "path": ["karczma", "rynek"]}
    t1 = _turn(
        "run:t:0:kael:1",
        "kael",
        gv,
        {"Agent:kael": v},
        ValidatedAction(kind="move", params={**route, "summary": "m1"}),
    )
    t2 = _turn(
        "run:t:0:kael:2",
        "kael",
        gv,
        {"Agent:kael": v},
        ValidatedAction(kind="move", params={**route, "summary": "m2"}),
    )

    results = await asyncio.gather(
        writer.commit_turn(t1), writer.commit_turn(t2), return_exceptions=True
    )
    successes = sum(1 for r in results if isinstance(r, WriteOutcome) and not r.replayed)
    conflicts = sum(1 for r in results if isinstance(r, Conflict))

    failures = 0 if (successes == 1 and conflicts == 1) else 1
    # D49-K3/K5/INV-05: a departure closes LOCATED_IN and marks the winner in transit.
    rows = await run_admin_query(
        driver,
        "MATCH (a:Agent {key:'kael'})-[r:LOCATED_IN]->() "
        "WHERE r.valid_to_tick IS NULL RETURN count(r) AS c",
    )
    if rows:
        record = rows[0]
        assert record is not None
        if record["c"] != 0:
            failures += 1
    transit = await run_admin_query(
        driver,
        "MATCH (a:Agent {key:'kael'}) RETURN a.moving_to AS to_key, a.arrival_tick AS arrival_tick",
    )
    if transit:
        row = transit[0]
        assert row is not None
        if row["to_key"] != "rynek" or row["arrival_tick"] != 2:
            failures += 1
    return failures


async def task_claim(driver: AsyncDriver) -> int:
    """Two agents claim one open task — a single winner (FIRST_VALID_CLAIM)."""
    writer = Writer(driver)
    repo, _ = await _snapshot(driver, "kael")
    gv = (await repo.world_state())["graph_version"]

    rows = await run_admin_query(driver, "MATCH (t:Task {key:'t_seed_roof'}) RETURN t.version AS v")
    tv = rows[0]["v"]

    t1 = _turn(
        "run:t:0:kael:c1",
        "kael",
        gv,
        {"Task:t_seed_roof": tv},
        ValidatedAction(kind="task_claim", params={"task_key": "t_seed_roof"}),
    )
    t2 = _turn(
        "run:t:0:marta:c1",
        "marta",
        gv,
        {"Task:t_seed_roof": tv},
        ValidatedAction(kind="task_claim", params={"task_key": "t_seed_roof"}),
    )

    results = await asyncio.gather(
        writer.commit_turn(t1), writer.commit_turn(t2), return_exceptions=True
    )
    successes = sum(1 for r in results if isinstance(r, WriteOutcome) and not r.replayed)
    return 0 if successes == 1 else 1


async def item_claim(driver: AsyncDriver) -> int:
    """Two agents take one unowned item — a single winner (FIRST_VALID_CLAIM)."""
    await run_admin_query(
        driver,
        "MERGE (i:Entity:Item {key:'i_kufel'}) "
        "SET i.label='Item', i.name='kufel', i.kind='tool', i.value=1, i.portable=true, "
        "i.visibility='PUBLIC', i.version=1, i.source='world_init', i.confidence=1.0, "
        "i.schema_version=1, i.created_tick=0, i.updated_tick=0, i.owner_key=NULL",
    )
    writer = Writer(driver)
    repo, _ = await _snapshot(driver, "kael")
    gv = (await repo.world_state())["graph_version"]

    t1 = _turn(
        "run:t:0:kael:i1",
        "kael",
        gv,
        {"Item:i_kufel": 1},
        ValidatedAction(kind="item_claim", params={"item_key": "i_kufel"}),
    )
    t2 = _turn(
        "run:t:0:barris:i1",
        "barris",
        gv,
        {"Item:i_kufel": 1},
        ValidatedAction(kind="item_claim", params={"item_key": "i_kufel"}),
    )

    results = await asyncio.gather(
        writer.commit_turn(t1), writer.commit_turn(t2), return_exceptions=True
    )
    successes = sum(1 for r in results if isinstance(r, WriteOutcome) and not r.replayed)
    return 0 if successes == 1 else 1


async def trust_delta(driver: AsyncDriver) -> int:
    """Two sequential trust deltas commute — no lost update (DELTA_MERGE)."""
    writer = Writer(driver)
    repo, _ = await _snapshot(driver, "kael")

    for i in range(2):
        gv = (await repo.world_state())["graph_version"]
        turn = _turn(
            f"run:t:0:kael:d{i}",
            "kael",
            gv,
            {},
            ValidatedAction(
                kind="change_relation",
                params={"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.0},
            ),
        )
        outcome = await writer.commit_turn(turn)
        assert isinstance(outcome, WriteOutcome)

    rows = await run_admin_query(
        driver,
        "MATCH (a:Agent {key:'kael'})-[r:KNOWS]->(b:Agent {key:'barris'}) RETURN r.trust AS trust",
    )
    assert rows
    trust = rows[0]["trust"]
    # 0.3 (seed) + 0.1 + 0.1 = 0.5; an overwrite would leave 0.4.
    return 0 if abs(trust - 0.5) < 1e-6 else 1


async def task_transition(driver: AsyncDriver) -> int:
    """A stale task version is rejected (version guard)."""
    writer = Writer(driver)
    repo, _ = await _snapshot(driver, "kael")
    gv = (await repo.world_state())["graph_version"]

    turn = _turn(
        "run:t:0:kael:tt",
        "kael",
        gv,
        {"Task:t_seed_debt": 999},
        ValidatedAction(
            kind="update_task",
            params={
                "task_key": "t_seed_debt",
                "status": "done",
                "progress": 1.0,
                "summary": "x",
                "from_status": "open",
                "to_status": "done",
            },
        ),
    )
    try:
        await writer.commit_turn(turn)
        return 1  # should have conflicted
    except Conflict:
        return 0


async def replay(driver: AsyncDriver) -> int:
    """Replaying a committed turn id is a no-op (idempotency)."""
    writer = Writer(driver)
    _, snap = await _snapshot(driver, "kael")
    gv = snap.graph_version
    v = snap.lock_tokens["Agent:kael"].version
    turn = _turn(
        "run:t:0:kael:r",
        "kael",
        gv,
        {"Agent:kael": v},
        ValidatedAction(kind="idle", params={"summary": "idle"}),
    )

    first = await writer.commit_turn(turn)
    assert isinstance(first, WriteOutcome) and not first.replayed
    second = await writer.commit_turn(turn)
    return 0 if (isinstance(second, WriteOutcome) and second.replayed) else 1


SCENARIOS: dict[str, Callable[[AsyncDriver], Awaitable[int]]] = {
    "move_lww": move_lww,
    "task_claim": task_claim,
    "item_claim": item_claim,
    "trust_delta": trust_delta,
    "task_transition": task_transition,
    "replay": replay,
}


async def run_suite(
    driver: AsyncDriver,
    names: list[str],
    *,
    seed: int,
    repeat: int,
    fixture: _Fixture,
) -> dict[str, dict[str, int]]:
    results: dict[str, dict[str, int]] = {}
    for name in names:
        scenario = SCENARIOS[name]
        failures = 0
        for _ in range(repeat):
            await _reset_and_seed(driver, fixture)
            failures += await scenario(driver)
        results[name] = {"runs": repeat, "failures": failures}
    return results
