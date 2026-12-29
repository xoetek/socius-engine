"""D99 integration (real Neo4j): courtship handshake, eligibility backstops, C19, death scope.

Covers the three real-graph write templates (propose -> accept writes both PARTNER edges and a
partnership Event; propose -> decline writes only the decline Event with no degraded turn), the
Event-derived pending window (no/stale proposal refuses E_NO_PROPOSAL), the validator/gatekeeper
and template backstop eligibility gates, the D99-D5 dead-partner rule, PARTNER rendering in the
slice, and C19 clean/violation cases.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from socius_engine.domain import (
    Conflict,
    ErrorCode,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
)
from socius_engine.domain.trust import COURTSHIP_WINDOW_TICKS
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.queries import CHECK_QUERIES
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ConsistencyChecker,
    ContextBuilder,
    TransactionGatekeeper,
    TurnRunner,
)

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
SESSION = "d99:it"


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


def _payload(
    agent: str,
    action: dict[str, Any],
    *,
    tick: int,
    dialogue: str | None = None,
) -> str:
    data: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": SESSION,
        "tick_id": tick,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
    }
    if dialogue is not None:
        data["dialogue"] = dialogue
    data["rationale"] = "działanie"
    return json.dumps(data, ensure_ascii=False)


def _runner(driver: Any, responses: list[str]) -> TurnRunner:
    repo = GraphRepository(driver)
    return TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, Writer(driver)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=3000),
        session_id=SESSION,
        intent_synonyms=_fixture().intent_synonyms,
    )


async def _rows(driver: Any, query: str, **params: Any) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(query, **params)
        return [dict(record) async for record in result]


async def _scalar(driver: Any, query: str, **params: Any) -> Any:
    async with driver.session() as session:
        record = await (await session.run(query, **params)).single()
    assert record is not None, query
    return record[0]


async def _agent_version(driver: Any, agent: str) -> int:
    return int(
        await _scalar(
            driver,
            "MATCH (a:Agent {key: $agent}) RETURN a.version",
            agent=agent,
        )
    )


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


async def _boost_knows(driver: Any, source: str, target: str) -> None:
    """Set an active qualifying KNOWS edge (trust 0.5, affinity 0.7) actor -> target."""
    async with driver.session() as session:
        await session.run(
            "MATCH (a:Agent {key: $source}), (b:Agent {key: $target}) "
            "MERGE (a)-[r:KNOWS]->(b) "
            "SET r.trust = 0.5, r.affinity = 0.7, r.since_tick = 0, "
            "r.valid_from_tick = 0, r.valid_to_tick = NULL, r.last_interaction_tick = 0, "
            "r.source = 'world_init', r.confidence = 1.0, r.version = coalesce(r.version, 0) + 1",
            source=source,
            target=target,
        )


async def _partner_edges(driver: Any) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (a:Agent)-[r:PARTNER]->(b:Agent) "
        "RETURN a.key AS source, b.key AS target, properties(r) AS props "
        "ORDER BY a.key, b.key",
    )


async def _event_rows(driver: Any, kind: str) -> list[dict[str, Any]]:
    return await _rows(
        driver,
        "MATCH (e:Entity:Event {kind: $kind}) "
        "OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location) "
        "RETURN properties(e) AS props, collect(DISTINCT l.key) AS locations",
        kind=kind,
    )


async def _turn(
    driver: Any,
    *,
    agent: str,
    tick: int,
    actions: tuple[ValidatedAction, ...],
    label: str,
    extra_agents: tuple[str, ...] = (),
) -> ValidatedTurn:
    versions = {f"Agent:{agent}": await _agent_version(driver, agent)}
    for extra in extra_agents:
        versions[f"Agent:{extra}"] = await _agent_version(driver, extra)
    return ValidatedTurn(
        turn_id=f"d99:direct:{label}:{tick}:{agent}",
        session_id=SESSION,
        tick=tick,
        agent_key=agent,
        graph_version=await _graph_version(driver),
        expected_versions=versions,
        actions=actions,
    )


# --------------------------------------------------------------------------- A2 handshake


async def test_propose_accept_writes_symmetric_partner_edges_event_and_slice(seeded: Any) -> None:
    await _boost_knows(seeded, "kael", "barris")
    kael_propose = _runner(
        seeded,
        [
            _payload(
                "kael",
                {"type": "PROPOSE_PARTNERSHIP", "target_agent_id": "a:barris"},
                tick=1,
            )
        ],
    )
    proposed = await kael_propose.run("kael", 1)
    assert proposed.report.degraded is False, proposed.report.errors
    assert proposed.report.action_type == "PROPOSE_PARTNERSHIP"
    assert proposed.command is not None and proposed.command.action.type == "PROPOSE_PARTNERSHIP"
    assert await _partner_edges(seeded) == []

    proposal_events = await _event_rows(seeded, "courtship")
    assert len(proposal_events) == 1
    proposal = proposal_events[0]["props"]
    assert proposal["actor_key"] == "kael" and proposal["target_key"] == "barris"
    assert proposal["tick"] == 1 and proposal["visibility"] == "PUBLIC"
    assert proposal_events[0]["locations"] == ["karczma"]
    roles = {
        str(row["a"]): str(row["r"])
        for row in await _rows(
            seeded,
            "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) RETURN a.key AS a, r.role AS r",
            key=str(proposal["key"]),
        )
    }
    assert roles == {"kael": "actor", "barris": "target"}

    barris_accept = _runner(
        seeded,
        [
            _payload(
                "barris",
                {"type": "ACCEPT_PARTNERSHIP", "target_agent_id": "a:kael"},
                tick=2,
            )
        ],
    )
    accepted = await barris_accept.run("barris", 2)
    assert accepted.report.degraded is False, accepted.report.errors
    assert accepted.report.action_type == "ACCEPT_PARTNERSHIP"
    assert accepted.command is not None and accepted.command.action.type == "ACCEPT_PARTNERSHIP"

    edges = await _partner_edges(seeded)
    assert [(row["source"], row["target"]) for row in edges] == [
        ("barris", "kael"),
        ("kael", "barris"),
    ]
    for row in edges:
        assert row["props"]["since_tick"] == 2
        assert row["props"]["valid_from_tick"] == 2
        assert row["props"]["version"] == 1

    partnership_events = await _event_rows(seeded, "partnership")
    assert len(partnership_events) == 1
    event = partnership_events[0]["props"]
    assert event["actor_key"] == "barris" and event["target_key"] == "kael"
    assert event["tick"] == 2 and partnership_events[0]["locations"] == ["karczma"]
    roles = {
        str(row["a"]): str(row["r"])
        for row in await _rows(
            seeded,
            "MATCH (a:Agent)-[r:PARTICIPATED_IN]->(:Event {key: $key}) RETURN a.key AS a, r.role AS r",
            key=str(event["key"]),
        )
    }
    assert roles == {"kael": "target", "barris": "actor"}

    # D99-D2: PARTNER is visible in the slice/KRAW and as an affordance partner marker.
    await Writer(seeded).seal_tick(2)
    repo = GraphRepository(seeded)
    ctx = await repo.ego_subgraph("kael", 2, depth=2, allowed_visibility=["PUBLIC"])
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael")
    assert any("|PARTNER|a:barris" in line for line in built.text.splitlines())
    assert any("|partner" in line for line in built.sections["DOSTĘPNE"])
    assert any("zawiera partnerstwo" in line for line in built.sections["ZDARZENIA"])
    assert await repo.run_check("C19_partner") == []


async def test_propose_decline_writes_only_decline_event_and_never_degrades(seeded: Any) -> None:
    await _boost_knows(seeded, "kael", "barris")
    proposed = await _runner(
        seeded,
        [
            _payload(
                "kael",
                {"type": "PROPOSE_PARTNERSHIP", "target_agent_id": "a:barris"},
                tick=1,
            )
        ],
    ).run("kael", 1)
    assert proposed.report.degraded is False

    declined = await _runner(
        seeded,
        [
            _payload(
                "barris",
                {"type": "DECLINE_PARTNERSHIP", "target_agent_id": "a:kael"},
                tick=2,
            )
        ],
    ).run("barris", 2)
    assert declined.report.degraded is False, declined.report.errors
    assert declined.report.fallback_reason is None
    assert declined.report.action_type == "DECLINE_PARTNERSHIP"
    assert declined.command is not None and declined.command.action.type == "DECLINE_PARTNERSHIP"

    assert await _partner_edges(seeded) == []
    assert len(await _event_rows(seeded, "partnership")) == 0
    decline_events = await _event_rows(seeded, "courtship_declined")
    assert len(decline_events) == 1
    assert decline_events[0]["props"]["actor_key"] == "barris"
    assert decline_events[0]["props"]["target_key"] == "kael"
    await Writer(seeded).seal_tick(2)
    assert await GraphRepository(seeded).run_check("C19_partner") == []


async def test_accept_without_or_with_stale_proposal_refuses_e_no_proposal(seeded: Any) -> None:
    await _boost_knows(seeded, "kael", "barris")
    no_proposal_payload = _payload(
        "barris", {"type": "ACCEPT_PARTNERSHIP", "target_agent_id": "a:kael"}, tick=2
    )
    refused = await _runner(seeded, [no_proposal_payload] * 3).run("barris", 2)
    assert refused.report.degraded is True
    assert str(refused.report.fallback_reason).startswith("E_NO_PROPOSAL")
    assert all(a.error_code == "E_NO_PROPOSAL" for a in refused.report.rejected_attempts)
    assert await _partner_edges(seeded) == []
    assert len(await _event_rows(seeded, "partnership")) == 0

    # Stale proposal outside COURTSHIP_WINDOW_TICKS: direct writer template backstop refuses.
    writer = Writer(seeded)
    proposed = await writer.commit_turn(
        await _turn(
            seeded,
            agent="kael",
            tick=1,
            actions=(ValidatedAction(kind="propose_partnership", params={"target_key": "barris"}),),
            label="stale-propose",
        ),
        lease_owner="d99-stale",
    )
    assert proposed.replayed is False
    stale_tick = 1 + COURTSHIP_WINDOW_TICKS + 1
    with pytest.raises(Conflict) as exc:
        await writer.commit_turn(
            await _turn(
                seeded,
                agent="barris",
                tick=stale_tick,
                actions=(
                    ValidatedAction(kind="accept_partnership", params={"target_key": "kael"}),
                ),
                label="stale-accept",
                extra_agents=("kael",),
            ),
            lease_owner="d99-stale",
        )
    assert exc.value.code is ErrorCode.E_NO_PROPOSAL
    assert exc.value.guard == "courtship:ineligible"
    assert await _partner_edges(seeded) == []


# --------------------------------------------------------------------------- A3 template backstops


async def test_template_backstop_refuses_each_ineligible_case(seeded: Any) -> None:
    writer = Writer(seeded)

    async def attempt(
        *,
        agent: str,
        target: str,
        kind: str = "propose_partnership",
        tick: int = 2,
        label: str,
        extra_agents: tuple[str, ...] = (),
    ) -> Conflict:
        with pytest.raises(Conflict) as exc:
            await writer.commit_turn(
                await _turn(
                    seeded,
                    agent=agent,
                    tick=tick,
                    actions=(
                        ValidatedAction(kind=kind, params={"target_key": target}),  # type: ignore[arg-type]
                    ),
                    label=label,
                    extra_agents=extra_agents,
                ),
                lease_owner="d99-backstop",
            )
        return exc.value

    # Dead target (writer commit-time dead guard + template E_AGENT_DEAD clause).
    async with seeded.session() as session:
        await session.run(
            "MATCH (b:Agent {key:'barris'}) SET b.status='dead', b.died_tick=1, b.updated_tick=2 "
            "WITH b MATCH (b)-[r:LOCATED_IN]->() WHERE r.valid_to_tick IS NULL "
            "SET r.valid_to_tick=2, r.updated_tick=2, r.version=coalesce(r.version,1)+1"
        )
    dead = await attempt(agent="kael", target="barris", label="dead-target")
    assert dead.code is ErrorCode.E_AGENT_DEAD
    assert dead.guard == "agent_alive"
    # Restore barris alive and co-located for the remaining precondition checks.
    async with seeded.session() as session:
        await session.run(
            "MATCH (b:Agent {key:'barris'}) SET b.status='alive', b.died_tick=NULL, b.updated_tick=2 "
            "WITH b MATCH (l:Location {key:'karczma'}) "
            "CREATE (b)-[:LOCATED_IN {since_tick:0, valid_from_tick:0, valid_to_tick:null, "
            "source:'world_init', confidence:1.0, version:1}]->(l)"
        )

    # Not co-located: marta is at rynek, kael at karczma.
    not_colocated = await attempt(agent="kael", target="marta", label="not-colocated")
    assert not_colocated.code is ErrorCode.E_NOT_CO_LOCATED
    assert not_colocated.details["actual"] == "E_NOT_CO_LOCATED"

    # Child target: a new co-located under-16 agent.
    async with seeded.session() as session:
        await session.run(
            "MERGE (c:Entity:Agent {key:'child'}) "
            "SET c.label='Agent', c.name='Child', c.status='alive', c.birth_tick=2, "
            "c.version=1, c.updated_tick=0, c.visibility='PUBLIC' "
            "WITH c MATCH (l:Location {key:'karczma'}) "
            "MERGE (c)-[r:LOCATED_IN]->(l) "
            "SET r.since_tick=0, r.valid_from_tick=0, r.valid_to_tick=NULL, r.version=1"
        )
    child = await attempt(agent="kael", target="child", label="child-target")
    assert child.code is ErrorCode.E_COURTSHIP_INELIGIBLE
    assert child.guard == "courtship:child"
    assert child.details["actual"] == "E_COURTSHIP_INELIGIBLE:child"

    # Already partnered to a living agent.
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'kael'}), (b:Agent {key:'barris'}) "
            "CREATE (a)-[:PARTNER {since_tick:0, valid_from_tick:0, version:1}]->(b), "
            "(b)-[:PARTNER {since_tick:0, valid_from_tick:0, version:1}]->(a)"
        )
    partnered = await attempt(agent="kael", target="barris", label="already-partnered")
    assert partnered.code is ErrorCode.E_COURTSHIP_INELIGIBLE
    assert partnered.guard == "courtship:already_partnered"
    async with seeded.session() as session:
        await session.run("MATCH ()-[r:PARTNER]->() DELETE r")

    # Below affinity and below trust thresholds.
    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'kael'})-[r:KNOWS]->(b:Agent {key:'barris'}) "
            "SET r.trust=0.5, r.affinity=0.4"
        )
    low_aff = await attempt(agent="kael", target="barris", label="low-affinity")
    assert low_aff.code is ErrorCode.E_COURTSHIP_INELIGIBLE
    assert low_aff.guard == "courtship:affinity"

    async with seeded.session() as session:
        await session.run(
            "MATCH (a:Agent {key:'kael'})-[r:KNOWS]->(b:Agent {key:'barris'}) "
            "SET r.trust=0.0, r.affinity=0.7"
        )
    low_trust = await attempt(agent="kael", target="barris", label="low-trust")
    assert low_trust.code is ErrorCode.E_COURTSHIP_INELIGIBLE
    assert low_trust.guard == "courtship:trust"

    # Accept and decline with no pending proposal.
    accept_none = await attempt(
        agent="kael",
        target="barris",
        kind="accept_partnership",
        label="accept-none",
        extra_agents=("barris",),
    )
    assert accept_none.code is ErrorCode.E_NO_PROPOSAL
    assert accept_none.details["actual"] == "E_NO_PROPOSAL"
    decline_none = await attempt(
        agent="kael",
        target="barris",
        kind="decline_partnership",
        label="decline-none",
    )
    assert decline_none.code is ErrorCode.E_NO_PROPOSAL

    # Self-target is refused by writer param validation before any template runs.
    with pytest.raises(Exception) as self_exc:
        await writer.commit_turn(
            await _turn(
                seeded,
                agent="kael",
                tick=3,
                actions=(
                    ValidatedAction(kind="propose_partnership", params={"target_key": "kael"}),
                ),
                label="self-target",
            ),
            lease_owner="d99-backstop",
        )
    assert getattr(self_exc.value, "code", None) is ErrorCode.E_SELF_TARGET


# --------------------------------------------------------------------------- A3 death scope


async def test_dead_partner_edge_persists_and_does_not_block_new_partnership(seeded: Any) -> None:
    await _boost_knows(seeded, "kael", "barris")
    proposed = await _runner(
        seeded,
        [
            _payload(
                "kael",
                {"type": "PROPOSE_PARTNERSHIP", "target_agent_id": "a:barris"},
                tick=1,
            )
        ],
    ).run("kael", 1)
    assert proposed.report.degraded is False
    accepted = await _runner(
        seeded,
        [
            _payload(
                "barris",
                {"type": "ACCEPT_PARTNERSHIP", "target_agent_id": "a:kael"},
                tick=2,
            )
        ],
    ).run("barris", 2)
    assert accepted.report.degraded is False

    # D98-style death of barris: status/died_tick set, open LOCATED_IN closed, PARTNER kept.
    async with seeded.session() as session:
        await session.run(
            "MATCH (b:Agent {key:'barris'}) SET b.status='dead', b.died_tick=3, b.updated_tick=3 "
            "WITH b MATCH (b)-[r:LOCATED_IN]->() WHERE r.valid_to_tick IS NULL "
            "SET r.valid_to_tick=3, r.updated_tick=3, r.version=coalesce(r.version,1)+1"
        )
        await session.run(
            "MATCH (m:Agent {key:'marta'})-[r:LOCATED_IN]->(:Location {key:'rynek'}) "
            "WHERE r.valid_to_tick IS NULL "
            "SET r.valid_to_tick=3, r.updated_tick=3, r.version=coalesce(r.version,1)+1"
        )
        await session.run(
            "MATCH (m:Agent {key:'marta'}), (l:Location {key:'karczma'}) "
            "CREATE (m)-[:LOCATED_IN {since_tick:3, valid_from_tick:3, valid_to_tick:null, "
            "source:'world_init', confidence:1.0, version:1}]->(l)"
        )
    await _boost_knows(seeded, "kael", "marta")

    # kael already has a PARTNER edge to dead barris (memory) but may partner with living marta.
    assert len(await _partner_edges(seeded)) == 2
    reproposed = await _runner(
        seeded,
        [
            _payload(
                "kael",
                {"type": "PROPOSE_PARTNERSHIP", "target_agent_id": "a:marta"},
                tick=4,
            )
        ],
    ).run("kael", 4)
    assert reproposed.report.degraded is False, reproposed.report.errors
    reaccepted = await _runner(
        seeded,
        [
            _payload(
                "marta",
                {"type": "ACCEPT_PARTNERSHIP", "target_agent_id": "a:kael"},
                tick=5,
            )
        ],
    ).run("marta", 5)
    assert reaccepted.report.degraded is False, reaccepted.report.errors

    edges = await _partner_edges(seeded)
    assert {(row["source"], row["target"]) for row in edges} == {
        ("kael", "barris"),
        ("barris", "kael"),
        ("kael", "marta"),
        ("marta", "kael"),
    }
    # The dead partner's edges stay, and C19 stays green (exclusivity scoped to living partners).
    assert len(edges) == 4
    await Writer(seeded).seal_tick(5)
    repo = GraphRepository(seeded)
    assert await repo.run_check("C19_partner") == []
    report = await ConsistencyChecker(repo).run(list(CHECK_QUERIES))
    assert report.ok, report.to_json()


# --------------------------------------------------------------------------- A5 C19 checks


async def test_c19_clean_and_reports_asymmetry_future_and_two_living_partners(seeded: Any) -> None:
    repo = GraphRepository(seeded)
    assert await repo.run_check("C19_partner") == []

    async def add_edge(source: str, target: str, since: int = 0) -> None:
        async with seeded.session() as session:
            await session.run(
                "MATCH (a:Agent {key:$source}), (b:Agent {key:$target}) "
                "MERGE (a)-[r:PARTNER]->(b) "
                "SET r.since_tick=$since, r.valid_from_tick=$since, r.version=1",
                source=source,
                target=target,
                since=since,
            )

    async def clear() -> None:
        async with seeded.session() as session:
            await session.run("MATCH ()-[r:PARTNER]->() DELETE r")

    # One-directional edge: asymmetric.
    await add_edge("kael", "barris", 0)
    rows = await repo.run_check("C19_partner")
    assert rows and {str(row["violation"]) for row in rows} == {"asymmetric"}
    await clear()

    # Future since_tick on a symmetric pair.
    await add_edge("kael", "barris", 99)
    await add_edge("barris", "kael", 99)
    rows = await repo.run_check("C19_partner")
    assert rows and {str(row["violation"]) for row in rows} == {"since_in_future"}
    await clear()

    # Two living partners for kael.
    for source, target in (
        ("kael", "barris"),
        ("barris", "kael"),
        ("kael", "marta"),
        ("marta", "kael"),
    ):
        await add_edge(source, target, 0)
    rows = await repo.run_check("C19_partner")
    assert rows and {str(row["violation"]) for row in rows} == {"two_living_partners"}
    assert {str(row["source"]) for row in rows} == {"kael"}
    await clear()

    # Non-agent endpoint.
    async with seeded.session() as session:
        await session.run(
            "MATCH (l:Location {key:'karczma'}), (a:Agent {key:'kael'}) "
            "CREATE (l)-[:PARTNER {since_tick:0, valid_from_tick:0, version:1}]->(a)"
        )
    rows = await repo.run_check("C19_partner")
    assert rows and {str(row["violation"]) for row in rows} == {"endpoint_not_agent"}
