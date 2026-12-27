"""D92-a: visible per-agent action labels in the demos (examples-only; no DB/network/LLM).

Covers the four D92-a surfaces: town2d conversation feed tags for every committed command,
town2d agent list/selected panel/map tooltip latest action with target, and the society view's
Actions panel as-of-tick semantics. Browser-side behaviour is exercised with Node over a minimal
DOM/fetch harness (skipped only when Node is unavailable). Feed/world payloads come from the real
bridge over a synthetic replay trace.
"""

from __future__ import annotations

import importlib.util
import io
import json
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from socius_engine.config import Settings
from socius_engine.domain import (
    AgentTurnReport,
    BeginTask,
    CognitiveState,
    DispatchCommand,
    Improvise,
    MoveTo,
    PayGold,
    SpeakTo,
    TickReport,
    WaitAction,
)

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = ROOT / "examples" / "bridge" / "server.py"
TOWN2D_PATH = ROOT / "examples" / "town2d" / "index.html"
SOCIETY_PATH = ROOT / "examples" / "society" / "index.html"
SESSION_ID = "sess-d92a"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _load_bridge() -> Any:
    spec = importlib.util.spec_from_file_location("d92a_demo_bridge", BRIDGE_PATH)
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
        cognitive_active=len(agents),
        system2_calls=0,
        system2_committed=0,
        system2_last_committed=None,
        tick_duration_ms=1,
        commands=commands,
        trace_id=f"{SESSION_ID}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
    )


def _turn(agent_id: str, action_type: str | None) -> AgentTurnReport:
    return AgentTurnReport(
        agent_id=agent_id,
        cognitive_state=CognitiveState.ACTIVE,
        action_type=action_type,
        attempts=1,
        degraded=False,
    )


def _reports() -> list[TickReport]:
    speak = SpeakTo(
        type="SPEAK_TO",
        rationale="wita Barrisa",
        target_agent_id="a:agent_0001",
        dialogue="Cześć, Barris.",
    )
    wait = WaitAction(type="WAIT", rationale="czeka na gości", duration_ticks=1)
    move = MoveTo(type="MOVE_TO", rationale="idzie do karczmy", target_location_id="l:loc_0001")
    begin = BeginTask(type="BEGIN_TASK", rationale="zaczyna zadanie", task_id="task_alpha")
    pay = PayGold(
        type="PAY_GOLD",
        rationale="płaci Barrisowi",
        target_agent_id="a:agent_0001",
        amount=2,
    )
    improvise = Improvise(type="IMPROVISE", rationale="rozkłada mapę", what="rozkłada mapę")
    return [
        _report(0, commands=()),  # empty tick: no stale action may appear as-of 0
        _report(
            1,
            agents=(_turn("agent_0000", "SPEAK_TO"), _turn("agent_0001", "WAIT")),
            commands=(
                _command(1, "agent_0000", speak, index=1),
                _command(1, "agent_0001", wait, index=2),
            ),
        ),
        _report(
            2,
            agents=(_turn("agent_0000", "MOVE_TO"), _turn("agent_0001", "BEGIN_TASK")),
            commands=(
                _command(2, "agent_0000", move, index=3),
                _command(2, "agent_0001", begin, index=4),
            ),
        ),
        _report(
            3,
            agents=(_turn("agent_0000", "PAY_GOLD"), _turn("agent_0001", "IMPROVISE")),
            commands=(
                _command(3, "agent_0000", pay, index=5),
                _command(3, "agent_0001", improvise, index=6),
            ),
        ),
        _report(4, commands=()),
    ]


def _write_trace(tmp_path: Path, reports: list[TickReport]) -> Path:
    path = tmp_path / "trace.jsonl"
    lines = [json.dumps(report.model_dump(mode="json"), ensure_ascii=False) for report in reports]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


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


# -- Node view harness --------------------------------------------------------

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
  ? ["state", "computeMapModel", "updateTooltip", "updateUI", "isBoundAgent",
     "boundAgentKey", "actorName", "ensureAgent", "collectEntries", "refreshAgentsAsOf",
     "updateConversation", "formatActionTag", "latestActionTag"]
  : ["state", "computeLatestActions", "updateActionPanel", "updateUI",
     "requestScrubTick", "updateS2Timeline", "dedupeTimeline", "trustNodeEntries"];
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
    harness_path = tmp_path / "d92a_harness.mjs"
    api_path = tmp_path / "d92a_api.json"
    scenario_path = tmp_path / "d92a_scenario.js"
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
    result = json.loads(lines[-1])
    assert "__exception" not in result, result.get("__exception")
    assert result.get("errors") == [], result.get("errors")
    return result


def _health_live(tick: int = 4, **overrides: Any) -> dict[str, Any]:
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


def _world_dict() -> dict[str, Any]:
    return {
        "world_source": "graph",
        "tick": 4,
        "locations": [
            {"key": "loc_0000", "name": "Rynek", "kind": "room", "region": None},
            {"key": "loc_0001", "name": "Karczma", "kind": "room", "region": None},
            {"key": "loc_0002", "name": "Trakt", "kind": "room", "region": None},
        ],
        "routes": [
            {"from": "loc_0000", "to": "loc_0001", "travel_ticks": 2},
            {"from": "loc_0001", "to": "loc_0002", "travel_ticks": 3},
        ],
        "agents": [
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
        "knows": [],
        "layout": {
            "loc_0000": {"x": 0.25, "y": 0.25},
            "loc_0001": {"x": 0.75, "y": 0.25},
            "loc_0002": {"x": 0.25, "y": 0.75},
        },
    }


def _society_payload() -> dict[str, Any]:
    return {
        "trust": {"edges": 0, "density": 0.0, "mean_degree": 0.0},
        "tasks": {"open": 0, "total": 0},
        "speech": {"utterances": 0, "by_speaker": {}},
        "activation": {"active_per_tick": [], "routine": []},
        "s2": [],
    }


def _feed_from_bridge(tmp_path: Path) -> dict[str, Any]:
    demo_bridge = _replay_bridge(tmp_path, _reports())
    try:
        status, feed = _Http(demo_bridge).get_json("/api/feed?after=-1&limit=100")
    finally:
        demo_bridge.close()
    assert status == 200
    rows = feed["rows"]
    assert [row["tick"] for row in rows] == [0, 1, 2, 3, 4]
    return feed


# -- D92a-T1: conversation feed action tags ----------------------------------


def test_town_conversation_feed_tags_dialogue_and_non_speech_actions(tmp_path: Path) -> None:
    feed = _feed_from_bridge(tmp_path)
    api = {
        "/api/health": _health_live(4),
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": feed,
        "/api/feed?after=4&limit=100": {"cursor": 4, "rows": []},
    }
    result = _run_view(
        tmp_path,
        "town2d",
        api,
        """
        const t = windowObj.__sociusTest;
        t.state.convFilter = "all";
        t.updateConversation();
        const html = document.getElementById("conversationList").innerHTML;
        const all = t.collectEntries(4, "all");
        const at0 = t.collectEntries(0, "all");
        const at1 = t.collectEntries(1, "all");
        return {
          hasCollect: typeof t.collectEntries === "function",
          html,
          taggedCount: all.filter((e) => !!e.actionTag).length,
          kinds: Array.from(new Set(all.map((e) => e.kind))).sort(),
          tags: Array.from(new Set(all.map((e) => e.actionTag).filter(Boolean))).sort(),
          at0Tags: at0.map((e) => e.actionTag).filter(Boolean),
          at1Tags: Array.from(new Set(at1.map((e) => e.actionTag).filter(Boolean))).sort(),
        };
        """,
    )
    assert result["hasCollect"] is True
    html = result["html"]
    assert "[SPEAK_TO → Barris]" in html
    assert "Cześć, Barris." in html
    assert "[WAIT]" in html
    assert "[MOVE_TO → Karczma]" in html
    assert "[BEGIN_TASK → task_alpha]" in html
    assert "[PAY_GOLD → Barris]" in html
    assert "[IMPROVISE]" in html
    # Rationale/thought entries are kept and carry the same action tag.
    for thought in ("wita Barrisa", "czeka na gości", "idzie do karczmy", "rozkłada mapę"):
        assert thought in html
    assert result["kinds"] == ["action", "dialogue", "thought"]
    assert result["taggedCount"] == 12
    assert result["tags"] == [
        "BEGIN_TASK → task_alpha",
        "IMPROVISE",
        "MOVE_TO → Karczma",
        "PAY_GOLD → Barris",
        "SPEAK_TO → Barris",
        "WAIT",
    ]
    # Empty tick 0 never shows a later tick's action; tick 1 stops at tick 1.
    assert result["at0Tags"] == []
    assert result["at1Tags"] == ["SPEAK_TO → Barris", "WAIT"]


# -- D92a-T2: town agent list / panel / map tooltip ---------------------------


def test_town_agent_list_panel_and_tooltip_show_latest_action_with_target(
    tmp_path: Path,
) -> None:
    feed = _feed_from_bridge(tmp_path)
    api = {
        "/api/health": _health_live(4),
        "/api/world": _world_dict(),
        "/api/feed?after=-1&limit=100": feed,
        "/api/feed?after=4&limit=100": {"cursor": 4, "rows": []},
    }
    result = _run_view(
        tmp_path,
        "town2d",
        api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        const initialList = document.getElementById("agentList").innerHTML;
        function viewAt(tick) {
          t.refreshAgentsAsOf(tick);
          state.row = state.rowsByTick.get(tick) || null;
          state.tick = tick;
          state.selected = "agent_0000";
          t.updateUI();
          t.updateTooltip("agent_0000", 120, 120);
          return {
            list: document.getElementById("agentList").innerHTML,
            details: document.getElementById("agentDetails").innerHTML,
            tooltip: document.getElementById("agentTooltip").innerHTML,
          };
        }
        return {
          initialList,
          at2: viewAt(2),
          at1: viewAt(1),
          at0: viewAt(0),
        };
        """,
    )
    # Live latest tick 4 shows the tick-3 actions with target.
    assert "Kael" in result["initialList"]
    assert "PAY_GOLD → Barris" in result["initialList"]
    assert "IMPROVISE" in result["initialList"]
    # As-of tick 2: list row, selected panel and map hover tooltip all carry type + target.
    at2 = result["at2"]
    assert "MOVE_TO → Karczma" in at2["list"]
    assert "BEGIN_TASK → task_alpha" in at2["list"]
    assert "Last action" in at2["details"]
    assert "MOVE_TO → Karczma" in at2["details"]
    assert "last action: MOVE_TO → Karczma" in at2["tooltip"]
    # As-of tick 1 never leaks the tick-2 move/task.
    at1 = result["at1"]
    assert "SPEAK_TO → Barris" in at1["list"]
    assert "WAIT" in at1["list"]
    assert "MOVE_TO" not in at1["list"]
    assert "MOVE_TO" not in at1["details"]
    assert "last action: SPEAK_TO → Barris" in at1["tooltip"]
    # Empty tick 0 clears the stale action everywhere.
    at0 = result["at0"]
    assert "SPEAK_TO" not in at0["list"]
    assert "MOVE_TO" not in at0["list"]
    assert "SPEAK_TO" not in at0["details"]
    assert "last action: —" in at0["tooltip"]


# -- D92a-T4: society Actions panel ------------------------------------------


def test_society_actions_panel_is_as_of_tick_and_replay_scrub_consistent(
    tmp_path: Path,
) -> None:
    feed = _feed_from_bridge(tmp_path)
    rows_by_tick = {row["tick"]: row for row in feed["rows"]}
    world = _world_dict()
    society = _society_payload()
    api: dict[str, Any] = {
        "/api/health": _health_live(4),
        "/api/world": world,
        "/api/society": society,
        "/api/feed?after=-1&limit=100": feed,
        "/api/feed?after=4&limit=100": {"cursor": 4, "rows": []},
    }
    for tick, row in rows_by_tick.items():
        api[f"/api/feed?tick={tick}"] = {"row": row}
        api[f"/api/world?tick={tick}"] = world
        api[f"/api/society?tick={tick}"] = society
    result = _run_view(
        tmp_path,
        "society",
        api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        const latest = (tick) => typeof t.computeLatestActions === "function"
          ? t.computeLatestActions(tick) : [];
        const liveHtml = document.getElementById("actionList").innerHTML;
        const liveActions = latest(4);
        state.uiMode = "scrub";
        state.scrubKind = "replay";
        state.scrubActive = true;
        state.minTick = 0;
        state.maxTick = 4;
        state.horizonMinTick = 0;
        state.horizonMaxTick = 4;
        await t.requestScrubTick(2);
        const html2 = document.getElementById("actionList").innerHTML;
        const actions2 = latest(2);
        await t.requestScrubTick(1);
        const html1 = document.getElementById("actionList").innerHTML;
        const actions1 = latest(1);
        await t.requestScrubTick(0);
        const html0 = document.getElementById("actionList").innerHTML;
        const actions0 = latest(0);
        await t.requestScrubTick(2);
        const html2Again = document.getElementById("actionList").innerHTML;
        return {
          liveHtml,
          liveActions,
          html2,
          actions2,
          html1,
          actions1,
          html0,
          actions0,
          html2Again,
        };
        """,
    )

    def tags(actions: list[dict[str, Any]]) -> list[tuple[str, str, int]]:
        return [(a["name"], a["tag"], a["tick"]) for a in actions]

    # Live viewed tick 4 shows the latest committed tick-3 actions.
    assert result["liveHtml"].find("PAY_GOLD → Barris") >= 0
    assert "IMPROVISE" in result["liveHtml"]
    assert "·" in result["liveHtml"]
    assert tags(result["liveActions"]) == [
        ("Kael", "PAY_GOLD → Barris", 3),
        ("Barris", "IMPROVISE", 3),
    ]
    # Scrub to tick 2: latest per agent at tick 2; no future tick-3 action leaks.
    assert "MOVE_TO → Karczma" in result["html2"]
    assert "BEGIN_TASK → task_alpha" in result["html2"]
    assert "t2" in result["html2"]
    assert "PAY_GOLD" not in result["html2"]
    assert "IMPROVISE" not in result["html2"]
    assert tags(result["actions2"]) == [
        ("Kael", "MOVE_TO → Karczma", 2),
        ("Barris", "BEGIN_TASK → task_alpha", 2),
    ]
    # Scrub back to tick 1: only tick-1 actions.
    assert tags(result["actions1"]) == [
        ("Kael", "SPEAK_TO → Barris", 1),
        ("Barris", "WAIT", 1),
    ]
    assert "MOVE_TO" not in result["html1"]
    # Empty tick 0 has no stale action at all.
    assert result["actions0"] == []
    assert "action-row" not in result["html0"]
    assert "No actions as of this tick." in result["html0"]
    assert "SPEAK_TO" not in result["html0"]
    # Same feed input -> identical rendering (determinism).
    assert result["html2Again"] == result["html2"]


# -- D92a-D5: empty tick clears previously rendered actions -------------------


def test_empty_tick_shows_no_stale_action_in_both_views(tmp_path: Path) -> None:
    feed = _feed_from_bridge(tmp_path)
    rows_by_tick = {row["tick"]: row for row in feed["rows"]}
    world = _world_dict()
    society = _society_payload()
    town_api = {
        "/api/health": _health_live(4),
        "/api/world": world,
        "/api/feed?after=-1&limit=100": feed,
        "/api/feed?after=4&limit=100": {"cursor": 4, "rows": []},
    }
    town_result = _run_view(
        tmp_path,
        "town2d",
        town_api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        state.row = state.rowsByTick.get(3);
        state.tick = 3;
        state.selected = "agent_0000";
        t.updateUI();
        t.updateTooltip("agent_0000", 100, 100);
        const before = {
          list: document.getElementById("agentList").innerHTML,
          tooltip: document.getElementById("agentTooltip").innerHTML,
        };
        t.refreshAgentsAsOf(0);
        state.row = state.rowsByTick.get(0) || null;
        state.tick = 0;
        state.convFilter = "all";
        t.updateUI();
        t.updateTooltip("agent_0000", 100, 100);
        return {
          before,
          afterList: document.getElementById("agentList").innerHTML,
          afterDetails: document.getElementById("agentDetails").innerHTML,
          afterTooltip: document.getElementById("agentTooltip").innerHTML,
          afterConv: document.getElementById("conversationList").innerHTML,
        };
        """,
    )
    assert "PAY_GOLD → Barris" in town_result["before"]["list"]
    assert "last action: PAY_GOLD → Barris" in town_result["before"]["tooltip"]
    assert "PAY_GOLD" not in town_result["afterList"]
    assert "PAY_GOLD" not in town_result["afterDetails"]
    assert "last action: —" in town_result["afterTooltip"]
    assert "PAY_GOLD" not in town_result["afterConv"]
    assert "MOVE_TO" not in town_result["afterConv"]

    society_api: dict[str, Any] = {
        "/api/health": _health_live(4),
        "/api/world": world,
        "/api/society": society,
        "/api/feed?after=-1&limit=100": feed,
        "/api/feed?after=4&limit=100": {"cursor": 4, "rows": []},
    }
    for tick, row in rows_by_tick.items():
        society_api[f"/api/feed?tick={tick}"] = {"row": row}
        society_api[f"/api/world?tick={tick}"] = world
        society_api[f"/api/society?tick={tick}"] = society
    society_result = _run_view(
        tmp_path,
        "society",
        society_api,
        """
        const t = windowObj.__sociusTest;
        const state = t.state;
        const latest = (tick) => typeof t.computeLatestActions === "function"
          ? t.computeLatestActions(tick) : [];
        state.uiMode = "scrub";
        state.scrubKind = "replay";
        state.scrubActive = true;
        state.minTick = 0;
        state.maxTick = 4;
        state.horizonMinTick = 0;
        state.horizonMaxTick = 4;
        await t.requestScrubTick(3);
        const before = document.getElementById("actionList").innerHTML;
        await t.requestScrubTick(0);
        return {
          before,
          after: document.getElementById("actionList").innerHTML,
          afterActions: latest(0),
        };
        """,
    )
    assert "PAY_GOLD → Barris" in society_result["before"]
    assert society_result["afterActions"] == []
    assert "PAY_GOLD" not in society_result["after"]
    assert "action-row" not in society_result["after"]
    assert "No actions as of this tick." in society_result["after"]
