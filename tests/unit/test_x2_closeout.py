"""X2-T5 close-out: the tests X2-T2 already requires (identity, contract, tasks, truncation)."""

from __future__ import annotations

import json
from types import SimpleNamespace
from uuid import uuid4

from socius_engine.domain import (
    AgentDecision,
    AgentTurnReport,
    ErrorCode,
    RejectedAttempt,
    TickReport,
    redact,
    summarise_payload,
)
from socius_engine.graph.serializer import estimate_tokens
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceCapabilities, InferenceOutcome, MockInference
from socius_engine.orchestrator import ContextBuilder, GrammarValidator
from socius_engine.orchestrator.turn import (
    MAX_DECISION_TOKENS,
    TurnRunner,
    normalise_decision_payload,
)
from socius_engine.simulation import deterministic_uuid


class _Repo:
    async def open_tasks(self, *_a, **_k):
        return []

    async def recent_events(self, *_a, **_k):
        return []


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _Repo()
        self._ctx = ctx

    async def retrieve(self, *_a, **_k):
        return self._ctx


class _Exec:
    def to_command(self, decision, *, commit_tx_id, graph_version):
        return SimpleNamespace(decision_id=decision.decision_id, turn_id=commit_tx_id)


class _Gate:
    def __init__(self, *, reject: bool = False) -> None:
        self.calls = 0
        self._reject = reject

    async def commit_turn(self, ctx, decision, **_kw):
        self.calls += 1
        if self._reject:
            raise AssertionError("gatekeeper must not be called")
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=False, turn_id="turn-1", graph_version_after=2)
        )


def _ctx(*, task_status: str | None = None) -> GraphContext:
    nodes = [
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
    ]
    if task_status is not None:
        nodes.append(
            GraphNode(
                key="t_debt",
                label="Task",
                props={"title": "Ściągnąć dług", "status": task_status, "visibility": "PUBLIC"},
            )
        )
    return GraphContext(
        root_key="kael", tick=3, depth=2, graph_version=1, nodes=tuple(nodes), edges=()
    )


def _wait_payload(**overrides) -> str:
    payload = {
        "schema_version": "1.0",
        "decision_id": "00000000-0000-4000-8000-000000000000",
        "session_id": "s",
        "tick_id": 3,
        "agent_id": "kael",
        "context_id": "00000000-0000-4000-8000-000000000001",
        "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"},
        "rationale": "obserwuje",
    }
    payload.update(overrides)
    return json.dumps(payload)


def _runner(inference, *, gate=None, ctx=None, **kw) -> TurnRunner:
    return TurnRunner(
        retriever=_Retriever(ctx or _ctx()),  # type: ignore[arg-type]
        inference=inference,
        gatekeeper=gate or _Gate(),  # type: ignore[arg-type]
        executor=_Exec(),  # type: ignore[arg-type]
        session_id="s",
        **kw,
    )


# -- T2.1 server-owned identity -------------------------------------------------


def test_normalise_decision_payload_is_authoritative():
    context_id = uuid4()
    out = normalise_decision_payload(
        {
            "decision_id": "run-1",
            "session_id": "wrong",
            "tick_id": 999,
            "agent_id": "a:impostor",
            "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "x"},
            "rationale": "x",
        },
        session_id="run:42",
        tick_id=3,
        agent_id="kael",
        context_id=context_id,
    )
    assert out["decision_id"] == deterministic_uuid("run:42", "3", "kael")
    assert out["session_id"] == "run:42"
    assert out["tick_id"] == 3
    assert out["agent_id"] == "kael"
    assert out["context_id"] == str(context_id)


async def test_model_supplied_identity_is_overwritten():
    """A model payload with bogus ids succeeds on attempt 1 and stores authoritative ids."""
    model = MockInference(
        [
            json.dumps(
                {
                    "decision_id": "run-1",  # not a UUID
                    "session_id": "wrong-session",
                    "tick_id": 999,
                    "agent_id": "a:impostor",
                    # context_id intentionally missing
                    "action": {"type": "WAIT", "duration_ticks": 1, "rationale": "czeka"},
                    "rationale": "czeka",
                }
            )
        ]
    )
    gate = _Gate()
    runner = _runner(model, gate=gate)
    result = await runner.run("kael", 3)

    assert result.report.degraded is False
    assert result.report.attempts == 1
    assert result.report.rejected_attempts == ()
    assert result.decision is not None
    decision = result.decision
    assert str(decision.decision_id) == deterministic_uuid("s", "3", "kael")
    assert decision.session_id == "s"
    assert decision.tick_id == 3
    assert decision.agent_id == "kael"
    assert decision.context_id is not None
    assert gate.calls == 1
    assert not any(
        "E_SCHEMA_TYPE" in error
        for a in result.report.rejected_attempts
        for error in [a.error_code]
    )


# -- T2.2 full json_object contract --------------------------------------------


async def _hint(inference) -> str:
    return await _runner(inference)._structured_hint()


class _JsonObjectOnly(MockInference):
    async def probe(self):
        return InferenceCapabilities(
            provider="openai_compatible", supports_json_object=True, supports_json_schema=False
        )


class _SchemaProvider(MockInference):
    async def probe(self):
        return InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)


async def test_json_object_hint_is_complete():
    hint = await _hint(_JsonObjectOnly())
    for action in (
        "WAIT",
        "MOVE_TO",
        "SPEAK_TO",
        "INTERACT_WITH",
        "BEGIN_TASK",
        "COMPLETE_TASK",
        "PAY_GOLD",
    ):
        assert action in hint, action
    for literal in (
        "neutral|warm|cold|hostile|pleading",
        "TAKE|GIVE|USE|DROP",
        "SUCCESS|PARTIAL|FAILED",
    ):
        assert literal in hint, literal
    assert "bez dodatkowych pól" in hint
    assert "BEGIN_TASK tylko dla zadań ze statusem open" in hint
    # compact contract, not the full pydantic schema
    # D95/D99: dialogue-on-any-action + courtship clauses grow the compact hint (~2.6 kB,
    # still no pydantic schema).
    assert '"properties"' not in hint and len(hint) < 2800


async def test_json_schema_provider_gets_no_prompt_hint():
    assert await _hint(_SchemaProvider()) == ""


# -- T2.3 actionable task state ------------------------------------------------


def test_in_progress_task_is_not_startable_in_the_prompt():
    ctx = _ctx(task_status="in_progress")
    built = ContextBuilder(budget_tokens=1200).build(
        ctx,
        agent_key="kael",
        tasks=[{"key": "t_debt", "title": "Ściągnąć dług", "status": "in_progress"}],
    )
    zadania = "\n".join(built.sections["ZADANIA"])
    assert "BEGIN_TASK tylko dla zadan ze statusem open" in zadania
    assert "startable=no" in zadania


async def test_begin_task_on_in_progress_is_rejected_without_a_write():
    ctx = _ctx(task_status="in_progress")
    model = MockInference(
        [
            json.dumps(
                {
                    "action": {
                        "type": "BEGIN_TASK",
                        "task_id": "t_debt",
                        "rationale": "zaczynam",
                    },
                    "task_ref": {
                        "task_id": "t_debt",
                        "title": "Ściągnąć dług",
                        "status": "in_progress",
                    },
                    "rationale": "zaczynam",
                }
            )
        ]
    )
    gate = _Gate(reject=True)
    runner = _runner(model, gate=gate, ctx=ctx)
    result = await runner.run("kael", 3)

    assert result.decision is None
    assert result.report.degraded is True
    assert gate.calls == 0
    assert any(
        attempt.error_code == ErrorCode.E_TASK_ILLEGAL_TRANSITION.value
        for attempt in result.report.rejected_attempts
    )


# -- T2.4 readable events / legend ---------------------------------------------


def test_event_line_has_actor_and_target_and_legend():
    ctx = _ctx()
    ctx = ctx.model_copy(
        update={
            "nodes": (
                *ctx.nodes,
                GraphNode(
                    key="f_obj",
                    label="Fact",
                    props={
                        "subject_key": "kael",
                        "predicate": "MA_DLUG",
                        "object_key": "barris",
                        "truth": "objective",
                        "visibility": "PUBLIC",
                    },
                ),
                GraphNode(
                    key="f_belief",
                    label="Fact",
                    props={
                        "subject_key": "kael",
                        "predicate": "UWAZA",
                        "object_literal": "barris jest uczciwy",
                        "truth": "claim",
                        "visibility": "SECRET",
                    },
                ),
            ),
            "edges": (
                GraphEdge(
                    type="KNOWS_ABOUT",
                    source="kael",
                    target="f_belief",
                    props={"learned_tick": 0},
                ),
            ),
        }
    )
    built = ContextBuilder(budget_tokens=1200).build(
        ctx,
        agent_key="kael",
        events=[
            {
                "key": "e_1",
                "kind": "dialogue",
                "tick": 7,
                "actor_key": "kael",
                "target_key": "barris",
                "summary": "Oddaj dług.",
            }
        ],
    )
    # D93: an Agent target outside the observer's slice still renders the neutral placeholder
    # beside the resolvable key (no true-name reveal, never a bare key).
    assert 'ZDARZ t=7 a:kael (Kael) -> a:barris (nieznajomy): "Oddaj dług."' in built.text
    assert "LEGENDA: PRAWDA = fakty obiektywne swiata" in built.text
    assert "LEGENDA: PRZEKONANIA" in built.text
    lines = {
        line.split()[1].split("|", 1)[0]: line
        for line in built.text.splitlines()
        if line.startswith("FAKT ")
    }
    assert lines["f_obj"] in built.sections["PRAWDA"]
    assert lines["f_belief"].endswith("|learn=0|via=KNOWS_ABOUT")
    assert lines["f_belief"] in built.sections["PRZEKONANIA"]


# -- T2d truncation, budget boundary and payload source ------------------------


class _LengthThenOk:
    def __init__(self, responses: list[InferenceOutcome]) -> None:
        self._responses = list(responses)
        self.budgets: list[int | None] = []

    async def probe(self):
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(self, messages, *, max_tokens=None, **_kw):
        self.budgets.append(max_tokens)
        return self._responses.pop(0)


async def test_truncated_response_retries_with_a_larger_budget():
    model = _LengthThenOk(
        [
            InferenceOutcome(content='{"action":', attempts=1, finish_reason="length"),
            InferenceOutcome(content=_wait_payload(), attempts=1, finish_reason="stop"),
        ]
    )
    gate = _Gate()
    runner = _runner(model, gate=gate)  # type: ignore[arg-type]
    result = await runner.run("kael", 3)

    assert result.report.degraded is False
    assert result.report.attempts == 2
    assert [a.error_code for a in result.report.rejected_attempts] == ["E_TRUNCATED"]
    assert not any(a.error_code.startswith("E_SCHEMA_") for a in result.report.rejected_attempts)
    assert model.budgets == [MAX_DECISION_TOKENS, MAX_DECISION_TOKENS * 2]
    assert gate.calls == 1


async def test_all_truncated_attempts_record_one_rejection_each_and_no_parse_error():
    model = _LengthThenOk(
        [InferenceOutcome(content='{"a":', attempts=1, finish_reason="length") for _ in range(3)]
    )
    gate = _Gate(reject=True)
    runner = _runner(model, gate=gate)  # type: ignore[arg-type]
    result = await runner.run("kael", 3)

    assert result.report.degraded is True
    assert [a.error_code for a in result.report.rejected_attempts] == [
        "E_TRUNCATED",
        "E_TRUNCATED",
        "E_TRUNCATED",
    ]
    assert model.budgets == [MAX_DECISION_TOKENS, MAX_DECISION_TOKENS * 2, MAX_DECISION_TOKENS * 3]
    assert gate.calls == 0


def test_full_length_dialogue_stays_inside_the_decision_budget():
    """The contract caps dialogue at 1 200 chars; that payload fits the default budget."""
    dialogue = ("Zdanie o dlugu i terminie. " * 60)[:1200]
    rationale = ("Powod decyzji. " * 40)[:600]
    payload = {
        "schema_version": "1.0",
        "decision_id": str(uuid4()),
        "session_id": "s",
        "tick_id": 3,
        "agent_id": "kael",
        "context_id": str(uuid4()),
        "action": {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": dialogue,
            "rationale": rationale,
        },
        "dialogue": dialogue,
        "rationale": rationale,
    }
    decision = AgentDecision.model_validate(payload)
    assert len(decision.dialogue or "") == 1200
    assert estimate_tokens(json.dumps(payload, ensure_ascii=False)) < MAX_DECISION_TOKENS

    # One character over the contract is a deterministic schema failure, not a provider truncation.
    payload["action"]["dialogue"] = dialogue + "x"
    payload["dialogue"] = dialogue + "x"
    result = GrammarValidator().validate(
        json.dumps(payload), context_id=decision.context_id, agent_id="kael"
    )
    assert result.ok is False
    assert result.report is not None and result.report.code.value.startswith("E_SCHEMA_")


async def test_payload_source_distinguishes_raw_from_normalised():
    model = MockInference(['{"action": ', _wait_payload(), _wait_payload()])
    runner = _runner(model)
    result = await runner.run("kael", 3)
    first = result.report.rejected_attempts[0]
    assert first.error_code == "E_JSON_PARSE"
    assert first.payload_source == "raw"


async def test_validation_rejection_is_marked_normalised():
    bad = _wait_payload(action={"type": "DANCE", "rationale": "x"})
    model = MockInference([bad, _wait_payload(), _wait_payload()])
    runner = _runner(model)
    result = await runner.run("kael", 3)
    first = result.report.rejected_attempts[0]
    assert first.error_code == "E_UNKNOWN_ACTION"
    assert first.payload_source == "normalised"


async def test_schema_rejection_names_the_missing_field_in_error_detail():
    """X2-T5.5: the captured diagnostic must name the field, not just ``Field required``.

    D20-T1 hoists ``action.<TYPE>.rationale`` up, so the missing-field case is now one where the
    value is absent at **both** levels (a value present only in the action is no longer a
    rejection). The diagnostic contract this test pins is unchanged.
    """
    missing = json.loads(_wait_payload())
    missing.pop("rationale")
    missing["action"].pop("rationale")
    model = MockInference([json.dumps(missing), _wait_payload()])
    result = await _runner(model).run("kael", 3)
    assert result.report.attempts == 2
    first = result.report.rejected_attempts[0]
    assert first.error_code == "E_SCHEMA_MISSING_FIELD"
    assert "rationale" in first.error_detail


# -- T5.1 / T5.3 diagnostics round-trip ---------------------------------------


def _report(**overrides) -> TickReport:
    base = dict(
        session_id="s",
        tick_id=1,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        trace_id="t",
        started_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
        finished_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
    )
    base.update(overrides)
    return TickReport(**base)  # type: ignore[arg-type]


def test_system2_last_committed_is_not_replay_state():
    plain = _report()
    with_commit = plain.model_copy(update={"system2_last_committed": "p kind=REFLECTION summary=x"})
    assert plain.deterministic_digest() == with_commit.deterministic_digest()


async def test_tick_engine_copies_the_accepted_proposal_into_the_trace(tmp_path):
    """X2-T5.1 producer path: a staging synthesizer -> barrier commit -> TickReport -> JSONL."""
    import asyncio

    from socius_engine.orchestrator import EventQueue, MemorySynthesizer, TickEngine
    from socius_engine.simulation import NullAdapter
    from socius_engine.telemetry import TraceWriter

    class _S2Repo:
        async def ego_subgraph(self, *_a, **_k):
            return GraphContext(
                root_key="kael",
                tick=0,
                depth=2,
                graph_version=0,
                nodes=(GraphNode(key="f_1", label="Fact", props={"truth": "objective"}),),
                edges=(),
                lock_tokens={},
            )

    class _CommittingGate:
        def __init__(self) -> None:
            self.calls = 0

        async def commit_turn(self, ctx, decision, **_kw):
            self.calls += 1

    gate = _CommittingGate()
    synth = MemorySynthesizer(
        repository=_S2Repo(),  # type: ignore[arg-type]
        gatekeeper=gate,  # type: ignore[arg-type]
        inference=MockInference(
            [json.dumps({"kind": "REFLECTION", "summary": "Kael nosi dług.", "scope": "AGENT"})]
        ),
        session_id="s",
        every_n_ticks=5,
    )
    path = tmp_path / "trace.jsonl"
    trace = TraceWriter(path)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id="s",
        synthesizer=synth,
    )
    await engine.run_tick(0)
    for _ in range(100):  # the synthesizer is spawned, never awaited by the tick
        if synth.has_staged:
            break
        await asyncio.sleep(0.01)
    assert synth.has_staged
    assert gate.calls == 0  # D47-T2: no post-hoc commit; tick 1's barrier commits it
    assert synth.last_committed is None

    # Tick 1 is off-cadence: its barrier commits the staged proposal and copies it into the report.
    report = await engine.run_tick(1)
    trace.close()
    assert gate.calls == 1
    assert synth.last_committed is not None
    assert report.system2_committed == 1

    assert report.system2_last_committed == synth.last_committed
    assert "kind=REFLECTION" in report.system2_last_committed
    stored = json.loads(path.read_text(encoding="utf-8").splitlines()[-1])
    assert stored["system2_last_committed"] == synth.last_committed
    assert stored["system2_committed"] == 1


def test_trace_round_trips_nested_diagnostics(tmp_path):
    from socius_engine.telemetry import TraceWriter

    raw = "Bearer " + "sk-" + "abcdefgh12345678 " + "x" * 400
    excerpt = summarise_payload(raw, excerpt_chars=64)
    rejected = RejectedAttempt(
        attempt=1,
        error_code="E_UNKNOWN_ACTION",
        error_detail="bad action",
        payload_source="normalised",
        **excerpt,
    )
    report = _report(
        agents=(
            AgentTurnReport(
                agent_id="kael",
                rejected_attempts=(rejected,),
            ),
        ),
        system2_last_rejection=RejectedAttempt(
            attempt=1, error_code="E_SCHEMA_TYPE", error_detail="bad proposal"
        ),
        system2_last_committed=f"{uuid4()} kind=REFLECTION summary={redact('tajne api_key=abcdef')}",
    )
    path = tmp_path / "trace.jsonl"
    writer = TraceWriter(path)
    writer.write(report)
    writer.close()

    line = path.read_text(encoding="utf-8").strip()
    restored = TickReport.model_validate(json.loads(line))
    assert restored == report
    stored = restored.agents[0].rejected_attempts[0]
    assert stored.payload_excerpt is not None
    assert "sk-abcdefgh12345678" not in stored.payload_excerpt
    assert stored.truncated is True
    assert stored.payload_bytes == len(raw.encode())
    assert "abcdef" not in (restored.system2_last_committed or "")
