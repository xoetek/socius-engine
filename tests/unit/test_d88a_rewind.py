"""D88-a: live rewind-and-continue for the demo bridge and both views.

No DB, no network, no LLM: the live stepping loop is driven on a background asyncio loop with a
fake engine exposing ``save_session``/``rewind``/``step``/``bind_client``/``submit_player_*``;
the bridge's real HTTP handler is driven in-process over an in-memory transport (as in D87/D88).
The trace-rewrite test replaces the trace file atomically so ``TraceView`` sees a new inode.
"""

from __future__ import annotations

import asyncio
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from socius_engine.api import SessionError, SessionIntegrityError
from socius_engine.config import Settings
from socius_engine.domain import AgentTurnReport, CognitiveState, PlayerReceipt, TickReport

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = ROOT / "examples" / "bridge" / "server.py"
TOWN2D_PATH = ROOT / "examples" / "town2d" / "index.html"
SOCIETY_PATH = ROOT / "examples" / "society" / "index.html"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _load_bridge() -> Any:
    spec = importlib.util.spec_from_file_location("d88a_demo_bridge", BRIDGE_PATH)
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


def _report(tick: int, session_id: str = "sess-d88a") -> TickReport:
    return TickReport(
        session_id=session_id,
        tick_id=tick,
        status="COMMIT",
        ticks_per_day=20,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        cognitive_active=0,
        tick_duration_ms=1,
        trace_id=f"{session_id}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
    )


class _FakeConnection:
    """In-process transport for the real ``BaseHTTPRequestHandler`` (no socket bind)."""

    def __init__(self, raw_request: bytes) -> None:
        self._reader = io.BytesIO(raw_request)
        self.written = bytearray()

    def makefile(self, mode: str, buffering: int = -1) -> Any:
        del buffering
        if "r" in mode:
            return self._reader
        outer = self

        class _Writer(io.BytesIO):
            def write(self, data: bytes) -> int:
                outer.written.extend(data)
                return len(data)

            def flush(self) -> None:
                return None

        return _Writer()

    def sendall(self, data: bytes) -> None:
        self.written.extend(data)

    def close(self) -> None:
        return None


class _FakeServer:
    server_name = "127.0.0.1"
    server_port = 0

    def __init__(self, demo_bridge: Any) -> None:
        self.bridge = demo_bridge


class _Http:
    """Drives the bridge's real HTTP handler in-process without binding a socket."""

    def __init__(self, demo_bridge: Any) -> None:
        self.bridge = demo_bridge

    def get_json(self, path: str) -> tuple[int, Any]:
        status, _content_type, payload = self._raw("GET", path, body=b"", headers={})
        return status, json.loads(payload.decode("utf-8"))

    def post_json(self, path: str, payload: Any) -> tuple[int, Any]:
        body = json.dumps(payload).encode("utf-8")
        status, _content_type, data = self._raw(
            "POST", path, body=body, headers={"Content-Type": "application/json"}
        )
        return status, json.loads(data.decode("utf-8"))

    def _raw(
        self,
        method: str,
        path: str,
        *,
        body: bytes,
        headers: dict[str, str],
    ) -> tuple[int, str, bytes]:
        header_lines = [
            f"{method} {path} HTTP/1.1",
            "Host: 127.0.0.1",
            "Connection: close",
            f"Content-Length: {len(body)}",
        ]
        header_lines.extend(f"{key}: {value}" for key, value in headers.items())
        raw_request = ("\r\n".join(header_lines) + "\r\n\r\n").encode("utf-8") + body
        connection = _FakeConnection(raw_request)
        bridge._BridgeHandler(connection, ("127.0.0.1", 0), _FakeServer(self.bridge))
        response = bytes(connection.written)
        head, separator, payload = response.partition(b"\r\n\r\n")
        assert separator, response[:200]
        lines = head.decode("utf-8").split("\r\n")
        status = int(lines[0].split()[1])
        parsed_headers: dict[str, str] = {}
        for line in lines[1:]:
            key, _, value = line.partition(":")
            parsed_headers[key.strip().lower()] = value.strip()
        length = parsed_headers.get("content-length")
        if length is not None:
            payload = payload[: int(length)]
        return status, parsed_headers.get("content-type", ""), payload


class _FakeRewindEngine:
    """Fake live engine with save_session/rewind/step and participant submission hooks."""

    def __init__(
        self,
        trace_path: Path | None = None,
        *,
        session_id: str = "sess-d88a",
        delay: float = 0.02,
        fail_with: Exception | None = None,
    ) -> None:
        self.trace_path = Path(trace_path) if trace_path is not None else None
        self.session_id = session_id
        self.delay = delay
        self.fail_with = fail_with
        self.next_tick = 0
        self.step_ticks: list[int] = []
        self.saved_dirs: list[Path] = []
        self.rewinds: list[tuple[int, Path | None]] = []
        self.messages: list[tuple[str, str, str, bool]] = []
        self.actions: list[dict[str, Any]] = []
        self.bindings: list[tuple[str, str]] = []
        self.in_flight = False
        self.in_flight_at_save: bool | None = None

    def _report(self, tick: int) -> TickReport:
        return _report(tick, self.session_id)

    def bind_client(self, client_id: str, agent_id: str) -> None:
        self.bindings.append((client_id, agent_id))

    async def step(self, *, deadline_ms: int = 5000) -> None:
        del deadline_ms
        self.in_flight = True
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            tick = self.next_tick
            self.next_tick += 1
            self.step_ticks.append(tick)
            if self.trace_path is not None:
                self.trace_path.parent.mkdir(parents=True, exist_ok=True)
                with self.trace_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(self._report(tick).model_dump(mode="json")) + "\n")
        finally:
            self.in_flight = False

    async def save_session(self, directory: Path | str) -> Path:
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        self.in_flight_at_save = self.in_flight
        (path / "manifest.json").write_text('{"bundle_version": 1}\n', encoding="utf-8")
        self.saved_dirs.append(path)
        return path

    async def rewind(
        self,
        tick: int,
        *,
        session_dir: Path | str | None = None,
        deadline_ms: int = 5000,
    ) -> TickReport:
        del deadline_ms
        directory = Path(session_dir) if session_dir is not None else None
        self.rewinds.append((tick, directory))
        if self.fail_with is not None:
            raise self.fail_with
        self.next_tick = tick + 1
        if self.trace_path is not None:
            reports = [self._report(t) for t in range(tick + 1)]
            replacement = self.trace_path.with_name(self.trace_path.name + ".rewrite")
            replacement.write_text(
                "\n".join(json.dumps(r.model_dump(mode="json")) for r in reports) + "\n",
                encoding="utf-8",
            )
            os.replace(replacement, self.trace_path)
        return self._report(tick)

    async def submit_player_message(
        self, client_id: str, target_agent_id: str, message: str, *, private: bool = False
    ) -> PlayerReceipt:
        self.messages.append((client_id, target_agent_id, message, private))
        return PlayerReceipt(
            kind="dialogue",
            player_id=client_id,
            agent_id="agent_0000",
            status="accepted",
            queued=True,
        )

    async def submit_player_action(
        self,
        client_id: str,
        action: dict[str, Any],
        *,
        agent_id: str | None = None,
        private: bool = False,
    ) -> PlayerReceipt:
        del agent_id, private
        self.actions.append(dict(action))
        return PlayerReceipt(
            kind="action",
            player_id=client_id,
            agent_id="agent_0000",
            status="accepted",
            queued=True,
        )


def _make_bridge(
    tmp_path: Path,
    *,
    trace_path: Path | None = None,
    session_id: str = "sess-d88a",
    session_dir: Path | None = None,
) -> Any:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    return bridge.DemoBridge(
        mode="live",
        trace_path=trace_path if trace_path is not None else tmp_path / "live-trace.jsonl",
        session_id=session_id,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
        player="alice",
        agent="agent_0000",
        session_dir=session_dir,
    )


def _start_live(
    tmp_path: Path, engine: _FakeRewindEngine
) -> tuple[Any, _Http, asyncio.AbstractEventLoop, Any, threading.Thread]:
    demo_bridge = _make_bridge(tmp_path, trace_path=engine.trace_path, session_id=engine.session_id)
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    demo_bridge.attach_engine(engine, loop)
    future = asyncio.run_coroutine_threadsafe(
        bridge.run_stepping_loop(
            engine, demo_bridge, deadline_ms=1000, tick_pause=0.005, max_ticks=0
        ),
        loop,
    )
    return demo_bridge, _Http(demo_bridge), loop, future, thread


def _wait_until(predicate: Any, *, timeout: float = 4.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("condition not reached before timeout")


def _health(client: _Http) -> dict[str, Any]:
    status, payload = client.get_json("/api/health")
    assert status == 200
    return payload


def _shutdown(
    loop: asyncio.AbstractEventLoop,
    thread: threading.Thread,
    future: Any,
    demo_bridge: Any,
) -> None:
    task = getattr(demo_bridge, "_restart_task", None)

    def cleanup() -> None:
        if task is not None and not task.done():
            task.cancel()
        if future is not None and not future.done():
            future.cancel()
        loop.stop()

    loop.call_soon_threadsafe(cleanup)
    thread.join(timeout=3)
    if not loop.is_closed():
        loop.close()
    demo_bridge.close()


def test_rewind_from_running_waits_pauses_saves_and_replays_then_paused_rewind(
    tmp_path: Path,
) -> None:
    trace_path = tmp_path / "live-trace.jsonl"
    engine = _FakeRewindEngine(trace_path, delay=0.03)
    demo_bridge, client, loop, future, thread = _start_live(tmp_path, engine)
    try:
        _wait_until(lambda: _health(client)["ticks_completed"] >= 3)
        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 1})
        assert status == 200
        assert payload["ok"] is True
        state = payload["state"]
        assert state["paused"] is True
        assert state["stopped"] is False
        assert state["ticks_completed"] == 2
        assert state["rewind_count"] == 1
        assert state["tick"] == 1
        expected_dir = trace_path.parent / "session"
        assert len(engine.saved_dirs) == 1
        assert engine.saved_dirs[0] == expected_dir
        assert expected_dir.is_dir() and (expected_dir / "manifest.json").is_file()
        assert engine.in_flight_at_save is False
        assert engine.rewinds == [(1, expected_dir)]
        assert engine.next_tick == 2
        health = _health(client)
        assert health["paused"] is True
        assert health["stopped"] is False
        assert health["stopped_reason"] is None
        assert health["ticks_completed"] == 2
        assert health["rewind_count"] == 1
        assert health["tick"] == 1
        steps_at_rewind = len(engine.step_ticks)
        time.sleep(0.12)
        assert len(engine.step_ticks) == steps_at_rewind  # paused: no ticks after rewind

        # say/act keep working while paused after a rewind (queued for the next tick).
        status, receipt = client.post_json("/api/say", {"target": "agent_0001", "message": "Cześć"})
        assert status == 200 and receipt["queued"] is True
        assert engine.messages == [("alice", "agent_0001", "Cześć", False)]
        status, receipt = client.post_json("/api/act", {"action": {"type": "WAIT"}})
        assert status == 200 and receipt["queued"] is True
        assert engine.actions[0]["type"] == "WAIT"

        # A second rewind from paused works, refreshes the same bundle dir and increments count.
        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 0})
        assert status == 200
        assert payload["state"]["paused"] is True
        assert payload["state"]["ticks_completed"] == 1
        assert payload["state"]["rewind_count"] == 2
        assert payload["state"]["tick"] == 0
        assert engine.saved_dirs == [expected_dir, expected_dir]
        assert engine.rewinds == [(1, expected_dir), (0, expected_dir)]
        assert _health(client)["tick"] == 0
        assert _health(client)["rewind_count"] == 2
    finally:
        _shutdown(loop, thread, future, demo_bridge)


def test_step_and_resume_after_rewind_continue_at_n_plus_1(tmp_path: Path) -> None:
    trace_path = tmp_path / "live-trace.jsonl"
    engine = _FakeRewindEngine(trace_path, delay=0.02)
    demo_bridge, client, loop, future, thread = _start_live(tmp_path, engine)
    try:
        _wait_until(lambda: _health(client)["ticks_completed"] >= 3)
        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 1})
        assert status == 200 and payload["state"]["paused"] is True
        assert engine.next_tick == 2
        steps_before = len(engine.step_ticks)

        status, payload = client.post_json("/api/control", {"action": "step"})
        assert status == 200 and payload["state"]["paused"] is True
        _wait_until(lambda: len(engine.step_ticks) == steps_before + 1)
        assert engine.step_ticks[-1] == 2
        assert engine.next_tick == 3
        _wait_until(lambda: _health(client)["ticks_completed"] == 3)
        assert _health(client)["paused"] is True

        status, payload = client.post_json("/api/control", {"action": "resume"})
        assert status == 200 and payload["state"]["paused"] is False
        _wait_until(lambda: len(engine.step_ticks) >= steps_before + 2)
        assert engine.step_ticks[steps_before : steps_before + 2] == [2, 3]
        status, _payload = client.post_json("/api/control", {"action": "pause"})
        assert status == 200
        _wait_until(lambda: _health(client)["paused"] is True)
    finally:
        _shutdown(loop, thread, future, demo_bridge)


def test_rewind_from_stopped_leaves_bridge_paused_and_paused_rewind_works(
    tmp_path: Path,
) -> None:
    trace_path = tmp_path / "live-trace.jsonl"
    engine = _FakeRewindEngine(trace_path, delay=0.01)
    demo_bridge, client, loop, future, thread = _start_live(tmp_path, engine)
    try:
        _wait_until(lambda: _health(client)["ticks_completed"] >= 3)
        status, payload = client.post_json("/api/control", {"action": "stop"})
        assert status == 200 and payload["state"]["stopped"] is True
        assert future.result(timeout=4) >= 1
        _wait_until(lambda: _health(client)["running"] is False)
        assert _health(client)["stopped"] is True

        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 1})
        assert status == 200
        state = payload["state"]
        assert state["paused"] is True
        assert state["stopped"] is False
        assert state["ticks_completed"] == 2
        assert state["rewind_count"] == 1
        health = _health(client)
        assert health["paused"] is True
        assert health["stopped"] is False
        assert health["stopped_reason"] is None
        assert health["ticks_completed"] == 2
        assert health["tick"] == 1
        _wait_until(lambda: _health(client)["running"] is True)

        steps_before = len(engine.step_ticks)
        status, payload = client.post_json("/api/control", {"action": "step"})
        assert status == 200 and payload["state"]["paused"] is True
        _wait_until(lambda: len(engine.step_ticks) == steps_before + 1)
        assert engine.step_ticks[-1] == 2
        assert engine.next_tick == 3
        _wait_until(lambda: _health(client)["ticks_completed"] == 3)
        assert _health(client)["paused"] is True

        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 0})
        assert status == 200
        assert payload["state"]["paused"] is True
        assert payload["state"]["ticks_completed"] == 1
        assert payload["state"]["rewind_count"] == 2
        assert _health(client)["tick"] == 0
    finally:
        _shutdown(loop, thread, future, demo_bridge)


def test_rewind_tick_validation_and_replay_mode(tmp_path: Path) -> None:
    trace_path = tmp_path / "live-trace.jsonl"
    engine = _FakeRewindEngine(trace_path, delay=0.01)
    demo_bridge, client, loop, future, thread = _start_live(tmp_path, engine)
    try:
        _wait_until(lambda: _health(client)["ticks_completed"] >= 3)
        status, _payload = client.post_json("/api/control", {"action": "pause"})
        assert status == 200
        _wait_until(lambda: _health(client)["paused"] is True)
        time.sleep(0.08)
        completed = _health(client)["ticks_completed"]
        assert completed >= 2

        for payload in (
            {"action": "rewind"},
            {"action": "rewind", "tick": None},
            {"action": "rewind", "tick": "1"},
            {"action": "rewind", "tick": 1.5},
            {"action": "rewind", "tick": True},
            {"action": "rewind", "tick": [1]},
        ):
            status, error = client.post_json("/api/control", payload)
            assert status == 400, payload
            assert error["error"] == "bad_tick", payload

        for out_of_range in (-1, completed, completed + 5):
            status, error = client.post_json(
                "/api/control", {"action": "rewind", "tick": out_of_range}
            )
            assert status == 409, out_of_range
            assert error["error"] == "tick_out_of_range", out_of_range
        assert engine.rewinds == []
    finally:
        _shutdown(loop, thread, future, demo_bridge)

    # Replay mode refuses rewind with replay_mode before any validation.
    replay_trace = tmp_path / "replay.jsonl"
    replay_trace.write_text(
        "\n".join(
            json.dumps(_report(t, "sess-d88a-replay").model_dump(mode="json")) for t in range(3)
        )
        + "\n",
        encoding="utf-8",
    )
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    replay_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=replay_trace,
        session_id="sess-d88a-replay",
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
    )
    try:
        replay_client = _Http(replay_bridge)
        status, error = replay_client.post_json("/api/control", {"action": "rewind", "tick": 1})
        assert status == 409
        assert error["error"] == "replay_mode"
        status, health = replay_client.get_json("/api/health")
        assert status == 200 and health["rewind_count"] == 0
    finally:
        replay_bridge.close()


@pytest.mark.parametrize(
    ("error_cls", "message"),
    [
        (SessionError, "session profile changed"),
        (SessionIntegrityError, "tick 1: digest chain mismatch"),
    ],
)
def test_rewind_failure_maps_to_409_and_leaves_bridge_usable(
    tmp_path: Path, error_cls: type[Exception], message: str
) -> None:
    trace_path = tmp_path / "live-trace.jsonl"
    engine = _FakeRewindEngine(trace_path, delay=0.01)
    demo_bridge, client, loop, future, thread = _start_live(tmp_path, engine)
    try:
        _wait_until(lambda: _health(client)["ticks_completed"] >= 3)
        status, _payload = client.post_json("/api/control", {"action": "pause"})
        assert status == 200
        _wait_until(lambda: _health(client)["paused"] is True)
        time.sleep(0.08)

        engine.fail_with = error_cls(message)
        status, error = client.post_json("/api/control", {"action": "rewind", "tick": 0})
        assert status == 409
        assert error["error"] == "rewind_failed"
        assert error["detail"] == message
        health = _health(client)
        assert health["ok"] is True
        assert health["paused"] is True
        assert health["stopped"] is False
        assert health["rewind_count"] == 0
        assert len(engine.rewinds) == 1  # attempted, failed, nothing applied

        engine.fail_with = None
        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 0})
        assert status == 200
        assert payload["state"]["paused"] is True
        assert payload["state"]["rewind_count"] == 1

        # A failed rewind from the stopped state leaves the bridge usable as stopped.
        status, _payload = client.post_json("/api/control", {"action": "stop"})
        assert status == 200
        _wait_until(lambda: _health(client)["stopped"] is True)
        _wait_until(lambda: _health(client)["running"] is False)
        engine.fail_with = error_cls(message)
        status, error = client.post_json("/api/control", {"action": "rewind", "tick": 0})
        assert status == 409
        assert error["error"] == "rewind_failed"
        stopped = _health(client)
        assert stopped["ok"] is True
        assert stopped["stopped"] is True
        assert stopped["rewind_count"] == 1
        engine.fail_with = None
        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 0})
        assert status == 200
        assert payload["state"]["paused"] is True
        assert payload["state"]["stopped"] is False
        assert payload["state"]["rewind_count"] == 2
    finally:
        _shutdown(loop, thread, future, demo_bridge)


def test_trace_rewrite_feed_reopens_and_never_serves_rows_past_n(tmp_path: Path) -> None:
    trace_path = tmp_path / "live-trace.jsonl"
    session_id = "sess-d88a-trace"
    initial = [_report(tick, session_id) for tick in range(5)]
    trace_path.write_text(
        "\n".join(json.dumps(r.model_dump(mode="json")) for r in initial) + "\n",
        encoding="utf-8",
    )
    engine = _FakeRewindEngine(trace_path, session_id=session_id, delay=0.0)
    engine.next_tick = 5
    demo_bridge = _make_bridge(tmp_path, trace_path=trace_path, session_id=session_id)
    with demo_bridge._control_lock:
        demo_bridge._ticks_completed = 5
        demo_bridge._paused = True
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    demo_bridge.attach_engine(engine, loop)
    client = _Http(demo_bridge)
    try:
        before_page = demo_bridge._read_page(-1, 10)
        assert [row.tick_id for row in before_page.rows] == [0, 1, 2, 3, 4]
        assert before_page.reopened is False
        status, feed = client.get_json("/api/feed?after=-1&limit=100")
        assert status == 200
        assert [row["tick"] for row in feed["rows"]] == [0, 1, 2, 3, 4]
        status, row4 = client.get_json("/api/feed?tick=4")
        assert status == 200 and row4["row"]["tick"] == 4

        status, payload = client.post_json("/api/control", {"action": "rewind", "tick": 2})
        assert status == 200
        assert payload["state"]["paused"] is True
        assert payload["state"]["ticks_completed"] == 3
        assert engine.rewinds == [(2, trace_path.parent / "session")]

        rewritten_page = demo_bridge._read_page(-1, 10)
        assert [row.tick_id for row in rewritten_page.rows] == [0, 1, 2]
        assert rewritten_page.reopened is True
        assert demo_bridge._view.reopen_count == 1
        again_page = demo_bridge._read_page(-1, 10)
        assert again_page.reopened is False

        status, feed = client.get_json("/api/feed?after=-1&limit=100")
        assert status == 200
        assert [row["tick"] for row in feed["rows"]] == [0, 1, 2]
        assert feed["cursor"] == 2
        status, tail = client.get_json("/api/feed?after=2")
        assert status == 200 and tail == {"cursor": 2, "rows": []}
        status, stale = client.get_json("/api/feed?after=4")
        assert status == 200 and stale["rows"] == []
        status, row2 = client.get_json("/api/feed?tick=2")
        assert status == 200 and row2["row"]["tick"] == 2
        for gone in (3, 4):
            status, error = client.get_json(f"/api/feed?tick={gone}")
            assert status == 404
            assert error["error"] == "tick_not_found"
        health = _health(client)
        assert health["tick"] == 2
        assert health["trace_bytes"] == trace_path.stat().st_size
    finally:
        _shutdown(loop, thread, None, demo_bridge)


def _inline_script(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"<script>([\s\S]*?)</script>", text)
    assert match is not None and match.group(1).strip(), f"no inline script in {path.name}"
    return match.group(1)


def _degraded_report(tick: int, session_id: str = "sess-d88a-t5") -> TickReport:
    degraded_agent = AgentTurnReport(
        agent_id="agent_0000",
        cognitive_state=CognitiveState.ACTIVE,
        action_type="WAIT",
        attempts=3,
        degraded=True,
        fallback_reason="E_REF_UNKNOWN_NODE:E_REF_UNKNOWN_NODE",
        ttft_ms=None,
        context_tokens=750,
    )
    return TickReport(
        session_id=session_id,
        tick_id=tick,
        status="COMMIT",
        degraded=True,
        ticks_per_day=20,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        agents=(degraded_agent,),
        cognitive_active=1,
        tick_duration_ms=25,
        trace_id=f"{session_id}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
    )


_D88A_VIEW_HARNESS = r"""
import fs from 'node:fs';
import vm from 'node:vm';

const [page, htmlPath, apiPath] = process.argv.slice(2);
const api = JSON.parse(fs.readFileSync(apiPath, 'utf8'));
const html = fs.readFileSync(htmlPath, 'utf8');
const match = html.match(/<script>([\s\S]*?)<\/script>/);
if (!match) throw new Error('no inline script');
const script = match[1];
const ctxTarget = {
  measureText: (t) => ({ width: String(t).length * 6 }),
  createLinearGradient: () => ({ addColorStop() {} }),
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600 }),
};
const ctx = new Proxy(ctxTarget, {
  get(t, p) { if (p in t) return t[p]; return () => {}; },
  set(t, p, v) { t[p] = v; return true; },
});
class El {
  constructor(id) {
    this.id = id; this.style = {}; this.listeners = {}; this.innerHTML = '';
    this.textContent = ''; this.value = ''; this.disabled = false; this.title = '';
    this.className = ''; this.scrollTop = 0; this.scrollHeight = 0;
    this.clientHeight = 0; this.clientWidth = 100; this.width = 800; this.height = 600;
    this.attrs = {};
    const self = this;
    this.classList = {
      add() {}, remove() {}, toggle() {},
      contains(c) { return String(self.className).split(/\s+/).includes(c); },
    };
  }
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }
  dispatch(t, ev) {
    for (const f of this.listeners[t] || []) {
      f.call(this, ev || { target: this, preventDefault() {}, key: '' });
    }
  }
  querySelectorAll() { return []; }
  getBoundingClientRect() { return { left: 0, top: 0, width: 800, height: 600, right: 800, bottom: 600 }; }
  getContext() { return ctx; }
  getAttribute(k) { return this.attrs[k]; }
  setAttribute(k, v) { this.attrs[k] = v; }
}
const els = new Map();
const document = {
  activeElement: null,
  getElementById(id) { if (!els.has(id)) els.set(id, new El(id)); return els.get(id); },
  createElement(id) { return new El(id); },
};
let rafCb = null;
const errors = [];
const windowObj = { devicePixelRatio: 1, addEventListener() {}, ResizeObserver: undefined };
const intervals = [];
const sandbox = {
  document, window: windowObj, console,
  performance: { now: () => Date.now() },
  requestAnimationFrame: (cb) => { rafCb = cb; return 1; },
  setTimeout: (fn, ms, ...a) => setTimeout(() => {
    try { fn(...a); } catch (e) { errors.push(e); }
  }, ms),
  clearTimeout: (id) => clearTimeout(id),
  setInterval: (fn, ms) => { intervals.push(fn); return intervals.length; },
  clearInterval: () => {},
  fetch: async (url) => {
    const data = api[url];
    if (data === undefined) {
      return { ok: false, status: 404, json: async () => ({ error: 'not_found', detail: url }) };
    }
    return { ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(data)) };
  },
  Date, Math, Number, String, Array, Object, Map, Set, JSON, Promise, Error,
  isFinite, parseFloat, encodeURIComponent,
};
windowObj.document = document;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
process.on('unhandledRejection', (e) => { errors.push(e); });
vm.runInContext(script, sandbox, { filename: 'demo.js' });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const tickInput = document.getElementById('tickInput');
const tickSlider = document.getElementById('tickSlider');
const nextBtn = document.getElementById('nextBtn');
const lastBtn = document.getElementById('lastBtn');
const playBtn = document.getElementById('playPauseBtn');
const speedSel = document.getElementById('speedSelect');
const playback = intervals[page === 'society' ? 4 : 3];
const tickText = () => document.getElementById('tickVal').textContent;
const tickNum = () => Number(String(tickText()).split(' ')[0]);
const maxTick = api['/api/health'].tick;
for (let i = 0; i < 120 && String(tickInput.max) !== String(maxTick); i++) await wait(20);
const result = { maxTick, initialMax: Number(tickInput.max) };
// Degraded replay tick renders without throwing (tick 2 is the degraded row).
tickInput.value = '2';
tickInput.dispatch('change', { target: tickInput });
await wait(150);
if (rafCb) { try { rafCb(Date.now()); } catch (e) { errors.push(e); } }
result.degradedTick = tickNum();
result.degradedPill = document.getElementById('degradedVal').textContent;
// Playback + rapid Next clicks while playing must accumulate and pause playback.
speedSel.value = '4';
speedSel.dispatch('change', { target: speedSel });
playBtn.dispatch('click', {});
await wait(30);
playback();
const beforeRapid = tickNum();
nextBtn.dispatch('click', {});
nextBtn.dispatch('click', {});
await wait(150);
playback();
result.rapidDelta = tickNum() - beforeRapid;
result.pausedAfterSeek = !playBtn.textContent.includes('Pause');
// Slider seek while playing must keep the dragged value and reach the target.
playBtn.dispatch('click', {});
const sliderTarget = maxTick - 1;
tickSlider.value = String(sliderTarget);
tickSlider.dispatch('input', { target: tickSlider });
result.sliderImmediate = Number(tickSlider.value);
await wait(150);
playback();
result.sliderTick = tickNum();
// Horizon stays 0..maxTick after pausing/stopping at an earlier tick.
tickSlider.value = '1';
tickSlider.dispatch('input', { target: tickSlider });
await wait(150);
playback();
result.pausedTick = tickNum();
result.sliderMax = Number(tickSlider.max);
result.inputMax = Number(tickInput.max);
lastBtn.dispatch('click', {});
await wait(150);
playback();
result.lastTick = tickNum();
// Playback reaching maxTick stops; Play at maxTick restarts from minTick.
tickSlider.value = '1';
tickSlider.dispatch('input', { target: tickSlider });
await wait(150);
playback();
playBtn.dispatch('click', {});
for (let i = 0; i < 120 && playBtn.textContent.includes('Pause'); i++) {
  await wait(30);
  playback();
}
await wait(150);
result.playAtMaxStopped = !playBtn.textContent.includes('Pause') && tickNum() === maxTick;
playBtn.dispatch('click', {});
await wait(40);
result.restartedAtMin = tickNum() === 0 && playBtn.textContent.includes('Pause');
result.errors = errors.map((e) => String(e.stack || e));
console.log(JSON.stringify(result));
process.exit(0);
"""


def test_replay_views_survive_degraded_trace_and_seek_in_any_play_state(
    tmp_path: Path,
) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available in this environment")
    session_id = "sess-d88a-t5"
    reports = [
        _report(0, session_id),
        _report(1, session_id),
        _degraded_report(2, session_id),
        _degraded_report(3, session_id),
        _report(4, session_id),
        _report(5, session_id),
    ]
    trace_path = tmp_path / "degraded-trace.jsonl"
    trace_path.write_text(
        "\n".join(json.dumps(r.model_dump(mode="json")) for r in reports) + "\n",
        encoding="utf-8",
    )
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    replay_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=trace_path,
        session_id=session_id,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
    )
    try:
        api: dict[str, Any] = {
            "/api/health": replay_bridge.health(),
            "/api/feed?after=-1&limit=100": replay_bridge.feed(-1, 100),
        }
        for tick in range(6):
            api[f"/api/feed?tick={tick}"] = replay_bridge.feed_at(tick)
            api[f"/api/world?tick={tick}"] = replay_bridge.world(tick)
            api[f"/api/society?tick={tick}"] = replay_bridge.society(tick)
        # A degraded/bare world snapshot can carry null entries; views must not crash on them.
        for tick in (2, 3):
            world_payload = api[f"/api/world?tick={tick}"]
            world_payload["agents"] = [None, *world_payload["agents"]]
            world_payload["knows"] = [None, *world_payload["knows"]]
    finally:
        replay_bridge.close()
    api_path = tmp_path / "api.json"
    api_path.write_text(json.dumps(api), encoding="utf-8")
    harness_path = tmp_path / "harness.mjs"
    harness_path.write_text(_D88A_VIEW_HARNESS, encoding="utf-8")
    for page, path in (("town2d", TOWN2D_PATH), ("society", SOCIETY_PATH)):
        proc = subprocess.run(
            [node, str(harness_path), page, str(path), str(api_path)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert proc.returncode == 0, f"{page}: {proc.stderr}\n{proc.stdout}"
        result = json.loads(proc.stdout.strip().splitlines()[-1])
        assert result["errors"] == [], f"{page}: {result['errors']}"
        assert result["initialMax"] == 5, page
        assert result["degradedTick"] == 2, page
        assert result["degradedPill"] in ("DEGRADED", "agent degraded"), (page, result)
        assert result["rapidDelta"] == 2, (page, result)
        assert result["pausedAfterSeek"] is True, page
        assert result["sliderImmediate"] == 4, (page, result)
        assert result["sliderTick"] == 4, (page, result)
        assert result["pausedTick"] == 1, (page, result)
        assert result["sliderMax"] == 5 and result["inputMax"] == 5, (page, result)
        assert result["lastTick"] == 5, (page, result)
        assert result["playAtMaxStopped"] is True, (page, result)
        assert result["restartedAtMin"] is True, (page, result)


def test_html_rewind_control_markers_both_pages_and_node_check(tmp_path: Path) -> None:
    for name, path in (("town2d", TOWN2D_PATH), ("society", SOCIETY_PATH)):
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        assert "http://" not in lowered, name
        assert "https://" not in lowered, name
        assert "cdn" not in lowered, name
        for marker in (
            "rewindControls",
            "rewindBtn",
            "rewindInput",
            "rewindSlider",
            'data-control="rewind"',
            "⏪",
            "PAUSED (rewound to ",
            "/api/control",
            "sendRewind",
            "dropRowsAfter",
            "rowsByTick.delete",
            "rewind_count",
        ):
            assert marker in text, f"{name} missing rewind marker {marker!r}"
        if name == "society":
            assert "/api/society?tick=" in text
        else:
            assert "/api/world?tick=" in text
        node = shutil.which("node")
        if node is not None:
            script_path = tmp_path / f"{name}-rewind.js"
            script_path.write_text(_inline_script(path), encoding="utf-8")
            proc = subprocess.run(
                [node, "--check", str(script_path)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            assert proc.returncode == 0, f"{path.name}: {proc.stderr}"
