"""X2-T5: the A/B metric block must report degraded-turn reasons, not only rejections."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from bench.metrics import metrics_from_reports

from socius_engine.domain import AgentTurnReport, RejectedAttempt, TickReport


def _report(agents: tuple[AgentTurnReport, ...]) -> TickReport:
    return TickReport(
        session_id="s",
        tick_id=0,
        status="COMMIT",
        rng_seed=1,
        graph_version_before=0,
        graph_version_after=1,
        agents=agents,
        trace_id="t",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


def test_degraded_turn_reasons_and_stale_snapshot_are_counted():
    """`E_STALE_SNAPSHOT` lives in fallback_reason/errors, not in rejected_attempts."""
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="barris",
                    action_type="WAIT",
                    degraded=True,
                    fallback_reason="E_STALE_SNAPSHOT",
                    errors=("E_STALE_SNAPSHOT",),
                ),
                AgentTurnReport(
                    agent_id="marta",
                    action_type="WAIT",
                    degraded=True,
                    fallback_reason="E_CYPHER_LEAK:E_CYPHER_LEAK",
                    errors=("E_CYPHER_LEAK:E_CYPHER_LEAK",),
                ),
                AgentTurnReport(
                    agent_id="kael",
                    action_type="SPEAK_TO",
                    attempts=2,
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_SCHEMA_MISSING_FIELD",
                            error_detail="Field required [rationale]",
                        ),
                    ),
                ),
                AgentTurnReport(
                    agent_id="marta2",
                    action_type="WAIT",
                    attempts=2,
                    # one failed provider response, one repair: the turn errors also carry the
                    # downstream E_UNKNOWN_ACTION echo (Round-37 table reconciliation).
                    errors=("E_JSON_PARSE:Unterminated string", "E_UNKNOWN_ACTION:unknown action"),
                    rejected_attempts=(
                        RejectedAttempt(attempt=1, error_code="E_JSON_PARSE", error_detail="cut"),
                    ),
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["degraded"] == 2
    assert metrics["degraded_reasons"] == {"E_CYPHER_LEAK": 1, "E_STALE_SNAPSHOT": 1}
    assert metrics["turn_errors"] == {
        "E_CYPHER_LEAK": 1,
        "E_JSON_PARSE": 1,
        "E_STALE_SNAPSHOT": 1,
        "E_UNKNOWN_ACTION": 1,
    }
    # `errors` is rejection-only; `turn_errors` is the per-turn view used by the thesis table.
    assert metrics["errors"] == {"E_JSON_PARSE": 1, "E_SCHEMA_MISSING_FIELD": 1}
    assert metrics["stale_snapshot"] == 1
    # Actions count every turn, including degraded WAITs (A: 20 WAIT, not 4).
    assert metrics["actions"] == {"SPEAK_TO": 1, "WAIT": 3}
    assert metrics["repairs"] == 2
