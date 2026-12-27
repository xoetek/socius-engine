"""D76-T1: the S2 payload/scope/evidence contract in the S2 context + prompt clause.

``_contract_hint()`` is empty for ``json_schema`` providers, so the S2 contract has to be
provider-visible in the context itself. These tests pin the block, the S2-only event key, the
S1 byte-identical output path, the json_schema user-message visibility, the resolvable-key basis
and the validation boundary (exact bare node keys, no ``a:`` stripping).
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import ErrorCode, System2Proposal, TurnRejected
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator.context_builder import S2_CONTRACT_KEY_CAP, ContextBuilder
from socius_engine.orchestrator.synthesizer import (
    S2_SYSTEM_PROMPT,
    MemorySynthesizer,
    validated_actions_for,
)

ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools" / "prompt_manifest.py"
FIXTURE = ROOT / "world" / "demo_v1.json"

EVENT_LINE_S2 = 'ZDARZ t=3 key=e_1 a:barris (Barris) -> a:kael (Kael): "Kael wita Barrisa."'
EVENT_LINE_S1 = 'ZDARZ t=3 a:barris (Barris) -> a:kael (Kael): "Kael wita Barrisa."'


def _ctx(tick: int = 3, *, include_event: bool = True) -> GraphContext:
    event = (
        (
            GraphNode(
                key="e_1",
                label="Event",
                props={
                    "kind": "dialogue",
                    "summary": "Kael wita Barrisa.",
                    "tick": tick,
                    "actor_key": "barris",
                    "target_key": "kael",
                    "visibility": "PUBLIC",
                },
            ),
        )
        if include_event
        else ()
    )
    nodes = (
        GraphNode(
            key="kael",
            label="Agent",
            props={"name": "Kael", "role": "szynkarz", "visibility": "PUBLIC"},
        ),
        GraphNode(key="barris", label="Agent", props={"name": "Barris", "visibility": "PUBLIC"}),
        GraphNode(
            key="karczma", label="Location", props={"name": "Karczma", "visibility": "PUBLIC"}
        ),
        GraphNode(
            key="f_1",
            label="Fact",
            props={
                "subject_key": "kael",
                "predicate": "LUBI",
                "object_literal": "x",
                "visibility": "PUBLIC",
            },
        ),
        *event,
    )
    edges = (
        GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
        GraphEdge(
            type="CALLS",
            source="kael",
            target="barris",
            props={"name": "Barris", "learned_tick": 0},
        ),
    )
    return GraphContext(
        root_key="kael", tick=tick, depth=2, graph_version=1, nodes=nodes, edges=edges
    )


def _build(
    mode: str, ctx: GraphContext | None = None, events: list[dict[str, Any]] | None = None
) -> Any:
    return ContextBuilder().build(ctx or _ctx(), agent_key="kael", mode=mode, events=events or [])


def _contract_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.startswith("KONTRAKT S2")]


class _Repo:
    def __init__(self, ctx: GraphContext | None = None) -> None:
        self.ctx = ctx or _ctx()

    async def ego_subgraph(self, *args: Any, **kwargs: Any) -> GraphContext:
        return self.ctx

    async def open_tasks(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return []


class _NoCommitGatekeeper:
    async def commit_turn(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("run() only stages; no commit in this unit test")


class _CapturingMockInference(MockInference):
    """MockInference with a scripted response that records every message list sent."""

    def __init__(self, responses: list[str], *, capabilities: InferenceCapabilities) -> None:
        super().__init__(responses, capabilities=capabilities)
        self.calls: list[list[dict[str, str]]] = []

    async def generate(self, messages: Any, **kwargs: Any) -> Any:
        self.calls.append(
            [
                {"role": str(message.get("role", "")), "content": str(message.get("content", ""))}
                for message in messages
            ]
        )
        return await super().generate(messages, **kwargs)


def _proposal(
    kind: str,
    *,
    payload: dict[str, Any] | None = None,
    scope: str = "AGENT",
    agent_id: str | None = "kael",
    summary: str = "x",
) -> System2Proposal:
    return System2Proposal(
        proposal_id=uuid4(),
        session_id="s",
        produced_at_tick=3,
        model_id="narrator",
        kind=kind,  # type: ignore[arg-type]
        scope=scope,  # type: ignore[arg-type]
        agent_id=agent_id,
        confidence=0.5,
        summary=summary,
        payload=payload or {},
    )


# --------------------------------------------------------------------------- S2 context block


def test_s2_context_contract_block_covers_kinds_payload_scope_and_evidence() -> None:
    built = _build("S2")
    lines = _contract_lines(built.text)
    assert lines, "S2 context must carry the mandatory KONTRAKT S2 block"
    block = "\n".join(lines)

    for kind in ("REFLECTION", "RELATIONSHIP_DELTA", "TASK_CREATION"):
        assert kind in block, kind
    for field in ("payload", "target_key", "trust_delta", "affinity_delta", "reason"):
        assert field in block, field
    assert 'scope="AGENT"' in block
    assert "agent_id" in block
    assert "bez prefiksu" in block
    assert "E_UNSUPPORTED_KIND" in block
    assert "TRUTH_FACT" in block and "zabronione" in block
    assert "evidence_keys" in block
    assert "E_EVIDENCE_UNRESOLVED" in block
    assert "bez prefiksow a:/i:/l:" in block

    # The block names the snapshot's visible/resolvable node keys, grouped deterministically.
    assert "KONTRAKT S2 klucze AGENT: barris, kael" in lines
    assert "KONTRAKT S2 klucze MIEJSCE: karczma" in lines
    assert "KONTRAKT S2 klucze FAKT: f_1" in lines
    assert "KONTRAKT S2 klucze ZDARZENIE: e_1" in lines
    assert "biezacy agent key=kael" in block

    # D57 truthfulness: the concrete due_tick horizon follows tick + configured day length.
    assert '"due_tick":<int 4..23>' in block
    assert "(tick 3 + 1..20)" in block


def test_s2_context_block_due_tick_follows_configured_day_clock() -> None:
    ctx = _ctx(tick=10)
    built = ContextBuilder(ticks_per_day=8).build(ctx, agent_key="kael", mode="S2")
    block = "\n".join(_contract_lines(built.text))
    assert '"due_tick":<int 11..18>' in block
    assert "(tick 10 + 1..8)" in block


def test_s2_event_line_carries_the_citable_node_key() -> None:
    built = _build("S2")
    assert EVENT_LINE_S2 in built.text.splitlines()
    assert built.sections["ZDARZENIA"] == (EVENT_LINE_S2,)


def test_s2_ambient_event_line_carries_key_and_s1_stays_unchanged() -> None:
    ambient = [
        {"key": "e_amb", "kind": "ambient", "tick": 2, "summary": "Deszcz pada nad karczma."}
    ]
    ctx = _ctx(include_event=False)
    s1 = _build("S1", ctx=ctx, events=ambient)
    s2 = _build("S2", ctx=ctx, events=ambient)
    assert s1.sections["ZDARZENIA"] == ('ZDARZ t=2 swiat: "Deszcz pada nad karczma."',)
    assert s2.sections["ZDARZENIA"] == ('ZDARZ t=2 key=e_amb swiat: "Deszcz pada nad karczma."',)


def test_s1_context_has_no_s2_contract_block_and_keeps_event_line_format() -> None:
    built = _build("S1")
    assert "KONTRAKT S2" not in built.text
    assert "key=" not in built.text
    assert built.sections["ZDARZENIA"] == (EVENT_LINE_S1,)
    assert EVENT_LINE_S1 in built.text.splitlines()
    assert "'relationship_delta'" not in built.text.lower()


def test_s2_contract_key_listing_is_capped_and_deterministic() -> None:
    nodes = (
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
        *(
            GraphNode(
                key=f"f_{index:03d}",
                label="Fact",
                props={
                    "subject_key": "kael",
                    "predicate": "LUBI",
                    "object_literal": "x",
                    "visibility": "PUBLIC",
                },
            )
            for index in range(100)
        ),
    )
    ctx = GraphContext(root_key="kael", tick=1, depth=2, graph_version=1, nodes=nodes, edges=())
    first = _build("S2", ctx=ctx)
    second = _build("S2", ctx=ctx)
    assert first.text == second.text

    lines = _contract_lines(first.text)
    fact_line = next(line for line in lines if line.startswith("KONTRAKT S2 klucze FAKT: "))
    listed = fact_line.split(": ", 1)[1].split(", ")
    assert len(listed) == S2_CONTRACT_KEY_CAP - 1  # one slot taken by Agent kael
    assert listed == [f"f_{index:03d}" for index in range(S2_CONTRACT_KEY_CAP - 1)]
    omitted = 100 - (S2_CONTRACT_KEY_CAP - 1)
    joined = "\n".join(lines)
    assert f"KONTRAKT S2 klucze +{omitted} wiecej" in joined
    assert "nadal widoczne na swoich liniach" in joined


# --------------------------------------------------------------------------- provider visibility


async def test_json_schema_provider_receives_contract_in_user_message_only() -> None:
    inference = _CapturingMockInference(
        [
            json.dumps(
                {
                    "kind": "REFLECTION",
                    "scope": "AGENT",
                    "agent_id": "kael",
                    "summary": "Kael rozważa.",
                }
            )
        ],
        capabilities=InferenceCapabilities(provider="mock", supports_json_schema=True),
    )
    synth = MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=_NoCommitGatekeeper(),  # type: ignore[arg-type]
        inference=inference,
        session_id="d76",
        every_n_ticks=1,
    )
    staged = await synth.run(3, agent_key="kael")
    assert staged is not None
    assert synth.rejected == []
    assert await synth._contract_hint() == ""

    assert len(inference.calls) == 1
    system_message, user_message = inference.calls[0]
    assert system_message["role"] == "system"
    assert user_message["role"] == "user"
    assert system_message["content"] == S2_SYSTEM_PROMPT
    assert "KONTRAKT S2" not in system_message["content"]
    assert "Kontrakt (dokładnie" not in system_message["content"]

    user = user_message["content"]
    assert "KONTRAKT S2" in user
    assert "RELATIONSHIP_DELTA" in user
    assert "target_key" in user
    assert "KONTRAKT S2 klucze AGENT: barris, kael" in user
    assert "KONTRAKT S2 klucze FAKT: f_1" in user
    assert "KONTRAKT S2 klucze ZDARZENIE: e_1" in user
    assert EVENT_LINE_S2 in user.splitlines()


# --------------------------------------------------------------------------- evidence basis


@pytest.mark.parametrize("evidence_key", ["e_1", "f_1"])
async def test_contract_named_keys_resolve_for_evidence(evidence_key: str) -> None:
    ctx = _ctx()
    built = _build("S2", ctx=ctx)
    assert evidence_key in "\n".join(
        line for line in _contract_lines(built.text) if line.startswith("KONTRAKT S2 klucze ")
    )
    synth = MemorySynthesizer(
        repository=_Repo(ctx),  # type: ignore[arg-type]
        gatekeeper=_NoCommitGatekeeper(),  # type: ignore[arg-type]
        inference=MockInference(
            [
                json.dumps(
                    {
                        "kind": "REFLECTION",
                        "scope": "AGENT",
                        "agent_id": "kael",
                        "summary": "x",
                        "evidence_keys": [evidence_key],
                    }
                )
            ]
        ),
        session_id="d76",
        every_n_ticks=1,
    )
    staged = await synth.run(3, agent_key="kael")
    assert staged is not None
    assert synth.rejected == []
    assert synth.rejection_reasons == {}


@pytest.mark.parametrize("bogus_key", ["ghost_key", "a:barris"])
async def test_bogus_or_prefixed_evidence_key_is_still_unresolved(bogus_key: str) -> None:
    synth = MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=_NoCommitGatekeeper(),  # type: ignore[arg-type]
        inference=MockInference(
            [
                json.dumps(
                    {
                        "kind": "REFLECTION",
                        "scope": "AGENT",
                        "agent_id": "kael",
                        "summary": "x",
                        "evidence_keys": [bogus_key],
                    }
                )
            ]
        ),
        session_id="d76",
        every_n_ticks=1,
    )
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected == ["E_EVIDENCE_UNRESOLVED"]
    assert synth.rejection_reasons == {"E_EVIDENCE_UNRESOLVED": 1}


# --------------------------------------------------------------------------- relationship contract


def test_relationship_delta_contract_matches_validation_boundary() -> None:
    block = "\n".join(_contract_lines(_build("S2").text))
    assert "BEZ prefiksu a:" in block
    assert "walidator nie usuwa prefiksu a:" in block

    base: dict[str, Any] = {
        "target_key": "barris",
        "trust_delta": 0.2,
        "affinity_delta": -0.1,
        "reason": "wspolna rozmowa",
    }
    actions = validated_actions_for(
        _proposal("RELATIONSHIP_DELTA", payload=base), ctx=_ctx(), agent_key="kael"
    )
    assert actions[0].kind == "change_relation"
    assert actions[0].params["target_key"] == "barris"

    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal("RELATIONSHIP_DELTA", payload={**base, "target_key": "a:barris"}),
            ctx=_ctx(),
            agent_key="kael",
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT

    with pytest.raises(TurnRejected) as exc_agent:
        validated_actions_for(
            _proposal("REFLECTION", agent_id="a:kael", summary="x"),
            ctx=_ctx(),
            agent_key="kael",
        )
    assert exc_agent.value.code is ErrorCode.E_REF_UNKNOWN_AGENT


# --------------------------------------------------------------------------- prompt + manifest


def test_s2_system_prompt_mirrors_scope_and_evidence_clause() -> None:
    prompt = S2_SYSTEM_PROMPT
    assert "scope" in prompt and "AGENT" in prompt
    assert "agent_id" in prompt
    assert "evidence_keys" in prompt
    assert "kontekstu" in prompt and "kontekście" in prompt
    assert "nie wymyślaj kluczy" in prompt
    # Existing constraints are preserved.
    assert "TRUTH_FACT" in prompt
    assert "Nie sterujesz agentami" in prompt


def _load_manifest_tool() -> Any:
    spec = importlib.util.spec_from_file_location("prompt_manifest_tool_d76", TOOL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_manifest_mock_s2_context_renders_the_contract_block() -> None:
    tool = _load_manifest_tool()
    manifest = tool.build_manifest(fixture_path=FIXTURE, s2=True, ticks=1)
    s2_hash = manifest["mock_context_sha256"]["s2_turn_0"]
    assert re.fullmatch(r"[0-9a-f]{64}", s2_hash)

    mock_ctx = tool._mock_context(0)
    built = ContextBuilder().build(mock_ctx, agent_key=tool.MOCK_AGENT, mode="S2")
    assert "KONTRAKT S2" in built.text
    assert "RELATIONSHIP_DELTA" in built.text
    assert "KONTRAKT S2 klucze AGENT: barris, kael, marta" in built.text
    assert (
        f"KONTRAKT S2 klucze ZDARZENIE: {tool.MOCK_EVENT_KEY}, {tool.MOCK_QUESTION_KEY}"
        in built.text
    )
    assert f"key={tool.MOCK_EVENT_KEY}" in built.text
    assert f"key={tool.MOCK_QUESTION_KEY}" in built.text
