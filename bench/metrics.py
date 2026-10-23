"""Metric extraction for the external A/B arms.

One definition shared by the runner (`--arm B`/`B+S2`) and the assembler (`--assemble`), so the
tracked summary can be recomputed from a recorded trace without re-sampling the provider.

Turn-level failures are not all rejection attempts: `E_STALE_SNAPSHOT` (and an inference outage) is
recorded in `AgentTurnReport.fallback_reason`/`errors`, not in `rejected_attempts`. The metric block
therefore carries both histograms (X2-T5 / Round-35 finding).

D16-T3 splits the one repair number into two with different denominators:

* `schema_repair_rate` (`repair_rate`) = schema repairs / turns **without** a transport failure.
  This is the number the normalisation gate reports.
* `repair_rate_all_turns` = the same repairs over **every** turn, kept for the historical X2
  comparison (the raw per-turn share, transport failures included in the denominator).

`repairs`/`repair_rate` keep their X2 key names but now mean the schema-repair split.
"""

from __future__ import annotations

import re
import statistics
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only, keeps the module import-light
    from socius_engine.domain import TickReport

__all__ = ["TRANSPORT_FAILURES", "metrics_from_reports"]

# D16-T3: the two codes the turn path records in ``fallback_reason`` when the provider never
# produced a usable response. They are not schema repairs: no payload was there to repair.
TRANSPORT_FAILURES = frozenset({"InferenceClientError", "CapabilityError"})

# The turn path appends the JSON pointer in brackets (``Field required [action.SPEAK_TO.dialogue]``);
# only a *trailing* bracket is the pointer, an excerpt may contain anything.
_POINTER_RE = re.compile(r"\[(?P<name>[^\[\]]+)\]\s*$")

_EXTRA_KEY_MARKERS = ("extra inputs", "extra_forbidden")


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


def _merge_histogram(target: dict[str, int], source: dict[str, int]) -> None:
    for key, count in source.items():
        target[key] = target.get(key, 0) + count


def _code(value: str | None) -> str:
    """`E_CYPHER_LEAK:E_CYPHER_LEAK` / `E_UNKNOWN_ACTION:unknown action type` → the code only."""
    return (value or "UNKNOWN").split(":", 1)[0].strip() or "UNKNOWN"


def _pointer(detail: str) -> str | None:
    """The trailing ``[...]`` JSON pointer recorded in ``error_detail``, if any."""
    match = _POINTER_RE.search(detail or "")
    return match.group("name") if match else None


def metrics_from_reports(reports: Sequence[TickReport]) -> dict[str, Any]:
    """Compute the per-arm metric block from the tick reports, including degraded-turn reasons."""
    turns = [a for r in reports for a in r.agents if a.action_type != "ROUTINE"]
    attempts = [a.attempts for a in turns]
    rejected = [attempt for a in turns for attempt in a.rejected_attempts]
    degraded = [a for a in turns if a.degraded]
    ttft = [a.ttft_ms for a in turns if a.ttft_ms is not None]
    durations = [r.tick_duration_ms for r in reports]
    # D16-T3: the two meanings of "repair" get their own numerator and denominator.
    transport_turns = [a for a in turns if _code(a.fallback_reason) in TRANSPORT_FAILURES]
    # A turn that ended in a transport failure is counted once, as a transport failure: a repair
    # attempt that was later lost to a 429/timeout is not evidence that the schema needed repair.
    # The classification deliberately does *not* require a `rejected_attempts` record: the arm-A
    # trace (`4386cac`) predates rejection diagnostics, so requiring one would silently report its
    # 17 multi-attempt turns as zero repairs and break the A/B comparison.
    schema_repair_turns = [
        a
        for a in turns
        if a.attempts > 1 and _code(a.fallback_reason) not in TRANSPORT_FAILURES
    ]
    schema_repairs = len(schema_repair_turns)
    transport_failures = len(transport_turns)
    turns_without_transport = len(turns) - transport_failures
    dropped_histogram: dict[str, int] = {}
    for turn in turns:
        _merge_histogram(dropped_histogram, turn.dropped_key_histogram)
    pointers = [pointer for pointer in (_pointer(a.error_detail) for a in rejected) if pointer]
    return {
        "turns": len(turns),
        "turn_count": len(turns),
        "degraded": len(degraded),
        "attempts": sum(attempts),
        # X2 key names kept (D16-T3); `repair_rate` is now the transport-excluded schema rate.
        "repairs": schema_repairs,
        "repair_rate": round(schema_repairs / max(1, turns_without_transport), 4),
        "repair_rate_all_turns": round(schema_repairs / max(1, len(turns)), 4),
        "schema_repairs": schema_repairs,
        "schema_repair_rate": round(schema_repairs / max(1, turns_without_transport), 4),
        "turns_without_transport": turns_without_transport,
        "transport_failures": transport_failures,
        "transport_failure_rate": round(transport_failures / max(1, len(turns)), 4),
        "transport_causes": _histogram(
            [a.transport_cause for a in turns if a.transport_cause is not None]
        ),
        # D16-T1/T3: envelope normalisation telemetry, aggregated per arm.
        "dropped_keys": sum(a.dropped_keys for a in turns),
        "dropped_key_histogram": dict(sorted(dropped_histogram.items())),
        "finish_reason": _histogram([a.finish_reason or "none" for a in turns]),
        "errors": _histogram([a.error_code for a in rejected]),
        "error_details": _histogram([a.error_detail for a in rejected]),
        # A8: make the residual classes machine-checkable instead of hand-counted.
        "missing_fields": _histogram(pointers),
        "extra_key_rejections": sum(
            1
            for a in rejected
            if any(marker in (a.error_detail or "").lower() for marker in _EXTRA_KEY_MARKERS)
        ),
        "missing_rationale_rejections": sum(
            1
            for a in rejected
            if _code(a.error_code) == "E_SCHEMA_MISSING_FIELD"
            and "rationale" in (_pointer(a.error_detail) or a.error_detail or "").lower()
        ),
        "missing_dialogue_rejections": sum(
            1
            for a in rejected
            if _code(a.error_code) == "E_SCHEMA_MISSING_FIELD"
            and "dialogue" in (_pointer(a.error_detail) or a.error_detail or "").lower()
        ),
        # Turn-level failures: E_STALE_SNAPSHOT is not a rejected attempt, it is a degraded turn.
        "degraded_reasons": _histogram([_code(a.fallback_reason) for a in degraded]),
        "turn_errors": _histogram([_code(e) for a in turns for e in a.errors]),
        "stale_snapshot": sum(
            1
            for a in degraded
            if _code(a.fallback_reason) == "E_STALE_SNAPSHOT"
            or any(_code(e) == "E_STALE_SNAPSHOT" for e in a.errors)
        ),
        "actions": _histogram([a.action_type or "UNKNOWN" for a in turns]),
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
