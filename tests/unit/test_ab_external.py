"""A/B trace restamp and assembly: checksum-only rewrite, and the deduped arm loop preserves output."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from bench import ab_external
from bench.ab_external import (
    ARM_B_DIR,
    ARM_B_S2_DIR,
    X2_ARM_B_DIR,
    X2_ARM_B_S2_DIR,
    _assemble,
    _recompute_arm_metrics,
    _restamp_trace,
)

from socius_engine.domain import AgentTurnReport, RejectedAttempt, TickReport


def _record() -> dict[str, Any]:
    report = TickReport(
        session_id="restamp",
        tick_id=3,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=2,
        graph_version_after=3,
        agents=(
            AgentTurnReport(
                agent_id="kael",
                action_type="WAIT",
                attempts=2,
                rejected_attempts=(
                    RejectedAttempt(
                        attempt=1,
                        error_code="E_SCHEMA_MISSING_FIELD",
                        error_detail="Field required [rationale]",
                        payload_source="normalised",
                    ),
                ),
            ),
        ),
        trace_id="trace-restamp",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    return report.model_dump(mode="json")


def test_restamp_changes_only_the_digest(tmp_path: Path) -> None:
    record = _record()
    expected = TickReport.model_validate(record).deterministic_digest()
    record["recorded_digest"] = "stale"
    path = tmp_path / "trace.jsonl"
    path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")

    assert _restamp_trace(path) == 1
    rewritten = json.loads(path.read_text(encoding="utf-8").strip())
    assert rewritten["recorded_digest"] == expected
    # Every other field, including the nested diagnostics, is byte-for-byte preserved.
    assert {k: v for k, v in rewritten.items() if k != "recorded_digest"} == {
        k: v for k, v in record.items() if k != "recorded_digest"
    }
    assert rewritten["agents"][0]["rejected_attempts"][0]["error_detail"] == (
        "Field required [rationale]"
    )

    # A second pass leaves the bytes unchanged (the writer still rewrites the same content).
    before = path.read_text(encoding="utf-8")
    assert _restamp_trace(path) == 0
    assert path.read_text(encoding="utf-8") == before


def _trace_record(session_id: str) -> dict[str, Any]:
    report = TickReport(
        session_id=session_id,
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(
            AgentTurnReport(
                agent_id="kael",
                action_type="WAIT",
                attempts=1,
                ttft_ms=10,
                context_tokens=100,
            ),
        ),
        tick_duration_ms=5,
        trace_id=f"trace-{session_id}",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    record = report.model_dump(mode="json")
    record["recorded_digest"] = TickReport.model_validate(record).deterministic_digest()
    return record


def _write_arm_base(base: Path, trace_path: Path) -> None:
    base.mkdir(parents=True)
    (base / "ab-summary.json").write_text(
        json.dumps(
            {"config": {"seed": 42}, "A_baseline": {"ticks_completed": 1}},
            indent=1,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    for name, s2 in ((ARM_B_DIR, False), (ARM_B_S2_DIR, True)):
        arm_dir = base / name
        arm_dir.mkdir(parents=True)
        summary = {
            "arm": name,
            "commit": "0" * 40,
            "dirty": False,
            "command": f"run {name}",
            "ticks_requested": 1,
            "ticks_completed": 1,
            "reset_verified": True,
            "trace": str(trace_path),
            # Deliberately stale: ``_assemble`` must refresh it from the trace.
            "metrics": {"stale": True},
            # D16-T2.2 run configuration.
            "model": "deepseek-flash",
            "model_resolved": {"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
            "timeout_ms": 60_000,
            "retries": 2,
            "max_context_tokens": 1200,
            "max_decision_tokens": 1600,
            "ttft_deadline_ms": 30_000,
            "capture_rejections": True,
            "s2": {"enabled": s2},
            "dialogue": [],
        }
        (arm_dir / "summary.json").write_text(
            json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
        )


def _patch_traces(monkeypatch: pytest.MonkeyPatch, *, arm_a: Path, missing: Path) -> None:
    """Point every trace constant at temp files so ``--assemble`` never replays a real artefact."""
    monkeypatch.setattr(ab_external, "ARM_A_TRACE", str(arm_a))
    for name in (
        "ARM_B_TRACE",
        "ARM_B_S2_TRACE",
        "X2_ARM_B_TRACE",
        "X2_ARM_B_S2_TRACE",
        "POSTFIX_TRACE",
    ):
        monkeypatch.setattr(ab_external, name, str(missing))


def test_assemble_preserves_output_after_the_loop_dedupe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """TD-003: listing each arm once must produce the same arm and A/B summaries as the old `a,b,a,b` loop."""
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("assemble")) + "\n", encoding="utf-8")
    missing = tmp_path / "missing.jsonl"
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=missing)

    old_base = tmp_path / "old"
    new_base = tmp_path / "new"
    _write_arm_base(old_base, shared_trace)
    _write_arm_base(new_base, shared_trace)

    # The pre-cleanup sequence listed the same two directories twice.
    for name in (X2_ARM_B_DIR, X2_ARM_B_S2_DIR, ARM_B_DIR, ARM_B_S2_DIR):
        summary_path = old_base / name / "summary.json"
        if summary_path.exists():
            _recompute_arm_metrics(summary_path)

    old_summary = _assemble(old_base)
    new_summary = _assemble(new_base)

    assert old_summary == new_summary
    assert json.loads((old_base / "ab-summary.json").read_text(encoding="utf-8")) == new_summary
    assert (old_base / "ab-summary.json").read_bytes() == (
        new_base / "ab-summary.json"
    ).read_bytes()
    for name in (ARM_B_DIR, ARM_B_S2_DIR):
        old_bytes = (old_base / name / "summary.json").read_bytes()
        new_bytes = (new_base / name / "summary.json").read_bytes()
        assert old_bytes == new_bytes
        assert json.loads(old_bytes)["metrics"] != {"stale": True}


def test_arm_summary_records_run_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A6/D16-T2.2: an arm sample is only comparable with its model id, timeout, retries and budgets."""
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("run-config")) + "\n", encoding="utf-8")
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=tmp_path / "missing.jsonl")

    base = tmp_path / "base"
    _write_arm_base(base, shared_trace)
    for name, arm in ((X2_ARM_B_DIR, "B"), (X2_ARM_B_S2_DIR, "B+S2")):
        x2_dir = base / name
        x2_dir.mkdir(parents=True)
        (x2_dir / "summary.json").write_text(
            json.dumps(
                {
                    "arm": arm,
                    "commit": "1" * 40,
                    "dirty": False,
                    "command": f"x2 {name}",
                    "ticks_requested": 80,
                    "ticks_completed": 80,
                    "reset_verified": True,
                    "trace": f"benchmarks/results/external/{name}/trace.jsonl",
                    "model": "deepseek-flash",
                    "model_resolved": None,
                    "timeout_ms": 60_000,
                    "retries": 2,
                    "max_context_tokens": 1200,
                    "max_decision_tokens": 1600,
                    "ttft_deadline_ms": 30_000,
                    "capture_rejections": True,
                    "s2": {"enabled": name == X2_ARM_B_S2_DIR},
                    "dialogue": [],
                    # Historical block: ``--assemble`` must read it, never recompute or rewrite it.
                    "metrics": {"turns": 80, "repairs": 3, "repair_rate": 0.15},
                },
                indent=1,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    x2_bytes = (base / X2_ARM_B_DIR / "summary.json").read_bytes()

    summary = _assemble(base)

    block = summary["B_d16"]
    for key in (
        "model",
        "model_resolved",
        "timeout_ms",
        "retries",
        "max_context_tokens",
        "max_decision_tokens",
    ):
        assert block[key] is not None, key
        assert block[key] == summary["config"][key], key
    assert block["model"] == "deepseek-flash"
    assert block["model_resolved"] == {"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"}
    assert (block["timeout_ms"], block["retries"]) == (60_000, 2)
    assert (block["max_context_tokens"], block["max_decision_tokens"]) == (1200, 1600)

    # The fresh D16 arms and the read-only X2 arms coexist in the assembled summary.
    assert {"B_d16", "B_d16_with_s2", "B_x2", "B_x2_with_s2"} <= set(summary)
    assert summary["B_d16_with_s2"]["s2"]["enabled"] is True
    assert summary["B_x2"]["arm"] == "B"
    assert summary["B_x2"]["model"] == "deepseek-flash"
    assert summary["B_x2"]["metrics"]["repairs"] == 3
    assert summary["B_x2_with_s2"]["arm"] == "B+S2"
    # The historical X2 summary is read-only: --assemble never rewrites it.
    assert (base / X2_ARM_B_DIR / "summary.json").read_bytes() == x2_bytes

    # Arm A is not re-sampled: its configuration is reconstructed and its resolved id unknowable.
    assert summary["A_baseline"]["model"] == "deepseek-flash"
    assert summary["A_baseline"]["model_resolved"] is None
    assert summary["A_baseline"]["run_config_reconstructed"] is True
    assert (summary["A_baseline"]["timeout_ms"], summary["A_baseline"]["retries"]) == (60_000, 2)

    # D16 evidence per arm, and the residual named as what was measured: the decision-level
    # rationale (the missing action dialogue is counted separately, D16-R2).
    assert set(summary["d16_normalisation"]["per_arm"]) == {"B", "B+S2"}
    normalisation = summary["d16_normalisation"]
    # D16-R2 / audit B1: D16 changed no prompt; arm A is a pre-X2 baseline, so it is not
    # prompt-identical to B and the A->B delta is the combined X2+D16 effect.
    assert normalisation["prompt_changed_by_d16"] is False
    assert normalisation["prompt_changed_relative_to_arm_A"] is True
    assert "prompt_changed" not in normalisation
    assert "D16 did not touch the prompt" in normalisation["prompt_note"]
    assert "MAX_DECISION_TOKENS=700" in normalisation["prompt_note"]
    assert "combined X2+D16" in normalisation["prompt_note"]

    # D16-R2: the metrics block says which number means what, and which one is the X2 alias.
    definitions = normalisation["metric_definitions"]
    assert {
        "schema_repairs",
        "multi_attempt_turns",
        "repairs",
        "unclassified_multi_attempt_turns",
    } <= set(definitions)
    assert "NOT the T3 schema-repair count" in definitions["repairs"]
    assert "rejected attempt" in definitions["schema_repairs"]

    # D16-R2 / audit B1: the D16-only comparison is B_x2 -> B_d16, read from the arm blocks.
    incremental = normalisation["incremental_comparison"]
    baseline_block = incremental["baseline"]
    assert baseline_block["arm"] == "B_x2"
    assert baseline_block["source"].endswith(f"{X2_ARM_B_DIR}/summary.json")
    assert baseline_block["commit"] == "1" * 40
    # X2 has no `multi_attempt_turns`/`schema_repairs`; its `repairs` is read as both, and labelled.
    assert baseline_block["turns"] == 80
    assert baseline_block["multi_attempt_turns"] == 3
    assert baseline_block["multi_attempt_rate"] == 0.15
    assert baseline_block["schema_repairs"] == 3
    assert "X2" in baseline_block["metric_schema"]
    assert set(incremental["arms"]) == {"B_d16", "B_d16_with_s2", "B_x2_with_s2"}
    d16_arm = incremental["arms"]["B_d16"]
    assert d16_arm["turns"] == 1
    assert d16_arm["multi_attempt_turns"] == 0
    assert d16_arm["schema_repairs"] == 0
    assert d16_arm["unclassified_multi_attempt_turns"] == 0
    assert incremental["arms"]["B_x2_with_s2"]["multi_attempt_rate"] == 0.15
    assert "no improvement in this sample" in incremental["note"]
    assert "Single seed" in incremental["note"]

    assert summary["residual_missing_field"]["field"] == "rationale (decision level)"
    assert summary["residual_missing_field"]["dialogue_residual"]["count_in_B"] == 0
    assert "rationale" in summary["residual_missing_field"]["history"]

    # Deterministic: no timestamp is added, so a second assemble is byte-identical.
    before = (base / "ab-summary.json").read_bytes()
    _assemble(base)
    assert (base / "ab-summary.json").read_bytes() == before
