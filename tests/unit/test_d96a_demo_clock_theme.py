"""D96-a: demo clock theme (day/night, seasons, holidays) — examples-only, no DB/network/LLM.

Covers the bridge clock authority (one ``ClockConfig`` per session; the eight D96 clock values
forwarded on ``feed``/``health``/``world``/``society``; D96+ rows carry their own engine-derived
clock, pre-D96 rows fall back to ``clock_for``), the pure client ``themeForClock`` function in
both views, and replay-scrub parity (the theme follows the viewed tick with no future leak).
Browser-side behaviour runs with Node over a minimal DOM/canvas harness (skipped when Node is
unavailable), in the shape of the D92/D92-a demo harnesses.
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
from types import SimpleNamespace
from typing import Any

import pytest

from socius_engine.api import ClockConfig, ClockView, clock_for
from socius_engine.config import Settings
from socius_engine.domain import TickReport

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = ROOT / "examples" / "bridge" / "server.py"
TOWN2D_PATH = ROOT / "examples" / "town2d" / "index.html"
SOCIETY_PATH = ROOT / "examples" / "society" / "index.html"
SESSION_ID = "sess-d96a"
NOW = datetime(2026, 1, 1, tzinfo=UTC)

CLOCK_FIELDS = (
    "day",
    "year",
    "day_of_year",
    "season",
    "holiday",
    "phase",
    "hour_of_day",
    "is_night",
)
# Custom calendar: 4 ticks/day, 8 days/year (2 days per season, holiday on the last two days).
CUSTOM_CONFIG = ClockConfig(ticks_per_day=4, days_per_year=8, night_start_hour=21, night_end_hour=5)


def _load_bridge() -> Any:
    spec = importlib.util.spec_from_file_location("d96a_demo_bridge", BRIDGE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


bridge = _load_bridge()


def _settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = {
        "neo4j_uri": "bolt://127.0.0.1:1",
        "neo4j_read_user": "socius_ro",
        "neo4j_read_password": "socius_ro",
        "neo4j_database": "neo4j",
    }
    base.update(overrides)
    return Settings(**base)


def _report(tick: int, *, ticks_per_day: int = 20, clock: ClockView | None = None) -> TickReport:
    values: dict[str, Any] = {}
    if clock is not None:
        values = {field: getattr(clock, field) for field in CLOCK_FIELDS}
    return TickReport(
        session_id=SESSION_ID,
        tick_id=tick,
        status="COMMIT",
        ticks_per_day=ticks_per_day,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        cognitive_active=0,
        tick_duration_ms=1,
        trace_id=f"{SESSION_ID}:tick:{tick}",
        started_at=NOW,
        finished_at=NOW,
        **values,
    )


def _write_trace(
    tmp_path: Path,
    reports: list[TickReport],
    *,
    legacy: bool = False,
) -> Path:
    path = tmp_path / "trace.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for report in reports:
        record = report.model_dump(mode="json")
        if legacy:
            for field in CLOCK_FIELDS:
                record.pop(field, None)
        rows.append(record)
    path.write_text("\n".join(json.dumps(row) for row in rows) + ("\n" if rows else ""))
    return path


def _clock_dict(clock: ClockView) -> dict[str, Any]:
    return {field: getattr(clock, field) for field in CLOCK_FIELDS}


def _bridge(tmp_path: Path, reports: list[TickReport], settings: Settings, *, legacy: bool):
    trace_path = _write_trace(tmp_path, reports, legacy=legacy)
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="replay",
        trace_path=trace_path,
        session_id=SESSION_ID,
        fixture=fixture,
        settings=settings,
        graph_enabled=False,
    )
    return demo_bridge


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

    def _raw(
        self,
        method: str,
        path: str,
        *,
        body: bytes,
        headers: dict[str, str],
    ) -> tuple[int, str, bytes]:
        header_lines = [f"{method} {path} HTTP/1.1", "Host: 127.0.0.1:0"]
        for key, value in headers.items():
            header_lines.append(f"{key}: {value}")
        if body:
            header_lines.append(f"Content-Length: {len(body)}")
        raw_request = ("\r\n".join(header_lines) + "\r\n\r\n").encode("utf-8") + body
        connection = _FakeConnection(raw_request)
        bridge._BridgeHandler(connection, ("127.0.0.1", 0), _FakeServer(self.bridge))
        response = bytes(connection.written)
        head, separator, payload = response.partition(b"\r\n\r\n")
        assert separator, response[:200]
        lines = head.decode("utf-8").split("\r\n")
        status = int(lines[0].split()[1])
        parsed: dict[str, str] = {}
        for line in lines[1:]:
            key, _, value = line.partition(":")
            parsed[key.strip().lower()] = value.strip()
        length = parsed.get("content-length")
        if length is not None:
            payload = payload[: int(length)]
        return status, parsed.get("content-type", ""), payload


# -- bridge clock forwarding --------------------------------------------------


def test_bridge_replay_forwards_clock_on_feed_health_world_society(tmp_path: Path) -> None:
    settings = _settings(ticks_per_day=4, days_per_year=8)
    ticks = [0, 7, 8, 23, 24, 31]
    demo_bridge = _bridge(
        tmp_path,
        [_report(tick, ticks_per_day=4) for tick in ticks],
        settings,
        legacy=True,
    )
    try:
        assert demo_bridge.clock_config == CUSTOM_CONFIG
        client = _Http(demo_bridge)

        status, health = client.get_json("/api/health")
        assert status == 200
        last = clock_for(31, CUSTOM_CONFIG)
        assert {field: health[field] for field in CLOCK_FIELDS} == _clock_dict(last)
        assert health["world_day"] == last.day == 8
        assert health["season"] == "zima"
        assert health["holiday"] == "boze_narodzenie"

        status, feed = client.get_json("/api/feed?after=-1&limit=100")
        assert status == 200
        assert [row["tick"] for row in feed["rows"]] == ticks
        for row in feed["rows"]:
            expected = clock_for(row["tick"], CUSTOM_CONFIG)
            assert {field: row[field] for field in CLOCK_FIELDS} == _clock_dict(expected)

        status, feed_at = client.get_json("/api/feed?tick=8")
        assert status == 200
        expected8 = clock_for(8, CUSTOM_CONFIG)
        assert {field: feed_at["row"][field] for field in CLOCK_FIELDS} == _clock_dict(expected8)

        # Season boundary across day 2 (tick 7, wiosna) -> day 3 (tick 8, lato).
        rows_by_tick = {row["tick"]: row for row in feed["rows"]}
        assert rows_by_tick[7]["season"] == "wiosna"
        assert rows_by_tick[8]["season"] == "lato"
        assert rows_by_tick[7]["day"] == 2
        assert rows_by_tick[8]["day"] == 3
        # Holiday boundary across day 6 (tick 23, no holiday) -> day 7 (tick 24, holiday).
        assert rows_by_tick[23]["holiday"] is None
        assert rows_by_tick[24]["holiday"] == "boze_narodzenie"
        assert rows_by_tick[24]["season"] == "zima"
        # Night flag follows the custom night window (21..5): tick 0 hour 0 is night, tick 7 hour
        # 18 is day.
        assert rows_by_tick[0]["hour_of_day"] == 0 and rows_by_tick[0]["is_night"] is True
        assert rows_by_tick[7]["hour_of_day"] == 18 and rows_by_tick[7]["is_night"] is False

        for tick in (7, 8, 24, 31):
            status, world = client.get_json(f"/api/world?tick={tick}")
            assert status == 200
            assert {field: world[field] for field in CLOCK_FIELDS} == _clock_dict(
                clock_for(tick, CUSTOM_CONFIG)
            )
            status, society = client.get_json(f"/api/society?tick={tick}")
            assert status == 200
            assert {field: society[field] for field in CLOCK_FIELDS} == _clock_dict(
                clock_for(tick, CUSTOM_CONFIG)
            )

        status, world_latest = client.get_json("/api/world")
        assert status == 200
        assert {field: world_latest[field] for field in CLOCK_FIELDS} == _clock_dict(last)
        status, society_latest = client.get_json("/api/society")
        assert status == 200
        assert {field: society_latest[field] for field in CLOCK_FIELDS} == _clock_dict(last)
    finally:
        demo_bridge.close()


def test_bridge_live_uses_engine_clock_config_as_the_clock_authority(tmp_path: Path) -> None:
    trace_path = _write_trace(tmp_path, [_report(15)], legacy=True)
    fixture = bridge.load_fixture(bridge.DEFAULT_SCENARIO)
    demo_bridge = bridge.DemoBridge(
        mode="live",
        trace_path=trace_path,
        session_id=SESSION_ID,
        fixture=fixture,
        settings=_settings(),
        graph_enabled=False,
    )
    engine_config = ClockConfig(
        ticks_per_day=4, days_per_year=12, night_start_hour=22, night_end_hour=4
    )
    engine = SimpleNamespace(clock_config=engine_config, ticks_per_day=4)
    demo_bridge.attach_engine(engine, SimpleNamespace())  # type: ignore[arg-type]
    try:
        assert demo_bridge.clock_config == engine_config
        assert demo_bridge.clock_config != _settings_clock_config(_settings())
        expected = clock_for(15, engine_config)
        assert demo_bridge.health()["day"] == expected.day == 4
        assert demo_bridge.health()["season"] == expected.season
        status, feed = _Http(demo_bridge).get_json("/api/feed?after=-1&limit=10")
        assert status == 200
        row = feed["rows"][0]
        assert {field: row[field] for field in CLOCK_FIELDS} == _clock_dict(expected)
        world = demo_bridge.world()
        society = demo_bridge.society()
        assert {field: world[field] for field in CLOCK_FIELDS} == _clock_dict(expected)
        assert {field: society[field] for field in CLOCK_FIELDS} == _clock_dict(expected)
    finally:
        demo_bridge.close()


def _settings_clock_config(settings: Settings) -> ClockConfig:
    return ClockConfig(
        ticks_per_day=settings.ticks_per_day,
        days_per_year=settings.days_per_year,
        night_start_hour=settings.night_start_hour,
        night_end_hour=settings.night_end_hour,
    )


def test_bridge_engine_derived_row_clock_wins_over_session_config(tmp_path: Path) -> None:
    # Tick 140: day 8 under 20 ticks/day. The row was written by an engine with its own
    # calendar (8 days/year, night 05..07) so its season/holiday/night differ from the default
    # replay settings (20 days/year, night 21..05).
    row_config = ClockConfig(
        ticks_per_day=20, days_per_year=8, night_start_hour=5, night_end_hour=7
    )
    row_clock = clock_for(140, row_config)
    assert (row_clock.day, row_clock.season, row_clock.holiday, row_clock.is_night) == (
        8,
        "zima",
        "boze_narodzenie",
        False,
    )
    session_clock = clock_for(140, ClockConfig())
    assert session_clock.season == "lato"
    assert session_clock.holiday is None
    assert session_clock.is_night is True

    demo_bridge = _bridge(
        tmp_path,
        [_report(140, clock=row_clock)],
        _settings(),
        legacy=False,
    )
    try:
        client = _Http(demo_bridge)
        status, feed = client.get_json("/api/feed?after=-1&limit=10")
        assert status == 200
        row = feed["rows"][0]
        assert {field: row[field] for field in CLOCK_FIELDS} == _clock_dict(row_clock)
        status, health = client.get_json("/api/health")
        assert status == 200
        assert {field: health[field] for field in CLOCK_FIELDS} == _clock_dict(row_clock)
        assert health["world_day"] == 8
        status, world = client.get_json("/api/world?tick=140")
        assert status == 200
        assert {field: world[field] for field in CLOCK_FIELDS} == _clock_dict(row_clock)
        status, society = client.get_json("/api/society?tick=140")
        assert status == 200
        assert {field: society[field] for field in CLOCK_FIELDS} == _clock_dict(row_clock)
    finally:
        demo_bridge.close()


def test_bridge_legacy_and_stale_default_rows_fall_back_to_clock_for(tmp_path: Path) -> None:
    settings = _settings()
    config = _settings_clock_config(settings)
    expected = clock_for(39, config)
    assert expected.day == 2
    assert expected.season == "wiosna"
    assert expected.is_night is True
    for legacy in (True, False):
        # ``legacy=False`` writes a row dumped with model defaults (day=1 at tick 39): not
        # engine-derived, so the bridge derives from clock_for instead of forwarding stale data.
        demo_bridge = _bridge(tmp_path / f"legacy-{legacy}", [_report(39)], settings, legacy=legacy)
        try:
            client = _Http(demo_bridge)
            status, health = client.get_json("/api/health")
            assert status == 200
            assert {field: health[field] for field in CLOCK_FIELDS} == _clock_dict(expected)
            assert health["world_day"] == 2
            status, feed = client.get_json("/api/feed?after=-1&limit=10")
            assert status == 200
            row = feed["rows"][0]
            assert {field: row[field] for field in CLOCK_FIELDS} == _clock_dict(expected)
            status, world = client.get_json("/api/world?tick=39")
            assert status == 200
            assert {field: world[field] for field in CLOCK_FIELDS} == _clock_dict(expected)
            status, society = client.get_json("/api/society?tick=39")
            assert status == 200
            assert {field: society[field] for field in CLOCK_FIELDS} == _clock_dict(expected)
        finally:
            demo_bridge.close()


def test_bridge_empty_trace_reports_zero_clock_without_crashing(tmp_path: Path) -> None:
    demo_bridge = _bridge(tmp_path, [], _settings(), legacy=True)
    try:
        health = demo_bridge.health()
        assert {field: health[field] for field in CLOCK_FIELDS} == {
            "day": 0,
            "year": 0,
            "day_of_year": 0,
            "season": "",
            "holiday": None,
            "phase": "",
            "hour_of_day": 0,
            "is_night": False,
        }
        assert health["world_day"] == 0
        client = _Http(demo_bridge)
        status, feed = client.get_json("/api/feed?after=-1")
        assert status == 200 and feed == {"cursor": -1, "rows": []}
        status, world = client.get_json("/api/world")
        assert status == 200
        assert world["day"] == 0 and world["is_night"] is False
        status, society = client.get_json("/api/society")
        assert status == 200
        assert society["day"] == 0 and society["season"] == ""
    finally:
        demo_bridge.close()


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
  ? ["state", "themeForClock", "applyTheme", "clockForViewed", "currentTheme", "updateUI",
     "requestScrubTick", "draw", "computeMapModel", "clockSummary"]
  : ["state", "themeForClock", "applyTheme", "clockForViewed", "currentTheme", "updateUI",
     "requestScrubTick", "drawTrustGraph", "redraw", "clockSummary"];
const inject = "\nwindow.__sociusTest = {" +
  names.map((n) => n + ": typeof " + n + " !== 'undefined' ? " + n + " : null").join(", ") +
  "};\n";
const endIdx = script.lastIndexOf('})();');
if (endIdx < 0) throw new Error('script end not found');
script = script.slice(0, endIdx) + inject + script.slice(endIdx);

const ctxCalls = {
  fillText: [], fillStyle: [], strokeStyle: [], lineWidth: [], globalAlpha: [],
};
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
    if (p === 'globalAlpha') ctxCalls.globalAlpha.push(Number(v));
    t[p] = v; return true;
  },
});
class El {
  constructor(id) {
    this.id = id;
    const styleVars = {};
    this.style = {
      setProperty(k, v) { styleVars[k] = String(v); },
      getPropertyValue(k) { return styleVars[k] || ''; },
    };
    this.listeners = {}; this.innerHTML = '';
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
const rootEl = new El('html');
const document = {
  activeElement: null,
  documentElement: rootEl,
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
  performance: { now: () => 1000 },
  requestAnimationFrame: (cb) => { rafCb = cb; return 1; },
  setTimeout: (fn, ms, ...a) => setTimeout(() => {
    try { fn(...a); } catch (e) { errors.push(e); }
  }, ms),
  clearTimeout: (id) => clearTimeout(id),
  setInterval: (fn, ms) => { intervals.push(fn); return intervals.length; },
  clearInterval: () => {},
  fetch: async (url, opts) => {
    const method = (opts && opts.method) || 'GET';
    const key = method === 'POST' ? method + ' ' + url : String(url);
    fetchCalls.push({ method, url: String(url) });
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
if (rafCb) { try { rafCb(1000); } catch (e) { errors.push(e); } }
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


def _run_view(tmp_path: Path, page: str, api: dict[str, Any], scenario: str) -> dict[str, Any]:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available in this environment")
    harness_path = tmp_path / "d96a_harness.mjs"
    api_path = tmp_path / "d96a_api.json"
    scenario_path = tmp_path / "d96a_scenario.js"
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


def _base_health(tick: int = 0, **overrides: Any) -> dict[str, Any]:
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


def _base_world(tick: int, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "world_source": "graph",
        "tick": tick,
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
        "knows": [
            {"from": "agent_0001", "to": "agent_0000", "trust": 0.2, "affinity": 0.5},
            {"from": "agent_0000", "to": "agent_0001", "trust": -0.4, "affinity": 0.4},
        ],
        "layout": {
            "loc_0000": {"x": 0.25, "y": 0.25},
            "loc_0001": {"x": 0.75, "y": 0.25},
            "loc_0002": {"x": 0.25, "y": 0.75},
        },
    }
    payload.update(overrides)
    return payload


def _base_society(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "trust": {"edges": 2, "density": 0.6667, "mean_degree": 1.0},
        "tasks": {"open": 0, "total": 0},
        "speech": {"utterances": 0, "by_speaker": {}},
        "activation": {"active_per_tick": [], "routine": []},
        "s2": [],
    }
    payload.update(overrides)
    return payload


def _live_api(tick: int, row: dict[str, Any] | None, **payload_overrides: Any) -> dict[str, Any]:
    health = _base_health(tick, **payload_overrides.get("health", {}))
    world = _base_world(tick, **payload_overrides.get("world", {}))
    society = _base_society(**payload_overrides.get("society", {}))
    rows = [row] if row is not None else []
    return {
        "/api/health": health,
        "/api/world": world,
        "/api/society": society,
        "/api/feed?after=-1&limit=100": {"cursor": tick if rows else -1, "rows": rows},
        f"/api/feed?after={tick}&limit=100": {"cursor": tick, "rows": []},
    }


# -- pure theme function ------------------------------------------------------


def test_theme_mapping_table_is_deterministic_day_night_seasons_holidays(tmp_path: Path) -> None:
    for page in ("town2d", "society"):
        api = _live_api(0, None)
        result = _run_view(
            tmp_path,
            page,
            api,
            """
            const t = windowObj.__sociusTest;
            const cases = {
              none: null,
              empty: {},
              unknownSeason: { day: 1, season: "monsoon", hour_of_day: 12, is_night: false },
              wiosna: { day: 1, season: "wiosna", hour_of_day: 12, is_night: false },
              lato: { day: 3, season: "lato", hour_of_day: 12, is_night: false },
              jesien: { day: 5, season: "jesien", hour_of_day: 12, is_night: false },
              zima: { day: 7, season: "zima", hour_of_day: 12, is_night: false },
              night: { day: 2, season: "lato", hour_of_day: 23, is_night: true },
              hliday: { day: 8, season: "zima", hour_of_day: 12, is_night: false,
                        holiday: "boze_narodzenie" },
              otherHoliday: { day: 8, season: "zima", hour_of_day: 12, is_night: false,
                              holiday: "dozynki" }
            };
            const out = {};
            for (const [name, clock] of Object.entries(cases)) {
              const a = t.themeForClock(clock);
              const b = t.themeForClock(clock);
              const c = JSON.parse(JSON.stringify(clock));
              const again = t.themeForClock(c);
              const mutated = t.themeForClock(clock);
              mutated.season = "mutated";
              const d = t.themeForClock(clock);
              out[name] = {
                theme: a,
                deterministic: JSON.stringify(a) === JSON.stringify(b) &&
                  JSON.stringify(a) === JSON.stringify(again) && JSON.stringify(a) === JSON.stringify(d),
                stableAfterMutation: t.themeForClock(clock).season === a.season,
              };
            }
            return { cases: out };
            """,
        )
        cases = result["cases"]
        for name, item in cases.items():
            assert item["deterministic"] is True, (page, name)
            assert item["stableAfterMutation"] is True, (page, name)

        # No clock data -> default theme (never crashes).
        for name in ("none", "empty", "unknownSeason"):
            theme = cases[name]["theme"]
            assert theme["season"] == "default", (page, name)
            assert theme["decoration"] == "none"
            assert theme["nightAlpha"] == 0
            assert theme["lampIntensity"] == 0
            assert theme["holidayDecoration"] is None
        assert cases["none"]["theme"]["key"] == "default:day:none:na"
        assert cases["empty"]["theme"]["key"] == "default:day:none:na"
        assert cases["unknownSeason"]["theme"]["key"] == "default:day:none:12"

        # Day vs night: overlay alpha, lamp intensity, key.
        day = cases["lato"]["theme"]["season"]
        assert day == "lato"
        assert cases["lato"]["theme"]["nightAlpha"] == 0
        assert cases["lato"]["theme"]["lampIntensity"] == 0
        night = cases["night"]["theme"]
        assert night["is_night"] is True
        assert night["nightAlpha"] > 0
        assert night["nightOverlay"] == f"rgba(4, 8, 20, {night['nightAlpha']:.2f})"
        assert night["lampIntensity"] == 1
        assert night["key"] != cases["lato"]["theme"]["key"]

        # Four seasons: distinct palette + decoration each.
        expected_decor = {
            "wiosna": "blossom",
            "lato": "sun",
            "jesien": "leaves",
            "zima": "snow",
        }
        seen_sky = set()
        seen_accent = set()
        for season, decoration in expected_decor.items():
            theme = cases[season]["theme"]
            assert theme["season"] == season
            assert theme["decoration"] == decoration
            assert theme["seasonDecoration"] == decoration
            assert theme["holidayDecoration"] is None
            seen_sky.add(theme["sky"])
            seen_accent.add(theme["accent"])
        assert len(seen_sky) == 4
        assert len(seen_accent) == 4

        # Holiday decoration (tree/lights + festive panel tint).
        holiday = cases["hliday"]["theme"]
        assert holiday["holiday"] == "boze_narodzenie"
        assert holiday["holidayDecoration"] == "tree_lights"
        assert holiday["holidayTint"] != "rgba(0, 0, 0, 0)"
        assert holiday["season"] == "zima"
        assert holiday["key"].endswith(":boze_narodzenie:12")
        assert cases["otherHoliday"]["theme"]["holidayDecoration"] == "lights"
        assert cases["zima"]["theme"]["holidayDecoration"] is None


def test_theme_function_is_static_pure_and_views_drop_ticks_per_day_math() -> None:
    town = TOWN2D_PATH.read_text(encoding="utf-8")
    society = SOCIETY_PATH.read_text(encoding="utf-8")
    for name, text in (("town2d", town), ("society", society)):
        assert "themeForClock" in text, name
        for marker in ("clockVal", "drawNightOverlay" if name == "town2d" else "drawThemeBackdrop"):
            assert marker in text, (name, marker)
        # D96-a-D4: client-side day re-derivation is gone (no row.ticks_per_day math).
        assert "ticks_per_day" not in text, name
        # D96-a-D3: the theme function is pure — no Math.random, no Date.now inside it.
        start = text.index("function themeForClock")
        end = text.index("function clockFromPayload", start)
        body = text[start:end]
        assert "Math.random(" not in body, name
        assert "Date.now(" not in body, name
        assert "Math.random(" not in text, name


# -- forwarded clock is the display source of truth ---------------------------


def test_views_use_forwarded_clock_day_not_ticks_per_day_math(tmp_path: Path) -> None:
    for page in ("town2d", "society"):
        row = {
            "tick": 39,
            "status": "COMMIT",
            "degraded": False,
            "ticks_per_day": 20,
            # Deliberately contradicts 39 // 20 + 1 == 2: the forwarded field must win.
            "day": 7,
            "year": 3,
            "day_of_year": 4,
            "season": "lato",
            "holiday": None,
            "phase": "wieczor",
            "hour_of_day": 22,
            "is_night": True,
            "active": 0,
            "deferred": 0,
            "duration_ms": 1,
            "agents": [],
            "commands": [],
            "s2": {"calls": 0, "committed": 0, "last": None},
            "conflicts": {},
        }
        api = _live_api(39, row)
        result = _run_view(
            tmp_path,
            page,
            api,
            """
            const t = windowObj.__sociusTest;
            const state = t.state;
            t.updateUI();
            const tickVal = document.getElementById("tickVal").textContent;
            const clockVal = document.getElementById("clockVal").textContent;
            return {
              tickVal,
              clockVal,
              theme: state.theme,
              rootSky: document.documentElement.style.getPropertyValue("--sky"),
              rootNight: document.documentElement.style.getPropertyValue("--night-overlay"),
              rootPanelTint: document.documentElement.style.getPropertyValue("--panel-tint"),
            };
            """,
        )
        assert result["tickVal"] == "39 (day 7)", (page, result["tickVal"])
        assert "(day 2)" not in result["tickVal"]
        assert "day 7" in result["clockVal"]
        assert "y3" in result["clockVal"]
        assert "22:00" in result["clockVal"]
        assert "lato" in result["clockVal"]
        assert "night" in result["clockVal"]
        theme = result["theme"]
        assert theme["season"] == "lato"
        assert theme["day"] == 7
        assert theme["is_night"] is True
        assert theme["hour_of_day"] == 22
        assert theme["nightAlpha"] > 0
        # CSS custom properties were applied on :root from the same theme.
        assert result["rootSky"] == theme["sky"]
        assert result["rootNight"] == theme["nightOverlay"]
        assert result["rootPanelTint"] == theme["panelTint"]


def test_views_fall_back_to_forwarded_health_clock_before_first_row(tmp_path: Path) -> None:
    clock = clock_for(24, CUSTOM_CONFIG)  # zima + boze_narodzenie in the custom calendar
    forwarded = _clock_dict(clock)
    for page in ("town2d", "society"):
        api = _live_api(24, None, health={**forwarded, "world_day": clock.day})
        result = _run_view(
            tmp_path,
            page,
            api,
            """
            const t = windowObj.__sociusTest;
            const state = t.state;
            await wait(80);
            t.updateUI();
            return {
              theme: state.theme,
              clockVal: document.getElementById("clockVal").textContent,
            };
            """,
        )
        assert result["theme"]["season"] == "zima"
        assert result["theme"]["holiday"] == "boze_narodzenie"
        assert result["theme"]["nightAlpha"] > 0
        assert "zima" in result["clockVal"]
        assert "boze_narodzenie" in result["clockVal"]


def test_views_render_default_theme_without_clock_data_and_do_not_crash(tmp_path: Path) -> None:
    for page in ("town2d", "society"):
        api = _live_api(5, {"tick": 5, "status": "COMMIT", "degraded": False, "active": 0})
        redraw_call = "t.draw(1000);" if page == "town2d" else "t.redraw();"
        result = _run_view(
            tmp_path,
            page,
            api,
            f"""
            const t = windowObj.__sociusTest;
            const state = t.state;
            ctxCalls.fillText.length = 0;
            ctxCalls.fillStyle.length = 0;
            t.updateUI();
            {redraw_call}
            return {{
              theme: state.theme,
              tickVal: document.getElementById("tickVal").textContent,
              clockVal: document.getElementById("clockVal").textContent,
            }};
            """,
        )
        theme = result["theme"]
        assert theme["season"] == "default"
        assert theme["nightAlpha"] == 0
        assert theme["lampIntensity"] == 0
        assert theme["decoration"] == "none"
        assert theme["holidayDecoration"] is None
        assert result["tickVal"] == "5"
        assert result["clockVal"] == "\u2013"


# -- draw hooks: night overlay, lamps, seasons, holiday -----------------------


def test_town2d_draw_applies_night_overlay_lamps_season_and_holiday_without_text_spam(
    tmp_path: Path,
) -> None:
    def api_with_clock(tick: int, clock: dict[str, Any]) -> dict[str, Any]:
        row = {"tick": tick, "status": "COMMIT", "degraded": False, **clock}
        return _live_api(tick, row, world={**clock}, health={**clock})

    day_clock = _clock_dict(clock_for(24, CUSTOM_CONFIG))
    day_clock.update({"season": "lato", "hour_of_day": 12, "is_night": False})
    day_api = api_with_clock(24, day_clock)
    night_clock = clock_for(24, CUSTOM_CONFIG)
    night_api = api_with_clock(24, _clock_dict(night_clock))
    scenario = """
    const t = windowObj.__sociusTest;
    const state = t.state;
    ctxCalls.fillText.length = 0;
    ctxCalls.fillStyle.length = 0;
    ctxCalls.strokeStyle.length = 0;
    t.updateUI();
    t.draw(1000);
    return {
      theme: state.theme,
      fillStyles: Array.from(new Set(ctxCalls.fillStyle)),
      strokeStyles: Array.from(new Set(ctxCalls.strokeStyle)),
      texts: ctxCalls.fillText.slice(),
    };
    """
    day = _run_view(tmp_path, "town2d", day_api, scenario)
    night = _run_view(tmp_path, "town2d", night_api, scenario)

    # Day (lato): warm sun decoration, no night overlay, no lamps (same tick as the night run so
    # the bubble-lane tick text is identical).
    assert day["theme"]["season"] == "lato"
    assert day["theme"]["nightAlpha"] == 0
    assert "#ffe08a" in day["fillStyles"]  # lato glyph (sun)
    assert not any("rgba(4, 8, 20," in style for style in day["fillStyles"])
    assert "#fff3c4" not in day["fillStyles"]  # lamp core only at night

    # Night + winter + boze_narodzenie: overlay, lamps, snow glyph, tree + lights.
    theme = night["theme"]
    assert theme["season"] == "zima"
    assert theme["holiday"] == "boze_narodzenie"
    assert theme["is_night"] is True
    assert theme["nightOverlay"] in night["fillStyles"]
    assert "#fff3c4" in night["fillStyles"]  # lamp core
    assert "#eaf4ff" in night["fillStyles"]  # snow glyph
    assert "#2f7d4f" in night["fillStyles"]  # holiday tree
    assert "#ff6b6b" in night["fillStyles"] or "#7fd4ff" in night["fillStyles"]

    # Decorations and the overlay add no canvas text; the label text is identical.
    assert night["texts"] == day["texts"]


def test_society_draw_applies_night_overlay_lamps_season_and_holiday_without_text_spam(
    tmp_path: Path,
) -> None:
    def api_with_clock(tick: int, clock: dict[str, Any]) -> dict[str, Any]:
        row = {"tick": tick, "status": "COMMIT", "degraded": False, **clock}
        return _live_api(tick, row, world={**clock}, society={**clock})

    day_clock = clock_for(2, CUSTOM_CONFIG)  # wiosna, hour 12, day
    assert day_clock.season == "wiosna" and day_clock.is_night is False
    day_api = api_with_clock(2, _clock_dict(day_clock))
    night_api = api_with_clock(24, _clock_dict(clock_for(24, CUSTOM_CONFIG)))
    scenario = """
    const t = windowObj.__sociusTest;
    const state = t.state;
    ctxCalls.fillText.length = 0;
    ctxCalls.fillStyle.length = 0;
    ctxCalls.strokeStyle.length = 0;
    t.updateUI();
    t.drawTrustGraph();
    return {
      theme: state.theme,
      fillStyles: Array.from(new Set(ctxCalls.fillStyle)),
      strokeStyles: Array.from(new Set(ctxCalls.strokeStyle)),
      texts: ctxCalls.fillText.slice(),
    };
    """
    day = _run_view(tmp_path, "society", day_api, scenario)
    night = _run_view(tmp_path, "society", night_api, scenario)

    assert day["theme"]["season"] == "wiosna"
    assert day["theme"]["nightAlpha"] == 0
    assert "#f4a7c3" in day["fillStyles"]  # blossom glyph
    assert not any("rgba(4, 8, 20," in style for style in day["fillStyles"])
    assert "#fff3c4" not in day["fillStyles"]

    theme = night["theme"]
    assert theme["season"] == "zima"
    assert theme["holiday"] == "boze_narodzenie"
    assert theme["is_night"] is True
    assert theme["nightOverlay"] in night["fillStyles"]
    assert "#ffd166" in night["fillStyles"]  # lamp halo colour
    assert "#eaf4ff" in night["fillStyles"]  # snow glyph
    assert "#2f7d4f" in night["fillStyles"]  # holiday tree
    assert night["texts"] == day["texts"]


# -- replay scrub parity: theme follows the viewed tick, no future leak --------


def test_replay_scrub_across_season_and_holiday_boundaries_follows_viewed_tick(
    tmp_path: Path,
) -> None:
    settings = _settings(ticks_per_day=4, days_per_year=8)
    ticks = [0, 7, 8, 23, 24, 31]
    demo_bridge = _bridge(
        tmp_path,
        [_report(tick, ticks_per_day=4) for tick in ticks],
        settings,
        legacy=True,
    )
    try:
        fixture_payloads: dict[str, Any] = {
            "/api/health": demo_bridge.health(),
            "/api/feed?after=-1&limit=100": demo_bridge.feed(-1, 100),
            "/api/feed?after=31&limit=100": demo_bridge.feed(31, 100),
            "/api/world": demo_bridge.world(),
            "/api/society": demo_bridge.society(),
        }
        for tick in ticks:
            fixture_payloads[f"/api/feed?tick={tick}"] = demo_bridge.feed_at(tick)
            fixture_payloads[f"/api/world?tick={tick}"] = demo_bridge.world(tick)
            fixture_payloads[f"/api/society?tick={tick}"] = demo_bridge.society(tick)
    finally:
        demo_bridge.close()

    scenario = """
    const t = windowObj.__sociusTest;
    const state = t.state;
    for (let i = 0; i < 100 && state.uiMode !== "scrub"; i++) await wait(10);
    async function themeAt(tick) {
      await t.requestScrubTick(tick);
      return {
        viewed: state.viewedTick,
        season: state.theme.season,
        holiday: state.theme.holiday,
        isNight: state.theme.is_night,
        lamp: state.theme.lampIntensity,
        nightAlpha: state.theme.nightAlpha,
        key: state.theme.key,
        clockVal: document.getElementById("clockVal").textContent,
        tickVal: document.getElementById("tickVal").textContent,
      };
    }
    // Seed a future row (tick 24, holiday) in the cache before viewing tick 0.
    state.rowsByTick.set(24, api["/api/feed?tick=24"].row);
    const at0 = await themeAt(0);
    const at7 = await themeAt(7);
    const at8 = await themeAt(8);
    const at24 = await themeAt(24);
    const at31 = await themeAt(31);
    const back0 = await themeAt(0);
    const back7 = await themeAt(7);
    return { mode: state.uiMode, at0, at7, at8, at24, at31, back0, back7 };
    """
    for page in ("town2d", "society"):
        result = _run_view(tmp_path, page, fixture_payloads, scenario)
        assert result["mode"] == "scrub"
        at0, at7, at8 = result["at0"], result["at7"], result["at8"]
        at24, at31 = result["at24"], result["at31"]
        back0, back7 = result["back0"], result["back7"]

        # Season boundary: tick 7 day 2 wiosna -> tick 8 day 3 lato.
        assert at7["season"] == "wiosna"
        assert at8["season"] == "lato"
        assert at7["key"] != at8["key"]
        assert "wiosna" in at7["clockVal"]
        assert "lato" in at8["clockVal"]
        assert at7["tickVal"] == "7 (day 2)"
        assert at8["tickVal"] == "8 (day 3)"

        # Night flag/lamp intensity follow the viewed clock (tick 0 hour 0 night; tick 7 day).
        assert at0["isNight"] is True and at0["lamp"] > 0 and at0["nightAlpha"] > 0
        assert at7["isNight"] is False and at7["lamp"] == 0 and at7["nightAlpha"] == 0
        assert at8["isNight"] is True and at8["lamp"] > 0

        # Holiday boundary: tick 23 no holiday -> tick 24 boze_narodzenie (zima); tick 31 too.
        assert at24["season"] == "zima"
        assert at24["holiday"] == "boze_narodzenie"
        assert at24["key"].endswith(":boze_narodzenie:0")
        assert "boze_narodzenie" in at24["clockVal"]
        assert at31["holiday"] == "boze_narodzenie"
        assert at31["tickVal"] == "31 (day 8)"
        assert at31["isNight"] is False

        # No future leak: the seeded tick-24 row never colours tick 0; stepping back from a
        # holiday/night tick restores the earlier tick's theme exactly.
        assert at0["season"] == "wiosna"
        assert at0["holiday"] is None
        assert "boze_narodzenie" not in at0["clockVal"]
        assert at0["tickVal"] == "0 (day 1)"
        assert back0 == at0
        assert back7 == at7
