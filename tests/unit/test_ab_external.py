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
            "max_context_tokens": 1200,
            "ttft_deadline_ms": 30_000,
            "capture_rejections": True,
            "s2": {"enabled": s2},
            "dialogue": [],
        }
        (arm_dir / "summary.json").write_text(
            json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
        )


def test_assemble_preserves_output_after_the_loop_dedupe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """TD-003: listing each arm once must produce the same arm and A/B summaries as the old `a,b,a,b` loop."""
    shared_trace = tmp_path / "trace.jsonl"
    shared_trace.write_text(json.dumps(_trace_record("assemble")) + "\n", encoding="utf-8")
    missing = tmp_path / "missing.jsonl"
    monkeypatch.setattr(ab_external, "ARM_A_TRACE", str(shared_trace))
    monkeypatch.setattr(ab_external, "ARM_B_TRACE", str(missing))
    monkeypatch.setattr(ab_external, "ARM_B_S2_TRACE", str(missing))
    monkeypatch.setattr(ab_external, "POSTFIX_TRACE", str(missing))

    old_base = tmp_path / "old"
    new_base = tmp_path / "new"
    _write_arm_base(old_base, shared_trace)
    _write_arm_base(new_base, shared_trace)

    # The pre-cleanup sequence listed the same two directories twice.
    for name in ("ab-armB-final", "ab-armB-s2-final", ARM_B_DIR, ARM_B_S2_DIR):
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
