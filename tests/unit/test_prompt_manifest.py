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
import json
import re
import shutil
import socket
from pathlib import Path
from typing import Any

import pytest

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
    "fixture_sha256",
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
