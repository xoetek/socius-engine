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
