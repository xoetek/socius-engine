"""D54-R6 P3-slice: socius_engine.testing conformance runner, skeleton and quickstart."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from socius_engine import testing
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter, ScriptedAdapter
from socius_engine.telemetry import TraceWriter
from socius_engine.testing import (
    QUICKSTART_SNIPPET,
    AdapterConformanceError,
    AdapterSkeleton,
    run_adapter_conformance,
)


def test_testing_package_pins_documented_exports() -> None:
    expected = {
        "AdapterConformanceError",
        "AdapterSkeleton",
        "ConformanceFailure",
        "ConformanceReport",
        "QUICKSTART_SNIPPET",
        "run_adapter_conformance",
    }
    assert expected <= set(testing.__all__)
    for name in expected:
        assert getattr(testing, name) is not None


def test_quickstart_snippet_compiles_and_mentions_d54_failure_semantics() -> None:
    compile(QUICKSTART_SNIPPET, "<quickstart>", "exec")
    for token in (
        "run_adapter_conformance",
        "AdapterSkeleton",
        "deadline_ms",
        "external_events",
        "adapter_failures",
        "recorded_external",
    ):
        assert token in QUICKSTART_SNIPPET


@pytest.mark.parametrize("adapter", [AdapterSkeleton, NullAdapter, ScriptedAdapter])
async def test_conformance_runner_passes_conforming_adapters(adapter: type[Any]) -> None:
    report = await run_adapter_conformance(adapter)
    assert report.passed is True
    assert report.ok is True
    assert report.failures == ()
    assert "calls_before_init" in report.checks
    assert "stale_tick" in report.checks
    assert "idempotent_replay" in report.checks
    report.raise_for_status()


async def test_conformance_runner_reports_broken_adapter_failures() -> None:
    class _BrokenAdapter(AdapterSkeleton):
        async def _apply_commands(self, tick: int, commands: Sequence[Any]) -> Sequence[str]:
            return []

    report = await run_adapter_conformance(_BrokenAdapter, name="broken")
    assert report.passed is False
    assert report.ok is False
    assert report.adapter == "broken"
    failed_checks = {failure.check for failure in report.failures}
    assert {"ordered_ids", "idempotent_replay"} <= failed_checks
    with pytest.raises(AdapterConformanceError) as excinfo:
        report.raise_for_status()
    assert "broken" in str(excinfo.value)
    assert excinfo.value.failures == report.failures


async def test_skeleton_reports_external_events_under_tick_budget(tmp_path: Path) -> None:
    adapter = AdapterSkeleton(external_events=[{"agent_id": "kael", "summary": "hello"}])
    trace = TraceWriter(tmp_path / "trace.jsonl")
    engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[],
        session_id="testing:skeleton",
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(0, deadline_ms=250)
    finally:
        trace.close()
    assert report.external_events[0].payload == {"summary": "hello"}
    assert report.adapter_failures == ()
    records = (tmp_path / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(records) == 1
    assert "external_events" in records[0]


async def test_conformance_runner_handles_supplied_instance() -> None:
    adapter = AdapterSkeleton(external_events=[{"agent_id": "kael", "summary": "x"}])
    report = await run_adapter_conformance(adapter)
    assert report.passed is True
    assert report.adapter == "AdapterSkeleton"
