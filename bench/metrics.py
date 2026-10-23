"""Metric extraction for the external A/B arms.

One definition shared by the runner (`--arm B`/`B+S2`) and the assembler (`--assemble`), so the
tracked summary can be recomputed from a recorded trace without re-sampling the provider.

Turn-level failures are not all rejection attempts: `E_STALE_SNAPSHOT` (and an inference outage) is
recorded in `AgentTurnReport.fallback_reason`/`errors`, not in `rejected_attempts`. The metric block
therefore carries both histograms (X2-T5 / Round-35 finding).
"""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only, keeps the module import-light
    from socius_engine.domain import TickReport

__all__ = ["metrics_from_reports"]


def _percentile(values: list[int], fraction: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(fraction * (len(ordered) - 1))))
    return int(ordered[index])


def _histogram(values: Sequence[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return dict(sorted(out.items()))


def _code(value: str | None) -> str:
    """`E_CYPHER_LEAK:E_CYPHER_LEAK` / `E_UNKNOWN_ACTION:unknown action type` → the code only."""
    return (value or "UNKNOWN").split(":", 1)[0].strip() or "UNKNOWN"


def metrics_from_reports(reports: Sequence[TickReport]) -> dict[str, Any]:
    """Compute the per-arm metric block from the tick reports, including degraded-turn reasons."""
    turns = [a for r in reports for a in r.agents if a.action_type != "ROUTINE"]
    attempts = [a.attempts for a in turns]
    rejected = [attempt for a in turns for attempt in a.rejected_attempts]
    degraded = [a for a in turns if a.degraded]
    ttft = [a.ttft_ms for a in turns if a.ttft_ms is not None]
    durations = [r.tick_duration_ms for r in reports]
    repairs = sum(1 for value in attempts if value > 1)
    return {
        "turns": len(turns),
        "degraded": len(degraded),
        "attempts": sum(attempts),
        "repairs": repairs,
        "repair_rate": round(repairs / max(1, len(attempts)), 4),
        "errors": _histogram([a.error_code for a in rejected]),
        "error_details": _histogram([a.error_detail for a in rejected]),
        # Turn-level failures: E_STALE_SNAPSHOT is not a rejected attempt, it is a degraded turn.
        "degraded_reasons": _histogram([_code(a.fallback_reason) for a in degraded]),
        "turn_errors": _histogram([_code(e) for a in turns for e in a.errors]),
        "stale_snapshot": sum(
            1
            for a in degraded
            if _code(a.fallback_reason) == "E_STALE_SNAPSHOT"
            or any(_code(e) == "E_STALE_SNAPSHOT" for e in a.errors)
        ),
        "actions": _histogram([a.action_type or "UNKNOWN" for a in turns if not a.degraded]),
        "completed_tasks": sum(1 for a in turns if a.action_type == "COMPLETE_TASK"),
        "events_kept": sum(a.events_kept for a in turns),
        "events_dropped": sum(a.events_dropped for a in turns),
        "context_tokens_mean": round(statistics.fmean([a.context_tokens for a in turns]), 1)
        if turns
        else 0.0,
        "context_tokens_max": max((a.context_tokens for a in turns), default=0),
        "truncated_turns": sum(1 for a in turns if a.context_truncated),
        "ttft_p50_ms": _percentile(ttft, 0.50),
        "ttft_p95_ms": _percentile(ttft, 0.95),
        "tick_duration_ms_mean": round(statistics.fmean(durations), 1) if durations else 0,
        "tick_duration_ms_max": max(durations, default=0),
    }
