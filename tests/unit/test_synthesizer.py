"""M5-T3: System 2 cadence, truth-write refusal, and non-blocking spawn."""

from __future__ import annotations

import asyncio
import json

from socius_engine.inference import MockInference
from socius_engine.orchestrator.synthesizer import (
    MemorySynthesizer,
    validate_system2_proposal,
)


class _Repo:
    async def ego_subgraph(self, *a, **k):
        from socius_engine.graph.snapshot import GraphContext, GraphNode

        return GraphContext(
            root_key="kael",
            tick=10,
            depth=2,
            graph_version=3,
            nodes=(GraphNode(key="f_1", label="Fact", props={"truth": "objective"}),),
            edges=(),
            lock_tokens={},
        )


class _Gatekeeper:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx, decision, **kw):
        self.calls += 1
        raise AssertionError("must not commit in these tests")


def _synth(responses, gatekeeper=None):
    return MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=gatekeeper or _Gatekeeper(),  # type: ignore[arg-type]
        inference=MockInference(responses),
        session_id="s",
        every_n_ticks=10,
    )


def test_cadence_every_n_ticks():
    s = _synth([])
    assert s.should_run(10) is True
    assert s.should_run(11) is False
    assert s.should_run(20) is True


def test_cadence_facts_threshold():
    s = _synth([])
    assert s.should_run(3, new_facts=5) is False
    assert s.should_run(4, new_facts=15) is True


def test_truth_fact_is_refused():
    proposal, error = validate_system2_proposal({"kind": "TRUTH_FACT", "summary": "x"})
    assert proposal is None
    assert error == "E_TRUTH_FACT_FORBIDDEN"


def test_valid_reflection_parses():
    proposal, error = validate_system2_proposal({"kind": "REFLECTION", "summary": "ok"})
    assert error is None
    assert proposal is not None and proposal.kind == "REFLECTION"


async def test_truth_fact_proposal_writes_nothing():
    gate = _Gatekeeper()
    synth = _synth([json.dumps({"kind": "TRUTH_FACT", "summary": "Kael jest bogaty"})], gate)
    result = await synth.run(10, agent_key="kael")
    assert result is None
    assert synth.rejected == ["E_TRUTH_FACT_FORBIDDEN"]
    assert gate.calls == 0


async def test_maybe_spawn_does_not_block():
    """The tick loop must not await S2."""
    synth = _synth([json.dumps({"kind": "REFLECTION", "summary": "x"})])
    started = asyncio.get_running_loop().time()
    task = synth.maybe_spawn(10, agent_key="kael")
    elapsed = asyncio.get_running_loop().time() - started
    assert task is not None
    assert elapsed < 0.05  # returned immediately
    await task


def test_maybe_spawn_skips_off_cadence():
    synth = _synth([])
    assert synth.maybe_spawn(7, agent_key="kael") is None


async def test_busy_guard_prevents_overlap():
    """Only one S2 reflection may be in flight (audit round 11)."""
    import asyncio

    class SlowInference:
        async def generate(self, *a, **k):
            from socius_engine.inference import InferenceOutcome

            await asyncio.sleep(0.2)
            return InferenceOutcome(
                content=json.dumps({"kind": "REFLECTION", "summary": "x"}), attempts=1
            )

    synth = MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=_Gatekeeper(),  # type: ignore[arg-type]
        inference=SlowInference(),  # type: ignore[arg-type]
        session_id="s",
        every_n_ticks=1,
    )
    first = synth.maybe_spawn(1, agent_key="kael")
    second = synth.maybe_spawn(2, agent_key="kael")
    assert first is not None
    assert second is None
    assert synth.skipped >= 1  # the second spawn was refused while the first runs
    await first
    assert synth.calls == 1


async def test_s2_context_uses_builder_under_s2_budget():
    """S2 renders through ContextBuilder with the 3200 budget, not a bespoke renderer."""
    from socius_engine.graph.snapshot import GraphContext, GraphNode

    class ManyRepo:
        async def ego_subgraph(self, *a, **k):
            nodes = tuple(
                GraphNode(
                    key=f"f_{i:03d}",
                    label="Fact",
                    props={
                        "subject_key": "kael",
                        "predicate": "LUBI",
                        "object_key": "kael",
                        "truth": "objective",
                        "visibility": "PUBLIC",
                    },
                )
                for i in range(200)
            )
            return GraphContext(
                root_key="kael",
                tick=5,
                depth=2,
                graph_version=0,
                nodes=nodes,
                edges=(),
                lock_tokens={},
            )

    seen = {}

    class CapturingInference:
        async def generate(self, messages, **kwargs):
            from socius_engine.inference import InferenceOutcome

            seen["len"] = len(messages[-1]["content"])
            return InferenceOutcome(
                content=json.dumps({"kind": "REFLECTION", "summary": "ok"}), attempts=1
            )

    synth = MemorySynthesizer(
        repository=ManyRepo(),  # type: ignore[arg-type]
        gatekeeper=_Gatekeeper(),  # type: ignore[arg-type]
        inference=CapturingInference(),  # type: ignore[arg-type]
        session_id="s",
        every_n_ticks=1,
    )
    await synth.run(5, agent_key="kael")
    from socius_engine.graph.serializer import estimate_tokens

    assert seen["len"] > 0
    assert estimate_tokens(str(seen["len"])) <= 3200


async def test_unresolved_evidence_is_rejected():
    """T3: an S2 proposal citing evidence absent from the snapshot must be refused."""
    gate = _Gatekeeper()
    synth = _synth(
        [json.dumps({"kind": "REFLECTION", "summary": "x", "evidence_keys": ["f_nonexistent"]})],
        gate,
    )
    result = await synth.run(10, agent_key="kael")
    assert result is None
    assert synth.rejected == ["E_EVIDENCE_UNRESOLVED"]
    assert gate.calls == 0


async def test_resolved_evidence_is_accepted():
    """T3: evidence that exists in the snapshot passes the check."""
    gate = _Gatekeeper()
    synth = _synth(
        [json.dumps({"kind": "REFLECTION", "summary": "x", "evidence_keys": ["f_1"]})],
        gate,
    )
    staged = await synth.run(10, agent_key="kael")
    assert staged is not None and synth.rejected == []
    assert gate.calls == 0  # D47-T2: staged, not committed
    # at the barrier the gatekeeper stub raises -> commit rejection recorded
    assert await synth.commit_staged() is None
    assert synth.rejected and synth.rejected[0].startswith("E_COMMIT_REJECTED")


async def test_model_evidence_keys_are_preserved(monkeypatch):
    """T3: the model's evidence_keys are kept, not overwritten by the snapshot list."""
    captured = {}

    def fake_validate(raw, *, evidence_keys=()):
        captured["keys"] = evidence_keys
        return None, "stop-here"

    monkeypatch.setattr(
        "socius_engine.orchestrator.synthesizer.validate_system2_proposal", fake_validate
    )
    synth = _synth([json.dumps({"kind": "REFLECTION", "summary": "x", "evidence_keys": ["f_1"]})])
    await synth.run(10, agent_key="kael")
    assert captured["keys"] == ("f_1",)


# -- D36-T4: S2 snapshot never wider than the reflecting agent ----------------


async def test_s2_retrieves_with_agent_acl_and_no_group_or_location_widening():
    from socius_engine.graph.snapshot import GraphContext, GraphNode

    class RecordingRepo:
        def __init__(self) -> None:
            self.kwargs: dict[str, object] = {}

        async def ego_subgraph(self, *args, **kwargs):
            self.kwargs = dict(kwargs)
            return GraphContext(
                root_key="kael",
                tick=10,
                depth=2,
                graph_version=1,
                nodes=(GraphNode(key="f_1", label="Fact", props={"visibility": "PUBLIC"}),),
                edges=(),
                lock_tokens={},
            )

    repo = RecordingRepo()
    synth = MemorySynthesizer(
        repository=repo,  # type: ignore[arg-type]
        gatekeeper=_CommittingGatekeeper(),  # type: ignore[arg-type]
        inference=MockInference([json.dumps({"kind": "REFLECTION", "summary": "x"})]),
        session_id="s",
        every_n_ticks=1,
    )
    await synth.run(10, agent_key="kael")
    assert tuple(repo.kwargs["allowed_visibility"]) == ("PUBLIC",)
    assert tuple(repo.kwargs["group_keys"]) == ()


async def test_uncited_proposal_carries_empty_evidence_not_the_whole_snapshot():
    from socius_engine.graph.snapshot import GraphContext, GraphNode

    class ManyFactsRepo:
        async def ego_subgraph(self, *a, **k):
            return GraphContext(
                root_key="kael",
                tick=10,
                depth=2,
                graph_version=1,
                nodes=tuple(
                    GraphNode(key=f"f_{i}", label="Fact", props={"visibility": "PUBLIC"})
                    for i in range(5)
                ),
                edges=(),
                lock_tokens={},
            )

    synth = MemorySynthesizer(
        repository=ManyFactsRepo(),  # type: ignore[arg-type]
        gatekeeper=_CommittingGatekeeper(),  # type: ignore[arg-type]
        inference=MockInference([json.dumps({"kind": "REFLECTION", "summary": "x"})]),
        session_id="s",
        every_n_ticks=1,
    )
    proposal = await synth.run(10, agent_key="kael")
    assert proposal is not None
    assert proposal.evidence_keys == ()


# -- X2-T5.1/T5.2: accepted-proposal observability and skip accounting ----------


class _CommittingGatekeeper:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx, decision, **kw):
        self.calls += 1
        return None


async def test_accepted_proposal_is_recorded_for_the_trace():
    gate = _CommittingGatekeeper()
    synth = _synth(
        [
            json.dumps(
                {
                    "kind": "REFLECTION",
                    "summary": "Kael i Barris negocjują spłatę długu.",
                    "scope": "AGENT",
                }
            )
        ],
        gate,  # type: ignore[arg-type]
    )
    staged = await synth.run(10, agent_key="kael")
    assert staged is not None
    assert gate.calls == 0
    proposal = await synth.commit_staged()
    assert proposal is not None
    assert gate.calls == 1
    assert synth.last_committed is not None
    assert str(proposal.proposal_id) in synth.last_committed
    assert "kind=REFLECTION" in synth.last_committed
    assert "negocjują spłatę długu" in synth.last_committed
    assert len(synth.last_committed) <= 512 + 80  # id + kind + bounded summary


async def test_producer_redacts_credentials_in_the_accepted_proposal():
    """X2-T5.1: ``redact`` runs in the producer, so the trace never carries a raw secret."""
    gate = _CommittingGatekeeper()
    fake_bearer = "sk-" + "abc12345" * 2
    fake_key = "topsecretvalue"
    synth = _synth(
        [
            json.dumps(
                {
                    "kind": "REFLECTION",
                    "summary": f"Bearer {fake_bearer} i api_key={fake_key} w notatce",
                    "scope": "AGENT",
                }
            )
        ],
        gate,  # type: ignore[arg-type]
    )
    staged = await synth.run(10, agent_key="kael")
    assert staged is not None and gate.calls == 0
    proposal = await synth.commit_staged()
    assert proposal is not None and gate.calls == 1
    assert synth.last_committed is not None
    assert fake_bearer not in synth.last_committed
    assert fake_key not in synth.last_committed
    assert "[REDACTED]" in synth.last_committed


def test_cadence_skip_is_not_a_call():
    synth = _synth([])
    assert synth.maybe_spawn(7, agent_key="kael") is None
    assert synth.skipped == 1
    assert synth.calls == 0
    assert synth.rejected == []
