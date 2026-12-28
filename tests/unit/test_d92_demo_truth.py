"""D92: demo truth + player agency (examples-only; no DB, network or LLM).

Covers: live graph snapshot transit shape, no phantom ``player:*`` agent, town MOVE_TO
control with typed rejection receipt, society S2 timeline dedupe, and the deterministic
topology-reflecting trust layout. The browser-side behaviour is exercised with Node over a
minimal DOM/fetch harness (skipped only when Node is unavailable).
"""

from __future__ import annotations

import asyncio
import importlib.util
import io
import json
import shutil
import subprocess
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
    PlayerReceipt,
    SpeakTo,
    TickReport,
)

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = ROOT / "examples" / "bridge" / "server.py"
TOWN2D_PATH = ROOT / "examples" / "town2d" / "index.html"
SOCIETY_PATH = ROOT / "examples" / "society" / "index.html"
SESSION_ID = "sess-d92"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _load_bridge() -> Any:
    spec = importlib.util.spec_from_file_location("d92_demo_bridge", BRIDGE_PATH)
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
    commands: tuple[DispatchCommand, ...] = (),
    agents: tuple[AgentTurnReport, ...] = (),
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
        agents=agents,
        cognitive_active=0,
        system2_calls=1 if s2_last else 0,
        system2_committed=1 if s2_last else 0,
        system2_last_committed=s2_last,
        tick_duration_ms=1,
        commands=commands,
        trace_id=f"{SESSION_ID}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
    )


def _write_trace(tmp_path: Path, reports: list[TickReport]) -> Path:
    path = tmp_path / "trace.jsonl"
    lines = [json.dumps(report.model_dump(mode="json"), ensure_ascii=False) for report in reports]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


def _live_bridge(tmp_path: Path, reports: list[TickReport], **kwargs: Any) -> Any:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    return bridge.DemoBridge(
        mode="live",
        trace_path=_write_trace(tmp_path, reports),
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
        **kwargs,
    )


def _replay_bridge(tmp_path: Path, reports: list[TickReport]) -> Any:
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    return bridge.DemoBridge(
        mode="replay",
        trace_path=_write_trace(tmp_path, reports),
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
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
    def __init__(self, demo_bridge: Any) -> None:
        self.bridge = demo_bridge

    def get_json(self, path: str) -> tuple[int, Any]:
        status, _ct, raw = self.request("GET", path, body=b"")
        return status, json.loads(raw.decode("utf-8"))

    def post_json(self, path: str, payload: Any) -> tuple[int, Any]:
        body = json.dumps(payload).encode("utf-8")
        status, _ct, raw = self.request("POST", path, body=body)
        return status, json.loads(raw.decode("utf-8"))

    def request(self, method: str, path: str, *, body: bytes) -> tuple[int, str, bytes]:
        header_lines = [
            f"{method} {path} HTTP/1.1",
            "Host: 127.0.0.1",
            "Connection: close",
            f"Content-Length: {len(body)}",
            "Content-Type: application/json",
        ]
        raw = ("\r\n".join(header_lines) + "\r\n\r\n").encode("utf-8") + body
        connection = _FakeConnection(raw)
        bridge._BridgeHandler(connection, ("127.0.0.1", 0), _FakeServer(self.bridge))
        response = bytes(connection.written)
        head, separator, payload = response.partition(b"\r\n\r\n")
        assert separator, response[:200]
        lines = head.decode("utf-8").split("\r\n")
        status = int(lines[0].split()[1])
        headers: dict[str, str] = {}
        for line in lines[1:]:
            key, _, value = line.partition(":")
            headers[key.strip().lower()] = value.strip()
        length = headers.get("content-length")
        if length is not None:
            payload = payload[: int(length)]
        return status, headers.get("content-type", ""), payload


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


class _FakeGraphDriver:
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
        self.queries: list[str] = []

    def session(self, **kwargs: Any) -> _FakeGraphSession:
        del kwargs
        return _FakeGraphSession(self)

    def close(self) -> None:
        return None

    def _open_location(self, agent_key: str) -> str | None:
        for edge in self.location_edges:
            if edge["agent_key"] == agent_key and edge["to_tick"] is None:
                return str(edge["location_key"])
        return None

    def rows(self, query: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        self.queries.append(query)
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
            return [
                {
                    "from_key": edge["from_key"],
                    "to_key": edge["to_key"],
                    "trust": edge.get("trust"),
                    "affinity": edge.get("affinity"),
                }
                for edge in self.knows
            ]
        if query == bridge._AGENTS_AT_TICK_QUERY:
            tick = int(params["tick"])
            out = []
            for agent in self.agents:
                loc = None
                for edge in self.location_edges:
                    if edge["agent_key"] != agent["key"]:
                        continue
                    if edge["from_tick"] <= tick and (
                        edge["to_tick"] is None or edge["to_tick"] > tick
                    ):
                        loc = str(edge["location_key"])
                        break
                out.append({**agent, "location_key": loc})
            return out
        if query == bridge._KNOWS_AT_TICK_QUERY:
            return [
                {
                    "from_key": edge["from_key"],
                    "to_key": edge["to_key"],
                    "trust": edge.get("trust"),
                    "affinity": edge.get("affinity"),
                }
                for edge in self.knows
            ]
        if query == bridge._AGENT_LOCATION_HISTORY_QUERY:
            return [dict(edge) for edge in self.location_edges]
        raise AssertionError(f"unexpected bridge query: {query!r}")


# -- Node view harness --------------------------------------------------------

_TOWN_NAMES = (
    "state",
    "computeMapModel",
    "updateTooltip",
    "legalMoveDestinations",
    "updateMoveControls",
    "showReceipt",
    "updateUI",
    "isBoundAgent",
    "boundAgentKey",
    "actorName",
    "actionTargetDisplay",
    "ensureAgent",
)
_SOCIETY_NAMES = (
    "state",
    "computeTrustLayout",
    "dedupeTimeline",
    "updateS2Timeline",
    "updateUI",
    "collectTrustGraph",
    "drawTrustGraph",
    "trustNodeEntries",
)

_HARNESS = r"""
import fs from 'node:fs';
import vm from 'node:vm';

const [page, htmlPath, apiPath, scenarioPath] = process.argv.slice(2);
const api = JSON.parse(fs.readFileSync(apiPath, 'utf8'));
const html = fs.readFileSync(htmlPath, 'utf8');
const scenarioSrc = fs.readFileSync(scenarioPath, 'utf8');
const match = html.match(/<script>([\s\S]*?)<\/script>/);
if (!match) throw new Error('no inline script');
let script = match[1];
const names = page === 'town2d'
  ? ["state", "computeMapModel", "updateTooltip", "legalMoveDestinations",
     "updateMoveControls", "showReceipt", "updateUI", "isBoundAgent", "boundAgentKey",
     "actorName", "actionTargetDisplay", "ensureAgent"]
  : ["state", "computeTrustLayout", "dedupeTimeline", "updateS2Timeline", "updateUI",
     "collectTrustGraph", "drawTrustGraph", "trustNodeEntries"];
const inject = "\nwindow.__sociusTest = {" +
  names.map((n) => n + ": typeof " + n + " !== 'undefined' ? " + n + " : null").join(", ") +
  "};\n";
const endIdx = script.lastIndexOf('})();');
if (endIdx < 0) throw new Error('script end not found');
script = script.slice(0, endIdx) + inject + script.slice(endIdx);

const ctxCalls = { fillText: [], strokeStyle: [], fillStyle: [], lineWidth: [] };
const ctxTarget = {
  measureText: (t) => ({ width: String(t).length * 6 }),
  createLinearGradient: () => ({ addColorStop() {} }),
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600 }),
  fillText: (text) => { ctxCalls.fillText.push(String(text)); },
};
const ctx = new Proxy(ctxTarget, {
  get(t, p) { if (p in t) return t[p]; return () => {}; },
  set(t, p, v) {
    if (p === 'strokeStyle') ctxCalls.strokeStyle.push(String(v));
    if (p === 'fillStyle') ctxCalls.fillStyle.push(String(v));
    if (p === 'lineWidth') ctxCalls.lineWidth.push(Number(v));
    t[p] = v; return true;
  },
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
const fetchCalls = [];
function respond(data) {
  const status = data && data.__status ? data.__status : 200;
  let payload = data;
  if (data && data.__status !== undefined) {
    payload = {};
    for (const k of Object.keys(data)) if (k !== '__status') payload[k] = data[k];
  }
  return {
    ok: status < 400, status,
    json: async () => JSON.parse(JSON.stringify(payload)),
  };
}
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
  fetch: async (url, opts) => {
    const method = (opts && opts.method) || 'GET';
    const body = opts && opts.body ? String(opts.body) : null;
    fetchCalls.push({ method, url: String(url), body });
    const key = method === 'POST' ? method + ' ' + url : String(url);
    const data = api[key] !== undefined ? api[key] : (method === 'GET' ? api[String(url)] : undefined);
    if (data === undefined) {
      return { ok: false, status: 404, json: async () => ({ error: 'not_found', detail: String(url) }) };
    }
    return respond(data);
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
await wait(160);
if (rafCb) { try { rafCb(Date.now()); } catch (e) { errors.push(e); } }
const scenario = new Function(
  'document', 'wait', 'api', 'fetchCalls', 'ctxCalls', 'windowObj', 'errors',
  'return (async () => {' + scenarioSrc + '})();'
);
let result;
try {
  result = await scenario(document, wait, api, fetchCalls, ctxCalls, windowObj, errors);
} catch (err) {
  result = { __exception: String(err && err.stack ? err.stack : err) };
}
result.errors = errors.map((e) => String(e && e.stack ? e.stack : e));
console.log(JSON.stringify(result));
process.exit(0);
"""


def _run_view(
    tmp_path: Path,
    page: str,
    api: dict[str, Any],
    scenario: str,
) -> dict[str, Any]:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available in this environment")
    harness_path = tmp_path / "d92_harness.mjs"
    api_path = tmp_path / "d92_api.json"
    scenario_path = tmp_path / "d92_scenario.js"
    harness_path.write_text(_HARNESS, encoding="utf-8")
    api_path.write_text(json.dumps(api), encoding="utf-8")
    scenario_path.write_text(scenario, encoding="utf-8")
    html_path = TOWN2D_PATH if page == "town2d" else SOCIETY_PATH
    proc = subprocess.run(
        [node, str(harness_path), page, str(html_path), str(api_path), str(scenario_path)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, f"{page}: {proc.stderr}\n{proc.stdout}"
    lines = proc.stdout.strip().splitlines()
    assert lines, proc.stdout
    return json.loads(lines[-1])


def _health_live(tick: int = 5, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ok": True,
        "mode": "live",
        "tick": tick,
        "session_id": SESSION_ID,
        "running": True,
        "paused": False,
        "stopped": False,
        "ticks_completed": tick + 1,
        "ticks_requested": tick + 1,
        "rewind_count": 0,
        "uptime_s": 1.0,
        "world_day": 1,
        "trace_bytes": 1,
        "rss_mb": None,
        "tokens": 0,
        "stopped_reason": None,
        "max_wall_minutes": 0.0,
        "max_tokens": 0,
        "tokens_counted_scope": "s1",
        "player": "alice",
        "bound_agent": "agent_0000",
    }
    payload.update(overrides)
    return payload


def _feed_empty(cursor: int = 5) -> dict[str, Any]:
    return {"cursor": cursor, "rows": []}


def _world_dict(*, agents: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "world_source": "graph",
        "tick": 5,
        "locations": [
            {"key": "loc_0000", "name": "Rynek", "kind": "room", "region": None},
            {"key": "loc_0001", "name": "Karczma", "kind": "room", "region": None},
            {"key": "loc_0002", "name": "Trakt", "kind": "room", "region": None},
        ],
        "routes": [
            {"from": "loc_0000", "to": "loc_0001", "travel_ticks": 2},
            {"from": "loc_0001", "to": "loc_0002", "travel_ticks": 3},
        ],
        "agents": agents
        if agents is not None
        else [
            {
                "key": "agent_0000",
                "name": "Kael",
                "role": "szynkarz",
                "location_key": "loc_0000",
                "mood": 0.0,
                "energy": 1.0,
                "gold": 5,
                "transit": None,
            },
            {
                "key": "agent_0001",
                "name": "Barris",
                "role": "najemnik",
                "location_key": "loc_0001",
                "mood": 0.0,
                "energy": 1.0,
                "gold": 1,
                "transit": None,
            },
        ],
        "knows": [
            {"from": "agent_0001", "to": "agent_0000", "trust": 0.2, "affinity": 0.5},
            {"from": "agent_0000", "to": "agent_0002", "trust": -0.4, "affinity": 0.4},
        ],
        "layout": {
            "loc_0000": {"x": 0.25, "y": 0.25},
            "loc_0001": {"x": 0.75, "y": 0.25},
            "loc_0002": {"x": 0.25, "y": 0.75},
        },
    }


# -- D92-T1: live snapshot transit -------------------------------------------


def test_live_graph_snapshot_carries_transit_and_history_windows(tmp_path: Path) -> None:
    graph = _FakeGraphDriver(
        locations=[
            {"key": "loc_a", "name": "A", "kind": "room", "region": None},
            {"key": "loc_b", "name": "B", "kind": "room", "region": None},
        ],
        agents=[
            _graph_agent("agent_0000"),
            _graph_agent(
                "agent_0001",
                moving_from="loc_a",
                moving_to="loc_b",
                arrival_tick=6,
                travel_ticks=2,
            ),
            _graph_agent("agent_0002"),
            _graph_agent("agent_0003"),
        ],
        location_edges=[
            {"agent_key": "agent_0000", "location_key": "loc_a", "from_tick": 0, "to_tick": None},
            {"agent_key": "agent_0001", "location_key": "loc_a", "from_tick": 0, "to_tick": 4},
            {"agent_key": "agent_0002", "location_key": "loc_a", "from_tick": 0, "to_tick": None},
        ],
    )
    demo_bridge = _live_bridge(tmp_path, [_report(5)])
    demo_bridge._world._driver = graph
    try:
        status, world = _Http(demo_bridge).get_json("/api/world")
        assert status == 200
        assert world["world_source"] == "graph"
        assert world["tick"] == 5
        assert bridge._AGENT_LOCATION_HISTORY_QUERY in graph.queries
        by_key = {agent["key"]: agent for agent in world["agents"]}
        assert all("transit" in agent for agent in world["agents"])
        moving = by_key["agent_0001"]
        assert moving["location_key"] is None
        assert moving["transit"] == {
            "from": "loc_a",
            "to": "loc_b",
            "departure_tick": 4,
            "arrival_tick": 6,
            "travel_ticks": 2,
            "progress": 0.5,
        }
        assert by_key["agent_0000"]["location_key"] == "loc_a"
        assert by_key["agent_0000"]["transit"] is None
        assert by_key["agent_0002"]["transit"] is None
        health = demo_bridge.health()
        assert health["player"] == "alice"
        assert health["bound_agent"] == "agent_0000"
    finally:
        demo_bridge.close()

    api = {
        "/api/health": _health_live(5),
        "/api/world": world,
        "/api/feed?after=-1&limit=100": _feed_empty(5),
        "/api/feed?after=5&limit=100": _feed_empty(5),
    }
    result = _run_view(
        tmp_path,
        "town2d",
        api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        const model = t.computeMapModel();
        const moving = model.positions.find((p) => p.key === "agent_0001");
        const placed = model.positions.find((p) => p.key === "agent_0000");
        t.updateTooltip("agent_0001", 100, 100);
        return {
          hasModelFn: typeof t.computeMapModel === "function",
          moving: moving ? { room: moving.room, transit: !!moving.transit,
                             fromKey: moving.transit && moving.transit.fromKey,
                             toKey: moving.transit && moving.transit.toKey,
                             progress: moving.transit && moving.transit.progress } : null,
          placedRoom: placed && placed.room,
          tooltip: document.getElementById("agentTooltip").innerHTML,
          unplacedKeys: model.positions.filter((p) => p.room === "__unplaced__").map((p) => p.key),
        };
        """,
    )
    assert result["errors"] == []
    assert result["moving"]["room"] is None
    assert result["moving"]["transit"] is True
    assert result["moving"]["fromKey"] == "loc_a"
    assert result["moving"]["toKey"] == "loc_b"
    assert result["moving"]["progress"] == 0.5
    assert result["moving"]["toKey"] != "__unplaced__"
    assert result["placedRoom"] == "loc_a"
    assert result["moving"]["fromKey"] != "__unplaced__"
    assert "in transit:" in result["tooltip"]
    assert "→" in result["tooltip"] and "50%" in result["tooltip"]
    assert "location: —" not in result["tooltip"]
    # Every positioned agent is on a route or a room; only the genuinely unknown key is unplaced.
    assert result["unplacedKeys"] == ["agent_0003"]


# -- D92-T2: no phantom player:* square + binding marker ---------------------


def test_no_phantom_player_agent_and_binding_marker(tmp_path: Path) -> None:
    speak = SpeakTo(
        type="SPEAK_TO",
        rationale="player says hi",
        target_agent_id="a:agent_0001",
        dialogue="Cześć Barris",
    )
    reports = [
        _report(
            5,
            commands=(_command(4, "player:alice", speak, index=1),),
            agents=(
                AgentTurnReport(
                    agent_id="agent_0000",
                    cognitive_state=CognitiveState.ACTIVE,
                    action_type="WAIT",
                    attempts=1,
                    degraded=False,
                ),
            ),
        )
    ]
    demo_bridge = _live_bridge(tmp_path, reports, player="alice", agent="agent_0000")
    try:
        client = _Http(demo_bridge)
        _, world = client.get_json("/api/world")
        _, feed = client.get_json("/api/feed?after=-1&limit=100")
        health = demo_bridge.health()
        assert health["player"] == "alice"
        assert health["bound_agent"] == "agent_0000"
    finally:
        demo_bridge.close()
    assert any(row["commands"][0]["agent"] == "player:alice" for row in feed["rows"])

    api = {
        "/api/health": health,
        "/api/world": world,
        "/api/feed?after=-1&limit=100": feed,
        "/api/feed?after=5&limit=100": _feed_empty(5),
    }
    result = _run_view(
        tmp_path,
        "town2d",
        api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        const keys = Array.from(state.agents.keys());
        const model = t.computeMapModel();
        state.selected = "agent_0000";
        t.updateUI();
        return {
          agentKeys: keys,
          phantomInMap: model.positions.some((p) => String(p.key).startsWith("player:")),
          phantomCreatorWorks: (() => {
            if (typeof t.ensureAgent !== "function") return null;
            t.ensureAgent("player:alice");
            return Array.from(state.agents.keys()).includes("player:alice");
          })(),
          bound: typeof t.isBoundAgent === "function" ? t.isBoundAgent("agent_0000") : null,
          details: document.getElementById("agentDetails").innerHTML,
          list: document.getElementById("agentList").innerHTML,
        };
        """,
    )
    assert result["errors"] == []
    assert not any(key.startswith("player:") for key in result["agentKeys"])
    assert result["phantomInMap"] is False
    assert result["phantomCreatorWorks"] is False
    assert result["bound"] is True
    assert "Binding" in result["details"]
    assert "you" in result["details"].lower()
    assert "alice" in result["details"]
    assert "you" in result["list"].lower()

    society_world = _world_dict(
        agents=[
            {
                "key": "player:alice",
                "name": "Alice",
                "role": "player",
                "location_key": "loc_0000",
                "mood": 0.0,
                "energy": 1.0,
                "gold": 0,
                "transit": None,
            },
            {
                "key": "agent_0000",
                "name": "Kael",
                "role": "szynkarz",
                "location_key": "loc_0000",
                "mood": 0.0,
                "energy": 1.0,
                "gold": 5,
                "transit": None,
            },
            {
                "key": "agent_0001",
                "name": "Barris",
                "role": "najemnik",
                "location_key": "loc_0001",
                "mood": 0.0,
                "energy": 1.0,
                "gold": 1,
                "transit": None,
            },
        ]
    )
    society_api = {
        "/api/health": health,
        "/api/world": society_world,
        "/api/feed?after=-1&limit=100": feed,
        "/api/society": {
            "trust": {"edges": 1, "density": 0.5, "mean_degree": 0.5},
            "tasks": {"open": 0, "total": 0},
            "speech": {"utterances": 0, "by_speaker": {}},
            "activation": {"active_per_tick": [], "routine": []},
            "s2": [],
        },
    }
    society_result = _run_view(
        tmp_path,
        "society",
        society_api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        const graph = typeof t.collectTrustGraph === "function" ? t.collectTrustGraph(800, 600) : null;
        return {
          trustNodeKeys: state.trustNodes.map((n) => n.key),
          graphKeys: graph ? graph.nodes.map((n) => n.key) : null,
          trustNodesText: document.getElementById("trustNodes").textContent,
        };
        """,
    )
    assert society_result["errors"] == []
    assert not any(key.startswith("player:") for key in society_result["trustNodeKeys"])
    assert society_result["graphKeys"] is not None
    assert not any(key.startswith("player:") for key in society_result["graphKeys"])
    assert society_result["trustNodesText"] == "2"


# -- D92-T3: player MOVE_TO agency + typed rejection -------------------------


class _FakeActionEngine:
    def __init__(self, rejection: PlayerReceipt | None = None) -> None:
        self.actions: list[dict[str, Any]] = []
        self.rejection = rejection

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
        if self.rejection is not None:
            return self.rejection
        return PlayerReceipt(
            kind="action",
            player_id=client_id,
            agent_id="agent_0000",
            status="accepted",
            queued=True,
            target_tick=0,
        )

    async def submit_player_message(
        self, client_id: str, target: str, message: str, private: bool = False
    ) -> PlayerReceipt:
        del target, message, private
        return PlayerReceipt(
            kind="dialogue",
            player_id=client_id,
            agent_id="agent_0000",
            status="accepted",
            queued=True,
        )


def test_act_endpoint_forwards_move_to_and_returns_typed_rejection(tmp_path: Path) -> None:
    demo_bridge = _live_bridge(tmp_path, [_report(0)])
    rejection = PlayerReceipt(
        kind="action",
        player_id="alice",
        agent_id="agent_0000",
        status="rejected",
        reason="E_IN_TRANSIT",
        detail="agent is in transit and has no turn",
        target_tick=0,
    )
    engine = _FakeActionEngine(rejection=rejection)
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    try:
        demo_bridge.attach_engine(engine, loop)  # type: ignore[arg-type]
        client = _Http(demo_bridge)
        status, receipt = client.post_json(
            "/api/act",
            {"action": {"type": "MOVE_TO", "target_location_id": "l:loc_0001"}},
        )
        assert status == 200
        assert receipt["status"] == "rejected"
        assert receipt["reason"] == "E_IN_TRANSIT"
        assert receipt["detail"] == "agent is in transit and has no turn"
        assert engine.actions == [
            {
                "type": "MOVE_TO",
                "target_location_id": "l:loc_0001",
                "rationale": bridge.DEFAULT_ACT_RATIONALE,
            }
        ]
    finally:
        loop.call_soon_threadsafe(loop.stop)
        thread.join(timeout=2)
        loop.close()
        demo_bridge.close()

    api = {
        "/api/health": _health_live(5),
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": _feed_empty(5),
        "/api/feed?after=5&limit=100": _feed_empty(5),
        "POST /api/act": {
            "__status": 200,
            **rejection.model_dump(mode="json"),
        },
        "POST /api/say": {
            "__status": 200,
            "kind": "dialogue",
            "player_id": "alice",
            "agent_id": "agent_0000",
            "status": "accepted",
            "queued": True,
            "reason": None,
            "detail": None,
        },
    }
    result = _run_view(
        tmp_path,
        "town2d",
        api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        const select = document.getElementById("moveSelect");
        const moveBtn = document.getElementById("moveBtn");
        const legal = typeof t.legalMoveDestinations === "function"
          ? t.legalMoveDestinations().destinations.map((d) => d.key)
          : null;
        select.value = "loc_0001";
        moveBtn.dispatch("click", {});
        await wait(80);
        const actCall = fetchCalls.find((c) => c.method === "POST" && c.url === "/api/act");
        const receiptText = document.getElementById("receipt").textContent;
        state.selected = "agent_0001";
        document.getElementById("sayInput").value = "Witaj w Karczmie";
        document.getElementById("sayBtn").dispatch("click", {});
        await wait(80);
        const sayCall = fetchCalls.filter((c) => c.method === "POST" && c.url === "/api/say").pop();
        return {
          hasSelect: !!select && !!moveBtn,
          hasLegalFn: typeof t.legalMoveDestinations === "function",
          legal,
          moveDisabled: moveBtn.disabled,
          actBody: actCall && actCall.body ? JSON.parse(actCall.body) : null,
          receiptText,
          sayBody: sayCall && sayCall.body ? JSON.parse(sayCall.body) : null,
        };
        """,
    )
    assert result["errors"] == []
    assert result["hasSelect"] is True
    assert result["hasLegalFn"] is True
    assert "loc_0001" in result["legal"]
    assert "loc_0000" not in result["legal"]
    assert result["moveDisabled"] is False
    assert result["actBody"]["action"]["type"] == "MOVE_TO"
    assert result["actBody"]["action"]["target_location_id"] == "l:loc_0001"
    assert "rejected" in result["receiptText"]
    assert "E_IN_TRANSIT" in result["receiptText"]
    assert "agent is in transit and has no turn" in result["receiptText"]
    assert result["sayBody"] == {"target": "agent_0001", "message": "Witaj w Karczmie"}


# -- D92-T4: S2 timeline dedupe ---------------------------------------------


def test_society_timeline_dedupes_sticky_and_keeps_distinct_proposals(tmp_path: Path) -> None:
    long_summary = "x" * 400
    reports = [
        _report(0),
        _report(1, s2_last="p-1 kind=REFLECTION summary=alpha"),
        _report(2, s2_last="p-1 kind=REFLECTION summary=alpha"),
        _report(3, s2_last="p-1 kind=REFLECTION summary=alpha"),
        _report(4, s2_last="p-2 kind=TASK_CREATION summary=beta"),
        _report(5, s2_last="p-2 kind=TASK_CREATION summary=beta"),
        _report(6, s2_last=f"p-3 kind=RELATIONSHIP_DELTA summary={long_summary}"),
        _report(7, s2_last="p-1 kind=REFLECTION summary=alpha"),
    ]
    demo_bridge = _replay_bridge(tmp_path, reports)
    try:
        status, society = _Http(demo_bridge).get_json("/api/society")
        assert status == 200
    finally:
        demo_bridge.close()
    timeline = society["s2"]
    assert [entry["proposal_id"] for entry in timeline] == ["p-1", "p-2", "p-3"]
    assert [entry["tick"] for entry in timeline] == [1, 4, 6]
    assert [entry["kind"] for entry in timeline] == [
        "REFLECTION",
        "TASK_CREATION",
        "RELATIONSHIP_DELTA",
    ]
    assert timeline[0]["summary"] == "alpha"
    assert timeline[1]["summary"] == "beta"
    assert timeline[2]["summary"] == long_summary
    assert len(timeline[2]["summary"]) == 400

    api = {
        "/api/health": _health_live(5),
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": _feed_empty(5),
        "/api/society": {
            "trust": {"edges": 1, "density": 0.5, "mean_degree": 0.5},
            "tasks": {"open": 0, "total": 0},
            "speech": {"utterances": 0, "by_speaker": {}},
            "activation": {"active_per_tick": [], "routine": []},
            # Raw sticky repeats + one duplicate row simulate a pre-dedupe server payload.
            "s2": [
                {"tick": 1, "kind": "REFLECTION", "summary": "alpha"},
                {"tick": 2, "kind": "REFLECTION", "summary": "alpha"},
                {"tick": 1, "kind": "REFLECTION", "summary": "alpha"},
                {"tick": 4, "kind": "TASK_CREATION", "summary": "beta"},
            ],
        },
    }
    result = _run_view(
        tmp_path,
        "society",
        api,
        """
        const t = windowObj.__sociusTest;
        const raw = t.state.society && t.state.society.s2 ? t.state.society.s2 : [];
        const deduped = typeof t.dedupeTimeline === "function" ? t.dedupeTimeline(raw) : raw;
        const html = document.getElementById("s2List").innerHTML;
        return {
          hasDedupe: typeof t.dedupeTimeline === "function",
          dedupedCount: deduped.length,
          dedupedTicks: deduped.map((e) => e.tick),
          rowCount: (html.match(/<li>/g) || []).length,
          html,
        };
        """,
    )
    assert result["errors"] == []
    assert result["hasDedupe"] is True
    assert result["dedupedCount"] == 2
    assert result["dedupedTicks"] == [1, 4]
    assert result["rowCount"] == 2
    assert "t1" in result["html"] and "alpha" in result["html"]
    assert "t4" in result["html"] and "beta" in result["html"]


def test_society_timeline_keeps_distinct_proposals_sharing_kind_and_summary(
    tmp_path: Path,
) -> None:
    # D92-D5 regression: two distinct committed proposals with identical kind+summary must not
    # collapse into one row; the sticky repeat of p-1 must still collapse.
    reports = [
        _report(0),
        _report(1, s2_last="p-1 kind=REFLECTION summary=same text"),
        _report(2, s2_last="p-2 kind=REFLECTION summary=same text"),
        _report(3, s2_last="p-1 kind=REFLECTION summary=same text"),
    ]
    demo_bridge = _replay_bridge(tmp_path, reports)
    try:
        status, society = _Http(demo_bridge).get_json("/api/society")
        assert status == 200
    finally:
        demo_bridge.close()
    timeline = society["s2"]
    assert [entry["proposal_id"] for entry in timeline] == ["p-1", "p-2"]
    assert [entry["tick"] for entry in timeline] == [1, 2]
    assert [entry["kind"] for entry in timeline] == ["REFLECTION", "REFLECTION"]
    assert [entry["summary"] for entry in timeline] == ["same text", "same text"]

    # Feed the real server payload into the society view, plus the raw sticky repeat of p-1
    # (tick 3) so the view-side dedupe by proposal_id is exercised as well.
    api = {
        "/api/health": _health_live(5),
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": _feed_empty(5),
        "/api/society": {
            "trust": {"edges": 1, "density": 0.5, "mean_degree": 0.5},
            "tasks": {"open": 0, "total": 0},
            "speech": {"utterances": 0, "by_speaker": {}},
            "activation": {"active_per_tick": [], "routine": []},
            "s2": [
                *society["s2"],
                {"proposal_id": "p-1", "tick": 3, "kind": "REFLECTION", "summary": "same text"},
            ],
        },
    }
    result = _run_view(
        tmp_path,
        "society",
        api,
        """
        const t = windowObj.__sociusTest;
        const raw = t.state.society && t.state.society.s2 ? t.state.society.s2 : [];
        const deduped = typeof t.dedupeTimeline === "function" ? t.dedupeTimeline(raw) : raw;
        const html = document.getElementById("s2List").innerHTML;
        return {
          rawCount: raw.length,
          dedupedCount: deduped.length,
          dedupedTicks: deduped.map((e) => e.tick),
          dedupedProposalIds: deduped.map((e) => e.proposal_id),
          dedupedKinds: deduped.map((e) => e.kind),
          rowCount: (html.match(/<li>/g) || []).length,
          html,
        };
        """,
    )
    assert result["errors"] == []
    assert result["rawCount"] == 3
    assert result["dedupedCount"] == 2
    assert result["dedupedProposalIds"] == ["p-1", "p-2"]
    assert result["dedupedTicks"] == [1, 2]
    assert result["dedupedKinds"] == ["REFLECTION", "REFLECTION"]
    assert result["rowCount"] == 2
    assert "t3" not in result["html"]
    assert "t1" in result["html"] and "t2" in result["html"]
    assert result["html"].count("REFLECTION") == 2
    assert result["html"].count("same text") == 2


# -- D92-T5: deterministic topology-reflecting trust layout ------------------


def test_trust_layout_is_deterministic_and_topology_reflecting(tmp_path: Path) -> None:
    api = {
        "/api/health": _health_live(5),
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": _feed_empty(5),
        "/api/society": {
            "trust": {"edges": 2, "density": 0.67, "mean_degree": 1.33},
            "tasks": {"open": 0, "total": 0},
            "speech": {"utterances": 0, "by_speaker": {}},
            "activation": {"active_per_tick": [], "routine": []},
            "s2": [],
        },
    }
    result = _run_view(
        tmp_path,
        "society",
        api,
        """
        const t = windowObj.__sociusTest;
        let out = {
          hasLayoutFn: typeof t.computeTrustLayout === "function",
          edgeCount: t.state.trustEdges.length,
          edges: t.state.trustEdges.map((e) => ({
            fromKey: e.fromKey, toKey: e.toKey, direction: e.direction,
            trustSign: e.trustSign, emergent: e.emergent, label: e.label,
            trust: e.trust,
          })),
          nodeKeys: t.state.trustNodes.map((n) => n.key),
          ctxTexts: ctxCalls.fillText.slice(),
          strokeStyles: ctxCalls.strokeStyle.slice(),
          lineWidths: ctxCalls.lineWidth.slice(),
        };
        if (typeof t.computeTrustLayout === "function") {
          const nodes = ["agent_0000","agent_0001","agent_0002","agent_0003","agent_0004","agent_0005","agent_0006"]
            .map((key) => ({ key, name: key, role: "" }));
          const chainEdges = [];
          for (let i = 1; i < nodes.length; i++) {
            chainEdges.push({ from: nodes[i].key, to: nodes[i - 1].key, trust: 0.1, affinity: 0.5 });
          }
          const hubEdges = [];
          for (let i = 1; i < nodes.length; i++) {
            hubEdges.push({ from: "agent_0000", to: nodes[i].key, trust: 0.2, affinity: 0.5 });
          }
          const layoutToObj = (map) => Object.fromEntries(map.entries());
          const chain1 = layoutToObj(t.computeTrustLayout(nodes, chainEdges, 800, 600));
          const chain2 = layoutToObj(t.computeTrustLayout(nodes.slice().reverse(), chainEdges.slice().reverse(), 800, 600));
          const hub = layoutToObj(t.computeTrustLayout(nodes, hubEdges, 800, 600));
          const cx = 400, cy = 300;
          const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
          const centroidDist = (pos) => Math.hypot(pos.x - cx, pos.y - cy);
          const hubCenterDist = centroidDist(hub["agent_0000"]);
          const hubLeafDists = nodes.slice(1).map((n) => centroidDist(hub[n.key]));
          const hubAvgLeaf = hubLeafDists.reduce((a, b) => a + b, 0) / hubLeafDists.length;
          // Chain middle node eccentricity vs star hub eccentricity.
          const chainEcc = (() => {
            const pts = nodes.map((n) => chain1[n.key]);
            let c = { x: 0, y: 0 };
            for (const p of pts) { c.x += p.x / pts.length; c.y += p.y / pts.length; }
            const sortedByCentrality = nodes.slice().sort((a, b) =>
              Math.hypot(chain1[a.key].x - c.x, chain1[a.key].y - c.y) -
              Math.hypot(chain1[b.key].x - c.x, chain1[b.key].y - c.y));
            const center = chain1[sortedByCentrality[0].key];
            const ds = nodes.map((n) => dist(center, chain1[n.key])).filter((d) => d > 0);
            return Math.max(...ds) / Math.max(1e-6, Math.min(...ds));
          })();
          const hubEcc = (() => {
            const center = hub["agent_0000"];
            const ds = nodes.slice(1).map((n) => dist(center, hub[n.key]));
            return Math.max(...ds) / Math.max(1e-6, Math.min(...ds));
          })();
          out.layout = {
            chainDeterministic: JSON.stringify(chain1) === JSON.stringify(chain2),
            coords: chain1["agent_0000"],
            chainVsHubDiffer: JSON.stringify(chain1) !== JSON.stringify(hub),
            hubCenterDist, hubAvgLeaf, chainEcc, hubEcc,
            chainPositions: chain1, hubPositions: hub,
          };
        }
        return out;
        """,
    )
    assert result["errors"] == []
    assert result["hasLayoutFn"] is True
    layout = result["layout"]
    assert layout["chainDeterministic"] is True
    assert layout["chainVsHubDiffer"] is True
    # Hub centre sits much nearer the centroid than its leaves; chain is spread out.
    assert layout["hubCenterDist"] < layout["hubAvgLeaf"] * 0.6
    assert layout["hubEcc"] < layout["chainEcc"]

    edges = {(e["fromKey"], e["toKey"]): e for e in result["edges"]}
    chain_edge = edges[("agent_0001", "agent_0000")]
    assert chain_edge["direction"] == "agent_0001→agent_0000"
    assert chain_edge["trustSign"] == "positive"
    assert chain_edge["emergent"] is False
    assert chain_edge["label"] == "+0.20"
    emergent_edge = edges[("agent_0000", "agent_0002")]
    assert emergent_edge["direction"] == "agent_0000→agent_0002"
    assert emergent_edge["trustSign"] == "negative"
    assert emergent_edge["emergent"] is True
    assert emergent_edge["label"] == "-0.40 emergent"
    assert any("emergent" in text for text in result["ctxTexts"])
    assert any("-0.40" in text for text in result["ctxTexts"])
    assert any("255, 107, 107" in style for style in result["strokeStyles"])
    assert any("46, 204, 113" in style for style in result["strokeStyles"])
    assert result["lineWidths"]


# -- D94-T4: society speaker chart and town2d label show the player as you (alice) ----------


def test_d94_player_speaker_labels_you_alice_in_society_and_town2d(tmp_path: Path) -> None:
    player_speak = SpeakTo(
        type="SPEAK_TO",
        rationale="player says hi",
        target_agent_id="a:agent_0001",
        dialogue="Cześć Barris",
    )
    agent_speak = SpeakTo(
        type="SPEAK_TO",
        rationale="agent replies",
        target_agent_id="player:alice",
        dialogue="Cześć alice",
    )
    reports = [
        _report(
            5,
            commands=(
                _command(5, "player:alice", player_speak, index=1),
                _command(5, "agent_0000", agent_speak, index=2),
            ),
        )
    ]
    demo_bridge = _live_bridge(tmp_path, reports, player="alice", agent="agent_0000")
    try:
        client = _Http(demo_bridge)
        _, society = client.get_json("/api/society")
        health = demo_bridge.health()
    finally:
        demo_bridge.close()
    assert society["speech"]["by_speaker"] == {"agent_0000": 1, "you (alice)": 1}

    api = {
        "/api/health": health,
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": _feed_empty(5),
        "/api/feed?after=5&limit=100": _feed_empty(5),
        "/api/society": {
            **society,
            "speech": {"utterances": 1, "by_speaker": {"player:alice": 1}},
        },
    }
    society_result = _run_view(
        tmp_path,
        "society",
        api,
        """
        const t = windowObj.__sociusTest;
        t.updateUI();
        return { texts: ctxCalls.fillText.map(String) };
        """,
    )
    assert society_result["errors"] == []
    texts = society_result["texts"]
    assert any("you (alice)" in text for text in texts), texts
    assert not any("player:alice" in text for text in texts), texts

    town_api = {
        "/api/health": health,
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": _feed_empty(5),
        "/api/feed?after=5&limit=100": _feed_empty(5),
    }
    town_result = _run_view(
        tmp_path,
        "town2d",
        town_api,
        """
        const t = windowObj.__sociusTest;
        return {
          playerTarget: t.actionTargetDisplay("player:alice"),
          agentTarget: t.actionTargetDisplay("a:agent_0001"),
        };
        """,
    )
    assert town_result["errors"] == []
    assert town_result["playerTarget"] == "you (alice)"
    assert town_result["agentTarget"] == "Barris"
