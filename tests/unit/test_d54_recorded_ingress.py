"""D54-R1..R5: recorded external ingress, typed adapter failures, tick budget, replay, digest."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from benchmarks.harness.metrics import metrics_from_reports

from socius_engine.domain import (
    MAX_EXCERPT_CHARS,
    AdapterFailure,
    AgentDecision,
    AgentTurnReport,
    ExternalEventRecord,
    TickReport,
    WaitAction,
)
from socius_engine.orchestrator import ActionExecutor, EventQueue, TickEngine
from socius_engine.orchestrator.tick_engine import EXTERNAL_EVENT_EPOCH
from socius_engine.simulation import (
    AbstractEnvironmentAdapter,
    AdapterCapabilities,
    NullAdapter,
    WorldSnapshot,
    deterministic_uuid,
)
from socius_engine.telemetry import TraceWriter


class _RowAdapter(NullAdapter):
    """Adapter emitting canned external rows; optionally raising from the drain."""

    def __init__(
        self,
        rows: Sequence[Any] = (),
        *,
        error: Exception | None = None,
        capabilities: AdapterCapabilities | None = None,
    ) -> None:
        super().__init__()
        self._rows = list(rows)
        self._error = error
        if capabilities is not None:
            self.capabilities = capabilities
        self.drain_calls = 0
        self.tick_end_calls: list[tuple[int, tuple[Any, ...]]] = []

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        self.drain_calls += 1
        if self._error is not None:
            raise self._error
        return list(self._rows)

    async def on_tick_end(self, tick: int, *, committed: Sequence[Any]) -> None:
        self.tick_end_calls.append((tick, tuple(committed)))


class _ForbiddenDrainAdapter(NullAdapter):
    """Replay adapter: any adapter drain call is a test failure."""

    def __init__(self) -> None:
        super().__init__()
        self.drain_calls = 0

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        self.drain_calls += 1
        raise AssertionError("drain_external_events must not be called on replay")


class _ObservingRunner:
    """Minimal recorded runner whose report digest depends on the ingested event ids."""

    def __init__(self) -> None:
        self.observed: list[tuple[Any, ...]] = []

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        self.observed.append(tuple(observations))
        report = AgentTurnReport(
            agent_id=agent_id,
            attempts=1,
            degraded=False,
            action_type="WAIT",
            errors=tuple(str(event.event_id) for event in observations),
        )
        return SimpleNamespace(report=report, command=None)

    async def run_recorded(
        self,
        agent_id: str,
        tick_id: int,
        *,
        decision: Any,
        observations: Sequence[Any] = (),
    ) -> Any:
        del decision
        return await self.run(agent_id, tick_id, observations=observations)


class _CommandRunner:
    """Serial runner that commits one DispatchCommand so dispatch reaches the adapter."""

    def __init__(self, decision: AgentDecision) -> None:
        self.executor = ActionExecutor()
        self.decision = decision

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        del observations
        command = self.executor.to_command(self.decision, commit_tx_id="tx", graph_version=0)
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=command)


class _FakeRepo:
    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []


class _FakeWriter:
    async def seal_tick(self, tick: int) -> None:
        return None


def _engine(
    tmp_path: Path,
    *,
    adapter: AbstractEnvironmentAdapter | None = None,
    agents: Sequence[str] = (),
    turn_runner: object | None = None,
    repository: object | None = None,
    writer: object | None = None,
    enable_planner: bool = False,
    session_id: str = "s:1",
    name: str = "trace.jsonl",
) -> TickEngine:
    return TickEngine(
        adapter=adapter or NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / name),
        session_seed=42,
        agents=list(agents),
        session_id=session_id,
        turn_runner=turn_runner,
        repository=repository,
        writer=writer,
        enable_planner=enable_planner,
    )


def _decision(agent_id: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=uuid4(),
        session_id="s:1",
        tick_id=0,
        agent_id=agent_id,
        context_id=uuid4(),
        action=WaitAction(type="WAIT", duration_ticks=1, rationale="r"),
        rationale="r",
    )


def _base_report() -> TickReport:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return TickReport(
        session_id="s",
        tick_id=0,
        status="COMMIT",
        rng_seed=1,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1),),
        trace_id="s:0",
        started_at=now,
        finished_at=now,
    )


def _expected_id(session_id: str, tick_id: int, ordinal: int, row: Mapping[str, Any]) -> str:
    summary = str(row.get("summary") or "")
    target_ids = row.get("target_ids") or ()
    if isinstance(target_ids, str):
        target_ids = (target_ids,)
    normalised_targets = tuple(str(item).strip() for item in target_ids if str(item).strip())
    actor = str(row.get("agent_id") or "").strip() or None
    location = str(row.get("location_id") or "").strip() or None
    canonical = json.dumps(
        {
            "actor_id": actor,
            "location_id": location,
            "summary": summary,
            "target_ids": list(normalised_targets),
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return deterministic_uuid(session_id, str(tick_id), str(ordinal), canonical)


# -- A1: recorded ingress fields + deterministic ids/timestamps -----------------


async def test_recorded_ingress_ids_and_occurred_at_are_deterministic(tmp_path: Path) -> None:
    rows = [
        {
            "agent_id": "kael",
            "summary": "Sekretny sygnał",
            "target_ids": ["marta"],
            "location_id": "karczma",
        },
        {"agent_id": "barris", "summary": "Drugi sygnał"},
    ]
    first = _engine(tmp_path, adapter=_RowAdapter(rows), agents=["kael", "marta"], name="a.jsonl")
    second = _engine(tmp_path, adapter=_RowAdapter(rows), agents=["kael", "marta"], name="b.jsonl")
    try:
        report_a = await first.run_tick(3)
        report_b = await second.run_tick(3)
    finally:
        first.trace.close()
        second.trace.close()

    assert [record.ordinal for record in report_a.external_events] == [0, 1]
    assert report_a.external_events == report_b.external_events
    expected_time = EXTERNAL_EVENT_EPOCH + timedelta(seconds=3)
    assert report_a.external_events[0].occurred_at == expected_time
    assert report_a.external_events[0].occurred_at.tzinfo == UTC
    assert str(report_a.external_events[0].event_id) == _expected_id("s:1", 3, 0, rows[0])
    assert str(report_a.external_events[1].event_id) == _expected_id("s:1", 3, 1, rows[1])
    assert report_a.external_events[0].event_id.version == 4
    assert report_a.external_events[0].actor_id == "kael"
    assert report_a.external_events[0].target_ids == ("marta",)
    assert report_a.external_events[0].location_id == "karczma"
    assert report_a.external_events[0].payload == {"summary": "Sekretny sygnał"}
    assert report_a.external_events[0].payload_bytes == len("Sekretny sygnał".encode())
    assert (
        report_a.external_events[0].payload_sha256
        == hashlib.sha256("Sekretny sygnał".encode()).hexdigest()
    )

    other = _engine(
        tmp_path,
        adapter=_RowAdapter([{**rows[0], "summary": "Inny sygnał"}, rows[1]]),
        agents=["kael", "marta"],
        name="c.jsonl",
    )
    try:
        report_c = await other.run_tick(3)
    finally:
        other.trace.close()
    assert report_c.external_events[0].event_id != report_a.external_events[0].event_id
    assert report_c.external_events[1].event_id == report_a.external_events[1].event_id

    # External ingress remains part of the trace evidence.
    records = [
        json.loads(line)
        for line in (tmp_path / "a.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    assert records[-1]["external_events"][0]["event_id"] == str(
        report_a.external_events[0].event_id
    )
    assert (
        datetime.fromisoformat(
            records[-1]["external_events"][0]["occurred_at"].replace("Z", "+00:00")
        )
        == expected_time
    )


async def test_recorded_ingress_payload_summary_is_bounded_and_redacted(tmp_path: Path) -> None:
    summary = "Bearer supersecrettoken123456 " + ("x" * (MAX_EXCERPT_CHARS + 50))
    engine = _engine(
        tmp_path,
        adapter=_RowAdapter([{"agent_id": "kael", "summary": summary}]),
        agents=["kael"],
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    record = report.external_events[0]
    assert record.truncated is True
    assert record.payload_bytes == len(summary.encode())
    assert record.payload_sha256 == hashlib.sha256(summary.encode()).hexdigest()
    excerpt = str(record.payload["summary"])
    assert len(excerpt) <= MAX_EXCERPT_CHARS
    assert "supersecrettoken123456" not in excerpt
    assert "Bearer [REDACTED]" in excerpt


async def test_malformed_external_rows_skip_individually_and_are_counted(tmp_path: Path) -> None:
    rows = [
        {"agent_id": "kael", "summary": "pierwszy"},
        None,
        {"agent_id": "marta", "summary": "drugi"},
        "not-a-mapping",
    ]
    engine = _engine(tmp_path, adapter=_RowAdapter(rows), agents=["kael", "marta"])
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert report.external_events_skipped == 2
    assert [record.ordinal for record in report.external_events] == [0, 2]
    assert [record.payload["summary"] for record in report.external_events] == ["pierwszy", "drugi"]


# -- A2: digest rule ------------------------------------------------------------


def test_external_ingress_and_adapter_failures_are_digest_excluded() -> None:
    base = _base_report()
    record = ExternalEventRecord(
        ordinal=0,
        event_id=uuid4(),
        tick_id=0,
        occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
        actor_id="kael",
        payload={"summary": "plotka"},
        payload_bytes=6,
    )
    failure = AdapterFailure(
        phase="drain_external_events", error_type="TimeoutError", reason="timeout", timeout=True
    )
    enriched = base.model_copy(
        update={
            "external_events": (record,),
            "external_events_skipped": 3,
            "adapter_failures": (failure,),
        }
    )
    assert enriched.deterministic_digest() == base.deterministic_digest()

    moved = base.model_copy(update={"degraded": True})
    assert moved.deterministic_digest() != base.deterministic_digest()


async def test_existing_tick_digest_is_unchanged(tmp_path: Path) -> None:
    engine = _engine(
        tmp_path,
        adapter=NullAdapter(),
        agents=["kael", "barris", "marta"],
        enable_planner=False,
        session_id="run:42",
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    # D56-T1/A9: TickReport gained the deterministic replay field ``routine`` (empty here because
    # every agent is active in this harness), so the canonical digest moved once. The field is
    # intentionally digest-covered, not excluded as diagnostics; the D56 negative test pins that
    # tampering a routine record changes the digest.
    # D62: conflicts/commit_tx_id are now digest-excluded (observability like stage_ms), which
    # removes those two keys from the canonical JSON; recomputed pin.
    # D81-D2: batch_ids is now digest-excluded (batch-scheduling observability), removing that key
    # from the canonical JSON; recomputed pin (old 21fdb41d… -> new 103dc460…).
    assert report.deterministic_digest() == (
        "103dc4600e8bec588e7d7e0b3b30b94196188f36e077a3f3f5aed345f139ad60"
    )


# -- A3: typed adapter failures + metrics --------------------------------------


async def test_drain_exception_is_recorded_typed_not_swallowed(tmp_path: Path) -> None:
    adapter = _RowAdapter(error=RuntimeError("engine down Bearer secret-token-123456"))
    engine = _engine(tmp_path, adapter=adapter, agents=[])
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert report.degraded is False  # adapter failures do not change degraded semantics
    assert report.external_events == ()
    assert len(report.adapter_failures) == 1
    failure = report.adapter_failures[0]
    assert failure.phase == "drain_external_events"
    assert failure.error_type == "RuntimeError"
    assert failure.timeout is False
    assert "engine down" in failure.reason
    assert "secret-token-123456" not in failure.reason


async def test_apply_actions_failure_is_typed_and_keeps_dispatch_failures(tmp_path: Path) -> None:
    class _ExplodingAdapter(_RowAdapter):
        async def _apply_commands(self, tick: int, commands: Sequence[Any]) -> Sequence[str]:
            raise RuntimeError("dispatch down")

    adapter = _ExplodingAdapter()
    await adapter.initialize_world({}, seed=42)
    engine = _engine(
        tmp_path,
        adapter=adapter,
        agents=["kael"],
        turn_runner=_CommandRunner(_decision("kael")),
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert report.dispatch_failures == 1
    assert report.degraded is True
    assert any(
        failure.phase == "apply_actions"
        and failure.error_type == "RuntimeError"
        and "dispatch down" in failure.reason
        and failure.timeout is False
        for failure in report.adapter_failures
    )
    # on_tick_end still runs after a failed dispatch and receives the attempted WorldCommand.
    assert len(adapter.tick_end_calls) == 1
    assert adapter.tick_end_calls[0][0] == 0
    assert len(adapter.tick_end_calls[0][1]) == 1


async def test_on_tick_end_failure_is_recorded_and_tick_continues(tmp_path: Path) -> None:
    class _FailingTickEnd(_RowAdapter):
        async def on_tick_end(self, tick: int, *, committed: Sequence[Any]) -> None:
            raise RuntimeError("tick-end down")

    engine = _engine(tmp_path, adapter=_FailingTickEnd(), agents=[])
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert [(f.phase, f.error_type, f.timeout) for f in report.adapter_failures] == [
        ("on_tick_end", "RuntimeError", False)
    ]


async def test_on_tick_end_is_called_for_clean_ticks(tmp_path: Path) -> None:
    adapter = _RowAdapter()
    engine = _engine(tmp_path, adapter=adapter, agents=[])
    try:
        report = await engine.run_tick(4)
    finally:
        engine.trace.close()
    assert report.adapter_failures == ()
    assert adapter.tick_end_calls == [(4, ())]


async def test_get_world_snapshot_failure_is_recorded(tmp_path: Path) -> None:
    class _SnapshotFail(_RowAdapter):
        capabilities = AdapterCapabilities(supports_world_snapshot=True)

        async def get_world_snapshot(self) -> WorldSnapshot:
            raise RuntimeError("snapshot down")

    engine = _engine(
        tmp_path,
        adapter=_SnapshotFail(),
        agents=[],
        repository=_FakeRepo(),
        writer=_FakeWriter(),
        enable_planner=True,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert any(
        failure.phase == "get_world_snapshot"
        and failure.error_type == "RuntimeError"
        and "snapshot down" in failure.reason
        for failure in report.adapter_failures
    )


def test_metrics_count_external_events_and_adapter_failures_by_phase() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    records = tuple(
        ExternalEventRecord(
            ordinal=index,
            event_id=uuid4(),
            tick_id=0,
            occurred_at=now,
            actor_id="kael",
            payload={"summary": f"event {index}"},
        )
        for index in range(2)
    )
    failures = (
        AdapterFailure(phase="drain_external_events", error_type="RuntimeError", reason="x"),
        AdapterFailure(
            phase="apply_actions", error_type="TimeoutError", reason="timeout", timeout=True
        ),
        AdapterFailure(phase="apply_actions", error_type="RuntimeError", reason="y"),
    )
    report = TickReport(
        session_id="s",
        tick_id=0,
        status="COMMIT",
        rng_seed=1,
        graph_version_before=0,
        graph_version_after=1,
        external_events=records,
        external_events_skipped=1,
        adapter_failures=failures,
        trace_id="s:0",
        started_at=now,
        finished_at=now,
    )
    metrics = metrics_from_reports([report])
    assert metrics["external_events"] == 2
    assert metrics["external_events_skipped"] == 1
    assert metrics["adapter_failures"] == {"apply_actions": 2, "drain_external_events": 1}


# -- A4: tick budget ------------------------------------------------------------


@pytest.mark.parametrize("deadline_ms", [0, -1, True])
async def test_deadline_ms_rejects_non_positive_values(tmp_path: Path, deadline_ms: Any) -> None:
    engine = _engine(tmp_path, adapter=NullAdapter(), agents=[])
    try:
        with pytest.raises(ValueError, match="deadline_ms"):
            await engine.run_tick(0, deadline_ms=deadline_ms)
    finally:
        engine.trace.close()


async def test_hanging_drain_returns_within_bound_and_records_timeout(tmp_path: Path) -> None:
    class _HangingDrain(_RowAdapter):
        async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
            await asyncio.sleep(5)
            return []

    engine = _engine(tmp_path, adapter=_HangingDrain(), agents=[])
    started = time.monotonic()
    try:
        report = await engine.run_tick(0, deadline_ms=50)
    finally:
        engine.trace.close()
    elapsed_ms = (time.monotonic() - started) * 1000
    assert elapsed_ms < 1500
    assert report.status == "COMMIT"
    assert report.degraded is False
    assert report.adapter_failures[0].phase == "drain_external_events"
    assert report.adapter_failures[0].error_type == "TimeoutError"
    assert report.adapter_failures[0].reason == "timeout"
    assert report.adapter_failures[0].timeout is True
    assert all(failure.timeout for failure in report.adapter_failures)


async def test_hanging_apply_actions_returns_within_bound_and_records_timeout(
    tmp_path: Path,
) -> None:
    class _HangingApply(_RowAdapter):
        async def _apply_commands(self, tick: int, commands: Sequence[Any]) -> Sequence[str]:
            await asyncio.sleep(5)
            return [str(index) for index, _ in enumerate(commands)]

    adapter = _HangingApply()
    await adapter.initialize_world({}, seed=42)
    engine = _engine(
        tmp_path,
        adapter=adapter,
        agents=["kael"],
        turn_runner=_CommandRunner(_decision("kael")),
    )
    started = time.monotonic()
    try:
        report = await engine.run_tick(0, deadline_ms=50)
    finally:
        engine.trace.close()
    elapsed_ms = (time.monotonic() - started) * 1000
    assert elapsed_ms < 1500
    assert report.status == "COMMIT"
    assert report.dispatch_failures == 1
    assert report.degraded is True
    assert any(
        failure.phase == "apply_actions" and failure.timeout for failure in report.adapter_failures
    )


async def test_hanging_on_tick_end_returns_within_bound_and_records_timeout(tmp_path: Path) -> None:
    class _HangingTickEnd(_RowAdapter):
        async def on_tick_end(self, tick: int, *, committed: Sequence[Any]) -> None:
            await asyncio.sleep(5)

    engine = _engine(tmp_path, adapter=_HangingTickEnd(), agents=[])
    started = time.monotonic()
    try:
        report = await engine.run_tick(0, deadline_ms=50)
    finally:
        engine.trace.close()
    elapsed_ms = (time.monotonic() - started) * 1000
    assert elapsed_ms < 1500
    assert report.status == "COMMIT"
    assert any(
        failure.phase == "on_tick_end" and failure.timeout and failure.reason == "timeout"
        for failure in report.adapter_failures
    )


async def test_hanging_snapshot_returns_within_bound_and_records_timeout(tmp_path: Path) -> None:
    class _HangingSnapshot(_RowAdapter):
        capabilities = AdapterCapabilities(supports_world_snapshot=True)

        async def get_world_snapshot(self) -> WorldSnapshot:
            await asyncio.sleep(5)
            return WorldSnapshot(tick=0, agents={}, locations={}, edges=())

    engine = _engine(
        tmp_path,
        adapter=_HangingSnapshot(),
        agents=[],
        repository=_FakeRepo(),
        writer=_FakeWriter(),
        enable_planner=True,
    )
    started = time.monotonic()
    try:
        report = await engine.run_tick(0, deadline_ms=50)
    finally:
        engine.trace.close()
    elapsed_ms = (time.monotonic() - started) * 1000
    assert elapsed_ms < 1500
    assert report.status == "COMMIT"
    assert any(
        failure.phase == "get_world_snapshot" and failure.timeout
        for failure in report.adapter_failures
    )


async def test_non_hanging_adapter_is_unaffected_by_budget(tmp_path: Path) -> None:
    adapter = _RowAdapter([{"agent_id": "kael", "summary": "szybki"}])
    engine = _engine(tmp_path, adapter=adapter, agents=["kael"])
    try:
        report = await engine.run_tick(0, deadline_ms=5000)
    finally:
        engine.trace.close()
    assert report.adapter_failures == ()
    assert len(report.external_events) == 1


# -- A5: replay with recorded ingress ------------------------------------------


async def test_replay_with_recorded_ingress_skips_adapter_and_reproduces_digest(
    tmp_path: Path,
) -> None:
    rows = [
        {"agent_id": "kael", "summary": "Sekretny sygnał", "target_ids": ["marta"]},
        {"agent_id": "marta", "summary": "Odpowiedź"},
    ]
    decision = _decision("kael")
    live_runner = _ObservingRunner()
    live_engine = _engine(
        tmp_path,
        adapter=_RowAdapter(rows),
        agents=["kael"],
        turn_runner=live_runner,
        name="live.jsonl",
    )
    try:
        live = await live_engine.run_tick(
            0, recorded_decisions={"kael": decision}, deadline_ms=5000
        )
    finally:
        live_engine.trace.close()

    replay_runner = _ObservingRunner()
    replay_adapter = _ForbiddenDrainAdapter()
    replay_engine = _engine(
        tmp_path,
        adapter=replay_adapter,
        agents=["kael"],
        turn_runner=replay_runner,
        name="replay.jsonl",
    )
    try:
        replay = await replay_engine.run_tick(
            0,
            recorded_decisions={"kael": decision},
            recorded_external=live.external_events,
            deadline_ms=5000,
        )
    finally:
        replay_engine.trace.close()

    assert replay_adapter.drain_calls == 0
    assert replay.external_events == live.external_events
    assert replay.deterministic_digest() == live.deterministic_digest()
    assert replay_runner.observed and live_runner.observed
    assert [str(event.event_id) for event in live_runner.observed[0]] == [
        str(event.event_id) for event in replay_runner.observed[0]
    ]
    assert [event.payload for event in live_runner.observed[0]] == [
        event.payload for event in replay_runner.observed[0]
    ]

    # Trace JSONL carries the replayed ingress as evidence.
    records = [
        json.loads(line)
        for line in (tmp_path / "replay.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    assert len(records[-1]["external_events"]) == 2

    # Mapping form (as read back from trace JSON) replays identically, and () suppresses drain.
    mapping_runner = _ObservingRunner()
    mapping_adapter = _ForbiddenDrainAdapter()
    mapping_engine = _engine(
        tmp_path,
        adapter=mapping_adapter,
        agents=["kael"],
        turn_runner=mapping_runner,
        name="mapping.jsonl",
    )
    try:
        mapped = await mapping_engine.run_tick(
            0,
            recorded_decisions={"kael": decision},
            recorded_external=[record.model_dump(mode="json") for record in live.external_events],
            deadline_ms=5000,
        )
        empty = await mapping_engine.run_tick(
            1,
            recorded_decisions={"kael": decision},
            recorded_external=(),
            deadline_ms=5000,
        )
    finally:
        mapping_engine.trace.close()
    assert mapping_adapter.drain_calls == 0
    assert mapped.external_events == live.external_events
    assert mapped.deterministic_digest() == live.deterministic_digest()
    assert empty.external_events == ()


async def test_replay_with_long_and_redacted_ingress_reproduces_payload_and_digest(
    tmp_path: Path,
) -> None:
    secret_summary = "Bearer supersecrettoken123456 incident on the north road"
    long_summary = "x" * (MAX_EXCERPT_CHARS + 36)
    rows = [
        {"agent_id": "kael", "summary": long_summary, "target_ids": ["marta"]},
        {"agent_id": "marta", "summary": secret_summary},
    ]
    decision = _decision("kael")
    live_runner = _ObservingRunner()
    live_engine = _engine(
        tmp_path,
        adapter=_RowAdapter(rows),
        agents=["kael"],
        turn_runner=live_runner,
        name="live-long.jsonl",
    )
    try:
        live = await live_engine.run_tick(
            0, recorded_decisions={"kael": decision}, deadline_ms=5000
        )
    finally:
        live_engine.trace.close()

    replay_runner = _ObservingRunner()
    replay_adapter = _ForbiddenDrainAdapter()
    replay_engine = _engine(
        tmp_path,
        adapter=replay_adapter,
        agents=["kael"],
        turn_runner=replay_runner,
        name="replay-long.jsonl",
    )
    try:
        replay = await replay_engine.run_tick(
            0,
            recorded_decisions={"kael": decision},
            recorded_external=live.external_events,
            deadline_ms=5000,
        )
    finally:
        replay_engine.trace.close()

    assert replay_adapter.drain_calls == 0
    assert replay.external_events == live.external_events
    assert replay.deterministic_digest() == live.deterministic_digest()
    assert live_runner.observed and replay_runner.observed
    assert [event.payload for event in live_runner.observed[0]] == [
        event.payload for event in replay_runner.observed[0]
    ]

    # The live queued payload is the bounded, redacted excerpt stored on the record.
    live_payloads = [event.payload for event in live_runner.observed[0]]
    assert live_payloads == [dict(record.payload) for record in live.external_events]
    long_excerpt = str(live_payloads[0]["summary"])
    assert len(long_excerpt) <= MAX_EXCERPT_CHARS
    secret_excerpt = str(live_payloads[1]["summary"])
    assert len(secret_excerpt) <= MAX_EXCERPT_CHARS
    assert "supersecrettoken123456" not in secret_excerpt
    assert "Bearer [REDACTED]" in secret_excerpt
