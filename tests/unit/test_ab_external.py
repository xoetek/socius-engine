"""The A/B checksum restamp (X2-T2b remediation) must rewrite ``recorded_digest`` and nothing else."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from bench.ab_external import _restamp_trace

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

    # A second pass is a no-op: the file is already valid and is not rewritten.
    before = path.read_text(encoding="utf-8")
    assert _restamp_trace(path) == 0
    assert path.read_text(encoding="utf-8") == before
