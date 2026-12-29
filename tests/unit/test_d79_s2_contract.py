"""D79-T2: S2 kind-semantics contract, manifest movement and rejected-by-kind diagnostics.

The S2 context renders the per-kind semantics (REFLECTION summarizes; RELATIONSHIP_DELTA updates
trust/affinity toward another Agent; TASK_CREATION creates a task) next to D76's payload/scope/
evidence contract, and ``S2_SYSTEM_PROMPT`` mirrors it. Rejections are counted per kind so the
gate can report which proposal kinds the model attempted and why they were refused.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.domain import ErrorCode, System2Proposal, TurnRejected
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator.context_builder import ContextBuilder
from socius_engine.orchestrator.synthesizer import (
    S2_SYSTEM_PROMPT,
    MemorySynthesizer,
    validated_actions_for,
)

ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools" / "prompt_manifest.py"
FIXTURE = ROOT / "world" / "demo_v1.json"
D76_BASELINE_MANIFEST = (
    ROOT / "benchmarks" / "results" / "external" / "ab-d76-manifests" / "new.json"
)
D79_BASE_MANIFEST = ROOT / "benchmarks" / "results" / "external" / "ab-d79-manifests" / "base.json"
D79_NEW_MANIFEST = ROOT / "benchmarks" / "results" / "external" / "ab-d79-manifests" / "new.json"

KIND_SEMANTICS = (
    "REFLECTION = wewnetrzne podsumowanie bez zmiany swiata",
    "RELATIONSHIP_DELTA = aktualizacja zaufania/cieplosci biezacego agenta wobec innego Agenta "
    "z tego kontekstu",
    "TASK_CREATION = zadanie narratora dla Agenta",
)
EVIDENCE_SEMANTICS = (
    'wybrany wylacznie z listy "KONTRAKT S2 klucze ..." ponizej albo z pola key= na linii ZDARZ'
)


def _ctx(tick: int = 3) -> GraphContext:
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


def _build(mode: str, ctx: GraphContext | None = None) -> Any:
    return ContextBuilder().build(ctx or _ctx(), agent_key="kael", mode=mode, events=[])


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


def _synth(response: str) -> MemorySynthesizer:
    return MemorySynthesizer(
        repository=_Repo(),  # type: ignore[arg-type]
        gatekeeper=_NoCommitGatekeeper(),  # type: ignore[arg-type]
        inference=MockInference([response]),
        session_id="d79",
        every_n_ticks=1,
    )


# --------------------------------------------------------------------------- S2 context + S1 clean


def test_s2_context_renders_kind_semantics_and_keeps_payload_contract() -> None:
    built = _build("S2")
    lines = _contract_lines(built.text)
    assert lines, "S2 context must carry the mandatory KONTRAKT S2 block"
    block = "\n".join(lines)

    for phrase in KIND_SEMANTICS:
        assert phrase in block, phrase
    assert EVIDENCE_SEMANTICS in block
    assert "RELATIONSHIP_DELTA zmienia relacje biezacego agenta wobec target_key" in block
    # D76 payload/scope/evidence contract stays intact.
    for field in ("payload", "target_key", "trust_delta", "affinity_delta", "reason"):
        assert field in block, field
    assert 'scope="AGENT"' in block
    assert "agent_id" in block
    assert 'scope="WORLD"' in block and "E_UNSUPPORTED_KIND" in block
    assert "TRUTH_FACT" in block and "zabronione" in block
    assert "evidence_keys" in block
    assert "E_EVIDENCE_UNRESOLVED" in block
    assert "bez prefiksow a:/i:/l:" in block
    assert "KONTRAKT S2 klucze AGENT: barris, kael" in lines
    assert "KONTRAKT S2 klucze ZDARZENIE: e_1" in lines


def test_s1_context_stays_clean_of_s2_contract_and_semantics() -> None:
    built = _build("S1")
    text = built.text
    assert "KONTRAKT S2" not in text
    assert "key=" not in text
    for phrase in (
        "REFLECTION =",
        "RELATIONSHIP_DELTA =",
        "TASK_CREATION =",
        "aktualizacja zaufania",
        "bez zmiany swiata",
        "zadanie narratora",
        "E_UNSUPPORTED_KIND",
        "E_EVIDENCE_UNRESOLVED",
    ):
        assert phrase not in text, phrase


# --------------------------------------------------------------------------- provider visibility


async def test_json_schema_provider_sees_semantics_in_user_message_only() -> None:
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
        session_id="d79",
        every_n_ticks=1,
    )
    staged = await synth.run(3, agent_key="kael")
    assert staged is not None
    assert synth.rejected == []
    assert await synth._contract_hint() == ""

    assert len(inference.calls) == 1
    system_message, user_message = inference.calls[0]
    assert system_message["content"] == S2_SYSTEM_PROMPT
    assert "KONTRAKT S2" not in system_message["content"]
    assert "Kontrakt (dokładnie" not in system_message["content"]

    user = user_message["content"]
    assert "KONTRAKT S2" in user
    for phrase in KIND_SEMANTICS:
        assert phrase in user, phrase
    assert EVIDENCE_SEMANTICS in user
    assert "RELATIONSHIP_DELTA zmienia relacje biezacego agenta wobec target_key" in user
    assert "KONTRAKT S2 klucze ZDARZENIE: e_1" in user


def test_s2_system_prompt_mirrors_kind_semantics_scope_and_evidence() -> None:
    prompt = S2_SYSTEM_PROMPT
    assert "REFLECTION tylko podsumowuje (bez zmiany świata)" in prompt
    assert "RELATIONSHIP_DELTA stosuj" in prompt
    assert "wobec innego Agenta z kontekstu" in prompt
    assert "TASK_CREATION tworzy zadanie dla Agenta" in prompt
    assert "target_key to dokładny klucz agenta bez prefiksu a:" in prompt
    assert "scope" in prompt and 'scope="AGENT"' in prompt
    assert "agent_id" in prompt
    assert "evidence_keys" in prompt
    assert "klucz widoczny w kontekście S2 albo klucz z pola key= na linii ZDARZ" in prompt
    assert "nie wymyślaj kluczy" in prompt
    assert "TRUTH_FACT" in prompt
    assert "Nie sterujesz agentami" in prompt


# --------------------------------------------------------------------------- manifest movement


def _load_manifest_tool() -> Any:
    spec = importlib.util.spec_from_file_location("prompt_manifest_tool_d79", TOOL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_manifest_moves_to_pair_required_with_only_s2_hashes_changed() -> None:
    tool = _load_manifest_tool()
    base = json.loads(D76_BASELINE_MANIFEST.read_text(encoding="utf-8"))
    d79_base = json.loads(D79_BASE_MANIFEST.read_text(encoding="utf-8"))
    d79_new = json.loads(D79_NEW_MANIFEST.read_text(encoding="utf-8"))
    new = tool.build_manifest(fixture_path=FIXTURE, s2=True, ticks=1)

    # D79's recorded pair moved only the S2 prompt and the S2 mock context.
    assert d79_base == base
    d79_eligibility = tool.evaluate_eligibility(d79_base, d79_new, activation_count=0)
    assert d79_eligibility["verdict"] == "pair_required"
    assert d79_eligibility["changed_hashes"] == [
        "mock_context_sha256.s2_turn_0",
        "s2_system_prompt_sha256",
    ]

    # D91 moves the S1 prompt clause, the S2 prompt/hint bound and the mock contexts. The
    # behaviour hash moves once the tooling manifest adds the TRUST_SOCIAL_WEIGHT knob, so it is
    # allowed in the diff but not required by this orchestrator-side test.
    assert new["system_prompt_sha256"] != d79_new["system_prompt_sha256"]
    assert new["s2_system_prompt_sha256"] != d79_new["s2_system_prompt_sha256"]
    assert new["s2_contract_hint_sha256"] != d79_new["s2_contract_hint_sha256"]
    assert new["mock_context_sha256"]["s2_turn_0"] != base["mock_context_sha256"]["s2_turn_0"]

    eligibility = tool.evaluate_eligibility(d79_new, new, activation_count=0)
    assert eligibility["verdict"] == "pair_required"
    moved_prompt_hashes = {
        "s2_contract_hint_sha256",
        "s2_system_prompt_sha256",
        "system_prompt_sha256",
    }
    moved_mock_context = {
        f"mock_context_sha256.{key}"
        for key, value in d79_new["mock_context_sha256"].items()
        if new["mock_context_sha256"].get(key) != value
    }
    changed = set(eligibility["changed_hashes"])
    assert moved_prompt_hashes <= changed
    assert moved_mock_context <= changed
    # D93 additionally moves the S1 schema/hint/repair texts and every mock context hash; the
    # behaviour hash stays in the allowed set (D91).
    moved_d93 = {
        "action_schema_sha256",
        "structured_hint_sha256.json_object",
        "repair_texts_sha256.instruction",
        "repair_texts_sha256.mock_run",
        "behaviour_sha256",
    }
    # D97 additionally moves the fixture hash (demo agents gain gender/birth_tick) and the
    # rendered day-header/AGENT-line hashes (covered by moved_mock_context above).
    moved_d97 = {"fixture_sha256"}
    assert changed <= moved_prompt_hashes | moved_mock_context | moved_d93 | moved_d97


def test_d72_mock_s2_context_contains_kind_semantics() -> None:
    tool = _load_manifest_tool()
    mock_ctx = tool._mock_context(0)
    built = ContextBuilder().build(mock_ctx, agent_key=tool.MOCK_AGENT, mode="S2")
    for phrase in KIND_SEMANTICS:
        assert phrase in built.text, phrase
    assert EVIDENCE_SEMANTICS in built.text
    assert "KONTRAKT S2" in built.text


# --------------------------------------------------------------------------- rejected-by-kind diagnostics


async def test_relationship_delta_unresolved_evidence_counts_under_kind() -> None:
    synth = _synth(
        json.dumps(
            {
                "kind": "RELATIONSHIP_DELTA",
                "scope": "AGENT",
                "agent_id": "kael",
                "summary": "Relacja z Barrisem.",
                "payload": {
                    "target_key": "barris",
                    "trust_delta": 0.2,
                    "affinity_delta": 0.1,
                    "reason": "rozmowa",
                },
                "evidence_keys": ["ghost_key"],
            }
        )
    )
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected_by_kind == {"RELATIONSHIP_DELTA": 1}
    assert synth.rejection_reasons == {"E_EVIDENCE_UNRESOLVED": 1}


async def test_reflection_world_scope_counts_under_reflection_kind() -> None:
    synth = _synth(
        json.dumps(
            {
                "kind": "REFLECTION",
                "scope": "WORLD",
                "agent_id": "kael",
                "summary": "Refleksja o świecie.",
            }
        )
    )
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected_by_kind == {"REFLECTION": 1}
    assert synth.rejection_reasons == {"E_UNSUPPORTED_KIND": 1}


async def test_truth_fact_counts_under_truth_fact_kind() -> None:
    synth = _synth(
        json.dumps(
            {
                "kind": "TRUTH_FACT",
                "scope": "AGENT",
                "agent_id": "kael",
                "summary": "Kael jest szynkarzem.",
            }
        )
    )
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected_by_kind == {"TRUTH_FACT": 1}
    assert synth.rejection_reasons == {"E_TRUTH_FACT_FORBIDDEN": 1}


async def test_type_alias_is_counted_under_its_kind_label() -> None:
    synth = _synth(
        json.dumps(
            {
                "type": "TRUTH_FACT",
                "scope": "AGENT",
                "agent_id": "kael",
                "summary": "Kael jest szynkarzem.",
            }
        )
    )
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected_by_kind == {"TRUTH_FACT": 1}
    assert synth.rejection_reasons == {"E_TRUTH_FACT_FORBIDDEN": 1}


async def test_task_creation_unknown_assignee_counts_under_task_creation_kind() -> None:
    synth = _synth(
        json.dumps(
            {
                "kind": "TASK_CREATION",
                "scope": "AGENT",
                "agent_id": "kael",
                "summary": "Przypomnienie.",
                "payload": {
                    "title": "Przynieś wodę",
                    "assignee": "nobody",
                    "priority": 1,
                    "due_tick": 5,
                },
            }
        )
    )
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected_by_kind == {"TASK_CREATION": 1}
    assert synth.rejection_reasons == {"E_REF_UNKNOWN_AGENT": 1}


async def test_invalid_json_counts_under_unknown_kind() -> None:
    synth = _synth("to nie jest json")
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected_by_kind == {"UNKNOWN": 1}
    assert synth.rejection_reasons == {"E_JSON_PARSE": 1}


async def test_reset_for_replay_clears_rejected_by_kind() -> None:
    synth = _synth("to nie jest json")
    assert await synth.run(3, agent_key="kael") is None
    assert synth.rejected_by_kind == {"UNKNOWN": 1}
    synth.reset_for_replay()
    assert synth.rejected_by_kind == {}
    assert synth.rejection_reasons == {}


# --------------------------------------------------------------------------- validation boundary


def test_d79_changes_no_validation_semantics() -> None:
    base: dict[str, Any] = {
        "target_key": "barris",
        "trust_delta": 0.2,
        "affinity_delta": -0.1,
        "reason": "rozmowa",
    }

    def _proposal(payload: dict[str, Any]) -> System2Proposal:
        return System2Proposal(
            proposal_id=uuid4(),
            session_id="d79",
            produced_at_tick=3,
            model_id="narrator",
            kind="RELATIONSHIP_DELTA",
            scope="AGENT",
            agent_id="kael",
            confidence=0.5,
            summary="x",
            payload=payload,
        )

    actions = validated_actions_for(_proposal(base), ctx=_ctx(), agent_key="kael")
    assert actions[0].kind == "change_relation"
    assert actions[0].params["target_key"] == "barris"

    with pytest.raises(TurnRejected) as exc:
        validated_actions_for(
            _proposal({**base, "target_key": "a:barris"}), ctx=_ctx(), agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_REF_UNKNOWN_AGENT
