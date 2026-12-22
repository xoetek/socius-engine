"""D35 belief-write integration tests (real Neo4j via ``seeded``).

Covers D35-T1 (``memory_proposals`` → ``KNOWS_ABOUT`` edge, idempotent re-proposal, typed
refusals that leave the graph untouched), D35-T3 (``assert_fact`` typed refusal), and D35-T4
(the next turn's rendered prompt shows the belief under ``PRZEKONANIA`` while a PUBLIC fact stays
``PRAWDA``/``via=PUBLIC``).
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import (
    ErrorCode,
    ObservationEvent,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
)
from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceCapabilities, InferenceOutcome, MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    EventQueue,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
    to_validated_actions,
)
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

TARGET = "f_seed_barris_likes_kael"
TICK = 3

_HEADERS = {
    "AGENT",
    "ZADANIA",
    "RELACJE",
    "PRAWDA",
    "PRZEKONANIA",
    "ZDARZENIA",
    "DALSZE",
    "KRAWEDZIE",
}


def _proposal(
    target: str,
    evidence: str | None,
    *,
    kind: str = "BELIEF",
    predicate: str = "KNOWS_ABOUT",
    confidence: float = 0.8,
    statement: str = "Barris szanuje Kaela",
) -> dict[str, Any]:
    return {
        "proposal_id": str(uuid4()),
        "kind": kind,
        "predicate": predicate,
        "target_id": target,
        "statement": statement,
        "confidence": confidence,
        "evidence_event_id": evidence,
    }


def _decision_json(
    agent: str,
    *,
    proposals: list[dict[str, Any]] | None = None,
    action: dict[str, Any] | None = None,
) -> str:
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": "d35",
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action or {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    }
    if proposals is not None:
        payload["memory_proposals"] = proposals
    return json.dumps(payload, ensure_ascii=False)


def _build_runner(
    driver: Any, responses: list[str], *, session: str, budget: int = 2000
) -> tuple[TurnRunner, GraphRepository, Writer]:
    repo = GraphRepository(driver)
    writer = Writer(driver)
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(responses),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=budget),
        session_id=session,
    )
    return runner, repo, writer


async def _link_target_into_kael_slice(driver: Any) -> None:
    """Make the PUBLIC target reachable from kael at hop 2 without an existing belief edge.

    ``f_seed_barris_likes_kael`` is PUBLIC but only known_by ``barris``; the ego query traverses
    edges, so a ``SUPERSEDES`` link from a fact in kael's slice puts it in the PUBLIC slice
    without creating a ``KNOWS_ABOUT`` edge.
    """
    async with driver.session() as session:
        await session.run(
            """
            MATCH (src:Entity:Fact {key: 'f_seed_debt'}),
                  (dst:Entity:Fact {key: $target})
            MERGE (src)-[r:SUPERSEDES]->(dst)
            SET r.valid_from_tick = 0, r.source = 'world_init'
            """,
            target=TARGET,
        )


async def _knows_props(driver: Any, agent: str, target: str) -> list[dict[str, Any]]:
    async with driver.session() as session:
        result = await session.run(
            """
            MATCH (:Agent {key: $agent})-[r:KNOWS_ABOUT]->(:Fact {key: $target})
            RETURN properties(r) AS props
            """,
            agent=agent,
            target=target,
        )
        return [dict(record["props"]) async for record in result]


async def _count_edges(driver: Any, agent: str) -> int:
    async with driver.session() as session:
        record = await (
            await session.run(
                "MATCH (:Agent {key: $agent})-[r:KNOWS_ABOUT]->() RETURN count(r) AS n",
                agent=agent,
            )
        ).single()
        assert record is not None
        return int(record["n"])


async def _count_label(driver: Any, label: str) -> int:
    async with driver.session() as session:
        record = await (await session.run(f"MATCH (n:{label}) RETURN count(n) AS n")).single()
        assert record is not None
        return int(record["n"])


async def _count_claim_facts(driver: Any) -> int:
    async with driver.session() as session:
        record = await (
            await session.run("MATCH (f:Fact) WHERE f.origin = 'llm_claim' RETURN count(f) AS n")
        ).single()
        assert record is not None
        return int(record["n"])


# -- D35-T1: belief write end-to-end ------------------------------------------


async def test_belief_write_end_to_end_and_t13_is_belief_only(seeded):
    await _link_target_into_kael_slice(seeded)
    decision = _decision_json(
        "kael",
        proposals=[_proposal(TARGET, "f_seed_debt", confidence=0.8)],
    )
    runner, repo, writer = _build_runner(seeded, [decision], session="d35:belief")
    result = await runner.run("kael", TICK)
    assert result.report.degraded is False, result.report.errors

    rows = await _knows_props(seeded, "kael", TARGET)
    assert len(rows) == 1
    props = rows[0]
    assert props["learned_tick"] == TICK
    assert props["source"] == "llm"
    assert props["confidence"] == pytest.approx(0.8)
    assert props["stance"] == "believe"
    assert props["valid_from_tick"] == TICK
    assert props["version"] == 1

    # World tick must cover the committed tick before the temporal checks (C11/C13).
    await writer.seal_tick(TICK)
    assert await repo.run_check("C11_knowledge_temporal") == []
    assert await repo.run_check("C13_belief_integrity") == []

    # Direct Writer commit of only the mapped knows_about action creates no Fact and no Event.
    assert result.decision is not None
    ctx = await repo.ego_subgraph("kael", TICK, depth=2, allowed_visibility=["PUBLIC"])
    mapped = to_validated_actions(result.decision, ctx=ctx)
    knows = [action for action in mapped if action.kind == "knows_about"]
    assert len(knows) == 1

    facts_before = await _count_label(seeded, "Fact")
    events_before = await _count_label(seeded, "Event")
    turn = ValidatedTurn(
        turn_id="d35:direct-knows",
        session_id="d35:belief",
        tick=TICK,
        agent_key="kael",
        graph_version=ctx.graph_version,
        expected_versions={k: token.version for k, token in ctx.lock_tokens.items()},
        actions=(knows[0],),
    )
    outcome = await writer.commit_turn(turn, lease_owner="worker-0")
    assert outcome.replayed is False
    assert await _count_label(seeded, "Fact") == facts_before
    assert await _count_label(seeded, "Event") == events_before
    assert len(await _knows_props(seeded, "kael", TARGET)) == 1


async def test_reproposing_the_same_belief_is_idempotent(seeded):
    await _link_target_into_kael_slice(seeded)
    runner1, _, _ = _build_runner(
        seeded,
        [_decision_json("kael", proposals=[_proposal(TARGET, "f_seed_debt", confidence=0.7)])],
        session="d35:repropose",
    )
    first = await runner1.run("kael", 1)
    assert first.report.degraded is False, first.report.errors

    runner2, _, _ = _build_runner(
        seeded,
        [_decision_json("kael", proposals=[_proposal(TARGET, "e_seed_02", confidence=0.6)])],
        session="d35:repropose",
    )
    second = await runner2.run("kael", 2)
    assert second.report.degraded is False, second.report.errors

    rows = await _knows_props(seeded, "kael", TARGET)
    assert len(rows) == 1
    assert rows[0]["learned_tick"] == 2
    assert rows[0]["version"] == 1
    assert rows[0]["valid_from_tick"] == 1


# -- D35-T1: refusals do not write, run continues ------------------------------


@pytest.mark.parametrize(
    ("proposal", "code"),
    [
        (
            _proposal("f_seed_debt", "f_seed_debt", predicate="FEELS_ABOUT"),
            ErrorCode.E_PREDICATE_NOT_ALLOWED,
        ),
        (_proposal("f_missing", "f_seed_debt"), ErrorCode.E_REF_UNKNOWN_NODE),
        (_proposal("f_seed_debt", "not-a-uuid"), ErrorCode.E_REF_UNKNOWN_NODE),
    ],
)
async def test_drop_eligible_proposal_commits_and_records_drop(seeded, proposal, code):
    text = _decision_json("kael", proposals=[proposal])
    runner, _repo, _ = _build_runner(seeded, [text], session="d35:drop")
    edges_before = await _count_edges(seeded, "kael")
    claims_before = await _count_claim_facts(seeded)

    result = await runner.run("kael", 0)

    assert result.report.degraded is False, result.report.errors
    assert result.decision is not None
    assert result.report.dropped_proposals == 1
    assert result.report.dropped_proposal_reasons == {code.value: 1}
    assert await _count_edges(seeded, "kael") == edges_before
    assert await _count_claim_facts(seeded) == claims_before == 0


async def test_truth_fact_proposal_degrades_turn_and_writes_nothing(seeded):
    proposal = _proposal("f_seed_debt", "e_seed_02", kind="TRUTH_FACT")
    text = _decision_json("kael", proposals=[proposal])
    runner, repo, _ = _build_runner(seeded, [text, text, text], session="d35:refuse")
    gv_before = (await repo.world_state())["graph_version"]
    edges_before = await _count_edges(seeded, "kael")
    claims_before = await _count_claim_facts(seeded)

    result = await runner.run("kael", 0)

    assert result.report.degraded is True
    assert result.decision is None
    joined = " ".join(result.report.errors)
    assert ErrorCode.E_TRUTH_FACT_FORBIDDEN.value in joined
    assert ErrorCode.E_TRUTH_FACT_FORBIDDEN.value in (result.report.fallback_reason or "")
    assert (await repo.world_state())["graph_version"] == gv_before
    assert await _count_edges(seeded, "kael") == edges_before
    assert await _count_claim_facts(seeded) == claims_before == 0


class _ByAgentInference:
    """Deterministic stub keyed by the agent named in the rendered prompt."""

    def __init__(self, responses: dict[str, str]) -> None:
        self._responses = responses

    async def probe(self) -> InferenceCapabilities:
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(
        self, messages: list[dict[str, str]], *, max_tokens: int | None = None, **_kw: Any
    ) -> InferenceOutcome:
        content = str(messages[-1]["content"])
        match = re.search(r"^AGENT a:([^\s|]+)", content, re.MULTILINE)
        agent = match.group(1) if match else "kael"
        return InferenceOutcome(content=self._responses[agent], attempts=1, finish_reason="stop")


def _activate(queue: EventQueue, agents: list[str], tick: int) -> None:
    for agent in agents:
        queue.ingest(
            ObservationEvent(
                event_id=uuid4(),
                session_id="d35:engine",
                tick_id=tick,
                occurred_at=datetime.now(UTC),
                kind="AGENT_SPEECH",
                source="adapter",
                actor_id=agent,
            )
        )


async def test_tick_engine_commits_both_agents_when_one_proposal_is_refused(seeded, tmp_path):
    session = "d35:engine"
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    bad = _decision_json(
        "kael",
        proposals=[_proposal("f_seed_debt", "f_seed_debt", predicate="FEELS_ABOUT")],
    )
    wait = _decision_json("barris")
    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=_ByAgentInference({"kael": bad, "barris": wait}),
        gatekeeper=TransactionGatekeeper(repo, writer),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id=session,
    )
    queue = EventQueue()
    _activate(queue, ["kael", "barris"], 1)
    trace = TraceWriter(tmp_path / "d35.jsonl")
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=queue,
        trace=trace,
        session_seed=42,
        agents=["kael", "barris"],
        session_id=session,
        repository=repo,
        writer=writer,
        turn_runner=runner,
    )
    await engine.adapter.initialize_world({}, seed=42)
    gv_before = (await repo.world_state())["graph_version"]
    edges_before = await _count_edges(seeded, "kael")
    reports = await engine.run(1, 1)
    trace.close()

    assert len(reports) == 1
    tick_report = reports[0]
    assert tick_report.status == "COMMIT"
    by_agent = {report.agent_id: report for report in tick_report.agents}
    assert set(by_agent) == {"kael", "barris"}
    assert by_agent["kael"].degraded is False
    assert by_agent["kael"].dropped_proposals == 1
    assert by_agent["kael"].dropped_proposal_reasons == {ErrorCode.E_PREDICATE_NOT_ALLOWED.value: 1}
    assert by_agent["barris"].degraded is False
    # 2 committed S1 turns (kael + barris) + 2 D39 per-tick character commits (kael, barris).
    assert tick_report.graph_version_after == gv_before + 4
    assert await _count_edges(seeded, "kael") == edges_before == 5  # only the seed beliefs


# -- D35-T3: assert_fact is refused typed ------------------------------------


async def test_assert_fact_is_refused_typed_and_never_binds_params(seeded):
    repo = GraphRepository(seeded)
    writer = Writer(seeded)
    gv = (await repo.world_state())["graph_version"]
    turn = ValidatedTurn(
        turn_id="d35:assert-fact",
        session_id="d35:assert",
        tick=0,
        agent_key="kael",
        graph_version=gv,
        actions=(ValidatedAction(kind="assert_fact", params={}),),
    )
    with pytest.raises(TurnRejected) as exc:
        await writer.commit_turn(turn, lease_owner="worker-0")
    assert exc.value.code is ErrorCode.E_UNSUPPORTED_KIND
    assert await _count_claim_facts(seeded) == 0


# -- D35-T4: belief write visible to the asking agent -------------------------


async def _create_secret_fact(driver: Any) -> None:
    async with driver.session() as session:
        await session.run(
            """
            CREATE (f:Entity:Fact {
                key: 'f_d35_secret', id: 'test_f_d35_secret', label: 'Fact',
                visibility: 'SECRET', status: 'active', observed_tick: 0,
                valid_from_tick: 0, truth: 'objective', subject_key: 'barris',
                predicate: 'UKRYWA', object_key: 'i_noz',
                statement: 'Barris ukrywa noz w karczmie', confidence: 0.8,
                source: 'world_init', origin: 'world_init', created_tick: 0,
                updated_tick: 0, version: 1, schema_version: 1
            })
            WITH f
            MATCH (kael:Entity:Agent {key: 'kael'})
            CREATE (kael)-[r:KNOWS_ABOUT {
                learned_tick: 0, confidence: 0.5, source: 'world_init',
                stance: 'believe', valid_from_tick: 0, valid_to_tick: null, version: 1
            }]->(f)
            """
        )


def _section_lines(text: str, section: str) -> list[str]:
    lines = text.splitlines()
    out: list[str] = []
    inside = False
    for line in lines:
        if line == section:
            inside = True
            continue
        if inside and line in _HEADERS:
            break
        if inside:
            out.append(line)
    return out


async def test_belief_renders_under_przekonania_and_public_fact_stays_prawda(seeded):
    await _create_secret_fact(seeded)
    decision = _decision_json(
        "kael",
        proposals=[
            _proposal("f_d35_secret", "f_seed_debt", confidence=0.9),
            _proposal("f_seed_debt", "e_seed_02", confidence=0.8),
        ],
    )
    runner, _, _ = _build_runner(seeded, [decision], session="d35:render")
    first = await runner.run("kael", 1)
    assert first.report.degraded is False, first.report.errors

    prepared = await runner.prepare("kael", 2)
    text = prepared.messages[-1]["content"]

    prawda = _section_lines(text, "PRAWDA")
    przekonania = _section_lines(text, "PRZEKONANIA")

    secret_lines = [line for line in przekonania if line.startswith("FAKT f_d35_secret|")]
    assert secret_lines, text
    assert "learn=1|via=KNOWS_ABOUT" in secret_lines[0]

    debt_lines = [line for line in prawda if line.startswith("FAKT f_seed_debt|")]
    assert debt_lines, text
    assert "vis=PUBLIC" in debt_lines[0]
    assert "via=PUBLIC" in debt_lines[0]
    assert "learn=" not in debt_lines[0]
    assert not any(line.startswith("FAKT f_d35_secret|") for line in prawda)

    # Deterministic re-render at the same tick.
    prepared_again = await runner.prepare("kael", 2)
    assert prepared_again.messages[-1]["content"] == text
    assert prepared_again.prompt_hash == prepared.prompt_hash
