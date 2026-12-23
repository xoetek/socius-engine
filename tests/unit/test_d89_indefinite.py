"""D89: indefinite demo runs — wall/token guards, stopped_reason, health fields, day rollover.

No DB, no network, no LLM: the live stepping loop is driven directly on an asyncio loop with a
fake engine and injected reported-token usage; the day-rollover loop uses a DB-free TickEngine
with a NullAdapter. The bridge module is loaded from ``examples/bridge/server.py`` as in D87/D88.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from socius_engine.config import Settings
from socius_engine.domain import TickReport
from socius_engine.domain.day_clock import day_for
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = ROOT / "examples" / "bridge" / "server.py"
NOW = datetime(2026, 1, 1, tzinfo=UTC)
SESSION_ID = "sess-d89"


def _load_bridge() -> Any:
    spec = importlib.util.spec_from_file_location("d89_demo_bridge", BRIDGE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


bridge = _load_bridge()


def _settings() -> Settings:
    return Settings(
        neo4j_uri="bolt://127.0.0.1:1",
        neo4j_read_user="socius_ro",
        neo4j_read_password="socius_ro",
        neo4j_database="neo4j",
    )


def _make_bridge(
    tmp_path: Path,
    *,
    max_wall_minutes: float = 0.0,
    max_tokens: int = 0,
    counter: Any | None = None,
    trace_path: Path | None = None,
    mode: str = "live",
) -> Any:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    return bridge.DemoBridge(
        mode=mode,
        trace_path=trace_path if trace_path is not None else tmp_path / "trace.jsonl",
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
        max_wall_minutes=max_wall_minutes,
        max_tokens=max_tokens,
        token_counter=counter,
    )


class _FakeEngine:
    """Minimal step-only engine stand-in (no DB, no LLM)."""

    def __init__(
        self,
        *,
        delay: float = 0.0,
        on_step: Any | None = None,
        ticks_per_day: int = 20,
    ) -> None:
        self.steps = 0
        self.delay = delay
        self.on_step = on_step
        self.ticks_per_day = ticks_per_day

    async def step(self, *, deadline_ms: int = 5000) -> None:
        del deadline_ms
        if self.delay:
            await asyncio.sleep(self.delay)
        self.steps += 1
        if self.on_step is not None:
            self.on_step(self)


@pytest.mark.asyncio
async def test_wall_guard_stops_with_max_wall_minutes(tmp_path: Path) -> None:
    engine = _FakeEngine(delay=0.05)
    demo_bridge = _make_bridge(tmp_path, max_wall_minutes=0.0005)  # 0.03 s
    demo_bridge.attach_engine(engine, asyncio.get_running_loop())
    try:
        completed = await bridge.run_stepping_loop(
            engine, demo_bridge, deadline_ms=1000, tick_pause=0.0, max_ticks=0
        )
        assert completed == 1
        assert engine.steps == 1
        assert demo_bridge.is_stopped() is True
        health = demo_bridge.health()
        assert health["running"] is False
        assert health["stopped"] is True
        assert health["stopped_reason"] == "max_wall_minutes"
        assert health["max_wall_minutes"] == pytest.approx(0.0005)
        assert health["max_tokens"] == 0
        assert health["tokens_counted_scope"] == "s1"
    finally:
        demo_bridge.close()


@pytest.mark.asyncio
async def test_token_guard_stops_at_threshold_and_counter_matches_injected_usage(
    tmp_path: Path,
) -> None:
    counter = bridge._TokenCounter()
    engine = _FakeEngine(on_step=lambda _engine: counter.add(200))
    demo_bridge = _make_bridge(tmp_path, max_tokens=400, counter=counter)
    demo_bridge.attach_engine(engine, asyncio.get_running_loop())
    try:
        completed = await bridge.run_stepping_loop(
            engine, demo_bridge, deadline_ms=1000, tick_pause=0.0, max_ticks=0
        )
        assert completed == 2
        assert engine.steps == 2
        health = demo_bridge.health()
        assert health["stopped"] is True
        assert health["stopped_reason"] == "max_tokens"
        assert health["tokens"] == 400
        assert health["tokens"] == counter.total
        assert health["max_tokens"] == 400
    finally:
        demo_bridge.close()


@pytest.mark.asyncio
async def test_counting_inference_records_prompt_plus_completion_usage() -> None:
    from socius_engine.inference import InferenceOutcome

    class _Delegate:
        def __init__(self) -> None:
            self.calls = 0
            self.closed = False

        async def generate(self, messages: Any, **kwargs: Any) -> InferenceOutcome:
            del messages, kwargs
            self.calls += 1
            if self.calls == 1:
                return InferenceOutcome(
                    content="{}", attempts=1, prompt_tokens=10, completion_tokens=5
                )
            return InferenceOutcome(content="{}", attempts=1, prompt_tokens=7)

        async def close(self) -> None:
            self.closed = True

    delegate = _Delegate()
    counter = bridge._TokenCounter()
    wrapper = bridge._CountingInference(delegate, counter)
    await wrapper.generate([{"role": "user", "content": "a"}])
    await wrapper.generate([{"role": "user", "content": "b"}])
    await wrapper.close()
    assert (counter.total, delegate.closed, delegate.calls) == (22, True, 2)


@pytest.mark.asyncio
async def test_no_guards_run_until_user_stop_reports_user_stop(tmp_path: Path) -> None:
    engine = _FakeEngine(delay=0.005)
    demo_bridge = _make_bridge(tmp_path)
    demo_bridge.attach_engine(engine, asyncio.get_running_loop())
    task = asyncio.create_task(
        bridge.run_stepping_loop(
            engine, demo_bridge, deadline_ms=1000, tick_pause=0.001, max_ticks=0
        )
    )
    try:
        deadline = asyncio.get_running_loop().time() + 2.0
        while engine.steps < 3:
            assert asyncio.get_running_loop().time() < deadline
            await asyncio.sleep(0.005)
        assert demo_bridge.stopped_reason() is None
        health = demo_bridge.health()
        assert health["stopped"] is False
        assert health["stopped_reason"] is None
        assert health["max_wall_minutes"] == 0.0
        assert health["max_tokens"] == 0

        status, payload = await demo_bridge._apply_control("stop")
        assert status == 200
        assert payload["state"]["stopped"] is True
        completed = await asyncio.wait_for(task, timeout=2.0)
        assert completed == engine.steps
        stopped = demo_bridge.health()
        assert stopped["running"] is False
        assert stopped["stopped"] is True
        assert stopped["stopped_reason"] == "user_stop"
    finally:
        if not task.done():
            task.cancel()
        demo_bridge.close()


@pytest.mark.asyncio
async def test_max_ticks_stops_via_stop_path_with_ticks_reason(tmp_path: Path) -> None:
    engine = _FakeEngine()
    demo_bridge = _make_bridge(tmp_path)
    demo_bridge.attach_engine(engine, asyncio.get_running_loop())
    try:
        completed = await bridge.run_stepping_loop(
            engine, demo_bridge, deadline_ms=1000, tick_pause=0.0, max_ticks=3
        )
        assert completed == 3
        health = demo_bridge.health()
        assert health["running"] is False
        assert health["stopped"] is True
        assert health["stopped_reason"] == "ticks"
    finally:
        demo_bridge.close()


def _report(tick: int) -> TickReport:
    return TickReport(
        session_id=SESSION_ID,
        tick_id=tick,
        status="COMMIT",
        ticks_per_day=20,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        cognitive_active=0,
        tick_duration_ms=1,
        trace_id=f"{SESSION_ID}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
    )


def test_health_has_new_observability_fields_with_sane_types(tmp_path: Path) -> None:
    trace_path = tmp_path / "replay.jsonl"
    rows = [_report(0), _report(39)]
    trace_path.write_text(
        "\n".join(json.dumps(row.model_dump(mode="json")) for row in rows) + "\n",
        encoding="utf-8",
    )
    demo_bridge = _make_bridge(tmp_path, mode="replay", trace_path=trace_path)
    try:
        health = demo_bridge.health()
        assert health["ok"] is True and health["mode"] == "replay"
        assert health["tick"] == 39
        assert health["world_day"] == 2  # day_for(39, ticks_per_day=20) == 2
        assert health["trace_bytes"] == trace_path.stat().st_size
        assert health["stopped_reason"] == "replay"
        assert health["tokens"] == 0
        assert health["max_wall_minutes"] == 0.0
        assert health["max_tokens"] == 0
        assert health["tokens_counted_scope"] == "s1"
        assert isinstance(health["uptime_s"], float) and health["uptime_s"] >= 0.0
        assert health["rss_mb"] is None or isinstance(health["rss_mb"], float)
        for key in ("running", "paused", "stopped"):
            assert isinstance(health[key], bool), key
        for key in (
            "ticks_completed",
            "ticks_requested",
            "world_day",
            "trace_bytes",
            "tokens",
            "max_tokens",
        ):
            assert isinstance(health[key], int) and not isinstance(health[key], bool), key
    finally:
        demo_bridge.close()


@pytest.mark.asyncio
async def test_db_free_tickengine_loop_crosses_days_with_counter_growth_and_stable_digests(
    tmp_path: Path,
) -> None:
    async def run_loop(name: str) -> tuple[list[TickReport], list[int], Path]:
        trace_path = tmp_path / name
        engine = TickEngine(
            adapter=NullAdapter(),
            event_queue=EventQueue(),
            trace=TraceWriter(trace_path),
            session_seed=42,
            agents=(),
            session_id="d89:soak",
            enable_planner=False,
            ticks_per_day=20,
            repository=None,
        )
        reports: list[TickReport] = []
        sizes: list[int] = []
        try:
            for tick in range(60):
                report = await engine.run_tick(tick)
                reports.append(report)
                sizes.append(trace_path.stat().st_size)
                assert len(engine.tick_decisions) == tick + 1
                assert len(engine.tick_degraded_reports) == tick + 1
                assert len(engine.tick_player_turns) == tick + 1
        finally:
            engine.trace.close()
        return reports, sizes, trace_path

    reports, sizes, trace_path = await run_loop("soak-a.jsonl")
    assert [report.tick_id for report in reports] == list(range(60))
    assert all(report.ticks_per_day == 20 for report in reports)
    days = [day_for(report.tick_id, ticks_per_day=report.ticks_per_day) for report in reports]
    assert days[0] == 1 and days[20] == 2 and days[40] == 3
    assert set(days) == {1, 2, 3}
    assert sizes == sorted(sizes) and sizes[-1] > sizes[0]
    assert len(trace_path.read_text(encoding="utf-8").splitlines()) == 60

    other_reports, _other_sizes, _other_path = await run_loop("soak-b.jsonl")
    assert [report.deterministic_digest() for report in reports] == [
        report.deterministic_digest() for report in other_reports
    ]
