"""D87: read-only demo bridge contract tests (replay mode, no DB / network / LLM).

The synthetic trace is built from the ``TickReport`` model in ``tmp_path``. The bridge's real
HTTP handler is driven in-process over an in-memory request/response transport (no socket bind,
so the suite is green inside the Seatbelt role sandbox); the ephemeral 127.0.0.1 TCP bind test
runs when the host permits ``network-bind`` and is a named environment-limited skip otherwise.
Graph reads are disabled for the contract tests so the fixture-derived world is exercised
deterministically.
"""

from __future__ import annotations

import asyncio
import http.client
import importlib.util
import io
import json
import sys
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.config import Settings
from socius_engine.domain import (
    AgentTurnReport,
    CognitiveState,
    DispatchCommand,
    MoveTo,
    PlayerReceipt,
    RoutineRecord,
    SpeakTo,
    TickReport,
)

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = ROOT / "examples" / "bridge" / "server.py"
TOWN2D_PATH = ROOT / "examples" / "town2d" / "index.html"
SOCIETY_PATH = ROOT / "examples" / "society" / "index.html"
SESSION_ID = "sess-d87"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _load_bridge() -> Any:
    spec = importlib.util.spec_from_file_location("d87_demo_bridge", BRIDGE_PATH)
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
    degraded: bool = False,
    active: int = 1,
    deferred: int = 0,
    duration_ms: int = 100,
    agents: tuple[AgentTurnReport, ...] = (),
    commands: tuple[DispatchCommand, ...] = (),
    routine: tuple[RoutineRecord, ...] = (),
    conflicts: dict[str, int] | None = None,
    s2_calls: int = 0,
    s2_committed: int = 0,
    s2_last: str | None = None,
) -> TickReport:
    return TickReport(
        session_id=SESSION_ID,
        tick_id=tick,
        status="COMMIT",
        degraded=degraded,
        ticks_per_day=20,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        agents=agents,
        conflicts=dict(conflicts or {}),
        cognitive_active=active,
        deferred_turns=deferred,
        routine=routine,
        system2_calls=s2_calls,
        system2_committed=s2_committed,
        system2_last_committed=s2_last,
        tick_duration_ms=duration_ms,
        commands=commands,
        trace_id=f"{SESSION_ID}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
    )


def _synthetic_reports() -> list[TickReport]:
    speak = SpeakTo(
        type="SPEAK_TO",
        rationale="rozmawia z Barrisem",
        target_agent_id="a:agent_0001",
        dialogue="Dobry wieczór.",
    )
    move = MoveTo(type="MOVE_TO", rationale="idzie na trakt", target_location_id="l:loc_0002")
    goodbye = SpeakTo(
        type="SPEAK_TO",
        rationale="żegna się",
        target_agent_id="a:agent_0001",
        dialogue="Do zobaczenia.",
    )
    return [
        _report(
            0,
            degraded=True,
            active=2,
            deferred=1,
            duration_ms=250,
            agents=(
                AgentTurnReport(
                    agent_id="agent_0000",
                    cognitive_state=CognitiveState.ACTIVE,
                    action_type="SPEAK_TO",
                    attempts=1,
                    degraded=False,
                    ttft_ms=42,
                    context_tokens=300,
                ),
                AgentTurnReport(
                    agent_id="agent_0001",
                    cognitive_state=CognitiveState.ROUTINE,
                    action_type=None,
                    attempts=2,
                    degraded=True,
                    fallback_reason="E_EMPTY_RESPONSE",
                    ttft_ms=None,
                    context_tokens=120,
                ),
            ),
            commands=(_command(0, "agent_0000", speak, index=1),),
            routine=(RoutineRecord(tick_id=0, agent_id="agent_0001", routine_kind="rest"),),
            conflicts={"lease_conflict": 1},
        ),
        _report(
            1,
            active=1,
            deferred=2,
            duration_ms=175,
            agents=(
                AgentTurnReport(
                    agent_id="agent_0002",
                    cognitive_state=CognitiveState.ACTIVE,
                    action_type="MOVE_TO",
                    attempts=1,
                    degraded=False,
                    ttft_ms=55,
                    context_tokens=210,
                ),
            ),
            commands=(_command(1, "agent_0002", move, index=2),),
            routine=(
                RoutineRecord(tick_id=1, agent_id="agent_0001", routine_kind="keep"),
                RoutineRecord(tick_id=1, agent_id="agent_0003", routine_kind="drift"),
            ),
            s2_calls=1,
            s2_committed=1,
            s2_last="p-1 kind=REFLECTION summary=hello world",
        ),
        _report(
            2,
            active=0,
            deferred=0,
            agents=(
                AgentTurnReport(
                    agent_id="agent_0000",
                    cognitive_state=CognitiveState.ASLEEP,
                    action_type="WAIT",
                    attempts=1,
                    degraded=False,
                    ttft_ms=None,
                    context_tokens=90,
                ),
            ),
            commands=(_command(2, "agent_0000", goodbye, index=3),),
            s2_calls=1,
            s2_committed=1,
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

    def get(self, path: str) -> tuple[int, str, bytes]:
        return self._raw("GET", path, body=b"", headers={})

    def post_json(self, path: str, payload: Any) -> tuple[int, str, Any]:
        body = json.dumps(payload).encode("utf-8")
        status, content_type, data = self._raw(
            "POST", path, body=body, headers={"Content-Type": "application/json"}
        )
        return status, content_type, json.loads(data.decode("utf-8"))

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

    def raw_post(self, path: str, body: bytes) -> tuple[int, str, bytes]:
        return self._raw("POST", path, body=body, headers={"Content-Type": "application/json"})


class _ReplayServer:
    def __init__(self, http: _Http, demo_bridge: Any) -> None:
        self.http = http
        self.bridge = demo_bridge

    def close(self) -> None:
        self.bridge.close()


def _start_replay(
    tmp_path: Path,
    *,
    trace_path: Path | None = None,
    graph_enabled: bool = False,
) -> _ReplayServer:
    resolved_trace = trace_path if trace_path is not None else _write_trace(tmp_path)
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=resolved_trace,
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=graph_enabled,
    )
    return _ReplayServer(_Http(demo_bridge), demo_bridge)


@pytest.fixture
def replay(tmp_path: Path) -> Any:
    started = _start_replay(tmp_path)
    try:
        yield started
    finally:
        started.close()


def _get_json(client: _Http, path: str) -> tuple[int, Any]:
    status, content_type, body = client.get(path)
    assert content_type.startswith("application/json")
    return status, json.loads(body.decode("utf-8"))


# -- health / feed ------------------------------------------------------------


def test_health_reports_replay_mode_and_tick(replay: _ReplayServer) -> None:
    status, payload = _get_json(replay.http, "/api/health")
    assert status == 200
    base = {
        "ok": True,
        "mode": "replay",
        "tick": 2,
        "session_id": SESSION_ID,
        "running": False,
        "paused": False,
        "stopped": False,
        "ticks_completed": 0,
        "ticks_requested": 0,
    }
    for key, value in base.items():
        assert payload[key] == value
    assert set(payload) == set(base) | {
        "uptime_s",
        "world_day",
        # D96-a: the eight forwarded clock keys (world_day stays as an alias of day).
        "day",
        "year",
        "day_of_year",
        "season",
        "holiday",
        "phase",
        "hour_of_day",
        "is_night",
        "trace_bytes",
        "rss_mb",
        "tokens",
        "stopped_reason",
        "max_wall_minutes",
        "max_tokens",
        "tokens_counted_scope",
        "capture_rejections",
        "rejection_excerpt_chars",
        "rewind_count",
        "player",
        "bound_agent",
    }
    assert payload["player"] == "alice"
    assert payload["bound_agent"] == "agent_0000"
    assert payload["rewind_count"] == 0
    assert payload["world_day"] == 1
    assert payload["trace_bytes"] == replay.bridge.trace_path.stat().st_size
    assert payload["tokens"] == 0
    assert payload["stopped_reason"] == "replay"
    assert payload["max_wall_minutes"] == 0.0
    assert payload["max_tokens"] == 0
    assert payload["tokens_counted_scope"] == "s1"
    assert isinstance(payload["uptime_s"], (int, float)) and payload["uptime_s"] >= 0
    assert payload["rss_mb"] is None or isinstance(payload["rss_mb"], (int, float))


def test_feed_cursor_paging_and_row_shape(replay: _ReplayServer) -> None:
    status, payload = _get_json(replay.http, "/api/feed")
    assert status == 200
    assert payload["cursor"] == 2
    rows = payload["rows"]
    assert [row["tick"] for row in rows] == [0, 1, 2]
    first = rows[0]
    assert set(first) == {
        "tick",
        "status",
        "degraded",
        "ticks_per_day",
        # D96-a: the eight forwarded clock keys on every feed row.
        "day",
        "year",
        "day_of_year",
        "season",
        "holiday",
        "phase",
        "hour_of_day",
        "is_night",
        "active",
        "deferred",
        "duration_ms",
        "agents",
        "commands",
        "s2",
        "conflicts",
    }
    assert first["status"] == "COMMIT"
    assert first["degraded"] is True
    assert first["ticks_per_day"] == 20
    assert first["active"] == 2
    assert first["deferred"] == 1
    assert first["duration_ms"] == 250
    assert first["conflicts"] == {"lease_conflict": 1}
    assert first["s2"] == {"calls": 0, "committed": 0, "last": None}
    agent = first["agents"][0]
    assert set(agent) == {
        "key",
        "name",
        "action_type",
        "cognitive_state",
        "attempts",
        "degraded",
        "fallback_reason",
        "ttft_ms",
        "context_tokens",
    }
    assert agent["key"] == "agent_0000"
    assert agent["name"] == "Kael z Karczmy"
    assert agent["action_type"] == "SPEAK_TO"
    assert agent["cognitive_state"] == "ACTIVE"
    assert agent["attempts"] == 1
    assert agent["degraded"] is False
    assert agent["ttft_ms"] == 42
    assert agent["context_tokens"] == 300
    degraded_agent = first["agents"][1]
    assert degraded_agent["cognitive_state"] == "ROUTINE"
    assert degraded_agent["degraded"] is True
    assert degraded_agent["fallback_reason"] == "E_EMPTY_RESPONSE"
    command = first["commands"][0]
    assert command["agent"] == "agent_0000"
    assert command["type"] == "SPEAK_TO"
    assert command["target"] == "a:agent_0001"
    assert command["dialogue"] == "Dobry wieczór."
    assert command["rationale"] == "rozmawia z Barrisem"

    status, after_zero = _get_json(replay.http, "/api/feed?after=0")
    assert status == 200
    assert after_zero["cursor"] == 2
    assert [row["tick"] for row in after_zero["rows"]] == [1, 2]
    move_command = after_zero["rows"][0]["commands"][0]
    assert move_command["type"] == "MOVE_TO"
    assert move_command["target_location"] == "l:loc_0002"
    assert move_command["rationale"] == "idzie na trakt"
    assert "dialogue" not in move_command
    assert after_zero["rows"][0]["s2"] == {
        "calls": 1,
        "committed": 1,
        "last": "p-1 kind=REFLECTION summary=hello world",
    }

    status, limited = _get_json(replay.http, "/api/feed?after=-1&limit=1")
    assert status == 200
    assert limited["cursor"] == 0
    assert [row["tick"] for row in limited["rows"]] == [0]

    status, tail = _get_json(replay.http, "/api/feed?after=2")
    assert status == 200
    assert tail == {"cursor": 2, "rows": []}


@pytest.mark.parametrize(
    "query",
    [
        "after=abc",
        "after=-2",
        "after=1.5",
        "after=",
        "limit=0",
        "limit=101",
        "limit=abc",
        "limit=",
        "after=1&after=2",
    ],
)
def test_feed_invalid_query_returns_400_json(replay: _ReplayServer, query: str) -> None:
    status, content_type, body = replay.http.get(f"/api/feed?{query}")
    assert status == 400
    assert content_type.startswith("application/json")
    payload = json.loads(body.decode("utf-8"))
    assert payload["error"] == "bad_request"


# -- world --------------------------------------------------------------------


def test_world_fixture_source_and_deterministic_layout(replay: _ReplayServer) -> None:
    status, payload = _get_json(replay.http, "/api/world")
    assert status == 200
    assert set(payload) == {
        "world_source",
        "tick",
        "locations",
        "routes",
        "agents",
        "knows",
        "layout",
        # D96-a: the eight forwarded clock keys.
        "day",
        "year",
        "day_of_year",
        "season",
        "holiday",
        "phase",
        "hour_of_day",
        "is_night",
    }
    assert payload["world_source"] == "fixture"
    assert payload["tick"] == 2
    assert len(payload["locations"]) == 4
    assert len(payload["routes"]) == 3
    assert len(payload["agents"]) == 20
    assert len(payload["knows"]) == 19
    assert set(payload["locations"][0]) == {"key", "name", "kind", "region"}
    assert set(payload["routes"][0]) == {"from", "to", "travel_ticks"}
    assert set(payload["agents"][0]) == {
        "key",
        "name",
        "role",
        "location_key",
        "mood",
        "energy",
        "gold",
    }
    assert set(payload["knows"][0]) == {"from", "to", "trust", "affinity"}
    expected_layout = {
        "loc_0000": {"x": 0.25, "y": 0.25},
        "loc_0001": {"x": 0.75, "y": 0.25},
        "loc_0002": {"x": 0.25, "y": 0.75},
        "loc_0003": {"x": 0.75, "y": 0.75},
    }
    assert payload["layout"] == expected_layout
    assert payload["layout"] == bridge.layout_for(
        [location["key"] for location in payload["locations"]],
        list(reversed(payload["routes"])),
    )
    status_again, payload_again = _get_json(replay.http, "/api/world")
    assert status_again == 200
    assert payload_again["layout"] == payload["layout"]


def test_world_graph_read_failure_falls_back_to_fixture(tmp_path: Path) -> None:
    trace_path = _write_trace(tmp_path)
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=trace_path,
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=True,
    )
    try:

        def _boom() -> None:
            raise RuntimeError("graph unavailable")

        demo_bridge._world._graph_snapshot = _boom  # type: ignore[method-assign]
        payload = demo_bridge.world()
    finally:
        demo_bridge.close()
    assert payload["world_source"] == "fixture"
    assert len(payload["agents"]) == 20
    assert len(payload["layout"]) == 4


def test_layout_for_is_deterministic_for_single_and_empty() -> None:
    assert bridge.layout_for([], []) == {}
    assert bridge.layout_for(["loc_0000"], []) == {"loc_0000": {"x": 0.5, "y": 0.5}}
    routes = [
        {"from": "loc_0000", "to": "loc_0001", "travel_ticks": 2},
        {"from": "loc_0001", "to": "loc_0002", "travel_ticks": 2},
    ]
    first = bridge.layout_for(["loc_0002", "loc_0000", "loc_0001"], routes)
    second = bridge.layout_for(["loc_0000", "loc_0001", "loc_0002"], list(reversed(routes)))
    assert first == second
    assert len(set(map(tuple, (pos.values() for pos in first.values())))) == 3


# -- society ------------------------------------------------------------------


def test_society_shape_and_demo_local_metrics(replay: _ReplayServer) -> None:
    status, payload = _get_json(replay.http, "/api/society")
    assert status == 200
    assert set(payload) == {
        "trust",
        "tasks",
        "speech",
        "activation",
        "s2",
        # D96-a: the eight forwarded clock keys.
        "day",
        "year",
        "day_of_year",
        "season",
        "holiday",
        "phase",
        "hour_of_day",
        "is_night",
    }
    assert payload["trust"] == {"edges": 19, "density": 0.05, "mean_degree": 0.95}
    assert set(payload["tasks"]) == {
        "open",
        "in_progress",
        "blocked",
        "done",
        "failed",
        "cancelled",
        "total",
    }
    assert payload["tasks"]["open"] == 5
    assert payload["tasks"]["total"] == 5
    assert payload["speech"] == {"utterances": 2, "by_speaker": {"agent_0000": 2}}
    assert payload["activation"] == {
        "active_per_tick": [2, 1, 0],
        "routine": [1, 2, 0],
    }
    assert payload["s2"] == [
        {
            "proposal_id": "p-1",
            "tick": 1,
            "kind": "REFLECTION",
            "summary": "hello world",
        }
    ]


# -- POST endpoints -----------------------------------------------------------


def test_post_say_and_act_refused_409_in_replay(replay: _ReplayServer) -> None:
    status, content_type, payload = replay.http.post_json(
        "/api/say", {"target": "agent_0001", "message": "Cześć"}
    )
    assert status == 409
    assert content_type.startswith("application/json")
    assert payload["error"] == "replay_mode"

    status, content_type, payload = replay.http.post_json(
        "/api/act", {"action": {"type": "WAIT", "rationale": "czekam"}}
    )
    assert status == 409
    assert content_type.startswith("application/json")
    assert payload["error"] == "replay_mode"

    status, content_type, body = replay.http.raw_post("/api/act", b"not-json")
    assert status == 409
    assert content_type.startswith("application/json")
    assert json.loads(body.decode("utf-8"))["error"] == "replay_mode"


# -- routing / static ---------------------------------------------------------


def test_unknown_routes_return_404_json(replay: _ReplayServer) -> None:
    status, payload = _get_json(replay.http, "/api/nope")
    assert status == 404
    assert payload["error"] == "not_found"
    status, payload = _get_json(replay.http, "/nope")
    assert status == 404
    assert payload["error"] == "not_found"
    status, payload = _get_json(replay.http, "/town2d/../bridge/server.py")
    assert status == 404
    assert payload["error"] == "not_found"
    status, payload = _get_json(replay.http, "/town2d/..%2f..%2fREADME.md")
    assert status == 404
    assert payload["error"] == "not_found"
    status, payload = _get_json(replay.http, "/town2d/missing.js")
    assert status == 404
    assert payload["error"] == "not_found"
    status, payload = _get_json(replay.http, "/api/health")
    assert status == 200
    status, content_type, body = replay.http.raw_post("/api/health", b"{}")
    assert status == 405
    assert content_type.startswith("application/json")
    assert json.loads(body.decode("utf-8"))["error"] == "method_not_allowed"


def test_static_views_exist_and_reference_no_external_resources(replay: _ReplayServer) -> None:
    assert TOWN2D_PATH.is_file()
    assert SOCIETY_PATH.is_file()
    for path in (TOWN2D_PATH, SOCIETY_PATH):
        text = path.read_text(encoding="utf-8")
        assert "http://" not in text
        assert "https://" not in text
        assert "cdn" not in text.lower()
    town = TOWN2D_PATH.read_text(encoding="utf-8")
    society = SOCIETY_PATH.read_text(encoding="utf-8")
    assert "<canvas" in town
    assert "/api/feed" in town
    assert "/api/world" in town
    assert "/api/say" in town
    assert "/api/act" in town
    assert "<canvas" in society
    assert "/api/feed" in society
    assert "/api/society" in society

    status, content_type, body = replay.http.get("/")
    assert status == 200
    assert content_type.startswith("text/html")
    root = body.decode("utf-8")
    assert "/town2d/" in root
    assert "/society/" in root

    status, content_type, body = replay.http.get("/town2d/")
    assert status == 200
    assert content_type.startswith("text/html")
    assert body.decode("utf-8") == town

    status, content_type, body = replay.http.get("/society/")
    assert status == 200
    assert content_type.startswith("text/html")
    assert body.decode("utf-8") == society


def test_cli_defaults_deadline_120000_and_localhost_contract(tmp_path: Path) -> None:
    parser = bridge.build_arg_parser()
    args = parser.parse_args(["--replay", "trace.jsonl"])
    assert args.deadline_ms == 120_000
    assert args.deadline_ms == bridge.DEFAULT_DEADLINE_MS
    assert args.port == bridge.DEFAULT_PORT
    assert args.out == "/tmp/socius-demo"

    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=_write_trace(tmp_path),
        session_id=SESSION_ID,
        fixture=bridge.load_fixture(bridge.DEFAULT_SCENARIO),
        settings=_settings(),
        graph_enabled=False,
    )
    try:
        try:
            server = bridge.create_server(demo_bridge, port=0)
        except PermissionError as exc:  # macOS Seatbelt role sandbox denies network-bind
            pytest.skip(f"environment-limited: loopback bind denied by sandbox ({exc})")
        try:
            assert server.server_address[0] == "127.0.0.1"
            port = server.server_address[1]
            thread = threading.Thread(
                target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
            )
            thread.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    conn.request("GET", "/api/health")
                    response = conn.getresponse()
                    data = json.loads(response.read().decode("utf-8"))
                    assert response.status == 200
                    for key, value in {
                        "ok": True,
                        "mode": "replay",
                        "tick": 2,
                        "session_id": SESSION_ID,
                        "running": False,
                        "paused": False,
                        "stopped": False,
                        "ticks_completed": 0,
                        "ticks_requested": 0,
                    }.items():
                        assert data[key] == value
                    assert data["world_day"] == 1
                    assert data["trace_bytes"] > 0
                    assert data["tokens"] == 0
                    assert data["stopped_reason"] == "replay"
                    assert data["max_wall_minutes"] == 0.0
                    assert data["max_tokens"] == 0
                    assert data["tokens_counted_scope"] == "s1"
                    assert isinstance(data["uptime_s"], (int, float))
                    assert data["rss_mb"] is None or isinstance(data["rss_mb"], (int, float))
                finally:
                    conn.close()
            finally:
                server.shutdown()
                thread.join(timeout=2)
        finally:
            server.server_close()
    finally:
        demo_bridge.close()


class _FakeEngine:
    """Minimal live-engine stand-in for the D59 POST contract (no DB, no LLM)."""

    def __init__(self) -> None:
        self.messages: list[tuple[str, str, str, bool]] = []
        self.actions: list[dict[str, Any]] = []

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


def test_live_post_say_and_act_return_player_receipts_and_fill_rationale(
    tmp_path: Path,
) -> None:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="live",
        trace_path=tmp_path / "live-trace.jsonl",
        session_id="sess-live",
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
        player="alice",
        agent="agent_0000",
    )
    engine = _FakeEngine()
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    try:
        demo_bridge.attach_engine(engine, loop)  # type: ignore[arg-type]
        client = _Http(demo_bridge)

        status, content_type, receipt = client.post_json(
            "/api/say", {"target": "agent_0001", "message": "Cześć"}
        )
        assert status == 200
        assert content_type.startswith("application/json")
        assert receipt["kind"] == "dialogue"
        assert receipt["status"] == "accepted"
        assert receipt["player_id"] == "alice"
        assert engine.messages == [("alice", "agent_0001", "Cześć", False)]

        status, _, receipt = client.post_json("/api/act", {"action": {"type": "WAIT"}})
        assert status == 200
        assert receipt["kind"] == "action"
        assert receipt["status"] == "accepted"
        assert engine.actions[0] == {
            "type": "WAIT",
            "rationale": bridge.DEFAULT_ACT_RATIONALE,
        }

        status, _, receipt = client.post_json(
            "/api/act", {"action": {"type": "WAIT", "rationale": "czekam"}}
        )
        assert status == 200
        assert engine.actions[1]["rationale"] == "czekam"

        status, _, error = client.post_json("/api/act", {"action": "nope"})
        assert status == 400
        assert error["error"] == "bad_request"
        status, _, error = client.post_json("/api/say", {"target": "agent_0001"})
        assert status == 400
        assert error["error"] == "bad_request"
        status, _, error = client.post_json("/api/say", {"target": "", "message": "x"})
        assert status == 400
        assert error["error"] == "bad_request"
        status, _, raw = client.raw_post("/api/say", b"not-json")
        assert status == 400
        assert json.loads(raw.decode("utf-8"))["error"] == "bad_request"
    finally:
        loop.call_soon_threadsafe(loop.stop)
        thread.join(timeout=2)
        loop.close()
        demo_bridge.close()


def test_world_graph_source_uses_graph_snapshot_when_available(tmp_path: Path) -> None:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=tmp_path / "empty-trace.jsonl",
        session_id="sess-graph",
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
                "location_key": "loc_a",
                "mood": 0.2,
                "energy": 0.8,
                "gold": 5,
            },
            {
                "key": "agent_0001",
                "name": "Barris z Rynku",
                "role": "najemnik",
                "location_key": "loc_b",
                "mood": -0.1,
                "energy": 0.4,
                "gold": 1,
            },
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
        demo_bridge._world._graph_snapshot = lambda tick=None: snapshot  # type: ignore[method-assign]
        world = demo_bridge.world()
        assert world["world_source"] == "graph"
        assert [location["key"] for location in world["locations"]] == ["loc_a", "loc_b"]
        assert world["layout"] == {
            "loc_a": {"x": 0.25, "y": 0.5},
            "loc_b": {"x": 0.75, "y": 0.5},
        }
        society = demo_bridge.society()
        assert society["tasks"] == snapshot["tasks"]
        assert society["trust"] == {"edges": 1, "density": 0.5, "mean_degree": 0.5}
        assert society["speech"] == {"utterances": 0, "by_speaker": {}}
        assert society["activation"] == {"active_per_tick": [], "routine": []}
        assert society["s2"] == []
    finally:
        demo_bridge.close()


def test_empty_replay_trace_reports_start_cursor(tmp_path: Path) -> None:
    trace_path = tmp_path / "empty.jsonl"
    trace_path.write_text("", encoding="utf-8")
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=trace_path,
        session_id="replay",
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
    )
    try:
        client = _Http(demo_bridge)
        status, content_type, health = client.get("/api/health")
        assert status == 200 and content_type.startswith("application/json")
        payload = json.loads(health.decode("utf-8"))
        for key, value in {
            "ok": True,
            "mode": "replay",
            "tick": -1,
            "session_id": "replay",
            "running": False,
            "paused": False,
            "stopped": False,
            "ticks_completed": 0,
            "ticks_requested": 0,
        }.items():
            assert payload[key] == value
        assert payload["world_day"] == 0
        assert payload["trace_bytes"] == 0
        assert payload["tokens"] == 0
        assert payload["stopped_reason"] == "replay"
        assert payload["max_wall_minutes"] == 0.0
        assert payload["max_tokens"] == 0
        assert payload["tokens_counted_scope"] == "s1"
        assert payload["rewind_count"] == 0
        assert isinstance(payload["uptime_s"], (int, float))
        assert payload["rss_mb"] is None or isinstance(payload["rss_mb"], (int, float))
        status, _, feed = client.get("/api/feed?after=-1")
        assert status == 200
        assert json.loads(feed.decode("utf-8")) == {"cursor": -1, "rows": []}
    finally:
        demo_bridge.close()
