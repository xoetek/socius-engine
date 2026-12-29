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


class _FakeGraphSession:
    def __init__(self, graph: _FakeGraphDriver) -> None:
        self._graph = graph

    def __enter__(self) -> _FakeGraphSession:
        return self

    def __exit__(self, *exc: Any) -> bool:
        del exc
        return False

    def run(self, query: str, **params: Any) -> list[dict[str, Any]]:
        return self._graph.rows(query, params)


def _graph_agent(key: str, **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "key": key,
        "name": f"Name {key}",
        "role": "rola",
        "mood": 0.0,
        "energy": 1.0,
        "gold": 0,
        "moving_from": None,
        "moving_to": None,
        "arrival_tick": None,
        "travel_ticks": None,
    }
    row.update(overrides)
    return row


class _FakeGraphDriver:
    """In-memory stand-in for the Neo4j driver over the read-only bridge queries (no DB)."""

    def __init__(
        self,
        *,
        locations: list[dict[str, Any]],
        agents: list[dict[str, Any]],
        location_edges: list[dict[str, Any]],
        knows: list[dict[str, Any]] | None = None,
        routes: list[dict[str, Any]] | None = None,
        tasks: list[dict[str, Any]] | None = None,
    ) -> None:
        self.locations = locations
        self.agents = agents
        self.location_edges = location_edges
        self.knows = knows or []
        self.routes = routes or []
        self.tasks = tasks or []
        self.queries: list[tuple[str, dict[str, Any]]] = []

    def session(self, **kwargs: Any) -> _FakeGraphSession:
        del kwargs
        return _FakeGraphSession(self)

    def close(self) -> None:
        return None

    def _location_at(self, agent_key: str, tick: int) -> str | None:
        for edge in self.location_edges:
            if edge["agent_key"] != agent_key:
                continue
            if edge["from_tick"] <= tick and (edge["to_tick"] is None or edge["to_tick"] > tick):
                return str(edge["location_key"])
        return None

    def _open_location(self, agent_key: str) -> str | None:
        for edge in self.location_edges:
            if edge["agent_key"] == agent_key and edge["to_tick"] is None:
                return str(edge["location_key"])
        return None

    def _knows_rows(self, tick: int | None = None) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for edge in self.knows:
            if tick is not None:
                from_tick = int(edge.get("from_tick") or 0)
                to_tick = edge.get("to_tick")
                if from_tick > tick or (to_tick is not None and int(to_tick) <= tick):
                    continue
            rows.append(
                {
                    "from_key": edge["from_key"],
                    "to_key": edge["to_key"],
                    "trust": edge.get("trust"),
                    "affinity": edge.get("affinity"),
                }
            )
        return rows

    def rows(self, query: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        self.queries.append((query, dict(params)))
        if query == bridge._LOCATIONS_QUERY:
            return [dict(location) for location in self.locations]
        if query == bridge._ROUTES_QUERY:
            return [
                {
                    "from_key": route["from"],
                    "to_key": route["to"],
                    "travel_ticks": route["travel_ticks"],
                }
                for route in self.routes
            ]
        if query == bridge._TASKS_QUERY:
            return [dict(task) for task in self.tasks]
        if query == bridge._AGENTS_QUERY:
            return [
                {**agent, "location_key": self._open_location(agent["key"])}
                for agent in self.agents
            ]
        if query == bridge._KNOWS_QUERY:
            return self._knows_rows()
        if query == bridge._AGENTS_AT_TICK_QUERY:
            tick = int(params["tick"])
            return [
                {**agent, "location_key": self._location_at(agent["key"], tick)}
                for agent in self.agents
            ]
        if query == bridge._KNOWS_AT_TICK_QUERY:
            return self._knows_rows(int(params["tick"]))
        if query == bridge._AGENT_LOCATION_HISTORY_QUERY:
            return [dict(edge) for edge in self.location_edges]
        raise AssertionError(f"unexpected bridge query: {query!r}")


def _replay_with_graph(
    tmp_path: Path, graph: _FakeGraphDriver, *, reports: list[TickReport] | None = None
) -> _Replay:
    trace_path = _write_trace(tmp_path, reports)
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=trace_path,
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
    )
    demo_bridge._world._driver = graph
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
    assert set(at_one) == {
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
    # Fixture-derived trust stays at fixture values (S2 deltas are not in the trace).
    assert at_one["trust"] == {"edges": 19, "density": 0.05, "mean_degree": 0.95}
    assert at_one["activation"] == {"active_per_tick": [2, 1], "routine": [0, 0]}
    assert at_one["speech"] == {"utterances": 1, "by_speaker": {"agent_0000": 1}}
    assert at_one["s2"] == [
        {
            "proposal_id": "p-1",
            "tick": 1,
            "kind": "REFLECTION",
            "summary": "hello world",
        }
    ]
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
    graph = _FakeGraphDriver(
        locations=[
            {"key": "loc_a", "name": "A", "kind": "room", "region": None},
            {"key": "loc_b", "name": "B", "kind": "room", "region": None},
        ],
        agents=[_graph_agent("agent_0000", mood=0.2, energy=0.8, gold=5)],
        location_edges=[
            {"agent_key": "agent_0000", "location_key": "loc_b", "from_tick": 0, "to_tick": None}
        ],
        knows=[{"from_key": "agent_0000", "to_key": "agent_0001", "trust": 0.4, "affinity": 0.3}],
        routes=[{"from": "loc_a", "to": "loc_b", "travel_ticks": 3}],
        tasks=[{"status": "open", "total": 2}, {"status": "done", "total": 1}],
    )
    started = _replay_with_graph(tmp_path, graph)
    try:
        status, world = started.http.get_json("/api/world?tick=2")
        assert status == 200
        assert world["world_source"] == "graph-at-tick"
        assert world["world_approximation"] is False
        assert world["tick"] == 2
        assert world["agents"][0]["location_key"] == "loc_b"
        assert "world_approximation_detail" not in world
        status, society = started.http.get_json("/api/society?tick=2")
        assert status == 200
        assert society["trust"] == {"edges": 1, "density": 0.0, "mean_degree": 1.0}
    finally:
        started.close()


def test_graph_at_tick_society_tasks_are_as_of_tick(tmp_path: Path) -> None:
    graph = _FakeGraphDriver(
        locations=[
            {"key": "loc_0000", "name": "Rynek", "kind": "room", "region": None},
            {"key": "loc_0001", "name": "Karczma", "kind": "room", "region": None},
        ],
        agents=[_graph_agent("agent_0000")],
        location_edges=[
            {"agent_key": "agent_0000", "location_key": "loc_0000", "from_tick": 0, "to_tick": None}
        ],
        tasks=[{"status": "open", "total": 4}, {"status": "done", "total": 1}],
    )
    started = _replay_with_graph(tmp_path, graph)
    try:
        expected = {
            0: {"open": 5, "in_progress": 0, "done": 0},
            1: {"open": 4, "in_progress": 1, "done": 0},
            2: {"open": 4, "in_progress": 0, "done": 1},
        }
        for tick, counts in expected.items():
            status, world = started.http.get_json(f"/api/world?tick={tick}")
            assert status == 200
            assert world["world_source"] == "graph-at-tick"
            assert world["world_approximation"] is False
            status, society = started.http.get_json(f"/api/society?tick={tick}")
            assert status == 200
            tasks = society["tasks"]
            assert tasks["open"] == counts["open"], tick
            assert tasks["in_progress"] == counts["in_progress"], tick
            assert tasks["done"] == counts["done"], tick
            assert tasks["total"] == 5, tick
        # The real graph-at-tick path ran (not the fixture fallback) and did not read current tasks.
        at_tick_queries = sum(
            1 for query, _ in graph.queries if query == bridge._AGENTS_AT_TICK_QUERY
        )
        assert at_tick_queries == 6  # /api/world + /api/society for ticks 0, 1, 2
        assert any(query == bridge._AGENT_LOCATION_HISTORY_QUERY for query, _ in graph.queries)
        assert all(query != bridge._TASKS_QUERY for query, _ in graph.queries)

        # Omitting tick keeps today's behaviour: current graph task counts.
        status, latest = started.http.get_json("/api/society")
        assert status == 200
        assert latest["tasks"]["open"] == 4
        assert latest["tasks"]["done"] == 1
        assert latest["tasks"]["total"] == 5
        assert any(query == bridge._TASKS_QUERY for query, _ in graph.queries)
    finally:
        started.close()


def test_graph_at_tick_transit_is_temporal(tmp_path: Path) -> None:
    graph = _FakeGraphDriver(
        locations=[
            {"key": "loc_a", "name": "A", "kind": "room", "region": None},
            {"key": "loc_b", "name": "B", "kind": "room", "region": None},
        ],
        agents=[
            _graph_agent("agent_0000"),  # already arrived: T19_arrive cleared moving_* fields
            _graph_agent(
                "agent_0001",
                moving_from="loc_a",
                moving_to="loc_b",
                arrival_tick=6,
                travel_ticks=2,  # departed at tick 4
            ),
        ],
        location_edges=[
            {"agent_key": "agent_0000", "location_key": "loc_a", "from_tick": 0, "to_tick": 2},
            {"agent_key": "agent_0000", "location_key": "loc_b", "from_tick": 4, "to_tick": None},
            {"agent_key": "agent_0001", "location_key": "loc_a", "from_tick": 0, "to_tick": 4},
        ],
    )
    started = _replay_with_graph(tmp_path, graph)
    try:

        def agent_at(tick: int, key: str) -> dict[str, Any]:
            status, world = started.http.get_json(f"/api/world?tick={tick}")
            assert status == 200
            assert world["world_source"] == "graph-at-tick"
            assert world["world_approximation"] is False
            return dict(next(item for item in world["agents"] if item["key"] == key))

        # Already-arrived agent (graph currently shows it at loc_b) at a historical mid-journey tick.
        mid = agent_at(3, "agent_0000")
        assert mid["location_key"] is None
        assert mid["transit"] == {
            "from": "loc_a",
            "to": "loc_b",
            "departure_tick": 2,
            "arrival_tick": 4,
            "travel_ticks": 2,
            "progress": 0.5,
        }
        assert agent_at(2, "agent_0000")["transit"]["progress"] == 0.0
        # Before departure and after arrival the agent is placed, never in transit.
        at_origin = agent_at(1, "agent_0000")
        assert at_origin["location_key"] == "loc_a"
        assert at_origin["transit"] is None
        arrived = agent_at(4, "agent_0000")
        assert arrived["location_key"] == "loc_b"
        assert arrived["transit"] is None

        # A currently moving agent is NOT in transit before its departure tick (tick 4)...
        before = agent_at(3, "agent_0001")
        assert before["location_key"] == "loc_a"
        assert before["transit"] is None
        earlier = agent_at(0, "agent_0001")
        assert earlier["location_key"] == "loc_a"
        assert earlier["transit"] is None
        # ...and is on the route with progress inside the journey window.
        moving = agent_at(5, "agent_0001")
        assert moving["location_key"] is None
        assert moving["transit"]["from"] == "loc_a"
        assert moving["transit"]["to"] == "loc_b"
        assert moving["transit"]["departure_tick"] == 4
        assert moving["transit"]["arrival_tick"] == 6
        assert moving["transit"]["progress"] == 0.5
        assert agent_at(4, "agent_0001")["transit"]["progress"] == 0.0
    finally:
        started.close()


def test_d91_return_trip_history_reconstruction_finds_t28_to_t30_window(
    tmp_path: Path,
) -> None:
    """D91-D4: A[0..28], B[30..63], A[65..open] history yields 28->30 and 63->65 windows."""
    from socius_engine.graph.queries import write_query

    arrive = write_query("T19_arrive")
    assert "CREATE (a)-[r:LOCATED_IN]->(dest)" in arrive
    assert "MERGE (a)-[r:LOCATED_IN]" not in arrive
    graph = _FakeGraphDriver(
        locations=[
            {"key": "loc_a", "name": "A", "kind": "room", "region": None},
            {"key": "loc_b", "name": "B", "kind": "room", "region": None},
        ],
        agents=[_graph_agent("agent_0000")],
        location_edges=[
            {"agent_key": "agent_0000", "location_key": "loc_a", "from_tick": 0, "to_tick": 28},
            {"agent_key": "agent_0000", "location_key": "loc_b", "from_tick": 30, "to_tick": 63},
            {"agent_key": "agent_0000", "location_key": "loc_a", "from_tick": 65, "to_tick": None},
        ],
    )
    windows = bridge._journey_windows_by_agent(graph.location_edges)
    assert windows["agent_0000"] == [
        {
            "from": "loc_a",
            "to": "loc_b",
            "departure_tick": 28,
            "arrival_tick": 30,
            "travel_ticks": 2,
        },
        {
            "from": "loc_b",
            "to": "loc_a",
            "departure_tick": 63,
            "arrival_tick": 65,
            "travel_ticks": 2,
        },
    ]
    started = _replay_with_graph(tmp_path, graph)
    try:

        def agent_at(tick: int) -> dict[str, Any]:
            status, world = started.http.get_json(f"/api/world?tick={tick}")
            assert status == 200
            assert world["world_source"] == "graph-at-tick"
            return dict(next(item for item in world["agents"] if item["key"] == "agent_0000"))

        assert agent_at(27)["location_key"] == "loc_a"
        at_28 = agent_at(28)
        assert at_28["location_key"] is None
        assert at_28["transit"]["from"] == "loc_a"
        assert at_28["transit"]["to"] == "loc_b"
        assert at_28["transit"]["departure_tick"] == 28
        assert at_28["transit"]["arrival_tick"] == 30
        at_29 = agent_at(29)
        assert at_29["transit"]["progress"] == 0.5
        assert agent_at(30)["location_key"] == "loc_b"
        assert agent_at(30)["transit"] is None
        at_64 = agent_at(64)
        assert at_64["location_key"] is None
        assert at_64["transit"]["from"] == "loc_b"
        assert at_64["transit"]["to"] == "loc_a"
        assert at_64["transit"]["departure_tick"] == 63
        assert at_64["transit"]["arrival_tick"] == 65
        assert agent_at(65)["location_key"] == "loc_a"
        assert agent_at(65)["transit"] is None
    finally:
        started.close()


def test_graph_at_tick_transit_falls_back_to_trace_move_history(tmp_path: Path) -> None:
    move = MoveTo(
        type="MOVE_TO",
        rationale="idzie do Karczmy",
        target_location_id="l:loc_0001",
    )
    reports = [
        _report(0),
        _report(1),
        _report(2, commands=(_command(2, "agent_0000", move, index=1),)),
        _report(3),
        _report(4),
    ]
    graph = _FakeGraphDriver(
        locations=[
            {"key": "loc_0000", "name": "Rynek", "kind": "room", "region": None},
            {"key": "loc_0001", "name": "Karczma", "kind": "room", "region": None},
        ],
        agents=[_graph_agent("agent_0000")],
        # Only the destination edge is present in the graph history (origin edge absent).
        location_edges=[
            {"agent_key": "agent_0000", "location_key": "loc_0001", "from_tick": 4, "to_tick": None}
        ],
        routes=[{"from": "loc_0000", "to": "loc_0001", "travel_ticks": 2}],
    )
    started = _replay_with_graph(tmp_path, graph, reports=reports)
    try:

        def agent_at(tick: int) -> dict[str, Any]:
            status, world = started.http.get_json(f"/api/world?tick={tick}")
            assert status == 200
            assert world["world_source"] == "graph-at-tick"
            return dict(next(item for item in world["agents"] if item["key"] == "agent_0000"))

        before = agent_at(1)
        assert before["location_key"] is None
        assert before["transit"] is None  # not in transit before the MOVE_TO at tick 2
        departed = agent_at(2)
        assert departed["transit"]["departure_tick"] == 2
        assert departed["transit"]["arrival_tick"] == 4
        assert departed["transit"]["progress"] == 0.0
        mid = agent_at(3)
        assert mid["transit"]["from"] == "loc_0000"
        assert mid["transit"]["to"] == "loc_0001"
        assert mid["transit"]["progress"] == 0.5
        arrived = agent_at(4)
        assert arrived["location_key"] == "loc_0001"
        assert arrived["transit"] is None
    finally:
        started.close()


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
        assert initial["player"] == "alice"
        assert initial["bound_agent"] == "agent_0000"
        assert initial["rewind_count"] == 0
        assert initial["stopped_reason"] is None
        assert initial["tokens_counted_scope"] == "s1"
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
        assert set(society) == {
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
