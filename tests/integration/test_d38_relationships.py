"""D38 integration: System 2 long-term relationships against real Neo4j.

Covers T2 (RELATIONSHIP_DELTA -> T8: deterministic/committed delta, clamps, ``last_reason``,
replay no-op, guards refuse without writing), T3 (unsupported kinds and scope/agent mismatches
refuse typed, count and never commit), T5 (outgoing KNOWS props in the S1 prompt; incoming bare)
and T6 as superseded by D91-D5 (only a co-located S1 SPEAK_TO/PAY_GOLD adds the deterministic
acquaintance delta; no other S1 action alters KNOWS).
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from socius_engine.graph import GraphRAGRetriever, GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.inference import MockInference
from socius_engine.orchestrator import (
    ActionExecutor,
    ContextBuilder,
    MemorySynthesizer,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.orchestrator.gatekeeper import S2_LEASE_OWNER, S2_TURN_NAMESPACE

SESSION = "d38:test"


def _raw_proposal(
    kind: str,
    *,
    summary: str = "Refleksja o relacji.",
    scope: str = "AGENT",
    agent_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> str:
    data: dict[str, Any] = {"kind": kind, "summary": summary, "scope": scope}
    if agent_id is not None:
        data["agent_id"] = agent_id
    if payload is not None:
        data["payload"] = payload
    return json.dumps(data, ensure_ascii=False)


def _delta(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "target_key": "barris",
        "trust_delta": 0.25,
        "affinity_delta": 0.2,
        "reason": "Barris spłacił część długu.",
    }
    payload.update(overrides)
    return payload


def _synth(driver: Any, responses: list[str]) -> MemorySynthesizer:
    repo = GraphRepository(driver)
    writer = Writer(driver)
    return MemorySynthesizer(
        repository=repo,
        gatekeeper=TransactionGatekeeper(
            repo,
            writer,
            lease_owner=S2_LEASE_OWNER,
            turn_namespace=S2_TURN_NAMESPACE,
        ),
        inference=MockInference(responses),
        session_id=SESSION,
        every_n_ticks=1,
    )


async def _run_and_commit(synth: MemorySynthesizer, tick: int) -> Any:
    """Stage at S2 run tick, then commit at the barrier (D47-T2) and return the outcome."""
    staged = await synth.run(tick, agent_key="kael")
    if staged is None:
        return None
    return await synth.commit_staged()


async def _knows_props(
    driver: Any, source: str = "kael", target: str = "barris"
) -> dict[str, Any] | None:
    async with driver.session() as session:
        record = await (
            await session.run(
                "MATCH (a:Agent {key: $a})-[r:KNOWS]->(b:Agent {key: $b}) RETURN properties(r) AS props",
                a=source,
                b=target,
            )
        ).single()
    return dict(record["props"]) if record is not None else None


async def _knows_count(driver: Any) -> int:
    async with driver.session() as session:
        record = await (
            await session.run("MATCH (:Agent)-[r:KNOWS]->(:Agent) RETURN count(r) AS n")
        ).single()
    assert record is not None
    return int(record["n"])


async def _audit_count(driver: Any) -> int:
    async with driver.session() as session:
        record = await (await session.run("MATCH (t:_TurnAudit) RETURN count(t) AS n")).single()
    assert record is not None
    return int(record["n"])


async def _event_count(driver: Any) -> int:
    async with driver.session() as session:
        record = await (await session.run("MATCH (e:Event) RETURN count(e) AS n")).single()
    assert record is not None
    return int(record["n"])


async def _graph_version(driver: Any) -> int:
    return int((await GraphRepository(driver).world_state())["graph_version"])


async def _create_unlinked_agent(driver: Any, key: str = "outsider") -> None:
    async with driver.session() as session:
        await session.run(
            "MERGE (n:Entity:Agent {key: $key}) "
            "SET n.label = 'Agent', n.name = $key, n.visibility = 'PUBLIC', n.version = 1",
            key=key,
        )


async def _create_free_item_for_kael(driver: Any) -> None:
    """An unowned public item reachable from kael, for the S1 TAKE regression path."""
    async with driver.session() as session:
        await session.run(
            "MERGE (i:Entity:Item {key: 'i_d38_free'}) "
            "SET i.id = 'test_i_d38_free', i.label = 'Item', i.name = 'kubek', i.kind = 'tool', "
            "i.value = 1, i.portable = true, i.visibility = 'PUBLIC', i.version = 1, "
            "i.source = 'world_init', i.confidence = 1.0 "
            "WITH i MATCH (k:Entity:Agent {key: 'kael'}) "
            "MERGE (k)-[r:ASSIGNED_TO {role: 'holder'}]->(i) "
            "SET r.valid_from_tick = 0, r.valid_to_tick = NULL, r.version = 1"
        )


# -- T2: end-to-end RELATIONSHIP_DELTA, last_reason and replay ----------------


async def test_s2_relationship_delta_changes_knows_edge_and_replays_noop(seeded):
    before = await _knows_props(seeded)
    assert before is not None
    assert before["trust"] == pytest.approx(0.3)
    assert before["affinity"] == pytest.approx(0.4)
    assert before["version"] == 1
    gv_before = await _graph_version(seeded)
    events_before = await _event_count(seeded)
    audits_before = await _audit_count(seeded)
    knows_before = await _knows_count(seeded)

    proposal = _raw_proposal("RELATIONSHIP_DELTA", payload=_delta())
    synth = _synth(seeded, [proposal, proposal])

    result = await _run_and_commit(synth, 0)
    assert result is not None and result.status == "VALIDATED"
    assert synth.rejected == [] and synth.errors == []
    assert len(synth.committed) == 1
    assert synth.last_committed is not None and "kind=RELATIONSHIP_DELTA" in synth.last_committed
    assert synth.last_outcome is not None and synth.last_outcome.replayed is False

    after = await _knows_props(seeded)
    assert after is not None
    assert after["trust"] == pytest.approx(0.55)
    assert after["affinity"] == pytest.approx(0.6)
    assert after["last_reason"] == "Barris spłacił część długu."
    assert after["last_interaction_tick"] == 0
    assert after["version"] == 2
    assert await _knows_count(seeded) == knows_before
    assert await _event_count(seeded) == events_before  # T8 emits no Event
    assert await _graph_version(seeded) == gv_before + 1
    assert await _audit_count(seeded) == audits_before + 1

    # Same S2 turn key replays: no second write, honest accounting, no committed duplicate.
    replayed = await _run_and_commit(synth, 0)
    assert replayed is None
    assert synth.replayed == 1
    assert len(synth.committed) == 1
    assert synth.last_outcome is not None and synth.last_outcome.replayed is True
    after_replay = await _knows_props(seeded)
    assert after_replay is not None
    assert after_replay["trust"] == pytest.approx(after["trust"])
    assert after_replay["affinity"] == pytest.approx(after["affinity"])
    assert after_replay["version"] == after["version"]
    assert after_replay["last_reason"] == after["last_reason"]
    assert await _graph_version(seeded) == gv_before + 1
    assert await _audit_count(seeded) == audits_before + 1


async def test_s2_relationship_delta_clamps_to_bounds(seeded):
    # tick 0: 0.3 + 1 -> 1.0, 0.4 + 1 -> 1.0 (upper clamp)
    # tick 1: 1 - 1 -> 0.0, 1 - 1 -> 0.0
    # tick 2: 0 - 1 -> -1.0, 0 - 1 -> 0.0 (affinity lower clamp)
    # tick 3: -1 - 1 -> -1.0 (trust lower clamp), affinity stays 0.0
    sequence = [
        _raw_proposal(
            "RELATIONSHIP_DELTA",
            payload=_delta(trust_delta=1.0, affinity_delta=1.0, reason="upper"),
        ),
        _raw_proposal(
            "RELATIONSHIP_DELTA",
            payload=_delta(trust_delta=-1.0, affinity_delta=-1.0, reason="down1"),
        ),
        _raw_proposal(
            "RELATIONSHIP_DELTA",
            payload=_delta(trust_delta=-1.0, affinity_delta=-1.0, reason="down2"),
        ),
        _raw_proposal(
            "RELATIONSHIP_DELTA",
            payload=_delta(trust_delta=-1.0, affinity_delta=0.0, reason="down3"),
        ),
    ]
    synth = _synth(seeded, sequence)
    expected = [
        (1.0, 1.0, "upper"),
        (0.0, 0.0, "down1"),
        (-1.0, 0.0, "down2"),
        (-1.0, 0.0, "down3"),
    ]
    for tick, (trust, affinity, reason) in enumerate(expected):
        proposal = await _run_and_commit(synth, tick)
        assert proposal is not None, (tick, synth.rejected, synth.last_error)
        props = await _knows_props(seeded)
        assert props is not None
        assert props["trust"] == pytest.approx(trust)
        assert props["affinity"] == pytest.approx(affinity)
        assert props["last_reason"] == reason
        assert props["last_interaction_tick"] == tick


# -- T2 guards: typed refusal, graph unchanged, no MERGE-created pair ---------


@pytest.mark.parametrize(
    ("payload", "code"),
    [
        (_delta(target_key="ghost"), "E_REF_UNKNOWN_AGENT"),
        (_delta(target_key="outsider"), "E_REF_UNKNOWN_AGENT"),
        (_delta(target_key="kael"), "E_SELF_TARGET"),
        (_delta(target_key="f_seed_debt"), "E_REF_UNKNOWN_AGENT"),
        (_delta(trust_delta=1.5), "E_SCHEMA_TYPE"),
        (_delta(affinity_delta=-1.5), "E_SCHEMA_TYPE"),
    ],
)
async def test_relationship_delta_guard_refusals_leave_graph_unchanged(seeded, payload, code):
    await _create_unlinked_agent(seeded, "outsider")
    before = await _knows_props(seeded)
    count_before = await _knows_count(seeded)
    gv_before = await _graph_version(seeded)
    audits_before = await _audit_count(seeded)

    synth = _synth(seeded, [_raw_proposal("RELATIONSHIP_DELTA", payload=payload)])
    result = await _run_and_commit(synth, 0)

    assert result is None
    assert synth.committed == []
    assert synth.last_committed is None
    assert synth.rejected == [code]
    assert synth.rejection_reasons == {code: 1}
    assert await _knows_props(seeded) == before
    assert await _knows_count(seeded) == count_before
    assert await _graph_version(seeded) == gv_before
    assert await _audit_count(seeded) == audits_before


async def test_unknown_target_never_merges_a_knows_pair(seeded):
    count_before = await _knows_count(seeded)
    synth = _synth(
        seeded, [_raw_proposal("RELATIONSHIP_DELTA", payload=_delta(target_key="ghost"))]
    )
    assert await _run_and_commit(synth, 0) is None
    assert await _knows_count(seeded) == count_before
    async with seeded.session() as session:
        record = await (
            await session.run(
                "MATCH (:Agent {key:'kael'})-[r:KNOWS]->(b:Agent {key:'ghost'}) RETURN count(r) AS n"
            )
        ).single()
    assert record is not None and int(record["n"]) == 0


# -- T3: unsupported kinds and scope/agent mismatches refuse typed ------------


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (_raw_proposal("TASK_CREATION"), "E_SCHEMA_MISSING_FIELD"),
        (_raw_proposal("GLOBAL_EVENT"), "E_UNSUPPORTED_KIND"),
        (_raw_proposal("REFLECTION", scope="WORLD"), "E_UNSUPPORTED_KIND"),
        (
            _raw_proposal("RELATIONSHIP_DELTA", scope="WORLD", payload=_delta()),
            "E_UNSUPPORTED_KIND",
        ),
        (_raw_proposal("REFLECTION", agent_id="barris"), "E_REF_UNKNOWN_AGENT"),
        (
            _raw_proposal("RELATIONSHIP_DELTA", agent_id="barris", payload=_delta()),
            "E_REF_UNKNOWN_AGENT",
        ),
    ],
)
async def test_explicit_s2_refusals_write_nothing_and_are_counted(seeded, raw, code):
    before = await _knows_props(seeded)
    gv_before = await _graph_version(seeded)
    audits_before = await _audit_count(seeded)

    synth = _synth(seeded, [raw])
    result = await _run_and_commit(synth, 0)

    assert result is None
    assert synth.committed == []
    assert synth.last_committed is None
    assert synth.rejected == [code]
    assert synth.rejection_reasons == {code: 1}
    assert await _knows_props(seeded) == before
    assert await _graph_version(seeded) == gv_before
    assert await _audit_count(seeded) == audits_before


# -- T5: relations rendered in the S1 prompt ----------------------------------


async def test_s1_prompt_renders_outgoing_knows_props_and_incoming_stays_bare(seeded):
    repo = GraphRepository(seeded)
    retriever = GraphRAGRetriever(repo)
    builder = ContextBuilder(budget_tokens=3200)

    kael_ctx = await retriever.retrieve("kael", 0, depth=2, allowed_visibility=("PUBLIC",))
    built_kael = builder.build(kael_ctx, agent_key="kael", mode="S1")
    kael_lines = built_kael.text.splitlines()
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (nieznajomy)|trust=0.3|aff=0.4" in kael_lines

    barris_ctx = await retriever.retrieve("barris", 0, depth=2, allowed_visibility=("PUBLIC",))
    built_barris = builder.build(barris_ctx, agent_key="barris", mode="S1")
    barris_lines = built_barris.text.splitlines()
    incoming = [line for line in barris_lines if line.startswith("KRAW a:kael (nieznajomy)|KNOWS|")]
    assert incoming == ["KRAW a:kael (nieznajomy)|KNOWS|a:barris (Barris)"]
    assert "trust=" not in "\n".join(incoming)
    assert "aff=" not in "\n".join(incoming)

    again = builder.build(kael_ctx, agent_key="kael", mode="S1")
    assert again.text == built_kael.text
    assert again.prompt_hash == built_kael.prompt_hash


# -- T6: S1 turns never change KNOWS ------------------------------------------


def _s1_json(agent: str, action: dict[str, Any], *, task_ref: dict[str, Any] | None = None) -> str:
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000001",
        "session_id": "d38:s1",
        "tick_id": 0,
        "agent_id": agent,
        "context_id": "00000000-0000-4000-8000-000000000002",
        "action": action,
        "rationale": "działanie S1",
    }
    if task_ref is not None:
        payload["task_ref"] = task_ref
    return json.dumps(payload, ensure_ascii=False)


async def test_s1_actions_only_change_knows_via_d91_acquaintance(seeded):
    await _create_free_item_for_kael(seeded)
    before = await _knows_props(seeded)
    assert before is not None
    count_before = await _knows_count(seeded)

    repo = GraphRepository(seeded)
    decisions = [
        # speak
        _s1_json(
            "kael",
            {
                "type": "SPEAK_TO",
                "target_agent_id": "a:barris",
                "dialogue": "Barris, porozmawiajmy o długu.",
                "rationale": "rozmowa",
            },
        ),
        # give (barris gives the knife to co-located kael)
        _s1_json(
            "barris",
            {
                "type": "INTERACT_WITH",
                "target_object_id": "i_noz",
                "verb": "GIVE",
                "rationale": "przekazanie",
            },
        ),
        # task begin
        _s1_json(
            "kael",
            {"type": "BEGIN_TASK", "task_id": "t_seed_debt", "rationale": "zaczynam"},
            task_ref={"task_id": "t_seed_debt", "title": "dług", "status": "open"},
        ),
        # task complete (partial -> failed, no settlement dependency)
        _s1_json(
            "kael",
            {
                "type": "COMPLETE_TASK",
                "task_id": "t_seed_debt",
                "outcome": "PARTIAL",
                "rationale": "częściowo",
            },
            task_ref={"task_id": "t_seed_debt", "title": "dług", "status": "in_progress"},
        ),
        # take (get) the unowned item
        _s1_json(
            "kael",
            {
                "type": "INTERACT_WITH",
                "target_object_id": "i_d38_free",
                "verb": "TAKE",
                "rationale": "bierze",
            },
        ),
        # move and wait (D49: kael starts in karczma; move to rynek over the CONNECTS route)
        _s1_json(
            "kael",
            {"type": "MOVE_TO", "target_location_id": "l:rynek", "rationale": "ruch"},
        ),
        _s1_json("kael", {"type": "WAIT", "duration_ticks": 1, "rationale": "czeka"}),
    ]

    runner = TurnRunner(
        retriever=GraphRAGRetriever(repo),
        inference=MockInference(decisions),
        gatekeeper=TransactionGatekeeper(repo, Writer(seeded)),
        executor=ActionExecutor(),
        context_builder=ContextBuilder(budget_tokens=2000),
        session_id="d38:s1",
    )
    actions = [
        ("kael", 0),
        ("barris", 1),
        ("kael", 2),
        ("kael", 3),
        ("kael", 4),
        ("kael", 5),
        ("kael", 6),
    ]
    incoming_before = await _knows_props(seeded, source="marta", target="kael")
    # D91-D5 (supersedes D38-T6 "S1 never writes KNOWS"): a co-located SPEAK_TO by an S1 agent
    # records the deterministic neutral acquaintance delta on the actor→target KNOWS edge in the
    # same turn commit; every other S1 action leaves KNOWS untouched.
    from socius_engine.orchestrator.gatekeeper import to_validated_actions

    for index, (agent, tick) in enumerate(actions):
        # Snapshot before the commit: D49 departure leaves the agent in transit afterwards.
        ctx = await retriever_for(repo, agent, tick)
        result = await runner.run(agent, tick)
        assert result.report.degraded is False, (agent, tick, result.report.errors)
        assert result.decision is not None
        mapped = to_validated_actions(result.decision, ctx=ctx, routes=await repo.routes())
        assert all(action.kind != "change_relation" for action in mapped)
        if index == 0:
            # kael -> barris (co-located at karczma): speak + D91 acquaintance note.
            assert [action.kind for action in mapped] == ["speak", "relation_note"]
            note = mapped[1].params
            assert note == {
                "target_key": "barris",
                "trust_delta": 0.05,
                "affinity_delta": 0.05,
                "reason": "speak:neutral",
            }
            after = await _knows_props(seeded)
            assert after is not None
            assert after["trust"] == pytest.approx(0.35)
            assert after["affinity"] == pytest.approx(0.45)
            assert after["version"] == int(before["version"]) + 1
            assert after["last_reason"] == "speak:neutral"
            assert after["last_interaction_tick"] == 0
            assert await _knows_props(seeded, source="marta", target="kael") == incoming_before
            before = after
        else:
            assert all(action.kind != "relation_note" for action in mapped)
            assert await _knows_props(seeded) == before
            assert await _knows_props(seeded, source="marta", target="kael") == incoming_before

    assert await _knows_count(seeded) == count_before


async def retriever_for(repo: GraphRepository, agent: str, tick: int) -> Any:
    return await GraphRAGRetriever(repo).retrieve(
        agent, tick, depth=2, allowed_visibility=("PUBLIC",)
    )
