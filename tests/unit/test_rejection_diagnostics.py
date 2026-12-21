"""X2-T2b: bounded, redacted rejection diagnostics."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from socius_engine.domain import (
    RejectedAttempt,
    TickReport,
    redact,
    summarise_payload,
)


def test_redacts_credentials():
    # assembled at runtime so the repository never contains a credential-shaped literal
    fake_bearer = "sk-" + "abc" * 4
    fake_key = "sk-" + "zzz" * 4
    fake_aws = "AKIA" + "ABCDEFGHIJKLMNOP"
    text = f"Authorization: Bearer {fake_bearer} x {fake_key} api_key=topsecret {fake_aws}"
    out = redact(text)
    for secret in (fake_bearer, fake_key, "topsecret", fake_aws):
        assert secret not in out
    assert "[REDACTED]" in out


def test_default_stores_hash_and_bytes_but_no_excerpt():
    fields = summarise_payload('{"action":"WAIT"}', excerpt_chars=0)
    assert fields["payload_sha256"] and len(fields["payload_sha256"]) == 64
    assert fields["payload_bytes"] == len('{"action":"WAIT"}')
    assert fields["payload_excerpt"] is None


def test_opt_in_excerpt_is_redacted_and_truncated():
    raw = "Bearer sk-secret123456 " + "x" * 500
    fields = summarise_payload(raw, excerpt_chars=50)
    assert fields["payload_excerpt"] is not None
    assert "sk-secret123456" not in fields["payload_excerpt"]
    assert len(fields["payload_excerpt"]) <= 50
    assert fields["truncated"] is True
    # hash/bytes still describe the raw payload
    assert fields["payload_bytes"] == len(raw.encode())


def test_rejected_attempt_model_is_frozen():
    import contextlib

    attempt = RejectedAttempt(attempt=1, error_code="E_UNKNOWN_ACTION", error_detail="x")
    with contextlib.suppress(Exception):
        attempt.error_code = "other"  # type: ignore[misc]
    assert attempt.error_code == "E_UNKNOWN_ACTION"


def test_diagnostics_do_not_change_the_digest():
    base = dict(
        session_id="s",
        tick_id=1,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        trace_id="t",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    plain = TickReport(**base)  # type: ignore[arg-type]
    noisy = plain.model_copy(
        update={
            "system2_last_error": "E_X: boom",
            "system2_rejection_reasons": {"E_X": 3},
            "system2_last_rejection": RejectedAttempt(
                attempt=1, error_code="E_X", error_detail="boom", payload_sha256="a" * 64
            ),
        }
    )
    assert plain.deterministic_digest() == noisy.deterministic_digest()


def test_nested_rejected_attempts_do_not_change_the_digest():
    """The per-agent diagnostics are nested, so a top-level exclude is not enough (X2-T5)."""
    from socius_engine.domain import AgentTurnReport

    base = dict(
        session_id="s",
        tick_id=1,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        trace_id="t",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    plain = TickReport(  # type: ignore[arg-type]
        **base, agents=(AgentTurnReport(agent_id="kael", attempts=2),)
    )
    noisy = TickReport(  # type: ignore[arg-type]
        **base,
        agents=(
            AgentTurnReport(
                agent_id="kael",
                attempts=2,
                rejected_attempts=(
                    RejectedAttempt(
                        attempt=1,
                        error_code="E_SCHEMA_MISSING_FIELD",
                        error_detail="Field required [rationale]",
                        payload_sha256="a" * 64,
                    ),
                ),
            ),
        ),
    )
    assert plain.deterministic_digest() == noisy.deterministic_digest()
    # A real state change must still be visible to the checksum.
    different = noisy.model_copy(
        update={"agents": (noisy.agents[0].model_copy(update={"action_type": "WAIT"}),)}
    )
    assert different.deterministic_digest() != plain.deterministic_digest()


async def test_s1_bad_response_is_captured():
    """A rejected S1 attempt must be recorded with its error code and payload hash."""
    from socius_engine.inference import MockInference
    from socius_engine.orchestrator.turn import TurnRunner

    class Repo:
        async def open_tasks(self, *_a, **_k):
            return []

        async def recent_events(self, *_a, **_k):
            return []

    class Retr:
        repository = Repo()

        async def retrieve(self, *_a, **_k):
            from socius_engine.graph.snapshot import GraphContext

            return GraphContext(
                root_key="kael", tick=0, depth=1, graph_version=0, nodes=(), edges=()
            )

    class Gate:
        async def commit_turn(self, *_a, **_k):
            raise AssertionError("must not commit")

    runner = TurnRunner(
        retriever=Retr(),  # type: ignore[arg-type]
        inference=MockInference(['{"action": "DANCE"}'] * 3),
        gatekeeper=Gate(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="s",
        capture_rejections=True,
        rejection_excerpt_chars=80,
    )
    result = await runner.run("kael", 0)
    assert result.report.degraded is True
    assert len(result.report.rejected_attempts) == 3
    first = result.report.rejected_attempts[0]
    assert first.error_code == "E_UNKNOWN_ACTION"
    assert first.payload_sha256 is not None and len(first.payload_sha256) == 64
    assert first.payload_excerpt is not None


async def test_s2_records_rejection_reason_and_last_payload():
    from socius_engine.inference import MockInference
    from socius_engine.orchestrator.synthesizer import MemorySynthesizer

    class Repo:
        async def ego_subgraph(self, *_a, **_k):
            from socius_engine.graph.snapshot import GraphContext, GraphNode

            return GraphContext(
                root_key="kael",
                tick=10,
                depth=2,
                graph_version=0,
                nodes=(GraphNode(key="f_1", label="Fact", props={}),),
                edges=(),
                lock_tokens={},
            )

    class Gate:
        async def commit_turn(self, *_a, **_k):
            raise AssertionError("must not commit")

    synth = MemorySynthesizer(
        repository=Repo(),  # type: ignore[arg-type]
        gatekeeper=Gate(),  # type: ignore[arg-type]
        inference=MockInference([json.dumps({"kind": "TRUTH_FACT", "summary": "x"})]),
        session_id="s",
        every_n_ticks=1,
        capture_rejections=True,
        rejection_excerpt_chars=64,
    )
    await synth.run(10, agent_key="kael")
    assert synth.rejection_reasons == {"E_TRUTH_FACT_FORBIDDEN": 1}
    assert (
        synth.last_rejection is not None
        and synth.last_rejection.error_code == "E_TRUTH_FACT_FORBIDDEN"
    )
    assert synth.last_error and "E_TRUTH_FACT_FORBIDDEN" in synth.last_error


async def test_s2_contract_hint_sent_only_for_json_object_providers():
    """X2-T2c: the S2 contract goes into the prompt when the provider cannot enforce a schema."""
    from socius_engine.inference import InferenceCapabilities, MockInference
    from socius_engine.orchestrator.synthesizer import MemorySynthesizer

    class Repo:
        async def ego_subgraph(self, *_a, **_k):
            from socius_engine.graph.snapshot import GraphContext, GraphNode

            return GraphContext(
                root_key="kael",
                tick=1,
                depth=2,
                graph_version=0,
                nodes=(GraphNode(key="f_1", label="Fact", props={}),),
                edges=(),
                lock_tokens={},
            )

    class Gate:
        async def commit_turn(self, *_a, **_k):
            raise AssertionError("must not commit")

    class JsonOnly(MockInference):
        async def probe(self):
            return InferenceCapabilities(provider="openai_compatible", supports_json_object=True)

    class SchemaProvider(MockInference):
        async def probe(self):
            return InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)

    def synth(inf):
        return MemorySynthesizer(
            repository=Repo(),
            gatekeeper=Gate(),
            inference=inf,  # type: ignore[arg-type]
            session_id="s",
            every_n_ticks=1,
        )

    assert await synth(JsonOnly())._contract_hint() != ""
    assert await synth(SchemaProvider())._contract_hint() == ""


def test_s2_contract_hint_lists_required_fields_and_forbids_puppeteering():
    from socius_engine.orchestrator.synthesizer import S2_CONTRACT_HINT

    for token in (
        "proposal_id",
        "session_id",
        "produced_at_tick",
        "model_id",
        "scope",
        "confidence",
        "summary",
        "REFLECTION",
        "TASK_CREATION",
        "RELATIONSHIP_DELTA",
    ):
        assert token in S2_CONTRACT_HINT, token
    # D47 N6: GLOBAL_EVENT is refused typed, so the hint must no longer advertise it.
    assert "GLOBAL_EVENT" not in S2_CONTRACT_HINT
    assert '"kind":"REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION"' in S2_CONTRACT_HINT
    assert "TRUTH_FACT" in S2_CONTRACT_HINT  # stated as forbidden
    assert "action" in S2_CONTRACT_HINT  # named among the fields not to add


def test_action_proposal_is_refused_not_remapped():
    """A narrator that tries to steer an agent must be rejected, never mapped to REFLECTION."""
    from socius_engine.orchestrator.synthesizer import validate_system2_proposal

    raw = {
        "type": "System2Proposal",
        "kind": "ACTION_PROPOSAL",
        "agent": "a:kael",
        "action": "OBSLUZUJE_ZAMOWIENIE",
        "summary": "x",
    }
    proposal, error = validate_system2_proposal(raw)
    assert proposal is None and error == "E_S2_ACTION_FORBIDDEN"


def test_unambiguous_aliases_are_normalised():
    from socius_engine.orchestrator.synthesizer import validate_system2_proposal

    proposal, error = validate_system2_proposal(
        {"type": "REFLECTION", "agent": "a:kael", "t": 7, "summary": "refleksja"}
    )
    assert error is None and proposal is not None
    assert proposal.kind == "REFLECTION"
    assert proposal.agent_id == "a:kael"
    assert proposal.produced_at_tick == 7


async def test_one_rejection_per_provider_attempt_after_parse_failure():
    """X2-T2d: a JSON parse failure must not also be recorded as a schema error."""
    from socius_engine.inference import MockInference
    from socius_engine.orchestrator.turn import TurnRunner

    class Repo:
        async def open_tasks(self, *_a, **_k):
            return []

        async def recent_events(self, *_a, **_k):
            return []

    class Retr:
        repository = Repo()

        async def retrieve(self, *_a, **_k):
            from socius_engine.graph.snapshot import GraphContext

            return GraphContext(
                root_key="kael", tick=0, depth=1, graph_version=0, nodes=(), edges=()
            )

    class Gate:
        async def commit_turn(self, *_a, **_k):
            raise AssertionError("must not commit")

    runner = TurnRunner(
        retriever=Retr(),  # type: ignore[arg-type]
        inference=MockInference(['{"dialogue": "urwane'] * 3),  # invalid JSON every time
        gatekeeper=Gate(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="s",
        capture_rejections=True,
    )
    result = await runner.run("kael", 0)
    attempts = result.report.rejected_attempts
    assert len(attempts) == 3, [a.error_code for a in attempts]  # 3 attempts, not 6
    assert all(a.error_code == "E_JSON_PARSE" for a in attempts)
