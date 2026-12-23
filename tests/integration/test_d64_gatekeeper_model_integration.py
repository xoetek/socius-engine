"""D64-D5 integration: deterministic gatekeeper conflict sequence against the real Writer/Neo4j.

One seeded Neo4j test drives the real ``TransactionGatekeeper`` + ``Writer`` on idle commits
through the guard order: valid commit, G3 stale ``graph_version``, G4 non-strict stale
``graph_version``, lease conflict naming the holder, ``node_cas`` stale agent version, replay of
a committed turn with a stale ctx, and a bounded deterministic mixed valid/conflict sequence.
End-state assertions check the no-lost-writes contract: the ``graph_version`` delta equals the
number of non-replayed commits, agent node versions match applied idle commits, and the audit
ledger holds exactly the committed turn_ids for this session (no duplicates; rows from other
sessions in a shared database are ignored).
"""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.domain import (
    AgentDecision,
    ConflictPolicy,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
)
from socius_engine.graph import GraphRepository
from socius_engine.graph.snapshot import GraphContext, LockToken
from socius_engine.graph.writer import Writer
from socius_engine.orchestrator import TransactionGatekeeper

SESSION = "d64"
CONTEXT_ID = "00000000-0000-4000-8000-000000000002"
AGENTS = ("kael", "barris")


def _wait_decision(agent: str, tick: int, *, session: str = SESSION) -> AgentDecision:
    return AgentDecision.model_validate(
        {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": session,
            "tick_id": tick,
            "agent_id": agent,
            "context_id": CONTEXT_ID,
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
            "rationale": "obserwuje",
        }
    )


def _ctx(agent: str, tick: int, graph_version: int, agent_version: int) -> GraphContext:
    return GraphContext(
        root_key=agent,
        tick=tick,
        depth=2,
        graph_version=graph_version,
        lock_tokens={
            f"Agent:{agent}": LockToken(version=agent_version, updated_tick=0, writer_turn_id=None)
        },
    )


def _idle_actions(agent: str) -> tuple[ValidatedAction, ...]:
    return (ValidatedAction(kind="idle", params={"summary": f"{agent} czeka"}),)


async def _scalar(driver: Any, query: str, **params: object) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _rows(driver: Any, query: str, **params: object) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _graph_version(driver: Any) -> int:
    return int(await _scalar(driver, "MATCH (w:_WorldState {key: 'world'}) RETURN w.graph_version"))


async def _agent_version(driver: Any, agent: str) -> int:
    return int(await _scalar(driver, "MATCH (a:Agent {key: $key}) RETURN a.version", key=agent))


async def _audit_turn_keys(driver: Any) -> list[str]:
    rows = await _rows(driver, "MATCH (t:_TurnAudit) RETURN t.turn_key AS key ORDER BY t.turn_key")
    return [str(row["key"]) for row in rows]


async def _state_snapshot(driver: Any) -> tuple[Any, ...]:
    agent_versions = tuple([await _agent_version(driver, agent) for agent in AGENTS])
    own_audit = [key for key in await _audit_turn_keys(driver) if key.startswith(f"{SESSION}:")]
    return (
        await _graph_version(driver),
        agent_versions,
        own_audit,
    )


async def test_d5_gatekeeper_conflict_sequence_against_real_writer(seeded) -> None:
    """INV-GK-INT: the real Writer + TransactionGatekeeper surface the exact structured tuples
    for G3, G4, lease (with holder) and node_cas; a conflict mutates nothing; replay returns
    replayed=True with unchanged graph_version even from a stale ctx; and after the mixed
    sequence graph_version delta == non-replayed commits, each agent's node version delta == its
    applied idle commits, and the audit ledger holds exactly the committed turn_ids."""
    gate = TransactionGatekeeper(GraphRepository(seeded), Writer(seeded))
    gv0 = await _graph_version(seeded)
    kael0 = await _agent_version(seeded, "kael")
    barris0 = await _agent_version(seeded, "barris")
    expected_audit: list[str] = []
    expected_idle = {"kael": 0, "barris": 0}

    # 1. Valid commit: kael tick 0, current graph_version and agent version.
    kael_tick0 = _wait_decision("kael", 0)
    first = await gate.commit_turn(
        _ctx("kael", 0, gv0, kael0),
        kael_tick0,
        strict_graph_version=True,
        lease_owner="worker-0",
        actions=_idle_actions("kael"),
    )
    assert first.attempts == 1
    assert first.outcome.replayed is False
    assert first.outcome.events_created == 1
    assert first.outcome.graph_version_after == gv0 + 1
    assert await _graph_version(seeded) == gv0 + 1
    assert await _agent_version(seeded, "kael") == kael0 + 1
    expected_idle["kael"] += 1
    expected_audit.append("d64:0:kael")

    # 2. G3: strict graph_version stale by one commit.
    before = await _state_snapshot(seeded)
    with pytest.raises(TurnRejected) as g3_info:
        await gate.commit_turn(
            _ctx("barris", 0, gv0, barris0),
            _wait_decision("barris", 0),
            strict_graph_version=True,
            lease_owner="worker-0",
            actions=_idle_actions("barris"),
        )
    g3 = g3_info.value
    assert g3.code is ErrorCode.E_STALE_SNAPSHOT
    assert (g3.guard, g3.node, g3.expected, g3.actual) == (
        "G3",
        "graph_version",
        gv0,
        gv0 + 1,
    )
    assert g3.policy is ConflictPolicy.REGENERATE
    assert g3.describe() == f"guard=G3 node=graph_version expected={gv0} actual={gv0 + 1}"
    assert await _state_snapshot(seeded) == before

    # 3. G4: non-strict graph_version ahead of the committed marker.
    with pytest.raises(TurnRejected) as g4_info:
        await gate.commit_turn(
            _ctx("barris", 0, gv0 + 5, barris0),
            _wait_decision("barris", 0),
            strict_graph_version=False,
            lease_owner="worker-0",
            actions=_idle_actions("barris"),
        )
    g4 = g4_info.value
    assert g4.code is ErrorCode.E_STALE_SNAPSHOT
    assert (g4.guard, g4.node, g4.expected, g4.actual) == (
        "G4",
        "graph_version",
        gv0 + 5,
        gv0 + 1,
    )
    assert g4.describe() == f"guard=G4 node=graph_version expected={gv0 + 5} actual={gv0 + 1}"
    assert await _state_snapshot(seeded) == before

    # 4. Lease conflict: an active externally-held lease names the holder.
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'barris'}) "
            "SET a.lease_owner = 'other-holder', a.lease_expires_tick = 1000"
        )
    lease_before = await _state_snapshot(seeded)
    with pytest.raises(TurnRejected) as lease_info:
        await gate.commit_turn(
            _ctx("barris", 1, gv0 + 1, barris0),
            _wait_decision("barris", 1),
            strict_graph_version=True,
            lease_owner="worker-0",
            actions=_idle_actions("barris"),
        )
    lease_exc = lease_info.value
    assert lease_exc.code is ErrorCode.E_LEASE_HELD
    assert (
        lease_exc.guard,
        lease_exc.node,
        lease_exc.expected,
        lease_exc.actual,
        lease_exc.holder,
    ) == ("lease", "barris", "worker-0", "other-holder", "other-holder")
    assert "guard=lease" in lease_exc.describe()
    assert "node=barris" in lease_exc.describe()
    assert "holder=other-holder" in lease_exc.describe()
    assert await _state_snapshot(seeded) == lease_before
    # The refused transaction did not take or release the foreign lease (rolled back).
    assert (
        await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.lease_owner")
        == "other-holder"
    )
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'barris'}) SET a.lease_owner = NULL, a.lease_expires_tick = NULL"
        )

    # 5. node_cas: stale expected agent node version (kael is at kael0 + 1 now).
    cas_before = await _state_snapshot(seeded)
    with pytest.raises(TurnRejected) as cas_info:
        await gate.commit_turn(
            _ctx("kael", 1, gv0 + 1, kael0),
            _wait_decision("kael", 1),
            strict_graph_version=True,
            lease_owner="worker-0",
            actions=_idle_actions("kael"),
        )
    cas_exc = cas_info.value
    assert cas_exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert (cas_exc.guard, cas_exc.node, cas_exc.expected) == ("node_cas", "kael", kael0)
    # G6 probes the node inside the refused transaction (after the template's increment-then-
    # verify SET), so the diagnostic actual is an int that differs from the stale expectation;
    # the committed version is unchanged (snapshot equality asserts the rollback).
    assert isinstance(cas_exc.actual, int)
    assert cas_exc.actual != kael0
    assert f"guard=node_cas node=kael expected={kael0} actual={cas_exc.actual}" == (
        cas_exc.describe()
    )
    assert await _state_snapshot(seeded) == cas_before

    # 6. Replay: the committed kael tick-0 turn with a stale ctx is an idempotent no-op.
    replay_before = await _state_snapshot(seeded)
    replay = await gate.commit_turn(
        _ctx("kael", 0, gv0, kael0),
        kael_tick0,
        strict_graph_version=True,
        lease_owner="worker-0",
        actions=_idle_actions("kael"),
    )
    assert replay.attempts == 1
    assert replay.outcome.replayed is True
    assert replay.outcome.graph_version_after == gv0 + 1
    assert replay.outcome.events_created == 0
    assert await _state_snapshot(seeded) == replay_before

    # 7. Bounded deterministic mixed valid/conflict sequence.
    barris_tick1 = _wait_decision("barris", 1)
    barris_commit = await gate.commit_turn(
        _ctx("barris", 1, gv0 + 1, barris0),
        barris_tick1,
        strict_graph_version=True,
        lease_owner="worker-0",
        actions=_idle_actions("barris"),
    )
    assert barris_commit.attempts == 1
    assert barris_commit.outcome.replayed is False
    assert barris_commit.outcome.events_created == 1
    assert barris_commit.outcome.graph_version_after == gv0 + 2
    expected_idle["barris"] += 1
    expected_audit.append("d64:1:barris")

    with pytest.raises(TurnRejected) as mixed_g3_info:
        await gate.commit_turn(
            _ctx("kael", 1, gv0 + 1, kael0 + 1),
            _wait_decision("kael", 1),
            strict_graph_version=True,
            lease_owner="worker-0",
            actions=_idle_actions("kael"),
        )
    mixed_g3 = mixed_g3_info.value
    assert (mixed_g3.guard, mixed_g3.node, mixed_g3.expected, mixed_g3.actual) == (
        "G3",
        "graph_version",
        gv0 + 1,
        gv0 + 2,
    )

    # The previously-conflicting turn id "d64:1:kael" is still free to commit with a fresh ctx.
    kael_tick1 = _wait_decision("kael", 1)
    kael_commit = await gate.commit_turn(
        _ctx("kael", 1, gv0 + 2, kael0 + 1),
        kael_tick1,
        strict_graph_version=True,
        lease_owner="worker-0",
        actions=_idle_actions("kael"),
    )
    assert kael_commit.outcome.replayed is False
    assert kael_commit.outcome.events_created == 1
    assert kael_commit.outcome.graph_version_after == gv0 + 3
    expected_idle["kael"] += 1
    expected_audit.append("d64:1:kael")

    with pytest.raises(TurnRejected) as mixed_cas_info:
        await gate.commit_turn(
            _ctx("barris", 2, gv0 + 3, barris0),
            _wait_decision("barris", 2),
            strict_graph_version=True,
            lease_owner="worker-0",
            actions=_idle_actions("barris"),
        )
    mixed_cas = mixed_cas_info.value
    assert mixed_cas.code is ErrorCode.E_STALE_SNAPSHOT
    assert (mixed_cas.guard, mixed_cas.node, mixed_cas.expected) == (
        "node_cas",
        "barris",
        barris0,
    )
    assert isinstance(mixed_cas.actual, int)
    assert mixed_cas.actual != barris0

    barris_replay = await gate.commit_turn(
        _ctx("barris", 1, gv0 + 1, barris0),
        barris_tick1,
        strict_graph_version=True,
        lease_owner="worker-0",
        actions=_idle_actions("barris"),
    )
    assert barris_replay.outcome.replayed is True
    assert barris_replay.outcome.graph_version_after == gv0 + 3
    assert barris_replay.outcome.events_created == 0

    kael_tick2 = await gate.commit_turn(
        _ctx("kael", 2, gv0 + 3, kael0 + 2),
        _wait_decision("kael", 2),
        strict_graph_version=False,
        lease_owner="worker-0",
        actions=_idle_actions("kael"),
    )
    assert kael_tick2.outcome.replayed is False
    assert kael_tick2.outcome.events_created == 1
    assert kael_tick2.outcome.graph_version_after == gv0 + 4
    expected_idle["kael"] += 1
    expected_audit.append("d64:2:kael")

    # Final no-lost-writes ledger check.
    committed = len(expected_audit)
    assert committed == 4
    assert expected_idle == {"kael": 3, "barris": 1}
    assert await _graph_version(seeded) - gv0 == committed
    assert await _agent_version(seeded, "kael") == kael0 + expected_idle["kael"]
    assert await _agent_version(seeded, "barris") == barris0 + expected_idle["barris"]
    audit_keys = await _audit_turn_keys(seeded)
    own = [key for key in audit_keys if key.startswith(f"{SESSION}:")]
    assert own == sorted(expected_audit)
    assert len(set(own)) == len(own) == committed
    # The successful barris commit released the lease it took (L2).
    assert await _scalar(seeded, "MATCH (a:Agent {key:'barris'}) RETURN a.lease_owner") is None
