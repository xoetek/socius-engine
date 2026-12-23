"""D88: demo playback controls, replay scrub + world-at-tick, and HTML legibility markers.

No DB, no network, no LLM: the replay bridge drives its real HTTP handler in-process over an
in-memory transport (as in D87), and the live loop is exercised with a fake step-counter engine on
a background asyncio loop. The static HTML checks extract the inline scripts and run
``node --check``.
"""

from __future__ import annotations

import asyncio
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.config import Settings
from socius_engine.domain import (
    BeginTask,
    CompleteTask,
    DispatchCommand,
    MoveTo,
    PlayerReceipt,
    SpeakTo,
    TickReport,
)

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = ROOT / "examples" / "bridge" / "server.py"
TOWN2D_PATH = ROOT / "examples" / "town2d" / "index.html"
SOCIETY_PATH = ROOT / "examples" / "society" / "index.html"
SESSION_ID = "sess-d88"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _load_bridge() -> Any:
    spec = importlib.util.spec_from_file_location("d88_demo_bridge", BRIDGE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


bridge = _load_bridge()


def _command(tick: int, agent_id: str, action: Any, *, index: int = 0) -> DispatchCommand:
    return DispatchCommand(
        command_id=uuid4(),
        tick_id=tick,
        session_id=SESSION_ID,
        agent_id=agent_id,
        decision_id=uuid4(),
        action=action,
        commit_tx_id=f"{SESSION_ID}:tick:{tick}:commit",
        graph_version=tick + 1,
        issued_at=NOW,
        idempotency_key=f"{index:064x}",
    )


def _report(
    tick: int,
    *,
    active: int = 1,
    commands: tuple[DispatchCommand, ...] = (),
    s2_last: str | None = None,
) -> TickReport:
    return TickReport(
        session_id=SESSION_ID,
        tick_id=tick,
        status="COMMIT",
        ticks_per_day=20,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        cognitive_active=active,
        system2_calls=1 if s2_last else 0,
        system2_committed=1 if s2_last else 0,
        system2_last_committed=s2_last,
        tick_duration_ms=100,
        commands=commands,
        trace_id=f"{SESSION_ID}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
    )


def _synthetic_reports() -> list[TickReport]:
    return [
        _report(
            0,
            active=2,
            commands=(
                _command(
                    0,
                    "agent_0000",
                    MoveTo(
                        type="MOVE_TO",
                        rationale="idzie na rynek",
                        target_location_id="l:loc_0001",
                    ),
                    index=1,
                ),
            ),
        ),
        _report(
            1,
            active=1,
            commands=(
                _command(
                    1,
                    "agent_0000",
                    SpeakTo(
                        type="SPEAK_TO",
                        rationale="wita Barrisa",
                        target_agent_id="a:agent_0001",
                        dialogue="Dobry wieczór.",
                    ),
                    index=2,
                ),
                _command(
                    1,
                    "agent_0002",
                    BeginTask(
                        type="BEGIN_TASK",
                        rationale="zaczyna zadanie",
                        task_id="task_0000",
                    ),
                    index=3,
                ),
            ),
            s2_last="p-1 kind=REFLECTION summary=hello world",
        ),
        _report(
            2,
            active=3,
            commands=(
                _command(
                    2,
                    "agent_0002",
                    SpeakTo(
                        type="SPEAK_TO",
                        rationale="żegna się",
                        target_agent_id="a:agent_0000",
                        dialogue="Do zobaczenia.",
                    ),
                    index=4,
                ),
                _command(
                    2,
                    "agent_0000",
                    CompleteTask(
                        type="COMPLETE_TASK",
                        rationale="kończy zadanie",
                        task_id="task_0000",
                        outcome="SUCCESS",
                    ),
                    index=5,
                ),
            ),
            s2_last="p-1 kind=REFLECTION summary=hello world",
        ),
    ]


def _write_trace(tmp_path: Path, reports: list[TickReport] | None = None) -> Path:
    rows = _synthetic_reports() if reports is None else reports
    path = tmp_path / "trace.jsonl"
    lines = [json.dumps(r.model_dump(mode="json"), ensure_ascii=False) for r in rows]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


def _settings() -> Settings:
    return Settings(
        neo4j_uri="bolt://127.0.0.1:1",
        neo4j_read_user="socius_ro",
        neo4j_read_password="socius_ro",
        neo4j_database="neo4j",
    )


class _FakeConnection:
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
    """Drive the bridge's real HTTP handler in-process without binding a socket."""

    def __init__(self, demo_bridge: Any) -> None:
        self.bridge = demo_bridge

    def get(self, path: str) -> tuple[int, bytes]:
        raw = self._raw("GET", path, body=b"", headers={})
        return raw

    def get_json(self, path: str) -> tuple[int, Any]:
        status, content_type, body = self._raw_parts("GET", path, body=b"", headers={})
        assert content_type.startswith("application/json")
        return status, json.loads(body.decode("utf-8"))

    def post_json(self, path: str, payload: Any) -> tuple[int, Any]:
        body = json.dumps(payload).encode("utf-8")
        status, content_type, data = self._raw_parts(
            "POST", path, body=body, headers={"Content-Type": "application/json"}
        )
        assert content_type.startswith("application/json")
        return status, json.loads(data.decode("utf-8"))

    def raw_post(self, path: str, body: bytes) -> tuple[int, Any]:
        status, _content_type, data = self._raw_parts(
            "POST", path, body=body, headers={"Content-Type": "application/json"}
        )
        return status, json.loads(data.decode("utf-8"))

    def _raw(
        self, method: str, path: str, *, body: bytes, headers: dict[str, str]
    ) -> tuple[int, bytes]:
        status, _content_type, payload = self._raw_parts(method, path, body=body, headers=headers)
        assert status > 0
        return status, payload

    def _raw_parts(
        self, method: str, path: str, *, body: bytes, headers: dict[str, str]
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


class _Replay:
    def __init__(self, client: _Http, demo_bridge: Any) -> None:
        self.http = client
        self.bridge = demo_bridge

    def close(self) -> None:
        self.bridge.close()


def _start_replay(tmp_path: Path, *, graph_enabled: bool = False) -> _Replay:
    trace_path = _write_trace(tmp_path)
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=trace_path,
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=graph_enabled,
    )
    return _Replay(_Http(demo_bridge), demo_bridge)


@pytest.fixture
def replay(tmp_path: Path) -> Any:
    started = _start_replay(tmp_path)
    try:
        yield started
    finally:
        started.close()


# -- feed?tick=N --------------------------------------------------------------


def test_feed_tick_returns_exact_row_and_rejects_bad_or_conflicting_query(
    replay: _Replay,
) -> None:
    status, full = replay.http.get_json("/api/feed")
    assert status == 200
    rows_by_tick = {row["tick"]: row for row in full["rows"]}
    assert sorted(rows_by_tick) == [0, 1, 2]

    for tick in (0, 1, 2):
        status, payload = replay.http.get_json(f"/api/feed?tick={tick}")
        assert status == 200
        assert set(payload) == {"row"}
        assert payload["row"] == rows_by_tick[tick]
        assert payload["row"]["tick"] == tick

    status, payload = replay.http.get_json("/api/feed?tick=99")
    assert status == 404
    assert payload["error"] == "tick_not_found"

    for query in ("tick=abc", "tick=-1", "tick=1.5", "tick=", "tick=1&tick=2"):
        status, payload = replay.http.get_json(f"/api/feed?{query}")
        assert status == 400, query
        assert payload["error"] == "bad_request"

    for query in ("tick=1&after=-1", "tick=1&after=0"):
        status, payload = replay.http.get_json(f"/api/feed?{query}")
        assert status == 400, query
        assert payload["error"] == "bad_request"

    # Existing cursor behaviour is unchanged.
    status, after_zero = replay.http.get_json("/api/feed?after=0")
    assert status == 200
    assert [row["tick"] for row in after_zero["rows"]] == [1, 2]


# -- world?tick=N / society?tick=N -------------------------------------------


def test_world_at_tick_fixture_fallback_move_transit_and_arrival(replay: _Replay) -> None:
    status, at_zero = replay.http.get_json("/api/world?tick=0")
    assert status == 200
    assert at_zero["world_source"] == "fixture-derived"
    assert at_zero["world_approximation"] is True
    assert "trust" in at_zero["world_approximation_detail"].lower()
    agent0 = next(a for a in at_zero["agents"] if a["key"] == "agent_0000")
    assert agent0["location_key"] is None
    assert agent0["transit"]["from"] == "loc_0000"
    assert agent0["transit"]["to"] == "loc_0001"
    assert agent0["transit"]["departure_tick"] == 0
    assert agent0["transit"]["arrival_tick"] == 2
    assert agent0["transit"]["travel_ticks"] == 2
    assert agent0["transit"]["progress"] == 0.0

    status, in_transit = replay.http.get_json("/api/world?tick=1")
    assert status == 200
    assert in_transit["world_source"] == "fixture-derived"
    assert in_transit["world_approximation"] is True
    assert in_transit["tick"] == 1
    assert in_transit["layout"] == replay.bridge.world()["layout"]
    agent0 = next(a for a in in_transit["agents"] if a["key"] == "agent_0000")
    assert agent0["location_key"] is None
    assert agent0["transit"]["progress"] == 0.5
    assert agent0["transit"]["arrival_tick"] == 2

    status, arrived = replay.http.get_json("/api/world?tick=2")
    assert status == 200
    agent0 = next(a for a in arrived["agents"] if a["key"] == "agent_0000")
    assert agent0["location_key"] == "loc_0001"
    assert agent0["transit"] is None

    # Omitting tick keeps today's behaviour and shape (no approximation key).
    status, latest = replay.http.get_json("/api/world")
    assert status == 200
    assert latest["world_source"] == "fixture"
    assert "world_approximation" not in latest
    assert "transit" not in latest["agents"][0]


def test_society_at_tick_slices_trust_activation_speech_s2_and_tasks(replay: _Replay) -> None:
    status, at_one = replay.http.get_json("/api/society?tick=1")
    assert status == 200
    assert set(at_one) == {"trust", "tasks", "speech", "activation", "s2"}
    # Fixture-derived trust stays at fixture values (S2 deltas are not in the trace).
    assert at_one["trust"] == {"edges": 19, "density": 0.05, "mean_degree": 0.95}
    assert at_one["activation"] == {"active_per_tick": [2, 1], "routine": [0, 0]}
    assert at_one["speech"] == {"utterances": 1, "by_speaker": {"agent_0000": 1}}
    assert at_one["s2"] == [{"tick": 1, "kind": "REFLECTION", "summary": "hello world"}]
    assert at_one["tasks"]["open"] == 4
    assert at_one["tasks"]["in_progress"] == 1
    assert at_one["tasks"]["done"] == 0
    assert at_one["tasks"]["total"] == 5

    status, at_two = replay.http.get_json("/api/society?tick=2")
    assert status == 200
    assert at_two["activation"] == {"active_per_tick": [2, 1, 3], "routine": [0, 0, 0]}
    assert at_two["speech"] == {
        "utterances": 2,
        "by_speaker": {"agent_0000": 1, "agent_0002": 1},
    }
    assert at_two["tasks"]["open"] == 4
    assert at_two["tasks"]["in_progress"] == 0
    assert at_two["tasks"]["done"] == 1
    assert at_two["tasks"]["total"] == 5

    status, at_zero = replay.http.get_json("/api/society?tick=0")
    assert status == 200
    assert at_zero["activation"] == {"active_per_tick": [2], "routine": [0]}
    assert at_zero["speech"] == {"utterances": 0, "by_speaker": {}}
    assert at_zero["s2"] == []
    assert at_zero["tasks"]["open"] == 5
    assert at_zero["tasks"]["total"] == 5

    # Invalid tick on world/society is a 400 JSON error.
    for path in ("/api/world?tick=abc", "/api/world?tick=-1", "/api/society?tick=abc"):
        status, payload = replay.http.get_json(path)
        assert status == 400
        assert payload["error"] == "bad_request"


def test_world_at_tick_graph_source_label_is_graph_at_tick(tmp_path: Path) -> None:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=_write_trace(tmp_path),
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=True,
    )
    snapshot = {
        "locations": [
            {"key": "loc_a", "name": "A", "kind": "room", "region": None},
            {"key": "loc_b", "name": "B", "kind": "room", "region": None},
        ],
        "routes": [{"from": "loc_a", "to": "loc_b", "travel_ticks": 3}],
        "agents": [
            {
                "key": "agent_0000",
                "name": "Kael z Karczmy",
                "role": "szynkarz",
                "location_key": None,
                "mood": 0.2,
                "energy": 0.8,
                "gold": 5,
                "transit": {
                    "from": "loc_a",
                    "to": "loc_b",
                    "departure_tick": 1,
                    "arrival_tick": 4,
                    "travel_ticks": 3,
                    "progress": 0.3333,
                },
            }
        ],
        "knows": [{"from": "agent_0000", "to": "agent_0001", "trust": 0.4, "affinity": 0.3}],
        "tasks": {
            "open": 2,
            "in_progress": 1,
            "blocked": 0,
            "done": 1,
            "failed": 0,
            "cancelled": 0,
            "total": 4,
        },
    }
    try:
        demo_bridge._world._graph_snapshot_at = lambda tick: snapshot  # type: ignore[method-assign]
        world = demo_bridge.world(2)
        assert world["world_source"] == "graph-at-tick"
        assert world["world_approximation"] is False
        assert world["tick"] == 2
        assert world["agents"][0]["transit"]["progress"] == 0.3333
        assert "world_approximation_detail" not in world
        society = demo_bridge.society(2)
        assert society["trust"] == {"edges": 1, "density": 0.0, "mean_degree": 1.0}
        assert society["tasks"] == snapshot["tasks"]
    finally:
        demo_bridge.close()


# -- live control endpoint + loop state machine -------------------------------


class _CountingEngine:
    def __init__(self, *, delay: float = 0.01) -> None:
        self.steps = 0
        self.delay = delay
        self.messages: list[tuple[str, str, str, bool]] = []
        self.actions: list[dict[str, Any]] = []

    async def step(self, *, deadline_ms: int = 5000) -> None:
        del deadline_ms
        if self.delay > 0:
            await asyncio.sleep(self.delay)
        self.steps += 1
        return None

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


def _make_live(
    tmp_path: Path, engine: Any
) -> tuple[Any, _Http, asyncio.AbstractEventLoop, Any, threading.Thread]:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="live",
        trace_path=tmp_path / "live-trace.jsonl",
        session_id="sess-live-d88",
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
        player="alice",
        agent="agent_0000",
    )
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


def _wait_until(predicate: Any, *, timeout: float = 3.0) -> None:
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


def _stop_thread(loop: asyncio.AbstractEventLoop, thread: threading.Thread, future: Any) -> None:
    if not future.done():
        future.cancel()
    loop.call_soon_threadsafe(loop.stop)
    thread.join(timeout=3)
    if not loop.is_closed():
        loop.close()


def test_live_control_pause_step_resume_stop_and_health_fields(tmp_path: Path) -> None:
    engine = _CountingEngine(delay=0.01)
    demo_bridge, client, loop, future, thread = _make_live(tmp_path, engine)
    try:
        _wait_until(lambda: _health(client)["running"] and _health(client)["ticks_completed"] >= 2)
        initial = _health(client)
        assert set(initial) == {
            "ok",
            "mode",
            "tick",
            "session_id",
            "running",
            "paused",
            "stopped",
            "ticks_completed",
            "ticks_requested",
        }
        assert initial["stopped"] is False
        assert initial["paused"] is False
        assert initial["ticks_requested"] >= initial["ticks_completed"]

        # step while running -> 409 not_paused.
        status, payload = client.post_json("/api/control", {"action": "step"})
        assert status == 409
        assert payload["error"] == "not_paused"

        # invalid control -> 400 bad_action.
        for bad in ({"action": "explode"}, {"action": 3}, {}):
            status, payload = client.post_json("/api/control", bad)
            assert status == 400
            assert payload["error"] == "bad_action"
        status, payload = client.raw_post("/api/control", b"not-json")
        assert status == 400
        assert payload["error"] == "bad_request"

        # pause -> no further step after the in-flight tick completes.
        status, payload = client.post_json("/api/control", {"action": "pause"})
        assert status == 200
        assert payload["ok"] is True
        assert payload["state"]["paused"] is True
        _wait_until(lambda: _health(client)["paused"] is True)
        time.sleep(0.12)
        settled = engine.steps
        _wait_until(lambda: _health(client)["ticks_completed"] == settled)
        time.sleep(0.12)
        assert engine.steps == settled
        paused_health = _health(client)
        assert paused_health["running"] is True
        assert paused_health["paused"] is True
        assert paused_health["stopped"] is False

        # step while paused -> exactly one tick, then back to paused.
        status, payload = client.post_json("/api/control", {"action": "step"})
        assert status == 200
        assert payload["state"]["paused"] is True
        _wait_until(lambda: engine.steps == settled + 1)
        time.sleep(0.12)
        assert engine.steps == settled + 1
        stepped_health = _health(client)
        assert stepped_health["paused"] is True
        assert stepped_health["ticks_completed"] == settled + 1
        assert stepped_health["ticks_requested"] == stepped_health["ticks_completed"]

        # resume -> continues stepping.
        status, payload = client.post_json("/api/control", {"action": "resume"})
        assert status == 200
        assert payload["state"]["paused"] is False
        _wait_until(lambda: engine.steps >= settled + 2)
        assert _health(client)["paused"] is False

        # stop -> loop exits, HTTP server keeps serving the recorded trace, POST disabled.
        status, payload = client.post_json("/api/control", {"action": "stop"})
        assert status == 200
        assert payload["state"]["stopped"] is True
        assert future.result(timeout=3) >= 1
        _wait_until(lambda: _health(client)["running"] is False)
        stopped = _health(client)
        assert stopped["ok"] is True
        assert stopped["stopped"] is True
        assert stopped["running"] is False
        assert stopped["ticks_completed"] == engine.steps

        status, _feed = client.get_json("/api/feed")
        assert status == 200
        status, world = client.get_json("/api/world")
        assert status == 200
        assert len(world["agents"]) == 20
        status, society = client.get_json("/api/society")
        assert status == 200
        assert set(society) == {"trust", "tasks", "speech", "activation", "s2"}

        status, error = client.post_json("/api/say", {"target": "agent_0001", "message": "Cześć"})
        assert status == 409
        assert error["error"] == "stopped"
        status, error = client.post_json("/api/act", {"action": {"type": "WAIT"}})
        assert status == 409
        assert error["error"] == "stopped"

        # Further pause/resume/step after stop are refused; stop stays idempotent.
        status, error = client.post_json("/api/control", {"action": "pause"})
        assert status == 409
        assert error["error"] == "stopped"
        status, payload = client.post_json("/api/control", {"action": "stop"})
        assert status == 200
        assert payload["state"]["stopped"] is True
    finally:
        _stop_thread(loop, thread, future)
        demo_bridge.close()


class _GatedEngine:
    """Blocks the first step until released so pause can be observed in-flight."""

    def __init__(self) -> None:
        self.steps = 0
        self.started = threading.Event()
        self.release: asyncio.Event | None = None

    async def step(self, *, deadline_ms: int = 5000) -> None:
        del deadline_ms
        if self.steps == 0:
            self.release = asyncio.Event()
            self.started.set()
            await self.release.wait()
        self.steps += 1
        return None


def test_pause_takes_effect_after_in_flight_tick_completes(tmp_path: Path) -> None:
    engine = _GatedEngine()
    demo_bridge, client, loop, future, thread = _make_live(tmp_path, engine)
    try:
        assert engine.started.wait(timeout=3)
        status, payload = client.post_json("/api/control", {"action": "pause"})
        assert status == 200
        assert payload["state"]["paused"] is True
        # The in-flight tick is not aborted mid-commit.
        assert engine.steps == 0
        assert _health(client)["ticks_completed"] == 0
        assert engine.release is not None
        loop.call_soon_threadsafe(engine.release.set)
        _wait_until(lambda: engine.steps == 1)
        _wait_until(lambda: _health(client)["ticks_completed"] == 1)
        time.sleep(0.12)
        assert engine.steps == 1
        assert _health(client)["paused"] is True
        status, payload = client.post_json("/api/control", {"action": "stop"})
        assert status == 200
        assert future.result(timeout=3) == 1
    finally:
        _stop_thread(loop, thread, future)
        demo_bridge.close()


def test_control_in_replay_returns_409_replay_mode(replay: _Replay) -> None:
    for action in ("pause", "resume", "step", "stop"):
        status, payload = replay.http.post_json("/api/control", {"action": action})
        assert status == 409
        assert payload["error"] == "replay_mode"
    status, payload = replay.http.raw_post("/api/control", b"not-json")
    assert status == 409
    assert payload["error"] == "replay_mode"
    status, payload = replay.http.post_json("/api/control", {"action": "explode"})
    assert status == 409
    assert payload["error"] == "replay_mode"


# -- static HTML contract -----------------------------------------------------


def _inline_script(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"<script>([\s\S]*?)</script>", text)
    assert match is not None and match.group(1).strip(), f"no inline script in {path.name}"
    return match.group(1)


def test_html_transport_markers_legibility_markers_and_no_external_urls() -> None:
    town = TOWN2D_PATH.read_text(encoding="utf-8")
    society = SOCIETY_PATH.read_text(encoding="utf-8")
    for name, text in (("town2d", town), ("society", society)):
        lowered = text.lower()
        assert "http://" not in lowered, name
        assert "https://" not in lowered, name
        assert "cdn" not in lowered, name
        for marker in (
            "transportBar",
            "modeBadge",
            "asOfTick",
            "as of tick",
            'data-control="pause"',
            'data-control="resume"',
            'data-control="step"',
            'data-control="stop"',
            'data-control="first"',
            'data-control="prev"',
            'data-control="next"',
            'data-control="last"',
            'data-control="playpause"',
            "⏸ Pause",
            "▶ Resume",
            "⏭ Step",
            "⏹ Stop",
            "⏮ First",
            "◀ Prev",
            "Next ▶",
            "Last ⏭",
            "0.5\u00d7",
            "1\u00d7",
            "2\u00d7",
            "4\u00d7",
            "LIVE",
            "PAUSED",
            "STOPPED",
            "REPLAY",
            "/api/control",
            "/api/feed?tick=",
            "/api/world?tick=",
        ):
            assert marker in text, f"{name} missing transport marker {marker!r}"
        assert "?tick=" in text
        assert "<canvas" in text

    assert "MAX_MAP_BUBBLES" in town
    cap_match = re.search(r"MAX_MAP_BUBBLES\s*=\s*(\d+)", town)
    assert cap_match is not None
    assert int(cap_match.group(1)) <= 3
    for marker in (
        "conversationList",
        "Dialogue only",
        "Thoughts only",
        "Selected agent",
        "transit",
        "zoomInBtn",
        "zoomOutBtn",
        "zoomFitBtn",
        "wheel",
        "shortName",
        "agentTooltip",
    ):
        assert marker in town, f"town2d missing legibility marker {marker!r}"

    for marker in (
        "/api/society?tick=",
        "trustWrap",
        "trustTooltip",
        "hoverNode",
        "shortNodeLabel",
    ):
        assert marker in society, f"society missing legibility marker {marker!r}"


def test_html_inline_scripts_pass_node_check(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available in this environment")
    for path in (TOWN2D_PATH, SOCIETY_PATH):
        script_path = tmp_path / (path.parent.name + ".js")
        script_path.write_text(_inline_script(path), encoding="utf-8")
        proc = subprocess.run(
            [node, "--check", str(script_path)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert proc.returncode == 0, f"{path.name}: {proc.stderr}"
