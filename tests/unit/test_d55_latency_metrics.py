"""D55: tick-latency percentiles in ``metrics_from_reports`` and the probe's pure decision math."""

from __future__ import annotations

import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.latency_probe import (
    build_probe_summary,
    decide_s2_threshold,
)
from benchmarks.harness.metrics import _percentile, metrics_from_reports

from socius_engine.domain import AgentTurnReport, TickReport


def _report(
    *,
    tick_duration_ms: int,
    agents: tuple[AgentTurnReport, ...] = (),
    tick_id: int = 0,
) -> TickReport:
    return TickReport(
        session_id="d55",
        tick_id=tick_id,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=agents,
        commands=(),
        trace_id="t",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
        tick_duration_ms=tick_duration_ms,
    )


def _turn(*, ttft_ms: int | None = None) -> AgentTurnReport:
    return AgentTurnReport(agent_id="kael", action_type="WAIT", ttft_ms=ttft_ms)


def test_metrics_from_reports_adds_tick_duration_p50_p95_and_keeps_mean_max():
    durations = [111, 222, 333, 444]
    reports = [
        _report(
            tick_duration_ms=duration,
            tick_id=index,
            agents=(_turn(ttft_ms=ttft),),
        )
        for index, (duration, ttft) in enumerate(zip(durations, (250, 750, 400, 100), strict=True))
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["tick_duration_ms_p50"] == _percentile(durations, 0.50)
    assert metrics["tick_duration_ms_p95"] == _percentile(durations, 0.95)
    assert metrics["tick_duration_ms_p50"] == 333
    assert metrics["tick_duration_ms_p95"] == 444
    # Mean and max stay exactly what they were before D55.
    assert metrics["tick_duration_ms_mean"] == round(statistics.fmean(durations), 1)
    assert metrics["tick_duration_ms_max"] == 444
    # Existing TTFT keys are unchanged.
    assert metrics["ttft_p50_ms"] == _percentile([250, 750, 400, 100], 0.50)
    assert metrics["ttft_p50_ms"] == 400
    assert metrics["ttft_p95_ms"] == _percentile([250, 750, 400, 100], 0.95)
    assert metrics["ttft_p95_ms"] == 750


def test_metrics_from_reports_empty_reports_yield_zero_percentiles():
    metrics = metrics_from_reports([])
    assert metrics["tick_duration_ms_p50"] == 0
    assert metrics["tick_duration_ms_p95"] == 0
    assert metrics["tick_duration_ms_mean"] == 0
    assert metrics["tick_duration_ms_max"] == 0
    assert metrics["ttft_p50_ms"] == 0
    assert metrics["ttft_p95_ms"] == 0


# --- decide_s2_threshold: synthetic runs, nearest-index p95 on pooled raw durations -----------


def _synthetic_run(config: str, seed: int, durations: list[int]) -> dict[str, Any]:
    return {
        "config": config,
        "seed": seed,
        "tick_duration_ms": {
            "p50": _percentile(durations, 0.50),
            "p95": _percentile(durations, 0.95),
            "p99": _percentile(durations, 0.99),
            "durations_ms": list(durations),
        },
        "incomplete": False,
        "incomplete_reason": None,
        "usage": {
            "calls": 2,
            "attempts": 2,
            "prompt_tokens": 100,
            "completion_tokens": 20,
            "total_tokens": 120,
            "tokens_reported": True,
            "wall_s": 1.5,
        },
    }


def test_decide_s2_threshold_within_15_percent_pooled_and_per_seed():
    runs = [
        _synthetic_run("s2_off", 42, [100, 200, 300]),
        _synthetic_run("s2_on", 42, [110, 220, 330]),
        _synthetic_run("s2_off", 43, [100, 200, 300]),
        _synthetic_run("s2_on", 43, [110, 220, 340]),
    ]
    decision = decide_s2_threshold(runs)

    # Per seed: 3 values, p95 index round(0.95 * 2) == 2 -> the max.
    assert decision["per_seed"][42] == {
        "s2_off_p95_ms": 300,
        "s2_on_p95_ms": 330,
        "p95_delta_ratio": round((330 - 300) / 300, 4),
        "within_15_percent": True,
    }
    assert decision["per_seed"][43] == {
        "s2_off_p95_ms": 300,
        "s2_on_p95_ms": 340,
        "p95_delta_ratio": round((340 - 300) / 300, 4),
        "within_15_percent": True,
    }
    # Pooled: 6 raw values per config, p95 index round(0.95 * 5) == 5 -> the max.
    pooled_on = [110, 220, 330, 110, 220, 340]
    assert decision["s2_off_pooled_p95_ms"] == 300
    assert decision["s2_on_pooled_p95_ms"] == _percentile(pooled_on, 0.95)
    assert decision["s2_on_pooled_p95_ms"] == 340
    assert decision["p95_delta_ratio"] == round((340 - 300) / 300, 4)
    assert decision["within_15_percent"] is True
    assert decision["interactive_default"] == "s2_off"


def test_decide_s2_threshold_beyond_15_percent_is_false():
    runs = [
        _synthetic_run("s2_off", 42, [100, 200, 300]),
        _synthetic_run("s2_on", 42, [110, 220, 400]),
        _synthetic_run("s2_off", 43, [100, 200, 300]),
        _synthetic_run("s2_on", 43, [110, 220, 500]),
    ]
    decision = decide_s2_threshold(runs)

    assert decision["per_seed"][42]["s2_on_p95_ms"] == 400
    assert decision["per_seed"][42]["p95_delta_ratio"] == round(100 / 300, 4)
    assert decision["per_seed"][42]["within_15_percent"] is False
    assert decision["per_seed"][43]["s2_on_p95_ms"] == 500
    assert decision["per_seed"][43]["within_15_percent"] is False
    pooled_on = [110, 220, 400, 110, 220, 500]
    assert decision["s2_on_pooled_p95_ms"] == _percentile(pooled_on, 0.95) == 500
    assert decision["p95_delta_ratio"] == round(200 / 300, 4)
    assert decision["within_15_percent"] is False
    assert decision["interactive_default"] == "s2_off"


def test_build_probe_summary_aggregates_usage_and_enforces_budget_guard():
    runs = [
        _synthetic_run("s2_off", 42, [100, 200, 300]),
        _synthetic_run("s2_on", 42, [110, 220, 330]),
    ]
    within = build_probe_summary(
        runs=runs,
        ticks=3,
        seeds=[42],
        configs=["s2_off", "s2_on"],
        declared_budget_tokens=1000,
    )
    assert within["usage"]["calls"] == 4
    assert within["usage"]["attempts"] == 4
    assert within["usage"]["total_tokens"] == 240
    assert within["usage"]["wall_s"] == 3.0
    assert within["budget_tokens_used"] == 240
    assert within["budget_ok"] is True
    assert within["incomplete"] is False
    assert within["incomplete_reason"] is None
    assert [run["config"] for run in within["runs"]] == ["s2_off", "s2_on"]

    exceeded = build_probe_summary(
        runs=runs,
        ticks=3,
        seeds=[42],
        configs=["s2_off", "s2_on"],
        declared_budget_tokens=100,
    )
    assert exceeded["budget_tokens_used"] == 240
    assert exceeded["budget_ok"] is False
    assert exceeded["incomplete"] is True
    assert "token budget exceeded" in str(exceeded["incomplete_reason"])
