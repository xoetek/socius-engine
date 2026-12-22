"""D58 unit tests: driver lock, cursor read view, ingress receipts/idempotency, bindings, bundles."""

from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from socius_engine.api import (
    ClientBindingError,
    DriverLock,
    DriverLockError,
    IngressReason,
    SociusEngine,
    TraceCursor,
    TraceView,
    TraceViewError,
    create_engine,
    driver_lock_path,
    session_trace_path,
)
from socius_engine.api.adapter_loading import AdapterInfo
from socius_engine.api.binding import (
    E_AGENT_ALREADY_BOUND,
    E_CLIENT_ALREADY_BOUND,
    E_INVALID_BINDING,
    E_UNKNOWN_AGENT,
)
from socius_engine.api.engine import _RecordingAdapter
from socius_engine.api.session import (
    MANIFEST_FILE,
    SESSION_BUNDLE_VERSION,
    ClientBinding,
    SessionManifest,
    SessionTickDigest,
    fixture_sha256,
    prompt_manifest_sha256,
    write_session_bundle,
)
from socius_engine.api.view import iter_trace_reports
from socius_engine.cli.main import app
from socius_engine.config import Settings
from socius_engine.domain import (
    AgentTurnReport,
    ExternalEventReceipt,
    TickReport,
    WorldFixture,
)
from socius_engine.domain import (
    IngressReason as DomainIngressReason,
)
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter, deterministic_uuid
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"
RUNNER = CliRunner()


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


def _facade(
    tmp_path: Path,
    *,
    name: str = "trace.jsonl",
    session_id: str = "d58:unit",
    max_pending: int = 64,
    agents: tuple[str, ...] = (),
) -> SociusEngine:
    fixture = _fixture()
    adapter = NullAdapter()
    trace_path = tmp_path / name
    trace = TraceWriter(trace_path)
    tick_engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=list(agents),
        session_id=session_id,
        enable_planner=False,
    )
    try:
        return SociusEngine(
            settings=Settings(_env_file=None),
            fixture=fixture,
            adapter=adapter,
            adapter_info=AdapterInfo(
                name="null",
                source="builtin",
                protocol_version="1.0",
                capabilities=adapter.capabilities,
            ),
            session_id=session_id,
            next_tick=0,
            tick_engine=tick_engine,
            recording_adapter=_RecordingAdapter(adapter),
            trace=trace,
            seed=42,
            max_pending_external_events=max_pending,
        )
    except BaseException:
        trace.close()
        raise


def _report(tick: int, *, session: str = "s:1", graph_version: int = 1) -> TickReport:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    report = TickReport(
        session_id=session,
        tick_id=tick,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=max(0, graph_version - 1),
        graph_version_after=graph_version,
        agents=(AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1),),
        trace_id=f"{session}:tick:{tick}",
        started_at=now,
        finished_at=now,
    )
    return report.model_copy(update={"recorded_digest": report.deterministic_digest()})


def _write_trace(path: Path, reports: list[TickReport]) -> None:
    path.write_text(
        "".join(
            json.dumps(r.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":")) + "\n"
            for r in reports
        ),
        encoding="utf-8",
    )


def _lock_info(pid: int, *, host: str | None = None, session: str = "other") -> dict[str, Any]:
    return {
        "pid": pid,
        "host": socket.gethostname() if host is None else host,
        "session_id": session,
        "token": "other-token",
        "created_at": time.time(),
    }


def _dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


# -- A1: session driver lock ------------------------------------------------------------------


async def test_driver_lock_in_process_contention_release_and_context_manager(
    tmp_path: Path,
) -> None:
    trace_path = tmp_path / "session" / "trace.jsonl"
    lock_path = driver_lock_path(trace_path)
    assert lock_path == trace_path.parent / "trace.jsonl.lock"

    lock = DriverLock.acquire(trace_path, session_id="s:1")
    try:
        assert lock_path.is_file()
        info = json.loads(lock_path.read_text(encoding="utf-8"))
        assert info["pid"] == os.getpid()
        assert info["host"] == socket.gethostname()
        assert info["session_id"] == "s:1"
        with pytest.raises(DriverLockError, match="already driven"):
            DriverLock.acquire(trace_path, session_id="s:1")
    finally:
        lock.release()
    assert not lock_path.exists()
    # release is idempotent and a second driver may now acquire the same session trace.
    lock.release()
    with DriverLock.acquire(trace_path, session_id="s:1") as second:
        assert second.token != lock.token
        assert lock_path.is_file()
    assert not lock_path.exists()


async def test_driver_lock_file_contention_and_stale_recovery(tmp_path: Path) -> None:
    trace_path = tmp_path / "trace.jsonl"
    lock = driver_lock_path(trace_path)
    lock.parent.mkdir(parents=True, exist_ok=True)

    # A second-process-style lock file held by a live PID refuses the new driver.
    lock.write_text(json.dumps(_lock_info(os.getpid())), encoding="utf-8")
    with pytest.raises(DriverLockError, match="already driven"):
        DriverLock.acquire(trace_path, session_id="owned")
    assert lock.is_file()

    # A stale lock file (recorded PID is dead) is reclaimed.
    lock.write_text(json.dumps(_lock_info(_dead_pid())), encoding="utf-8")
    acquired = DriverLock.acquire(trace_path, session_id="owned")
    try:
        info = json.loads(lock.read_text(encoding="utf-8"))
        assert info["pid"] == os.getpid()
        assert info["session_id"] == "owned"
    finally:
        acquired.release()
    assert not lock.exists()

    # Malformed recent lock is treated as held; malformed old lock is reclaimed.
    lock.write_text("{not-json", encoding="utf-8")
    with pytest.raises(DriverLockError):
        DriverLock.acquire(trace_path, session_id="owned")
    old_time = time.time() - 3600
    os.utime(lock, (old_time, old_time))
    acquired = DriverLock.acquire(trace_path, session_id="owned")
    acquired.release()
    assert not lock.exists()

    # A JSON object missing host/pid is malformed metadata: recent = held, old = stale.
    lock.write_text(json.dumps({}), encoding="utf-8")
    with pytest.raises(DriverLockError):
        DriverLock.acquire(trace_path, session_id="owned")
    os.utime(lock, (old_time, old_time))
    acquired = DriverLock.acquire(trace_path, session_id="owned")
    acquired.release()
    assert not lock.exists()

    # A lock recorded on another host is treated as held (shared filesystem out of scope).
    lock.write_text(json.dumps(_lock_info(_dead_pid(), host="other-host")), encoding="utf-8")
    with pytest.raises(DriverLockError):
        DriverLock.acquire(trace_path, session_id="owned")
    lock.unlink()


async def test_driver_lock_real_second_process_contention(tmp_path: Path) -> None:
    trace_path = tmp_path / "trace.jsonl"
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(ROOT / "src"), env.get("PYTHONPATH")]))
    code = (
        "import sys\n"
        "from socius_engine.api.driver_lock import DriverLock\n"
        "lock = DriverLock.acquire(sys.argv[1], session_id='s:child')\n"
        "print('locked', flush=True)\n"
        "sys.stdin.readline()\n"
        "lock.release()\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", code, str(trace_path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    try:
        assert proc.stdout is not None and proc.stdin is not None
        line = proc.stdout.readline().strip()
        if line != "locked":
            stderr = proc.stderr.read() if proc.stderr is not None else ""
            raise AssertionError(f"child failed to lock: stdout={line!r} stderr={stderr!r}")
        with pytest.raises(DriverLockError, match="already driven"):
            DriverLock.acquire(trace_path, session_id="s:parent")
        proc.stdin.write("\n")
        proc.stdin.flush()
        assert proc.wait(timeout=10) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                with suppress(Exception):
                    stream.close()
    acquired = DriverLock.acquire(trace_path, session_id="s:parent")
    acquired.release()


async def test_socius_engine_takes_lock_and_cli_run_refuses_a_locked_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _facade(tmp_path, name="facade.jsonl", session_id="d58:lock")
    lock_path = driver_lock_path(engine.trace_path)
    assert lock_path.is_file()
    try:
        with pytest.raises(DriverLockError, match="already driven"):
            _facade(tmp_path, name="facade.jsonl", session_id="d58:lock")
        assert lock_path.is_file()
    finally:
        await engine.close()
    assert not lock_path.exists()
    replacement = _facade(tmp_path, name="facade.jsonl", session_id="d58:lock")
    await replacement.close()

    # CLI `socius run` acquires the same lock before wiring roles/DB.
    import socius_engine.cli.commands.run as run_mod

    def _forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("CLI run must refuse a locked session before opening roles")

    monkeypatch.setattr(run_mod, "open_role_connections", _forbidden)
    out = tmp_path / "cli"
    cli_trace = session_trace_path(
        out, scenario="demo", seed=42, session_id="run:42", legacy_default=True
    )
    cli_lock = driver_lock_path(cli_trace)
    cli_lock.parent.mkdir(parents=True, exist_ok=True)
    cli_lock.write_text(json.dumps(_lock_info(os.getpid(), session="run:42")), encoding="utf-8")
    result = RUNNER.invoke(
        app,
        [
            "run",
            "--scenario",
            "demo",
            "--ticks",
            "0",
            "--seed",
            "42",
            "--mock",
            "--out",
            str(out),
        ],
    )
    assert result.exit_code == 3, result.output
    output = result.output + getattr(result, "stderr", "")
    assert "driver lock error" in output
    help_result = RUNNER.invoke(app, ["run", "--help"])
    assert help_result.exit_code == 0
    assert "--session-id" in help_result.output


async def test_session_trace_paths_are_session_scoped() -> None:
    legacy = session_trace_path(
        "traces", scenario="demo", seed=42, session_id="run:42", legacy_default=True
    )
    default_scoped = session_trace_path("traces", scenario="demo", seed=42, session_id="run:42")
    other = session_trace_path("traces", scenario="demo", seed=42, session_id="session-a")
    another = session_trace_path("traces", scenario="demo", seed=42, session_id="session-b")
    assert legacy == Path("traces/demo-42/trace.jsonl")
    assert default_scoped != legacy
    assert {"run:42", "session-a", "session-b"} and len({default_scoped, other, another}) == 3
    assert other.name == "trace.jsonl"
    assert other.parent.parent == Path("traces/demo-42/sessions")
    # Same session id resolves deterministically to the same session-scoped path.
    assert other == session_trace_path("traces", scenario="demo", seed=42, session_id="session-a")
    for bad in ("", "   ", " padded "):
        with pytest.raises(ValueError):
            session_trace_path("traces", scenario="demo", seed=42, session_id=bad)


async def test_create_engine_and_worker_refuse_a_locked_session_before_wiring_roles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import socius_engine.api.engine as api_engine
    from socius_engine.api import worker

    trace_path = tmp_path / "locked.jsonl"
    lock = DriverLock.acquire(trace_path, session_id="worker:42")

    def _forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("a locked session must fail before open_role_connections")

    monkeypatch.setattr(api_engine, "open_role_connections", _forbidden)
    for bad_session in ("", "   ", " padded "):
        with pytest.raises(ValueError, match="session_id"):
            await create_engine(
                settings=Settings(_env_file=None),
                adapter="null",
                scenario="demo",
                seed=42,
                session_id=bad_session,
                trace_path=tmp_path / "bad-session.jsonl",
                mock=True,
            )
    try:
        with pytest.raises(DriverLockError, match="already driven"):
            await create_engine(
                settings=Settings(_env_file=None),
                adapter="null",
                scenario="demo",
                seed=42,
                session_id="worker:42",
                trace_path=trace_path,
                mock=True,
            )
        with pytest.raises(DriverLockError, match="already driven"):
            await worker.run_worker(
                settings=Settings(_env_file=None),
                ready_file=tmp_path / "worker.ready",
                interval_ms=0,
                max_ticks=1,
                adapter="null",
                trace_path=trace_path,
            )
    finally:
        lock.release()
    assert not driver_lock_path(trace_path).exists()


# -- A2: cursor read view ---------------------------------------------------------------------


async def test_trace_view_cursor_bounded_reads_visibility_and_identical_readers(
    tmp_path: Path,
) -> None:
    path = tmp_path / "trace.jsonl"
    _write_trace(path, [_report(t, session="s:1", graph_version=t + 1) for t in range(3)])

    with TraceView(path, session_id="s:1") as view_a, TraceView(path, session_id="s:1") as view_b:
        cursor = TraceCursor("s:1", -1)
        page_a = view_a.read_after(cursor, limit=2)
        page_b = view_b.read_after(cursor, limit=2)
        assert page_a == page_b
        assert [r.tick_id for r in page_a.rows] == [0, 1]
        assert page_a.has_more is True
        assert page_a.cursor == TraceCursor("s:1", 1)
        assert page_a.row_keys == ("s:1:tick:0", "s:1:tick:1")

        next_page = view_a.read_after(page_a.cursor, limit=2)
        assert [r.tick_id for r in next_page.rows] == [2]
        assert next_page.has_more is False
        assert next_page.cursor == TraceCursor("s:1", 2)
        assert view_a.read_after(next_page.cursor).rows == ()

        # Tuple cursor form is accepted; a different session cursor is a typed refusal.
        assert [r.tick_id for r in view_a.read_after(("s:1", 1), limit=1).rows] == [2]
        with pytest.raises(TraceViewError):
            view_a.read_after(TraceCursor("other", -1))
        with pytest.raises(TraceViewError):
            view_a.read_after(cursor, limit=0)
        with pytest.raises(TraceViewError):
            TraceCursor("s:1", -2)

        # Bounded read: a corrupt row past the requested limit is not parsed yet.
        corrupt = tmp_path / "bounded.jsonl"
        _write_trace(corrupt, [_report(0, session="s:1"), _report(1, session="s:1")])
        with corrupt.open("a", encoding="utf-8") as handle:
            handle.write("{not-json\n")
        with TraceView(corrupt, session_id="s:1") as bounded_view:
            first_page = bounded_view.read_after(("s:1", -1), limit=1)
            assert [r.tick_id for r in first_page.rows] == [0]
            assert first_page.has_more is True
            with pytest.raises(TraceViewError):
                bounded_view.read_after(first_page.cursor, limit=10)

        # Invisible until the newline-terminated line is flushed: a partial trailing line is ignored.
        line = json.dumps(
            _report(3, session="s:1", graph_version=4).model_dump(mode="json"),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        with path.open("a", encoding="utf-8") as handle:
            handle.write(line[: len(line) // 2])
        assert view_a.read_after(TraceCursor("s:1", 2)).rows == ()
        with path.open("a", encoding="utf-8") as handle:
            handle.write(line[len(line) // 2 :] + "\n")
        visible = view_a.read_after(TraceCursor("s:1", 2))
        assert [r.tick_id for r in visible.rows] == [3]
        assert visible.cursor == TraceCursor("s:1", 3)


async def test_trace_view_world_state_snapshot_and_rewrite_reopen(tmp_path: Path) -> None:
    path = tmp_path / "trace.jsonl"
    with TraceView(path, session_id="s:1") as empty_view:
        snapshot = empty_view.world_state()
        assert snapshot.tick == -1
        assert snapshot.graph_version == 0
        assert snapshot.trace_id is None

    _write_trace(path, [_report(0, session="s:1", graph_version=3)])
    with TraceView(path, session_id="s:1") as view:
        snap = view.world_state()
        assert snap.tick == 0
        assert snap.graph_version == 3
        assert snap.trace_id == "s:1:tick:0"
        first = view.read_after(("s:1", -1), limit=1)
        assert [r.tick_id for r in first.rows] == [0]
        assert first.reopened is False

        # A rewrite (rewind unlinks/recreates, here modeled as atomic replace) changes the inode;
        # the reader reopens the stream and continues from the cursor.
        replacement = tmp_path / "replacement.jsonl"
        _write_trace(
            replacement,
            [
                _report(0, session="s:1", graph_version=3),
                _report(1, session="s:1", graph_version=4),
                _report(2, session="s:1", graph_version=5),
            ],
        )
        os.replace(replacement, path)
        rewritten = view.read_after(first.cursor, limit=10)
        assert [r.tick_id for r in rewritten.rows] == [1, 2]
        assert rewritten.reopened is True
        assert view.reopen_count == 1
        # A later read on the same (new) inode is not reported as reopened again.
        after = view.read_after(rewritten.cursor, limit=10)
        assert after.rows == ()
        assert after.reopened is False
        assert view.world_state().tick == 2
        assert view.world_state().graph_version == 5


async def test_slow_or_absent_reader_cannot_stall_ticks_and_reads_identical_rows(
    tmp_path: Path,
) -> None:
    trace_path = tmp_path / "engine-trace.jsonl"
    trace = TraceWriter(trace_path)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[],
        session_id="d58:view",
        enable_planner=False,
    )
    try:
        await engine.run_tick(0)
        with TraceView(trace_path, session_id="d58:view") as reader_a:
            first = reader_a.read_after(("d58:view", -1), limit=1)
            assert [r.tick_id for r in first.rows] == [0]

            # No reader drain happens on the tick path: two more ticks complete while readers
            # are absent/slow (bounded by a timeout), then both readers catch up from the cursor.
            await asyncio.wait_for(engine.run_tick(1), timeout=2)
            await asyncio.wait_for(engine.run_tick(2), timeout=2)

            page_a = reader_a.read_after(first.cursor, limit=10)
            with TraceView(trace_path, session_id="d58:view") as reader_b:
                page_b = reader_b.read_after(first.cursor, limit=10)
            assert [r.tick_id for r in page_a.rows] == [1, 2]
            assert page_a.rows == page_b.rows
            assert page_a.cursor == TraceCursor("d58:view", 2)
            assert reader_a.world_state().tick == 2
    finally:
        trace.close()


async def test_iter_trace_reports_is_bounded_and_cli_view_streams_from_cursor(
    tmp_path: Path,
) -> None:
    path = tmp_path / "trace.jsonl"
    lines = [
        json.dumps(_report(t, session="s:1").model_dump(mode="json"), ensure_ascii=False)
        for t in range(5)
    ]
    # A malformed complete line after the bound must not be parsed when limit stops reading.
    path.write_text(
        "\n".join([lines[0], lines[1], "{not-json", *lines[2:]]) + "\n", encoding="utf-8"
    )
    bounded = list(iter_trace_reports(path, limit=2))
    assert [r.tick_id for r in bounded] == [0, 1]
    with pytest.raises(TraceViewError):
        list(iter_trace_reports(path, limit=3))

    clean = tmp_path / "clean.jsonl"
    _write_trace(
        clean,
        [_report(t, session="s:1", graph_version=t + 1) for t in range(5)],
    )
    ranged = list(iter_trace_reports(clean, from_tick=2, limit=2))
    assert [r.tick_id for r in ranged] == [2, 3]
    assert list(iter_trace_reports(clean, limit=0)) == []

    result = RUNNER.invoke(
        app,
        ["view", str(clean), "--from-tick", "2", "--limit", "2", "--json"],
    )
    assert result.exit_code == 0, result.output
    parsed = json.loads(result.output)
    assert [row["tick_id"] for row in parsed] == [2, 3]
    tail = RUNNER.invoke(app, ["view", str(clean), "--limit", "2", "--json"])
    assert tail.exit_code == 0, tail.output
    assert [row["tick_id"] for row in json.loads(tail.output)] == [3, 4]
    zero_tail = RUNNER.invoke(app, ["view", str(clean), "--limit", "0", "--json"])
    assert zero_tail.exit_code == 0, zero_tail.output
    assert json.loads(zero_tail.output) == []
    tick_result = RUNNER.invoke(app, ["view", str(clean), "--tick", "4"])
    assert tick_result.exit_code == 0
    assert "tick 4" in tick_result.output


# -- A3: client ingress identity, idempotency, receipts, bounds -------------------------------


async def test_submit_external_event_receipts_fifo_bounds_and_recorded_evidence(
    tmp_path: Path,
) -> None:
    engine = _facade(tmp_path, max_pending=3, session_id="d58:ingress")
    try:
        bad_client = engine.submit_external_event(summary="x", client_id="   ", idempotency_key="k")
        assert bad_client.status == "rejected"
        assert bad_client.reason == DomainIngressReason.INVALID_CLIENT_ID
        bad_key = engine.submit_external_event(summary="x", client_id="alice", idempotency_key="")
        assert bad_key.status == "rejected"
        assert bad_key.reason == DomainIngressReason.INVALID_IDEMPOTENCY_KEY

        a1 = engine.submit_external_event(
            summary="A1", actor_id="kael", client_id="alice", idempotency_key="k1"
        )
        assert a1.status == "accepted" and a1.reason is None and a1.queue_depth == 1
        b1 = engine.submit_external_event(
            summary="B1", actor_id="marta", client_id="bob", idempotency_key="b1"
        )
        assert b1.status == "accepted"
        dup_pending = engine.submit_external_event(
            summary="A1 again", actor_id="kael", client_id="alice", idempotency_key="k1"
        )
        assert dup_pending.status == "duplicate"
        assert dup_pending.reason == DomainIngressReason.DUPLICATE_IDEMPOTENCY_KEY
        assert dup_pending.queue_depth == 2
        a2 = engine.submit_external_event(
            summary="A2", actor_id="kael", client_id="alice", idempotency_key="k2"
        )
        assert a2.status == "accepted"
        overflow = engine.submit_external_event(
            summary="A3", actor_id="kael", client_id="alice", idempotency_key="k3"
        )
        assert overflow.status == "deferred"
        assert overflow.reason == DomainIngressReason.QUEUE_FULL
        assert overflow.queue_depth == 3

        report = await engine.step()
        assert report.tick_id == 0
        assert [record.payload["summary"] for record in report.external_events] == [
            "A1",
            "B1",
            "A2",
        ]
        assert [record.client_id for record in report.external_events] == [
            "alice",
            "bob",
            "alice",
        ]
        assert [record.idempotency_key for record in report.external_events] == [
            "k1",
            "b1",
            "k2",
        ]
        assert [record.ordinal for record in report.external_events] == [0, 1, 2]
        assert [receipt.status for receipt in report.ingress_outcomes] == [
            "rejected",
            "rejected",
            "accepted",
            "accepted",
            "duplicate",
            "accepted",
            "deferred",
        ]
        assert report.ingress_outcomes[4].reason == DomainIngressReason.DUPLICATE_IDEMPOTENCY_KEY

        # Canonical payload includes client_id only for new callers: event id is reproducible.
        canonical = json.dumps(
            {
                "actor_id": "kael",
                "client_id": "alice",
                "location_id": None,
                "summary": "A1",
                "target_ids": [],
            },
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        assert str(report.external_events[0].event_id) == deterministic_uuid(
            "d58:ingress", "0", "0", canonical
        )

        # Duplicate after the tick returns the original event identity and creates no new event.
        dup_after = engine.submit_external_event(
            summary="anything", client_id="alice", idempotency_key="k1"
        )
        assert dup_after.status == "duplicate"
        assert dup_after.event_id == report.external_events[0].event_id
        assert dup_after.tick_id == 0
        second = await engine.step()
        assert second.external_events == ()
        assert [receipt.status for receipt in second.ingress_outcomes] == ["duplicate"]
        assert second.ingress_outcomes[0].event_id == report.external_events[0].event_id
    finally:
        await engine.close()


async def test_ingress_outcome_journal_is_bounded_with_explicit_suppressed_count(
    tmp_path: Path,
) -> None:
    engine = _facade(tmp_path, max_pending=3, session_id="d58:journal")
    try:
        for _ in range(140):
            receipt = engine.submit_external_event(
                summary="x", client_id="   ", idempotency_key="k"
            )
            assert receipt.status == "rejected"
        report = await engine.step()
        assert len(report.ingress_outcomes) == 128
        assert report.ingress_outcomes_suppressed == 12
        assert all(r.status == "rejected" for r in report.ingress_outcomes)
        second = await engine.step()
        assert second.ingress_outcomes == ()
        assert second.ingress_outcomes_suppressed == 0
    finally:
        await engine.close()


async def test_old_callers_canonical_event_id_and_digest_unchanged_by_d58(
    tmp_path: Path,
) -> None:
    engine = _facade(tmp_path, session_id="d58:compat")
    try:
        receipt = engine.submit_external_event(
            summary="legacy", actor_id="kael", target_ids=("marta",), location_id="rynek"
        )
        assert receipt.status == "accepted"
        assert receipt.client_id is None and receipt.idempotency_key is None
        report = await engine.step()
        record = report.external_events[0]
        canonical = json.dumps(
            {
                "actor_id": "kael",
                "location_id": "rynek",
                "summary": "legacy",
                "target_ids": ["marta"],
            },
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        assert record.client_id is None and record.idempotency_key is None
        assert str(record.event_id) == deterministic_uuid("d58:compat", "0", "0", canonical)
        enriched = report.model_copy(
            update={
                "ingress_outcomes": (
                    ExternalEventReceipt(
                        status="accepted",
                        reason=IngressReason.QUEUE_FULL,
                    ),
                )
            }
        )
        assert enriched.deterministic_digest() == report.deterministic_digest()
    finally:
        await engine.close()


async def test_idempotency_survives_reconnect_from_the_trace_file(tmp_path: Path) -> None:
    trace_name = "reconnect.jsonl"
    first = _facade(tmp_path, name=trace_name, session_id="d58:reconnect")
    try:
        accepted = first.submit_external_event(
            summary="persist me", actor_id="kael", client_id="alice", idempotency_key="k1"
        )
        assert accepted.status == "accepted"
        report = await first.step()
        original_event_id = report.external_events[0].event_id
    finally:
        await first.close()

    second = _facade(tmp_path, name=trace_name, session_id="d58:reconnect")
    try:
        duplicate = second.submit_external_event(
            summary="persist me", actor_id="kael", client_id="alice", idempotency_key="k1"
        )
        assert duplicate.status == "duplicate"
        assert duplicate.reason == DomainIngressReason.DUPLICATE_IDEMPOTENCY_KEY
        assert duplicate.event_id == original_event_id
        assert duplicate.tick_id == 0
        next_report = await second.step()
        assert next_report.external_events == ()
        assert [receipt.status for receipt in next_report.ingress_outcomes] == ["duplicate"]
    finally:
        await second.close()


# -- A4: client identity != agent identity, bindings, bundles ---------------------------------


async def test_bind_client_registry_conflicts_spectator_and_unbind(tmp_path: Path) -> None:
    engine = _facade(tmp_path, session_id="d58:bind")
    try:
        binding = engine.bind_client("alice", "kael")
        assert binding == ClientBinding(client_id="alice", agent_id="kael")
        assert engine.binding_for_client("alice") == "kael"
        assert engine.client_for_agent("kael") == "alice"
        # Same pair is idempotent; cross conflicts are typed refusals.
        assert engine.bind_client("alice", "kael") == binding
        with pytest.raises(ClientBindingError) as client_conflict:
            engine.bind_client("alice", "barris")
        assert client_conflict.value.code == E_CLIENT_ALREADY_BOUND
        with pytest.raises(ClientBindingError) as agent_conflict:
            engine.bind_client("bob", "kael")
        assert agent_conflict.value.code == E_AGENT_ALREADY_BOUND
        with pytest.raises(ClientBindingError) as unknown:
            engine.bind_client("bob", "nobody")
        assert unknown.value.code == E_UNKNOWN_AGENT
        with pytest.raises(ClientBindingError) as invalid:
            engine.bind_client("   ", "barris")
        assert invalid.value.code == E_INVALID_BINDING
        assert engine.bindings == (binding,)

        # Spectator: no binding, but may still submit external events as a client_id.
        assert engine.binding_for_client("spectator") is None
        receipt = engine.submit_external_event(
            summary="spectator signal", client_id="spectator", idempotency_key="s1"
        )
        assert receipt.status == "accepted"
        assert all(b.client_id != "spectator" for b in engine.bindings)
        assert "spectator" not in {agent.key for agent in engine.fixture.agents}

        released = engine.unbind("alice")
        assert released == binding
        assert engine.binding_for_client("alice") is None
        assert engine.client_for_agent("kael") is None
        assert engine.unbind("alice") is None
        assert engine.bind_client("bob", "kael").client_id == "bob"
        report = await engine.step()
        assert [record.client_id for record in report.external_events] == ["spectator"]
    finally:
        await engine.close()


async def test_save_session_persists_bindings_and_rewind_refuses_bad_bindings_before_reset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import socius_engine.api.engine as api_engine

    engine = _facade(tmp_path, session_id="d58:bundle")
    try:
        engine.bind_client("alice", "kael")
        await engine.step()
        bundle = tmp_path / "bundle"
        await engine.save_session(bundle)
        manifest_data = json.loads((bundle / MANIFEST_FILE).read_text(encoding="utf-8"))
        assert manifest_data["client_bindings"] == [{"client_id": "alice", "agent_id": "kael"}]

        reset_calls: list[str] = []

        async def _fake_reset(*args: Any, **kwargs: Any) -> None:
            reset_calls.append("reset")

        monkeypatch.setattr(api_engine, "reset_world", _fake_reset)
        bad_cases = {
            "conflict-agent": (
                [
                    {"client_id": "alice", "agent_id": "kael"},
                    {"client_id": "bob", "agent_id": "kael"},
                ],
                E_AGENT_ALREADY_BOUND,
            ),
            "conflict-client": (
                [
                    {"client_id": "alice", "agent_id": "kael"},
                    {"client_id": "alice", "agent_id": "barris"},
                ],
                E_CLIENT_ALREADY_BOUND,
            ),
            "dangling-agent": (
                [{"client_id": "alice", "agent_id": "nobody"}],
                E_UNKNOWN_AGENT,
            ),
        }
        for name, (bindings, code) in bad_cases.items():
            tampered = tmp_path / name
            tampered.mkdir()
            for item in bundle.iterdir():
                (tampered / item.name).write_bytes(item.read_bytes())
            data = dict(manifest_data)
            data["client_bindings"] = bindings
            (tampered / MANIFEST_FILE).write_text(json.dumps(data), encoding="utf-8")
            with pytest.raises(ClientBindingError) as excinfo:
                await engine.rewind(0, session_dir=tampered)
            assert excinfo.value.code == code
        assert reset_calls == []
    finally:
        await engine.close()


async def test_write_session_bundle_is_atomic_and_leaves_no_partial_or_temp_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import socius_engine.api.session as session_mod

    report = _report(0, session="d58:atomic", graph_version=1)
    fixture = _fixture()
    manifest = SessionManifest(
        bundle_version=SESSION_BUNDLE_VERSION,
        fixture_sha256=fixture_sha256(fixture),
        seed=42,
        session_id="d58:atomic",
        profile={"interactive": False},
        prompt_manifest_sha256=await prompt_manifest_sha256(),
        last_tick=0,
        tick_digests=(
            SessionTickDigest(tick_id=0, deterministic_digest=report.deterministic_digest()),
        ),
    )
    root = tmp_path / "bundle"
    write_session_bundle(
        root,
        manifest=manifest,
        reports=[report],
        decisions={0: {}},
        degraded_reports={0: {}},
        external={0: ()},
    )
    original = {p.name: p.read_bytes() for p in root.iterdir()}
    assert set(original) == {
        "manifest.json",
        "trace.jsonl",
        "decisions.jsonl",
        "external_events.jsonl",
    }

    replace_calls: list[str] = []
    real_replace = session_mod.os.replace

    def _failing_replace(src: Any, dst: Any) -> None:
        replace_calls.append(Path(dst).name)
        raise OSError("simulated rename crash")

    monkeypatch.setattr(session_mod.os, "replace", _failing_replace)
    with pytest.raises(OSError, match="simulated rename crash"):
        write_session_bundle(
            root,
            manifest=manifest,
            reports=[report],
            decisions={0: {"kael": {"changed": True}}},  # type: ignore[dict-item]
            degraded_reports={0: {}},
            external={0: ()},
        )
    assert replace_calls == ["trace.jsonl"]
    # Nothing partial was renamed in and the failed temp file was cleaned up.
    assert {p.name: p.read_bytes() for p in root.iterdir()} == original

    monkeypatch.setattr(session_mod.os, "replace", real_replace)
    recorded: list[str] = []

    def _recording_replace(src: Any, dst: Any) -> None:
        recorded.append(Path(dst).name)
        real_replace(src, dst)

    monkeypatch.setattr(session_mod.os, "replace", _recording_replace)
    write_session_bundle(
        root,
        manifest=manifest,
        reports=[report],
        decisions={0: {}},
        degraded_reports={0: {}},
        external={0: ()},
    )
    assert recorded == ["trace.jsonl", "decisions.jsonl", "external_events.jsonl", "manifest.json"]
    assert sorted(p.name for p in root.iterdir()) == sorted(original)
