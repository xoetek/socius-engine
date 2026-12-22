"""A/B trace restamp and assembly: checksum-only rewrite, and the deduped arm loop preserves output."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness import ab_external
from benchmarks.harness.ab_external import (
    ARM_B_D20_DIR,
    ARM_B_D21_BASE_DIR,
    ARM_B_D21_DIR,
    ARM_B_DIR,
    ARM_B_S2_D20_DIR,
    ARM_B_S2_DIR,
    X2_ARM_B_DIR,
    X2_ARM_B_S2_DIR,
    _assemble,
    _load_matrix,
    _recompute_arm_metrics,
    _restamp_trace,
    _retry_transient,
    _summary_metrics,
    _summary_result,
    _UsageMeter,
    _validate_workers,
    arm_database,
    run_matrix,
)

from socius_engine.config import Settings
from socius_engine.domain import (
    AgentTurnReport,
    DispatchCommand,
    RejectedAttempt,
    SpeakTo,
    TickReport,
)
from socius_engine.inference import InferenceClientError, InferenceOutcome, RetryableError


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


def test_summary_metrics_merges_degraded_reasons_without_double_counting(
    tmp_path: Path,
) -> None:
    """D47-T5: summary ``errors`` includes turn-level degraded codes and takes max per code."""
    report = TickReport(
        session_id="summary-metrics",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(
            AgentTurnReport(
                agent_id="barris",
                action_type="WAIT",
                degraded=True,
                fallback_reason="E_STALE_SNAPSHOT",
                errors=("E_STALE_SNAPSHOT",),
                rejected_attempts=(),
            ),
            AgentTurnReport(
                agent_id="marta",
                action_type="WAIT",
                degraded=True,
                fallback_reason="E_CYPHER_LEAK",
                errors=("E_CYPHER_LEAK",),
                rejected_attempts=(
                    RejectedAttempt(
                        attempt=1,
                        error_code="E_CYPHER_LEAK",
                        error_detail="E_CYPHER_LEAK:E_CYPHER_LEAK",
                    ),
                ),
            ),
        ),
        trace_id="trace-summary-metrics",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )

    record = report.model_dump(mode="json")
    record["recorded_digest"] = TickReport.model_validate(record).deterministic_digest()
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    summary_path = tmp_path / "summary.json"
    summary_path.write_text(
        json.dumps({"trace": str(trace_path), "metrics": {"stale": True}}), encoding="utf-8"
    )

    for metrics in (
        _summary_metrics([report]),
        _recompute_arm_metrics(summary_path)["metrics"],
    ):
        # E_STALE_SNAPSHOT is not a rejected attempt; it reaches ``errors`` via degraded_reasons.
        assert metrics["errors"]["E_STALE_SNAPSHOT"] == 1
        # E_CYPHER_LEAK appears in both views (1 rejection + 1 degraded) and is counted once.
        assert metrics["errors"]["E_CYPHER_LEAK"] == 1
        assert list(metrics["errors"]) == sorted(metrics["errors"])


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
        "ARM_B_D20_TRACE",
        "ARM_B_S2_D20_TRACE",
        "ARM_B_D21_BASE_TRACE",
        "ARM_B_D21_TRACE",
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


# --- D20-T6: the D20 arm block ---------------------------------------------------------------

_D20_COMMAND_ID = UUID("00000000-0000-4000-8000-0000000000d1")
_D20_DECISION_ID = UUID("00000000-0000-4000-8000-0000000000d2")


def _d20_trace_record(session_id: str) -> dict[str, Any]:
    """One report with a recorded SPEAK_TO command, so the degeneracy block has an utterance."""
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
                action_type="SPEAK_TO",
                attempts=2,
                ttft_ms=10,
                context_tokens=100,
                hoisted_keys=1,
                hoisted_key_histogram={"action.rationale": 1},
                repetitions_blocked=1,
                rejected_attempts=(
                    RejectedAttempt(
                        attempt=1,
                        error_code="E_REPEATED_DIALOGUE",
                        error_detail="normalised repeat of an earlier utterance",
                    ),
                ),
            ),
        ),
        commands=(
            DispatchCommand(
                command_id=_D20_COMMAND_ID,
                tick_id=0,
                session_id=session_id,
                agent_id="kael",
                decision_id=_D20_DECISION_ID,
                action=SpeakTo(
                    type="SPEAK_TO",
                    rationale="asking about the ledger",
                    target_agent_id="barris",
                    dialogue="Barris, the tick turns; read the ledger with me.",
                ),
                commit_tx_id="tx-d20",
                graph_version=1,
                issued_at=datetime.now(UTC),
                idempotency_key="d" * 64,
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


def _write_x2_arm(base: Path, name: str, arm: str) -> None:
    """A recorded historical X2 summary: read-only for ``--assemble``, and stable across runs."""
    x2_dir = base / name
    x2_dir.mkdir(parents=True, exist_ok=True)
    (x2_dir / "summary.json").write_text(
        json.dumps(
            {
                "arm": arm,
                "commit": "1" * 40,
                "dirty": False,
                "command": f"x2 {name}",
                "ticks_requested": 1,
                "ticks_completed": 1,
                "reset_verified": True,
                "trace": f"benchmarks/results/external/{name}/trace.jsonl",
                "metrics": {"turns": 1, "repairs": 0, "repair_rate": 0.0},
            },
            indent=1,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def _write_d20_arm(base: Path, name: str, arm: str, trace_path: Path, commit: str) -> None:
    arm_dir = base / name
    arm_dir.mkdir(parents=True, exist_ok=True)
    (arm_dir / "summary.json").write_text(
        json.dumps(
            {
                "arm": arm,
                "commit": commit,
                "dirty": False,
                "command": f"run {name}",
                "ticks_requested": 1,
                "ticks_completed": 1,
                "reset_verified": True,
                "trace": str(trace_path),
                # Deliberately stale: ``_assemble`` must refresh it from the d20 trace.
                "metrics": {"stale": True},
                "model": "deepseek-flash",
                "model_resolved": {"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
                "timeout_ms": 60_000,
                "retries": 2,
                "max_context_tokens": 1200,
                "max_decision_tokens": 1600,
                "ttft_deadline_ms": 30_000,
                "capture_rejections": True,
                "s2": {"enabled": name == ARM_B_S2_D20_DIR},
                "dialogue": [],
            },
            indent=1,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def test_d20_arms_assemble_as_placeholders_when_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A11/D20-T6: a bare run must not target the d16 directory, and an unmeasured arm is a placeholder."""
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("d20-absent")) + "\n", encoding="utf-8")
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=tmp_path / "missing.jsonl")
    base = tmp_path / "base"
    _write_arm_base(base, shared_trace)

    summary = _assemble(base)

    for key in ("B_d20", "B_d20_with_s2"):
        assert summary[key]["available"] is False
        assert summary[key]["arm"] is None
        assert summary[key]["metrics"] == {}
    assert summary["config"]["arm_B_d20_commit"] is None
    assert summary["config"]["arm_B_d20_dirty"] is None
    # The d20 table is still assembled from the recorded D16 baseline, with zeroed D20 telemetry.
    d20 = summary["d20_repair"]
    assert d20["gate"] == "D20"
    assert d20["baseline"]["arm"] == "B_d16"
    assert d20["baseline"]["source"].endswith(f"{ARM_B_DIR}/summary.json")
    assert set(d20["arms"]) == {"B_d16", "B_d16_with_s2", "B_d20", "B_d20_with_s2"}
    assert d20["arms"]["B_d20"]["schema_repairs"] == 0
    assert d20["arms"]["B_d20"]["hoisted_keys"] == 0
    assert d20["arms"]["B_d20"]["degeneracy"] == {}
    assert d20["arms"]["B_d20"]["repair_outcomes"] == {}
    # The note is conditional and claims nothing beyond the measurement.
    assert "< 10 %" in d20["note"]
    assert "not a quality claim" in d20["metric_definitions"]["degeneracy"]
    assert "Single seed" in d20["note"]


def test_recorded_d20_arm_appears_with_telemetry_and_degeneracy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A10/A11/D20-T6: a measured d20 arm is refreshed from its trace and reported in `d20_repair`."""
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("d20")) + "\n", encoding="utf-8")
    d20_trace = tmp_path / "d20-trace.jsonl"
    d20_trace.write_text(json.dumps(_d20_trace_record("d20-arm")) + "\n", encoding="utf-8")
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=tmp_path / "missing.jsonl")
    base = tmp_path / "base"
    _write_arm_base(base, shared_trace)
    _write_x2_arm(base, X2_ARM_B_DIR, "B")
    _write_x2_arm(base, X2_ARM_B_S2_DIR, "B+S2")
    _write_d20_arm(base, ARM_B_D20_DIR, "B_d20", d20_trace, "2" * 40)

    summary = _assemble(base)

    # A11: the measured arm appears with its provenance, refreshed from the trace (not `stale`).
    block = summary["B_d20"]
    assert block["arm"] == "B_d20"
    assert block["commit"] == "2" * 40
    assert block["dirty"] is False
    assert block["trace"] == str(d20_trace)
    assert block["metrics"] != {"stale": True}
    assert block["metrics"]["hoisted_keys"] == 1
    assert summary["B_d20_with_s2"]["available"] is False

    # The gate's own comparison is keyed by the recorded commit and carries the D20 telemetry.
    d20 = summary["d20_repair"]
    assert summary["config"]["arm_B_d20_commit"] == "2" * 40
    assert summary["config"]["arm_B_d20_dirty"] is False
    assert d20["arms"]["B_d20"]["commit"] == "2" * 40
    assert d20["baseline"]["commit"] == "0" * 40
    measured = d20["arms"]["B_d20"]
    assert measured["hoisted_keys"] == 1
    assert measured["hoisted_key_histogram"] == {"action.rationale": 1}
    assert measured["repetitions_blocked"] == 1
    assert measured["E_EMPTY_RESPONSE"] == 0
    assert measured["truncated"] == 0
    assert measured["repair_outcomes"] == {
        "E_REPEATED_DIALOGUE": {"recovered": 1, "recovered_on_attempt_2": 1, "degraded": 0}
    }
    # A repeated dialogue is a repair class, so the strict count sees it (D20-T4: this can raise
    # the repair count, and the gate reports it rather than hiding it).
    assert measured["schema_repairs"] == 1
    degeneracy = measured["degeneracy"]
    assert degeneracy["utterances"] == 1
    assert degeneracy["distinct_utterances"] == 1
    assert degeneracy["verbatim_duplicates"] == 0
    assert degeneracy["engine_vocabulary"]["leakage_ratio"] > 0  # "tick" leaked into dialogue
    assert degeneracy["engine_vocabulary"]["matched"] == {"tick": 1}
    assert 0.0 <= degeneracy["mattr_50"] <= 1.0
    assert 0.0 <= degeneracy["distinct_opener_ratio"] <= 1.0
    assert set(degeneracy["six_gram_reuse"]) == {
        "positions",
        "reused_positions",
        "reused_ratio",
        "max_document_frequency",
        "top",
    }
    # The D16 arm is reported on the same terms and its D16 keys are untouched.
    assert d20["arms"]["B_d16"]["hoisted_keys"] == 0
    assert d20["arms"]["B_d16"]["degeneracy"]["utterances"] == 0
    assert {
        "schema_repairs",
        "multi_attempt_turns",
        "unclassified_multi_attempt_turns",
    } <= set(d20["arms"]["B_d16"])
    # The per-arm D16 evidence block also carries the D20 telemetry, next to its D16 keys.
    per_arm = summary["d16_normalisation"]["per_arm"]["B"]
    assert {
        "hoisted_keys",
        "hoisted_key_histogram",
        "repetitions_blocked",
        "E_EMPTY_RESPONSE",
        "truncated",
        "repair_outcomes",
        "degeneracy",
        "schema_repairs",
        "dropped_keys",
    } <= set(per_arm)

    # Deterministic: a second assemble is byte-identical (no timestamp, no set iteration order).
    before = (base / "ab-summary.json").read_bytes()
    _assemble(base)
    assert (base / "ab-summary.json").read_bytes() == before
    # The D20 arm summary is refreshed from its own trace, exactly like the D16 arms.
    assert (
        json.loads((base / ARM_B_D20_DIR / "summary.json").read_text("utf-8"))["metrics"][
            "hoisted_keys"
        ]
        == 1
    )


# --- D21-T3/T4: the prompt-contract pair -----------------------------------------------------


def _d21_trace_record(session_id: str) -> dict[str, Any]:
    """A D21 record whose hoist is the action-only `rationale` (the D20-T1 mechanism, A4).

    ``_d20_trace_record`` records ``action.rationale``; the D21 treatment question is the bare
    decision-level `rationale` key, so the histogram is written as ``{"rationale": 1}`` and the
    digest is re-stamped against the edited report.
    """
    record = _d20_trace_record(session_id)
    record["agents"][0]["hoisted_key_histogram"] = {"rationale": 1}
    record["recorded_digest"] = TickReport.model_validate(record).deterministic_digest()
    return record


def test_d21_arms_assemble_as_placeholders_when_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D21-T3/T4: a bare run targets the treatment directory, and an unmeasured arm is a placeholder."""
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("d21-absent")) + "\n", encoding="utf-8")
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=tmp_path / "missing.jsonl")
    base = tmp_path / "base"
    _write_arm_base(base, shared_trace)

    summary = _assemble(base)

    for key in ("B_d21_base", "B_d21"):
        assert summary[key]["available"] is False
        assert summary[key]["arm"] is None
        assert summary[key]["metrics"] == {}
    assert summary["config"]["arm_B_d21_commit"] is None
    assert summary["config"]["arm_B_d21_base_commit"] is None

    # The pair is still assembled, with zeros and empty blocks instead of an invented number.
    d21 = summary["d21_prompt_contract"]
    assert d21["gate"] == "D21"
    assert set(d21["arms"]) == {"B_d21_base", "B_d21"}
    treatment = d21["arms"]["B_d21"]
    assert treatment["hoisted_key_histogram"] == {}
    assert treatment["schema_repairs"] == 0
    assert treatment["errors"] == {}
    assert treatment["degeneracy"] == {}
    assert treatment["arm"] is None
    assert treatment["commit"] is None
    assert treatment["source"].endswith(f"{ARM_B_D21_DIR}/summary.json")
    baseline = d21["arms"]["B_d21_base"]
    assert baseline["source"].endswith(f"{ARM_B_D21_BASE_DIR}/summary.json")
    assert baseline["hoisted_key_histogram"] == {}
    # The report states the mechanism claim, never a quality claim.
    assert "mechanism claim" in d21["note"]
    assert "Single seed" in d21["note"]
    assert "hypothesis" in d21
    assert "A4" in d21["metric_definitions"]["hoisted_key_histogram.rationale"]


def test_recorded_d21_arm_is_reported_with_rationale_hoists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D21-T4: a measured treatment arm surfaces its own numbers, refreshed from its own trace."""
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("d21")) + "\n", encoding="utf-8")
    d21_trace = tmp_path / "d21-trace.jsonl"
    d21_trace.write_text(json.dumps(_d21_trace_record("d21-arm")) + "\n", encoding="utf-8")
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=tmp_path / "missing.jsonl")
    base = tmp_path / "base"
    _write_arm_base(base, shared_trace)
    # The historical X2 arms are present (read-only) so the second assemble reads the same inputs
    # as the first: an absent arm assembles as a placeholder on run one only.
    _write_x2_arm(base, X2_ARM_B_DIR, "B")
    _write_x2_arm(base, X2_ARM_B_S2_DIR, "B+S2")
    _write_d20_arm(base, ARM_B_D21_DIR, "B_d21", d21_trace, "3" * 40)

    summary = _assemble(base)

    # The measured arm appears as a real block (refreshed from the trace, not the stale metrics).
    block = summary["B_d21"]
    assert block["arm"] == "B_d21"
    assert block["commit"] == "3" * 40
    assert block["dirty"] is False
    assert block["metrics"] != {"stale": True}
    assert summary["B_d21_base"]["available"] is False
    assert summary["config"]["arm_B_d21_commit"] == "3" * 40
    assert summary["config"]["arm_B_d21_dirty"] is False

    measured = summary["d21_prompt_contract"]["arms"]["B_d21"]
    assert measured["arm"] == "B_d21"
    assert measured["commit"] == "3" * 40
    assert measured["dirty"] is False
    assert measured["command"] == f"run {ARM_B_D21_DIR}"
    assert measured["trace"] == str(d21_trace)
    assert measured["source"].endswith(f"{ARM_B_D21_DIR}/summary.json")
    assert measured["model"] == "deepseek-flash"
    assert measured["model_resolved"] == {
        "id": "deepseek-v4.1-flash",
        "name": "DeepSeek-V4.1-Flash",
    }
    assert measured["reset_verified"] is True
    assert measured["ticks_completed"] == 1
    # The numbers come from the arm's own trace, never from a hardcoded default.
    assert measured["hoisted_keys"] == 1
    assert measured["hoisted_key_histogram"] == {"rationale": 1}
    assert measured["schema_repairs"] == 1
    assert measured["multi_attempt_turns"] == 1
    assert measured["attempts"] == 2
    assert measured["errors"] == {"E_REPEATED_DIALOGUE": 1}
    assert measured["actions"] == {"SPEAK_TO": 1}
    assert measured["degeneracy"]["utterances"] == 1
    assert measured["repair_outcomes"] == {
        "E_REPEATED_DIALOGUE": {"recovered": 1, "recovered_on_attempt_2": 1, "degraded": 0}
    }
    # The unmeasured baseline stays a placeholder row inside the same table.
    assert summary["d21_prompt_contract"]["arms"]["B_d21_base"]["commit"] is None

    # Deterministic: a second assemble is byte-identical (no timestamp added).
    before = (base / "ab-summary.json").read_bytes()
    _assemble(base)
    assert (base / "ab-summary.json").read_bytes() == before


# --- D70 V4/V5: matrix workers, backoff, usage meter and summary fields -----------------------


def _base_args(**overrides: Any) -> argparse.Namespace:
    values: dict[str, Any] = {
        "arm": "B",
        "out": "unused",
        "ticks": 2,
        "seed": 42,
        "s2": False,
        "context_tokens": 1200,
        "capture_rejections": False,
        "capture_prompts": False,
        "pause": 0.0,
        "ttft_deadline_ms": 30_000,
        "force": True,
        "database": None,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


class _FakeInference:
    """Minimal async inference client for the V5 meter tests (no provider, no network)."""

    def __init__(self, outcomes: list[Any]) -> None:
        self.outcomes = list(outcomes)
        self.closed = False
        self.marker = "real-client"

    async def generate(self, *args: Any, **kwargs: Any) -> Any:
        item = self.outcomes.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    async def probe(self) -> Any:
        return SimpleNamespace(model="deepseek-flash")

    async def warmup(self, *args: Any, **kwargs: Any) -> None:
        return None

    async def resolve_model_id(self) -> dict[str, str] | None:
        return {"id": "alias", "name": "Resolved-Model"}

    async def close(self) -> None:
        self.closed = True


def test_arm_database_passthrough_sanitization_and_uniqueness() -> None:
    assert arm_database("neo4j", "B", matrix=False) == "neo4j"
    assert arm_database("graphdb", "B+S2", matrix=False) == "graphdb"
    assert arm_database("neo4j", "B", matrix=True) == "neo4j__b"
    assert arm_database("neo4j", "B+S2", matrix=True) == "neo4j__b_s2"
    assert arm_database("neo4j", "Arm 1/foo.bar", matrix=True) == "neo4j__arm_1_foo_bar"
    assert arm_database("neo4j", "B", matrix=True) != arm_database("neo4j", "B+S2", matrix=True)


def test_workers_and_matrix_specs_are_validated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _validate_workers(1) == 1
    assert _validate_workers(4) == 4
    for workers in (0, 5, -1):
        with pytest.raises(ValueError, match="--workers"):
            _validate_workers(workers)

    # Values outside 1..4 exit non-zero from the CLI with a clear error.
    monkeypatch.setattr(sys, "argv", ["ab_external.py", "--workers", "5"])
    with pytest.raises(SystemExit) as exc:
        ab_external.main()
    assert exc.value.code != 0

    matrix_path = tmp_path / "matrix.json"
    matrix_path.write_text(json.dumps([{"arm": "A", "out": "arms/a"}]), encoding="utf-8")
    assert _load_matrix(matrix_path) == [{"arm": "A", "out": "arms/a"}]

    matrix_path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="non-empty"):
        _load_matrix(matrix_path)
    matrix_path.write_text(json.dumps([{"arm": "A"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="out"):
        _load_matrix(matrix_path)
    matrix_path.write_text(
        json.dumps([{"arm": "A", "out": "a"}, {"arm": "A", "out": "b"}]), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="duplicate arm"):
        _load_matrix(matrix_path)


async def test_retry_transient_backoff_retries_429_with_exponential_delays() -> None:
    calls = 0
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    async def fn() -> str:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise RetryableError("retryable HTTP 429")
        return "ok"

    assert await _retry_transient(fn, attempts=3, base_delay_s=0.5, sleep=sleep) == "ok"
    assert calls == 3
    assert delays == [0.5, 1.0]


async def test_retry_transient_retries_5xx_cause_and_exhausts_with_capped_delay() -> None:
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    calls = 0

    async def flaky() -> int:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise InferenceClientError(
                "inference failed after 2 attempts",
                attempts=2,
                cause=RetryableError("retryable HTTP 503"),
            )
        return 7

    assert await _retry_transient(flaky, attempts=3, base_delay_s=0.5, sleep=sleep) == 7
    assert calls == 2
    assert delays == [0.5]

    delays.clear()

    async def always_fails() -> None:
        raise RetryableError("retryable HTTP 500")

    with pytest.raises(RetryableError):
        await _retry_transient(
            always_fails, attempts=4, base_delay_s=0.5, max_delay_s=0.75, sleep=sleep
        )
    assert delays == [0.5, 0.75, 0.75]


def test_is_transient_error_reads_message_and_status_attributes() -> None:
    status_error = RuntimeError("upstream failed")
    status_error.status_code = 429  # type: ignore[attr-defined]
    assert ab_external._is_transient_error(status_error) is True
    assert ab_external._is_transient_error(RetryableError("retryable HTTP 429")) is True
    assert (
        ab_external._is_transient_error(
            InferenceClientError("failed", attempts=3, cause=RetryableError("retryable HTTP 502"))
        )
        is True
    )
    assert ab_external._is_transient_error(ValueError("HTTP 400")) is False


async def test_retry_transient_reraises_non_retryable_immediately_without_sleeping() -> None:
    calls = 0
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    async def fn() -> None:
        nonlocal calls
        calls += 1
        raise ValueError("bad request")

    with pytest.raises(ValueError, match="bad request"):
        await _retry_transient(fn, attempts=3, base_delay_s=0.5, sleep=sleep)
    assert calls == 1
    assert delays == []


async def test_matrix_retry_recovers_from_real_run_mid_run_429(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D70 V4 B3: a mid-run 429 in the real ``_run`` path is cleaned and retried."""
    settings = Settings(
        neo4j_database="neo4j",
        neo4j_uri="bolt://mock.invalid:7687",
        neo4j_user="neo4j",
        neo4j_password="pw",
        llm_base_url="https://mock.invalid/v1",
        llm_system2_base_url="https://mock.invalid/v1",
        capture_rejections=False,
    )
    monkeypatch.setattr(ab_external, "get_settings", lambda: settings)

    models: list[Any] = []

    class _FakeModel:
        def __init__(self, role: str) -> None:
            self.role = role
            self.closed = False
            models.append(self)

        async def probe(self) -> Any:
            return SimpleNamespace(
                model="mock-model",
                supports_json_schema=True,
                supports_json_object=True,
                supports_grammar=False,
            )

        async def resolve_model_id(self) -> dict[str, str]:
            return {"id": "mock-alias", "name": "mock-model"}

        async def close(self) -> None:
            self.closed = True

    monkeypatch.setattr(
        ab_external,
        "build_inference",
        lambda run_settings, *, role: _FakeModel(role),
    )

    drivers: list[Any] = []
    reset_calls: list[str] = []

    class _FakeDriver:
        def __init__(self) -> None:
            self.closed = False
            drivers.append(self)

        async def close(self) -> None:
            self.closed = True

    monkeypatch.setattr(ab_external, "create_async_driver", lambda *args, **kwargs: _FakeDriver())

    async def fake_reset_world(driver: Any, *, database: str = "neo4j") -> None:
        reset_calls.append(database)

    monkeypatch.setattr(ab_external, "reset_world", fake_reset_world)

    class _FakeMigrations:
        def __init__(self, driver: Any, *, database: str = "neo4j") -> None:
            self.driver = driver
            self.database = database

        async def apply(self) -> list[dict[str, object]]:
            return []

    monkeypatch.setattr(ab_external, "MigrationRunner", _FakeMigrations)

    async def fake_load_fixture(driver: Any, fixture: Any, *, database: str = "neo4j") -> None:
        return None

    monkeypatch.setattr(ab_external, "load_fixture", fake_load_fixture)

    class _FakeRepo:
        def __init__(self, driver: Any, *, database: str = "neo4j") -> None:
            self.driver = driver
            self.database = database

        async def world_state(self) -> dict[str, int]:
            return {"tick": 0, "graph_version": 0}

        async def recent_events(self, agent: str, ticks: int, **kwargs: Any) -> list[Any]:
            return []

    monkeypatch.setattr(ab_external, "GraphRepository", _FakeRepo)

    class _StubTurnRunner:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

    monkeypatch.setattr(ab_external, "TurnRunner", _StubTurnRunner)

    engine_attempts: list[int] = []
    engine_planner: list[Any] = []

    def tick_report(tick_id: int) -> TickReport:
        now = datetime.now(UTC)
        return TickReport(
            session_id="ab:B",
            tick_id=tick_id,
            status="COMMIT",
            rng_seed=42,
            graph_version_before=tick_id,
            graph_version_after=tick_id + 1,
            agents=(AgentTurnReport(agent_id="kael", action_type="WAIT"),),
            trace_id=f"trace-{tick_id}",
            started_at=now,
            finished_at=now,
        )

    class _FakeTickEngine:
        def __init__(self, **kwargs: Any) -> None:
            self.trace = kwargs["trace"]
            engine_planner.append(kwargs.get("enable_planner"))
            self.attempt = len(engine_attempts) + 1
            engine_attempts.append(self.attempt)

        async def run_tick(self, tick_id: int) -> TickReport:
            self.trace.write({"attempt": self.attempt, "tick": tick_id})
            if self.attempt == 1 and tick_id == 1:
                raise RetryableError("retryable HTTP 429")
            return tick_report(tick_id)

    monkeypatch.setattr(ab_external, "TickEngine", _FakeTickEngine)

    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    arm_dir = tmp_path / "arms" / "b"
    summary = await run_matrix(
        [{"arm": "B", "out": str(arm_dir), "ticks": 2, "planner": False}],
        _base_args(force=False, ticks=2, pause=0.0),
        workers=1,
        base_database="neo4j",
        matrix_out=tmp_path,
        retry_attempts=3,
        retry_base_delay_s=0.25,
        max_delay_s=8.0,
        sleep=sleep,
    )

    assert engine_attempts == [1, 2]
    assert engine_planner == [False, False]
    assert delays == [0.25]
    assert reset_calls == ["neo4j__b", "neo4j__b"]
    assert summary["completed"] == 1
    assert summary["failed"] == 0
    record = summary["arms"][0]
    assert record["arm"] == "B"
    assert record["status"] == "completed"
    assert record["reason"] is None
    assert record["incomplete"] is False
    assert record["incomplete_reason"] is None
    assert record["summary"] == "arms/b/summary.json"
    assert record["database"] == "neo4j__b"

    trace_path = arm_dir / "trace.jsonl"
    assert trace_path.exists()
    trace_records = [
        json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()
    ]
    assert trace_records == [{"attempt": 2, "tick": 0}, {"attempt": 2, "tick": 1}]

    written = json.loads((arm_dir / "summary.json").read_text(encoding="utf-8"))
    assert written["arm"] == "B"
    assert written["database"] == "neo4j__b"
    assert written["ticks_requested"] == 2
    assert written["ticks_completed"] == 2
    assert written["incomplete"] is False
    assert written["incomplete_reason"] is None
    assert written["reset_verified"] is True
    assert written["model"] == "mock-model"
    assert written["model_resolved"] == {"id": "mock-alias", "name": "mock-model"}
    assert written["trace"] == str(trace_path)
    assert len(models) == 2
    assert all(model.closed for model in models)
    assert len(drivers) == 2
    assert all(driver.closed for driver in drivers)


async def test_matrix_transient_retry_cleans_partial_outputs_and_keeps_preexisting(
    tmp_path: Path,
) -> None:
    clean_dir = tmp_path / "arms" / "clean"
    keep_dir = tmp_path / "arms" / "keep"
    keep_dir.mkdir(parents=True)
    preexisting_prompts = keep_dir / "prompts.jsonl"
    preexisting_prompts.write_text("pre-existing\n", encoding="utf-8")
    attempts: dict[str, int] = {}
    second_attempt_seen: dict[str, dict[str, bool]] = {}
    delays: list[float] = []

    async def run_one(namespace: argparse.Namespace, database: str) -> int:
        arm = str(namespace.arm)
        attempts[arm] = attempts.get(arm, 0) + 1
        out = Path(namespace.out)
        out.mkdir(parents=True, exist_ok=True)
        if attempts[arm] == 1:
            (out / "trace.jsonl").write_text("partial trace\n", encoding="utf-8")
            (out / "summary.json").write_text("{}", encoding="utf-8")
            if arm == "clean":
                (out / "prompts.jsonl").write_text("partial prompts\n", encoding="utf-8")
            raise RetryableError("retryable HTTP 503")
        second_attempt_seen[arm] = {
            "trace": (out / "trace.jsonl").exists(),
            "summary": (out / "summary.json").exists(),
            "prompts": (out / "prompts.jsonl").exists(),
        }
        (out / "trace.jsonl").write_text("final trace\n", encoding="utf-8")
        (out / "summary.json").write_text(
            json.dumps({"ticks_requested": 2, "ticks_completed": 2}), encoding="utf-8"
        )
        return 0

    async def sleep(delay: float) -> None:
        delays.append(delay)

    summary = await run_matrix(
        [
            {"arm": "clean", "out": str(clean_dir), "ticks": 2},
            {"arm": "keep", "out": str(keep_dir), "ticks": 2},
        ],
        _base_args(ticks=2),
        workers=1,
        run_one=run_one,
        base_database="neo4j",
        matrix_out=tmp_path,
        retry_attempts=2,
        retry_base_delay_s=0.25,
        sleep=sleep,
    )

    assert attempts == {"clean": 2, "keep": 2}
    assert delays == [0.25, 0.25]
    assert second_attempt_seen["clean"] == {
        "trace": False,
        "summary": False,
        "prompts": False,
    }
    assert second_attempt_seen["keep"] == {
        "trace": False,
        "summary": False,
        "prompts": True,
    }
    assert (clean_dir / "trace.jsonl").read_text(encoding="utf-8") == "final trace\n"
    assert preexisting_prompts.read_text(encoding="utf-8") == "pre-existing\n"
    by_arm = {arm["arm"]: arm for arm in summary["arms"]}
    assert by_arm["clean"]["status"] == "completed"
    assert by_arm["keep"]["status"] == "completed"
    assert summary["failed"] == 0


async def test_matrix_non_retryable_failure_does_not_retry_or_clean(tmp_path: Path) -> None:
    arm_dir = tmp_path / "arms" / "bad"
    attempts = 0
    delays: list[float] = []

    async def run_one(namespace: argparse.Namespace, database: str) -> int:
        nonlocal attempts
        attempts += 1
        out = Path(namespace.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "trace.jsonl").write_text("partial\n", encoding="utf-8")
        raise ValueError("bad request")

    async def sleep(delay: float) -> None:
        delays.append(delay)

    summary = await run_matrix(
        [{"arm": "bad", "out": str(arm_dir), "ticks": 2}],
        _base_args(ticks=2),
        run_one=run_one,
        base_database="neo4j",
        matrix_out=tmp_path,
        retry_attempts=3,
        retry_base_delay_s=0.25,
        sleep=sleep,
    )

    assert attempts == 1
    assert delays == []
    assert (arm_dir / "trace.jsonl").read_text(encoding="utf-8") == "partial\n"
    record = summary["arms"][0]
    assert record["status"] == "failed"
    assert record["incomplete"] is True
    assert record["summary"] is None
    assert record["reason"] == "ValueError: bad request"


async def test_matrix_real_run_refuses_preexisting_trace_without_cleaning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(
        neo4j_database="neo4j",
        neo4j_uri="bolt://mock.invalid:7687",
        neo4j_user="neo4j",
        neo4j_password="pw",
        llm_base_url="https://mock.invalid/v1",
        llm_system2_base_url="https://mock.invalid/v1",
    )
    monkeypatch.setattr(ab_external, "get_settings", lambda: settings)

    def fail_build_inference(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("_run must refuse before touching the inference provider")

    monkeypatch.setattr(ab_external, "build_inference", fail_build_inference)
    arm_dir = tmp_path / "arms" / "b"
    arm_dir.mkdir(parents=True)
    trace_path = arm_dir / "trace.jsonl"
    trace_path.write_text('{"existing": true}\n', encoding="utf-8")
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    summary = await run_matrix(
        [{"arm": "B", "out": str(arm_dir), "ticks": 2}],
        _base_args(force=False, ticks=2),
        workers=1,
        base_database="neo4j",
        matrix_out=tmp_path,
        retry_attempts=3,
        retry_base_delay_s=0.25,
        sleep=sleep,
    )

    assert delays == []
    assert summary["completed"] == 0
    assert summary["failed"] == 1
    record = summary["arms"][0]
    assert record["status"] == "failed"
    assert record["incomplete"] is True
    assert record["summary"] is None
    assert record["reason"].startswith("SystemExit: refusing to reuse run directory:")
    assert str(trace_path) in record["reason"]
    assert trace_path.read_text(encoding="utf-8") == '{"existing": true}\n'
    assert not (arm_dir / "summary.json").exists()


async def test_matrix_serial_and_parallel_assemble_identical_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D70 V4: completion order cannot change matrix-summary.json or the assembled matrix block."""
    specs = [
        {"arm": "Slow_arm", "out": "arms/slow", "ticks": 2},
        {"arm": "Fast-arm", "out": "arms/fast", "ticks": 2},
    ]
    completion_serial: list[str] = []
    completion_parallel: list[str] = []

    def make_runner(log: list[str]) -> Any:
        async def run_one(namespace: argparse.Namespace, database: str) -> int:
            await asyncio.sleep(0.05 if namespace.arm == "Slow_arm" else 0.0)
            out = Path(namespace.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / "summary.json").write_text(
                json.dumps(
                    {
                        "arm": namespace.arm,
                        "database": database,
                        "ticks_requested": namespace.ticks,
                        "ticks_completed": namespace.ticks,
                        "incomplete": False,
                        "incomplete_reason": None,
                    }
                ),
                encoding="utf-8",
            )
            log.append(namespace.arm)
            return 0

        return run_one

    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("matrix")) + "\n", encoding="utf-8")
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=tmp_path / "missing.jsonl")
    base_serial = tmp_path / "serial"
    base_parallel = tmp_path / "parallel"
    _write_arm_base(base_serial, shared_trace)
    _write_arm_base(base_parallel, shared_trace)

    monkeypatch.chdir(base_serial)
    serial_summary = await run_matrix(
        specs,
        _base_args(),
        workers=1,
        run_one=make_runner(completion_serial),
        base_database="neo4j",
        matrix_out=Path("."),
    )
    monkeypatch.chdir(base_parallel)
    parallel_summary = await run_matrix(
        specs,
        _base_args(),
        workers=2,
        run_one=make_runner(completion_parallel),
        base_database="neo4j",
        matrix_out=Path("."),
    )
    monkeypatch.chdir(tmp_path)

    assert completion_serial == ["Slow_arm", "Fast-arm"]
    assert completion_parallel == ["Fast-arm", "Slow_arm"]
    assert serial_summary["workers"] == 1
    assert parallel_summary["workers"] == 2
    for summary in (serial_summary, parallel_summary):
        assert [arm["arm"] for arm in summary["arms"]] == ["Fast-arm", "Slow_arm"]
        assert {arm["status"] for arm in summary["arms"]} == {"completed"}
        assert {arm["database"] for arm in summary["arms"]} == {
            "neo4j__fast_arm",
            "neo4j__slow_arm",
        }
        by_arm = {arm["arm"]: arm for arm in summary["arms"]}
        assert by_arm["Fast-arm"]["summary"] == "arms/fast/summary.json"
        assert by_arm["Slow_arm"]["summary"] == "arms/slow/summary.json"

    serial_assembled = _assemble(base_serial)
    parallel_assembled = _assemble(base_parallel)
    assert serial_assembled["matrix"] == parallel_assembled["matrix"]
    assert [arm["arm"] for arm in serial_assembled["matrix"]["arms"]] == [
        "Fast-arm",
        "Slow_arm",
    ]
    assert (base_serial / "ab-summary.json").read_bytes() == (
        base_parallel / "ab-summary.json"
    ).read_bytes()


async def test_matrix_records_incomplete_and_failed_arms_never_dropped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("matrix-fail")) + "\n", encoding="utf-8")
    _patch_traces(monkeypatch, arm_a=shared_trace, missing=tmp_path / "missing.jsonl")
    base = tmp_path / "base"
    _write_arm_base(base, shared_trace)
    specs = [
        {"arm": "Z_bad", "out": str(base / "arms" / "z_bad"), "ticks": 5},
        {"arm": "M_partial", "out": str(base / "arms" / "m_partial"), "ticks": 80},
        {"arm": "A_full", "out": str(base / "arms" / "a_full"), "ticks": 5},
    ]

    async def sleep(delay: float) -> None:
        return None

    async def run_one(namespace: argparse.Namespace, database: str) -> int:
        if namespace.arm == "Z_bad":
            raise RuntimeError("provider exploded with Bearer supersecrettoken12345 " + "x" * 500)
        out = Path(namespace.out)
        out.mkdir(parents=True, exist_ok=True)
        if namespace.arm == "M_partial":
            payload: dict[str, Any] = {"ticks_requested": 80, "ticks_completed": 12}
        else:
            payload = {"ticks_requested": 5, "ticks_completed": 5}
        (out / "summary.json").write_text(json.dumps(payload), encoding="utf-8")
        return 0

    summary = await run_matrix(
        specs,
        _base_args(),
        workers=2,
        run_one=run_one,
        base_database="neo4j",
        matrix_out=base,
        retry_attempts=1,
        sleep=sleep,
    )

    assert summary["workers"] == 2
    assert summary["completed"] == 2
    assert summary["failed"] == 1
    assert [arm["arm"] for arm in summary["arms"]] == ["A_full", "M_partial", "Z_bad"]
    by_arm = {arm["arm"]: arm for arm in summary["arms"]}
    assert by_arm["A_full"]["status"] == "completed"
    assert by_arm["A_full"]["incomplete"] is False
    assert by_arm["A_full"]["incomplete_reason"] is None
    assert by_arm["A_full"]["reason"] is None
    assert by_arm["A_full"]["summary"] == "arms/a_full/summary.json"
    assert by_arm["M_partial"]["status"] == "completed"
    assert by_arm["M_partial"]["incomplete"] is True
    assert by_arm["M_partial"]["incomplete_reason"] == ("ticks_completed 12 < ticks_requested 80")
    assert by_arm["M_partial"]["summary"] == "arms/m_partial/summary.json"
    bad = by_arm["Z_bad"]
    assert bad["status"] == "failed"
    assert bad["summary"] is None
    assert bad["reason"].startswith("RuntimeError: provider exploded")
    assert "supersecrettoken" not in bad["reason"]
    assert len(bad["reason"]) <= ab_external._MAX_REASON_CHARS
    assert bad["database"] == "neo4j__z_bad"

    written = json.loads((base / "matrix-summary.json").read_text(encoding="utf-8"))
    assert written == summary
    assert (base / "matrix-summary.json").read_bytes() == json.dumps(
        summary, indent=1, ensure_ascii=False
    ).encode("utf-8")

    assembled = _assemble(base)
    matrix = assembled["matrix"]
    assert matrix["completed"] == 2
    assert matrix["failed"] == 1
    assert [arm["arm"] for arm in matrix["arms"]] == ["A_full", "M_partial", "Z_bad"]
    matrix_by_arm = {arm["arm"]: arm for arm in matrix["arms"]}
    assert matrix_by_arm["Z_bad"]["status"] == "failed"
    assert matrix_by_arm["Z_bad"]["reason"].startswith("RuntimeError: provider exploded")
    assert matrix_by_arm["M_partial"]["incomplete"] is True
    assert matrix_by_arm["M_partial"]["incomplete_reason"] == (
        "ticks_completed 12 < ticks_requested 80"
    )


async def test_run_matrix_bounds_concurrency_to_workers(tmp_path: Path) -> None:
    active = 0
    max_active = 0

    async def run_one(namespace: argparse.Namespace, database: str) -> int:
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.02)
        active -= 1
        return 0

    specs = [
        {"arm": "arm-a", "out": str(tmp_path / "a")},
        {"arm": "arm-b", "out": str(tmp_path / "b")},
        {"arm": "arm-c", "out": str(tmp_path / "c")},
        {"arm": "arm-d", "out": str(tmp_path / "d")},
    ]
    summary = await run_matrix(
        specs,
        _base_args(),
        workers=2,
        run_one=run_one,
        base_database="neo4j",
        matrix_out=tmp_path,
    )
    assert max_active == 2
    assert summary["completed"] == 4
    assert [arm["arm"] for arm in summary["arms"]] == [
        "arm-a",
        "arm-b",
        "arm-c",
        "arm-d",
    ]


def _summary_turn(agent_id: str, **overrides: Any) -> AgentTurnReport:
    if "conflict_retry" in AgentTurnReport.model_fields:
        return AgentTurnReport(agent_id=agent_id, **overrides)
    retry = overrides.pop("conflict_retry", None)
    turn = AgentTurnReport(agent_id=agent_id, **overrides)
    if retry is not None:
        turn = turn.model_copy(update={"conflict_retry": retry})
    return turn


def _summary_report(agents: tuple[AgentTurnReport, ...]) -> TickReport:
    return TickReport(
        session_id="summary-v5",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=agents,
        trace_id="trace-summary-v5",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


async def test_usage_meter_counts_calls_attempts_and_reported_tokens() -> None:
    outcomes = [
        InferenceOutcome(content="a", attempts=2),
        InferenceOutcome(
            content="b", attempts=1, prompt_tokens=10, completion_tokens=5, total_tokens=15
        ),
    ]
    meter = _UsageMeter(_FakeInference(outcomes))
    first = await meter.generate([])
    assert first.content == "a"
    mid = meter.snapshot()
    assert (mid["calls"], mid["attempts"]) == (1, 2)
    assert mid["prompt_tokens"] is None
    assert mid["completion_tokens"] is None
    assert mid["total_tokens"] is None
    assert mid["tokens_reported"] is False

    await meter.generate([])
    assert meter.snapshot() == {
        "calls": 2,
        "attempts": 3,
        "prompt_tokens": 10,
        "completion_tokens": 5,
        "total_tokens": 15,
        "tokens_reported": True,
    }

    partial = _UsageMeter(
        _FakeInference([InferenceOutcome(content="c", attempts=1, completion_tokens=7)])
    )
    await partial.generate([])
    snapshot = partial.snapshot()
    assert snapshot["completion_tokens"] == 7
    assert snapshot["prompt_tokens"] is None
    assert snapshot["total_tokens"] is None
    assert snapshot["tokens_reported"] is True


async def test_usage_meter_counts_exception_attempts() -> None:
    outcomes: list[Any] = [
        InferenceClientError(
            "inference failed after 4 attempts",
            attempts=4,
            cause=RetryableError("retryable HTTP 429"),
        ),
        RuntimeError("no attempts attribute"),
    ]
    meter = _UsageMeter(_FakeInference(outcomes))
    with pytest.raises(InferenceClientError):
        await meter.generate([])
    with pytest.raises(RuntimeError):
        await meter.generate([])
    snapshot = meter.snapshot()
    assert snapshot["calls"] == 2
    assert snapshot["attempts"] == 5
    assert snapshot["tokens_reported"] is False
    assert snapshot["prompt_tokens"] is None
    assert snapshot["completion_tokens"] is None
    assert snapshot["total_tokens"] is None


async def test_usage_meter_forwards_client_attributes() -> None:
    inner = _FakeInference([])
    meter = _UsageMeter(inner)
    assert meter.marker == "real-client"
    assert (await meter.probe()).model == "deepseek-flash"
    assert await meter.resolve_model_id() == {"id": "alias", "name": "Resolved-Model"}
    await meter.warmup()
    await meter.close()
    assert inner.closed is True


async def test_summary_result_keeps_serial_keys_and_adds_v5_fields() -> None:
    meter = _UsageMeter(
        _FakeInference(
            [
                InferenceOutcome(
                    content="ok",
                    attempts=2,
                    prompt_tokens=10,
                    completion_tokens=4,
                    total_tokens=14,
                )
            ]
        )
    )
    await meter.generate([])
    degraded_turn = _summary_turn(
        "barris",
        action_type="WAIT",
        degraded=True,
        fallback_reason="E_STALE_SNAPSHOT",
        errors=("E_STALE_SNAPSHOT",),
        conflict_retry=1,
    )
    reports = [_summary_report((degraded_turn,))]
    metrics = _summary_metrics(reports)
    settings = SimpleNamespace(
        llm_base_url="https://api.deepseek.com/v1",
        llm_system2_base_url="https://api.deepseek.com/v1",
        llm_max_retries=2,
        llm_timeout_ms=60_000,
    )
    caps = SimpleNamespace(
        model="deepseek-flash",
        supports_json_schema=True,
        supports_json_object=False,
        supports_grammar=False,
    )
    summary = _summary_result(
        args=_base_args(ticks=1),
        settings=settings,
        caps=caps,
        s2_caps=None,
        model_resolved={"id": "alias", "name": "Resolved-Model"},
        s2_resolved=None,
        s2_committed=[],
        synthesizer=None,
        reports=reports,
        dialogue=[],
        capture=False,
        capture_prompts=False,
        excerpt_chars=0,
        reset_verified=True,
        wall=12.345,
        database="neo4j",
        trace_path=Path("trace.jsonl"),
        metrics=metrics,
        meters=[meter],
        commit="a" * 40,
        dirty=False,
        command="uv run python benchmarks/harness/ab_external.py --arm B",
        timestamp="2026-01-01T00:00:00+00:00",
    )

    previous_keys = {
        "arm",
        "commit",
        "dirty",
        "command",
        "timestamp",
        "ticks_requested",
        "ticks_completed",
        "seed",
        "agents",
        "scenario",
        "provider",
        "endpoint",
        "model",
        "model_resolved",
        "capabilities",
        "s2",
        "capture_rejections",
        "capture_prompts",
        "prompt_sidecar",
        "rejection_excerpt_chars",
        "max_context_tokens",
        "max_decision_tokens",
        "retries",
        "ttft_deadline_ms",
        "timeout_ms",
        "reset_verified",
        "wall_s",
        "pause_s",
        "metrics",
        "dialogue",
        "trace",
    }
    new_keys = {
        "database",
        "usage",
        "incomplete",
        "incomplete_reason",
        "degraded",
        "turns",
        "degraded_rate",
        "degraded_reasons",
        "conflict_retry",
    }
    assert previous_keys <= set(summary)
    assert new_keys <= set(summary)
    assert summary["database"] == "neo4j"
    assert summary["provider"] == "deepseek"
    assert summary["ticks_completed"] == 1
    assert summary["incomplete"] is False
    assert summary["incomplete_reason"] is None
    assert summary["degraded"] == 1
    assert summary["turns"] == 1
    assert summary["degraded_rate"] == 1.0
    assert summary["degraded_reasons"] == {"E_STALE_SNAPSHOT": 1}
    assert summary["conflict_retry"] == 1
    assert summary["usage"] == {
        "calls": 1,
        "attempts": 2,
        "prompt_tokens": 10,
        "completion_tokens": 4,
        "total_tokens": 14,
        "tokens_reported": True,
        "wall_s": 12.35,
    }
    assert summary["wall_s"] == 12.35
    # ``_arm_block`` keeps reading the pre-D70 subset from the same summary.
    arm_block = ab_external._arm_block(summary, fallback_trace="trace.jsonl")
    assert arm_block["arm"] == "B"
    assert arm_block["metrics"] == metrics

    incomplete = _summary_result(
        args=_base_args(ticks=3),
        settings=settings,
        caps=caps,
        s2_caps=None,
        model_resolved=None,
        s2_resolved=None,
        s2_committed=[],
        synthesizer=None,
        reports=reports,
        dialogue=[],
        capture=False,
        capture_prompts=False,
        excerpt_chars=0,
        reset_verified=True,
        wall=1.0,
        database="neo4j__b",
        trace_path=Path("trace.jsonl"),
        metrics=metrics,
        meters=[],
        commit="a" * 40,
        dirty=False,
        command="cmd",
        timestamp="2026-01-01T00:00:00+00:00",
    )
    assert incomplete["incomplete"] is True
    assert incomplete["incomplete_reason"] == "ticks_completed 1 < ticks_requested 3"
    assert incomplete["database"] == "neo4j__b"
    assert incomplete["usage"] == {
        "calls": 0,
        "attempts": 0,
        "prompt_tokens": None,
        "completion_tokens": None,
        "total_tokens": None,
        "tokens_reported": False,
        "wall_s": 1.0,
    }
