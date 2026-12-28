"""D70-T1: V1 prompt manifest + V6 eligibility helper (deterministic, no network, no writes).

The tool is loaded directly from ``tools/prompt_manifest.py`` so the test pins the standalone CLI
artefact rather than a library import. The manifest must cover the whole prompt-affecting
surface, be byte-identical across invocations, move on a prompt/schema change, and stay still for
a neutral refactor; eligibility must turn manifest diffs and recorded evidence flags into the
V6 verdict.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import inspect
import json
import re
import shutil
import socket
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import socius_engine.config.settings as settings_module
import socius_engine.orchestrator.activation as activation_module
import socius_engine.orchestrator.gatekeeper as gatekeeper_module
import socius_engine.orchestrator.synthesizer as synthesizer_module
import socius_engine.orchestrator.turn as turn_module
from socius_engine.domain import AgentDecision

ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools" / "prompt_manifest.py"
FIXTURE = ROOT / "world" / "demo_v1.json"


def _load_tool() -> Any:
    spec = importlib.util.spec_from_file_location("prompt_manifest_tool", TOOL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prompt_manifest = _load_tool()

REQUIRED_TOP_LEVEL = {
    "action_schema_sha256",
    "behaviour_sha256",
    "fixture_sha256",
    "manifest_version",
    "max_context_tokens",
    "max_decision_tokens",
    "mock_context_sha256",
    "mode",
    "repair_texts_sha256",
    "s2",
    "s2_contract_hint_sha256",
    "s2_proposal_schema_sha256",
    "s2_system_prompt_sha256",
    "structured_hint_sha256",
    "system_prompt_sha256",
    "ticks",
}

EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _base_manifest(**kwargs: Any) -> dict[str, Any]:
    kwargs.setdefault("fixture_path", FIXTURE)
    return prompt_manifest.build_manifest(**kwargs)


def _signature_with_default(func: Any, name: str, new_default: Any) -> inspect.Signature:
    signature = inspect.signature(func)
    parameters = [
        parameter.replace(default=new_default) if parameter.name == name else parameter
        for parameter in signature.parameters.values()
    ]
    return signature.replace(parameters=parameters)


def _assert_only_behaviour_hash_moved(base: dict[str, Any], new: dict[str, Any]) -> None:
    assert new["behaviour_sha256"] != base["behaviour_sha256"]
    base_hashes = prompt_manifest.manifest_hashes(base)
    new_hashes = prompt_manifest.manifest_hashes(new)
    changed = sorted(
        key
        for key in set(base_hashes) | set(new_hashes)
        if base_hashes.get(key) != new_hashes.get(key)
    )
    assert changed == ["behaviour_sha256"]
    assert {k: v for k, v in new.items() if k != "behaviour_sha256"} == {
        k: v for k, v in base.items() if k != "behaviour_sha256"
    }


def _prepare_mock_turn(tick: int) -> Any:
    repository = prompt_manifest._StubRepository()
    runner = turn_module.TurnRunner(
        retriever=prompt_manifest._StubRetriever(repository),
        inference=prompt_manifest._CapabilityStub(supports_json_schema=False),
        gatekeeper=prompt_manifest._StubGatekeeper(),
        executor=prompt_manifest._StubExecutor(),
        context_builder=prompt_manifest.ContextBuilder(budget_tokens=1200),
        session_id=prompt_manifest.MOCK_SESSION,
    )
    return prompt_manifest._run_sync(runner.prepare("kael", tick))


def test_manifest_contains_every_required_field_and_is_deterministic() -> None:
    first = _base_manifest()
    second = _base_manifest()

    assert first == second
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert set(first) >= REQUIRED_TOP_LEVEL

    for field in (
        "action_schema_sha256",
        "fixture_sha256",
        "s2_contract_hint_sha256",
        "s2_proposal_schema_sha256",
        "s2_system_prompt_sha256",
        "system_prompt_sha256",
    ):
        assert _is_sha256(first[field]), field

    structured = first["structured_hint_sha256"]
    assert set(structured) == {"json_schema", "json_object"}
    assert structured["json_schema"] == EMPTY_SHA256
    assert structured["json_object"] != EMPTY_SHA256
    assert all(_is_sha256(value) for value in structured.values())

    repairs = first["repair_texts_sha256"]
    assert {"instruction", "repeat_hint", "mock_run"} <= set(repairs)
    assert all(_is_sha256(value) for value in repairs.values())

    mock_context = first["mock_context_sha256"]
    assert {"turn_0", "turn_0_repair", "repeat_turn_0", "repeat_turn_1_repair"} <= set(mock_context)
    assert mock_context["turn_0"] != mock_context["turn_0_repair"]
    assert mock_context["repeat_turn_1"] != mock_context["repeat_turn_1_repair"]
    assert all(_is_sha256(value) for value in mock_context.values())

    assert first["max_context_tokens"] == 1200
    assert first["max_decision_tokens"] == 1600
    assert first["ticks"] == 1
    assert first["s2"] is False
    assert first["mode"] == "s1"
    assert first["fixture_sha256"] == hashlib.sha256(FIXTURE.read_bytes()).hexdigest()


def test_behaviour_hash_is_sha256_deterministic_and_listed() -> None:
    first = _base_manifest()
    second = _base_manifest()

    assert first["manifest_version"] == 2
    assert _is_sha256(first["behaviour_sha256"])
    assert first["behaviour_sha256"] == second["behaviour_sha256"]
    assert prompt_manifest.manifest_hashes(first)["behaviour_sha256"] == first["behaviour_sha256"]


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("SIGNAL_WEIGHTS", {**activation_module.SIGNAL_WEIGHTS, "event": 3.5}),
        ("DEFAULT_THRESHOLD", activation_module.DEFAULT_THRESHOLD + 0.5),
        ("NEED_WEIGHT", activation_module.NEED_WEIGHT + 0.25),
        ("TRUST_SOCIAL_WEIGHT", 0.9),
    ],
)
def test_activation_constant_moves_only_behaviour_hash(
    monkeypatch: pytest.MonkeyPatch, attribute: str, value: Any
) -> None:
    base = _base_manifest()
    monkeypatch.setattr(activation_module, attribute, value)
    new = _base_manifest()

    _assert_only_behaviour_hash_moved(base, new)


@pytest.mark.parametrize(
    ("knob", "value"),
    [("max_silence_ticks", 17), ("cognitive_budget", 111)],
)
def test_activation_constructor_default_moves_only_behaviour_hash(
    monkeypatch: pytest.MonkeyPatch, knob: str, value: int
) -> None:
    base = _base_manifest()
    init = activation_module.ActivationScheduler.__init__
    monkeypatch.setattr(
        init,
        "__signature__",
        _signature_with_default(init, knob, value),
        raising=False,
    )
    new = _base_manifest()

    _assert_only_behaviour_hash_moved(base, new)


@pytest.mark.parametrize(
    ("knob", "value"),
    [("every_n_ticks", 7), ("facts_threshold", 33)],
)
def test_synthesizer_constructor_default_moves_only_behaviour_hash(
    monkeypatch: pytest.MonkeyPatch, knob: str, value: int
) -> None:
    base = _base_manifest()
    init = synthesizer_module.MemorySynthesizer.__init__
    monkeypatch.setattr(
        init,
        "__signature__",
        _signature_with_default(init, knob, value),
        raising=False,
    )
    new = _base_manifest()

    _assert_only_behaviour_hash_moved(base, new)


def test_settings_cognitive_budget_default_moves_only_behaviour_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    fields = dict(settings_module.Settings.model_fields)
    original_default = fields["cognitive_budget"].default
    fields["cognitive_budget"] = SimpleNamespace(default=int(original_default) + 1)
    monkeypatch.setattr(settings_module.Settings, "model_fields", fields)
    new = _base_manifest()

    _assert_only_behaviour_hash_moved(base, new)


@pytest.mark.parametrize(("speak", "idle"), [(4, 5), (3, 6)])
def test_gatekeeper_think_every_change_moves_only_behaviour_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    speak: int,
    idle: int,
) -> None:
    base = _base_manifest()
    source_path = Path(gatekeeper_module.__file__)
    source = source_path.read_text(encoding="utf-8")
    original = 'think_every = 3 if actions and actions[0].kind == "speak" else 5'
    changed = f'think_every = {speak} if actions and actions[0].kind == "speak" else {idle}'
    assert source.count(original) == 1
    copy_path = tmp_path / "gatekeeper.py"
    copy_path.write_text(source.replace(original, changed), encoding="utf-8")
    monkeypatch.setattr(gatekeeper_module, "__file__", str(copy_path))
    new = _base_manifest()

    assert prompt_manifest._gatekeeper_think_every() == {"speak": speak, "idle": idle}
    _assert_only_behaviour_hash_moved(base, new)


def test_gatekeeper_think_every_extraction_failure_is_explicit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = tmp_path / "gatekeeper.py"
    broken.write_text("def _to_validated_turn():\n    pass\n", encoding="utf-8")
    monkeypatch.setattr(gatekeeper_module, "__file__", str(broken))

    with pytest.raises(RuntimeError, match="think_every"):
        prompt_manifest._gatekeeper_think_every()


def test_behaviour_only_manifest_diff_requires_pair(monkeypatch: pytest.MonkeyPatch) -> None:
    base = _base_manifest()
    monkeypatch.setattr(
        activation_module, "DEFAULT_THRESHOLD", activation_module.DEFAULT_THRESHOLD + 0.5
    )
    new = _base_manifest()

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)

    assert verdict["pair_required"] is True
    assert verdict["verdict"] == "pair_required"
    assert verdict["changed_hashes"] == ["behaviour_sha256"]
    assert "manifest_hash_changed" in verdict["reasons"]
    assert verdict["changed_fields"] == []
    base_hashes = prompt_manifest.manifest_hashes(base)
    new_hashes = prompt_manifest.manifest_hashes(new)
    assert {k: v for k, v in new_hashes.items() if k != "behaviour_sha256"} == {
        k: v for k, v in base_hashes.items() if k != "behaviour_sha256"
    }


def test_behaviour_payload_records_trust_social_weight() -> None:
    payload = prompt_manifest._behaviour_payload()

    assert payload["activation"]["TRUST_SOCIAL_WEIGHT"] == 0.5
    assert payload["activation"]["TRUST_SOCIAL_WEIGHT"] == activation_module.TRUST_SOCIAL_WEIGHT


def test_trust_social_weight_moves_only_behaviour_hash_and_requires_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    monkeypatch.setattr(activation_module, "TRUST_SOCIAL_WEIGHT", 0.9)
    new = _base_manifest()

    _assert_only_behaviour_hash_moved(base, new)
    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=3)
    assert verdict["verdict"] == "pair_required"
    assert verdict["pair_required"] is True
    assert verdict["changed_hashes"] == ["behaviour_sha256"]


def test_mock_context_has_event_node_and_matching_recent_events_row() -> None:
    ctx = prompt_manifest._mock_context(0)
    event_nodes = [node for node in ctx.nodes if node.label == "Event"]

    assert [node.key for node in event_nodes] == [
        prompt_manifest.MOCK_EVENT_KEY,
        prompt_manifest.MOCK_QUESTION_KEY,
    ]
    event_node, question_node = event_nodes
    assert event_node.props == {
        "kind": "dialogue",
        "summary": prompt_manifest.MOCK_EVENT_SUMMARY,
        "tick": 0,
        "actor_key": "kael",
        "target_key": "barris",
        "location_key": "karczma",
        "visibility": "PUBLIC",
    }
    assert question_node.props == {
        "kind": "dialogue",
        "summary": prompt_manifest.MOCK_QUESTION_SUMMARY,
        "tick": 0,
        "actor_key": "barris",
        "target_key": "kael",
        "location_key": "karczma",
        "visibility": "PUBLIC",
    }
    assert any(
        node.key == "barris" and node.label == "Agent" and node.props.get("name") == "Barris"
        for node in ctx.nodes
    )
    knows = [
        edge
        for edge in ctx.edges
        if edge.type == "KNOWS" and edge.source == "kael" and edge.target == "barris"
    ]
    assert len(knows) == 1
    assert knows[0].props == {"trust": 0.3, "affinity": 0.4}

    rows = prompt_manifest._run_sync(prompt_manifest._StubRepository().recent_events("kael", 0))
    assert len(rows) == 2
    for row, node in ((rows[0], event_node), (rows[1], question_node)):
        assert row == {
            "key": node.key,
            "kind": node.props["kind"],
            "tick": node.props["tick"],
            "summary": node.props["summary"],
            "actor_key": node.props["actor_key"],
            "target_key": node.props["target_key"],
            "location_key": node.props["location_key"],
        }
    assert rows[1]["summary"] == "Kael, czy oddasz dług?"
    assert rows[1]["actor_key"] == "barris"
    assert rows[1]["target_key"] == "kael"


def test_mock_context_includes_public_fact_node() -> None:
    ctx = prompt_manifest._mock_context(0)
    fact_nodes = [node for node in ctx.nodes if node.label == "Fact"]

    assert [node.key for node in fact_nodes] == ["f_manifest_work"]
    fact_node = fact_nodes[0]
    assert fact_node.props == {
        "subject_key": "kael",
        "predicate": "PRACUJE_W",
        "object_key": "karczma",
        "confidence": 1.0,
        "truth": "objective",
        "visibility": "PUBLIC",
        "source": "world_init",
        "observed_tick": 0,
    }
    # D80: the fact key must not match the harness id-leakage regex.
    assert not re.search(r"\bt_[A-Za-z0-9_]+\b", fact_node.key)
    assert any(node.key == "kael" and node.label == "Agent" for node in ctx.nodes)
    assert any(node.key == "karczma" and node.label == "Location" for node in ctx.nodes)


def test_rendered_mock_prompt_renders_fact_with_display_names() -> None:
    prepared = _prepare_mock_turn(0)
    text = prepared.messages[-1]["content"]
    fact_lines = [line for line in text.splitlines() if line.startswith("FAKT ")]

    assert prepared.truncated is False
    assert len(fact_lines) == 1
    fact_line = fact_lines[0]
    assert fact_line.startswith("FAKT f_manifest_work|")
    assert "|s=a:kael (Kael)|" in fact_line
    assert "|p=PRACUJE_W|" in fact_line
    assert "|o=Karczma|" in fact_line
    assert "s=kael" not in text
    assert "o=karczma" not in text


def test_rendered_mock_prompt_includes_event_and_knows_lines() -> None:
    prepared = _prepare_mock_turn(0)
    text = prepared.messages[-1]["content"]

    assert prepared.truncated is False
    assert 'ZDARZ t=0 a:kael (Kael) -> a:barris (nieznajomy): "Kael wita nieznajomy."' in text
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (nieznajomy)|trust=0.3|aff=0.4" in text
    assert "PYTANIA" in text.splitlines()
    assert 'PYTANIE od a:barris (nieznajomy) (czeka na odpowiedź): "Kael, czy oddasz dług?"' in text


def test_mock_question_row_drives_pytania_and_mock_context_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    base_text = _prepare_mock_turn(0).messages[-1]["content"]
    assert "PYTANIA" in base_text.splitlines()
    assert "PYTANIE od a:barris (nieznajomy)" in base_text

    original_row = prompt_manifest._mock_question_row

    def statement_row(tick: int) -> dict[str, Any]:
        row = original_row(tick)
        row["summary"] = "Kael oddaje dług."
        return row

    monkeypatch.setattr(prompt_manifest, "_mock_question_row", statement_row)
    new = _base_manifest()
    new_text = _prepare_mock_turn(0).messages[-1]["content"]

    assert "PYTANIA" not in new_text.splitlines()
    assert "PYTANIE od" not in new_text
    assert new["mock_context_sha256"]["turn_0"] != base["mock_context_sha256"]["turn_0"]
    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True
    assert "mock_context_sha256.turn_0" in verdict["changed_hashes"]


def test_event_line_format_change_moves_mock_context_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()

    def changed_event_lines(
        self: Any, events: Any, agent_names: Any = None, **kwargs: Any
    ) -> list[str]:
        del self, agent_names, kwargs
        return [
            f"EVENT {event.get('key')} {event.get('summary')}"
            for event in sorted(events, key=lambda item: str(item.get("key") or ""))
        ]

    monkeypatch.setattr(prompt_manifest.ContextBuilder, "_event_lines", changed_event_lines)
    new = _base_manifest()

    assert new["mock_context_sha256"]["turn_0"] != base["mock_context_sha256"]["turn_0"]
    base_hashes = prompt_manifest.manifest_hashes(base)
    new_hashes = prompt_manifest.manifest_hashes(new)
    changed = sorted(
        key
        for key in set(base_hashes) | set(new_hashes)
        if base_hashes.get(key) != new_hashes.get(key)
    )
    assert changed
    assert all(key.startswith("mock_context_sha256.") for key in changed)
    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True
    assert verdict["changed_hashes"] == changed


def test_edge_line_format_change_moves_mock_context_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()

    def changed_edge_line(
        self: Any,
        edge: Any,
        agent_key: Any = None,
        node_labels: Any = None,
        agent_names: Any = None,
    ) -> str:
        del self, agent_key, node_labels, agent_names
        return f"EDGE {edge.source}->{edge.type}->{edge.target}"

    monkeypatch.setattr(prompt_manifest.ContextBuilder, "_edge_line", changed_edge_line)
    new = _base_manifest()

    assert new["mock_context_sha256"]["turn_0"] != base["mock_context_sha256"]["turn_0"]
    assert new["behaviour_sha256"] == base["behaviour_sha256"]
    assert new["action_schema_sha256"] == base["action_schema_sha256"]
    assert new["system_prompt_sha256"] == base["system_prompt_sha256"]


def test_manifest_has_no_timestamp_or_absolute_path() -> None:
    manifest = _base_manifest()
    text = json.dumps(manifest, sort_keys=True, ensure_ascii=False)

    assert str(ROOT) not in text
    assert "/Users/" not in text
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text) is None
    assert not (set(manifest) & {"timestamp", "generated_at", "created_at", "wall_clock"})


def test_s2_flag_records_the_s2_prompt_context() -> None:
    manifest = _base_manifest(s2=True)

    assert manifest["s2"] is True
    assert manifest["mode"] == "s1+s2"
    assert "s2_turn_0" in manifest["mock_context_sha256"]
    assert _is_sha256(manifest["mock_context_sha256"]["s2_turn_0"])


def test_system_prompt_change_moves_manifest_and_requires_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    monkeypatch.setattr(turn_module, "SYSTEM_PROMPT", turn_module.SYSTEM_PROMPT + " ZMIANA")
    new = _base_manifest()

    assert new["system_prompt_sha256"] != base["system_prompt_sha256"]
    assert new["mock_context_sha256"]["turn_0"] != base["mock_context_sha256"]["turn_0"]

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True
    assert verdict["verdict"] == "pair_required"
    assert "system_prompt_sha256" in verdict["changed_hashes"]
    assert "manifest_hash_changed" in verdict["reasons"]


def test_repeat_repair_hint_change_moves_manifest_and_requires_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    monkeypatch.setattr(turn_module, "_REPEAT_REPAIR_HINT", "powiedz cos nowego")
    new = _base_manifest()

    assert new["repair_texts_sha256"]["repeat_hint"] != base["repair_texts_sha256"]["repeat_hint"]
    assert new["repair_texts_sha256"]["mock_run"] != base["repair_texts_sha256"]["mock_run"]
    assert (
        new["mock_context_sha256"]["repeat_turn_1_repair"]
        != base["mock_context_sha256"]["repeat_turn_1_repair"]
    )

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True
    assert "repair_texts_sha256.repeat_hint" in verdict["changed_hashes"]


def test_repair_instruction_change_moves_repair_hashes(monkeypatch: pytest.MonkeyPatch) -> None:
    base = _base_manifest()
    monkeypatch.setattr(
        turn_module,
        "_repair_instruction",
        lambda attempt, report, action_type: "REPAIR CHANGED",
    )
    new = _base_manifest()

    assert new["repair_texts_sha256"]["instruction"] != base["repair_texts_sha256"]["instruction"]
    assert new["repair_texts_sha256"]["mock_run"] != base["repair_texts_sha256"]["mock_run"]

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True


def test_structured_hint_change_moves_manifest_and_requires_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()

    async def changed_hint(self: Any) -> str:
        return "\n\nKONTRAKT ZMIENIONY"

    monkeypatch.setattr(turn_module.TurnRunner, "_structured_hint", changed_hint)
    new = _base_manifest()

    assert new["structured_hint_sha256"] != base["structured_hint_sha256"]
    assert new["mock_context_sha256"]["turn_0"] != base["mock_context_sha256"]["turn_0"]

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True


def test_s2_prompt_change_moves_manifest_and_requires_pair(monkeypatch: pytest.MonkeyPatch) -> None:
    base = _base_manifest()
    monkeypatch.setattr(
        synthesizer_module, "S2_SYSTEM_PROMPT", synthesizer_module.S2_SYSTEM_PROMPT + " ZMIANA"
    )
    new = _base_manifest()

    assert new["s2_system_prompt_sha256"] != base["s2_system_prompt_sha256"]

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True
    assert "s2_system_prompt_sha256" in verdict["changed_hashes"]


def test_s2_contract_hint_change_moves_manifest_and_requires_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    monkeypatch.setattr(synthesizer_module, "S2_CONTRACT_HINT", "\n\nKONTRAKT S2 ZMIENIONY")
    new = _base_manifest()

    assert new["s2_contract_hint_sha256"] != base["s2_contract_hint_sha256"]

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True
    assert "s2_contract_hint_sha256" in verdict["changed_hashes"]


def test_schema_only_change_moves_action_schema_hash_and_requires_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    original = AgentDecision.model_json_schema

    def mutated_schema(*args: Any, **kwargs: Any) -> dict[str, Any]:
        schema = copy.deepcopy(original(*args, **kwargs))
        schema["title"] = "AgentDecisionSchemaProbe"
        return schema

    monkeypatch.setattr(AgentDecision, "model_json_schema", mutated_schema)
    new = _base_manifest()

    assert new["action_schema_sha256"] != base["action_schema_sha256"]
    assert new["s2_proposal_schema_sha256"] == base["s2_proposal_schema_sha256"]
    assert new["mock_context_sha256"] == base["mock_context_sha256"]

    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=5)
    assert verdict["pair_required"] is True
    assert verdict["verdict"] == "pair_required"
    assert verdict["changed_hashes"] == ["action_schema_sha256"]


def test_neutral_refactor_does_not_move_manifest_or_verdict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _base_manifest()
    monkeypatch.setattr(turn_module, "_TRANSPORT_CAUSE_CHARS", 999)
    new = _base_manifest()

    assert new == base
    verdict = prompt_manifest.evaluate_eligibility(base, new, activation_count=3)
    assert verdict["pair_required"] is False
    assert verdict["verdict"] == "mock_restamp"
    assert verdict["reasons"] == []
    assert verdict["changed_hashes"] == []
    assert verdict["manifest_pair"]["hashes_equal"] is True


@pytest.mark.parametrize(
    ("kwargs", "expected_reason"),
    [
        ({"activation_count": 0}, "no_prior_activation"),
        ({"activation_count": 3, "measurement_gate": True}, "measurement_gate"),
        ({"activation_count": 3, "digest_changed": True}, "digest_semantics_changed"),
        ({"activation_count": 3, "dispatch_changed": True}, "dispatch_semantics_changed"),
    ],
)
def test_eligibility_rule_cases(kwargs: dict[str, Any], expected_reason: str) -> None:
    manifest = _base_manifest()
    verdict = prompt_manifest.evaluate_eligibility(manifest, manifest, **kwargs)

    assert verdict["pair_required"] is True
    assert verdict["verdict"] == "pair_required"
    assert expected_reason in verdict["reasons"]
    assert verdict["reasons"] == sorted(verdict["reasons"])


def test_build_manifest_blocks_sockets_and_writes_no_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = tmp_path / "world"
    world.mkdir()
    shutil.copyfile(FIXTURE, world / "demo_v1.json")
    monkeypatch.chdir(tmp_path)

    def _blocked_socket(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("network access attempted")

    before = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    monkeypatch.setattr(socket, "socket", _blocked_socket)
    manifest = prompt_manifest.build_manifest()
    after = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))

    assert after == before
    assert str(tmp_path) not in json.dumps(manifest, sort_keys=True)
    assert (
        manifest["fixture_sha256"]
        == hashlib.sha256((world / "demo_v1.json").read_bytes()).hexdigest()
    )


def test_cli_manifest_and_eligibility_outputs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert prompt_manifest.main(["manifest", "--fixture", str(FIXTURE)]) == 0
    stdout_manifest = json.loads(capsys.readouterr().out)
    assert stdout_manifest == _base_manifest()

    manifest_file = tmp_path / "manifest.json"
    assert (
        prompt_manifest.main(
            ["manifest", "--fixture", str(FIXTURE), "--ticks", "2", "--out", str(manifest_file)]
        )
        == 0
    )
    written = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert written == _base_manifest(ticks=2)
    assert "turn_1" in written["mock_context_sha256"]

    base_file = tmp_path / "base.json"
    new_file = tmp_path / "new.json"
    base_file.write_text(json.dumps(written), encoding="utf-8")
    new_file.write_text(json.dumps(written), encoding="utf-8")
    assert (
        prompt_manifest.main(
            [
                "eligibility",
                "--base",
                str(base_file),
                "--new",
                str(new_file),
                "--activation-count",
                "2",
            ]
        )
        == 0
    )
    verdict = json.loads(capsys.readouterr().out)
    assert verdict["pair_required"] is False
    assert verdict["verdict"] == "mock_restamp"

    assert (
        prompt_manifest.main(
            [
                "eligibility",
                "--base",
                str(base_file),
                "--new",
                str(new_file),
                "--activation-count",
                "2",
                "--digest-changed",
            ]
        )
        == 0
    )
    digest_verdict = json.loads(capsys.readouterr().out)
    assert digest_verdict["pair_required"] is True
    assert "digest_semantics_changed" in digest_verdict["reasons"]
