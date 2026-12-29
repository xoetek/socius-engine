#!/usr/bin/env python3
"""D87 demo host bridge — one stdlib HTTP server over a read-only engine session.

Two modes, one JSON contract (no build step, no third-party HTTP framework):

* **live** (default): seeds the world (``seed_world(reset=True)``), creates one
  :class:`~socius_engine.api.SociusEngine` (the session keeps its ``DriverLock``) and runs a host
  loop calling ``engine.step(deadline_ms=...)`` with a default 120000 ms deadline (the 5 s default
  degrades live ticks on adapter dispatch timeout, TD-240; the bridge does not touch ``src/``).
  One participant client is bound (``--player alice --agent agent_0000``).
* **replay** (``--replay <trace.jsonl>``): no engine, no LLM, no seed. The feed is read from the
  public :class:`~socius_engine.api.TraceView` cursor API; ``POST`` endpoints refuse with 409
  ``replay_mode``.

Data sources are read-only: the trace cursor (public D58 API) plus demo-side Cypher reads over the
graph through the read-only role connection (``GraphRepository`` has no all-agents/all-``KNOWS``
read). When the graph is absent/unreachable the world is derived from the fixture and labelled
``world_source: "fixture"``. The location layout is a deterministic demo-side function of the
undirected route graph: BFS order from the lexicographically first location, laid out on a square
grid in normalized 0..1 coordinates (fixed for the 4-location ``scale-20`` world).

Traces are written under ``/tmp/socius-demo`` (or ``--out``), never into the repo. The server binds
``127.0.0.1`` only and has no authentication (local demo, disclosed).
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import inspect
import json
import math
import re
import sys
import threading
import time
from collections import deque
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from neo4j import READ_ACCESS, GraphDatabase

from socius_engine.api import (
    ClockConfig,
    ClockView,
    DriverLock,
    DriverLockError,
    SessionError,
    SociusEngine,
    TraceCursor,
    TraceView,
    TraceViewError,
    clock_for,
    create_engine,
    seed_world,
    session_trace_path,
)
from socius_engine.config import Settings, get_settings
from socius_engine.domain import TickReport, WorldFixture
from socius_engine.inference import build_inference

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "examples"

DEFAULT_SCENARIO = "scenarios/scale-20.json"
DEFAULT_OUT = Path("/tmp/socius-demo")
DEFAULT_PORT = 8765
DEFAULT_DEADLINE_MS = 120_000
DEFAULT_TICK_PAUSE = 1.0
DEFAULT_PLAYER = "alice"
DEFAULT_AGENT = "agent_0000"
DEFAULT_ACT_RATIONALE = "player action"

MAX_FEED_LIMIT = 100
MAX_POST_BYTES = 65_536
GRAPH_CONNECT_TIMEOUT_SECONDS = 1.0
WORLD_CACHE_TTL_SECONDS = 0.5

TASK_STATUSES = ("open", "in_progress", "blocked", "done", "failed", "cancelled")
TOKENS_COUNTED_SCOPE = "s1"

# D96-a: the eight read-only D96 clock values forwarded on every per-tick payload. The order is
# the ``ClockView`` field order (``socius_engine.domain.day_clock``).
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
# D96-a: no tick available yet (empty trace -> tick = -1): every clock value is zero/empty so the
# payload keeps a stable shape and the views fall back to their default theme.
EMPTY_CLOCK: dict[str, Any] = {
    "day": 0,
    "year": 0,
    "day_of_year": 0,
    "season": "",
    "holiday": None,
    "phase": "",
    "hour_of_day": 0,
    "is_night": False,
}


def _clock_config_from_settings(settings: Settings) -> ClockConfig:
    """Resolve the session clock config from settings (D96-a replay/fallback authority)."""
    return ClockConfig(
        ticks_per_day=int(settings.ticks_per_day),
        days_per_year=int(settings.days_per_year),
        night_start_hour=int(settings.night_start_hour),
        night_end_hour=int(settings.night_end_hour),
    )


def _clock_payload(clock: ClockView) -> dict[str, Any]:
    """Serialise one derived :class:`ClockView` into the forwarded clock keys."""
    return {
        "day": clock.day,
        "year": clock.year,
        "day_of_year": clock.day_of_year,
        "season": clock.season,
        "holiday": clock.holiday,
        "phase": clock.phase,
        "hour_of_day": clock.hour_of_day,
        "is_night": clock.is_night,
    }


def _report_carries_clock(report: TickReport) -> bool:
    """True when the trace row itself carries usable D96 clock keys (D96+ trace rows).

    Pre-D96 rows have no clock keys in their JSON, so ``TickReport.model_validate`` fills model
    defaults and ``model_fields_set`` lacks them; those rows are re-derived with ``clock_for``.
    A row whose carried ``day`` disagrees with its own tick and ``ticks_per_day`` (a stale
    default dump, never an engine-derived row) also falls back to ``clock_for``.
    """
    fields = report.model_fields_set
    if not all(field in fields for field in CLOCK_FIELDS):
        return False
    ticks_per_day = report.ticks_per_day
    if isinstance(ticks_per_day, bool) or not isinstance(ticks_per_day, int) or ticks_per_day <= 0:
        return False
    return report.day == report.tick_id // ticks_per_day + 1


def _find_report(reports: list[TickReport], tick: int) -> TickReport | None:
    for report in reports:
        if int(report.tick_id) == tick:
            return report
    return None


def _process_rss_mb() -> float | None:
    """Process resident set size in MiB, or ``None`` when the platform cannot report it.

    Reads ``/proc/self/statm`` on Linux (current RSS); falls back to stdlib ``resource``
    (``ru_maxrss`` is bytes on macOS and KiB on Linux; peak rather than current where no
    ``/proc`` exists).
    """
    try:
        with open("/proc/self/statm", encoding="utf-8") as handle:
            fields = handle.read().split()
        if len(fields) >= 2:
            pages = int(fields[1])
            page_size = 4096
            try:
                import os

                page_size = int(os.sysconf("SC_PAGE_SIZE"))
            except (AttributeError, ValueError, OSError):
                pass
            return round(pages * page_size / (1024 * 1024), 2)
    except (OSError, ValueError):
        pass
    try:
        import resource
    except ImportError:
        return None
    try:
        rss = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    except (AttributeError, OSError, ValueError):
        return None
    if sys.platform == "darwin":
        rss /= 1024 * 1024
    else:
        rss /= 1024
    return round(rss, 2)


class _TokenCounter:
    """Thread-safe counter of provider-reported usage (prompt + completion tokens)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._total = 0

    def add(self, amount: int) -> None:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            return
        with self._lock:
            self._total += amount

    @property
    def total(self) -> int:
        with self._lock:
            return self._total


def _reported_tokens(outcome: Any) -> int:
    """Prompt + completion tokens from one inference outcome (``total_tokens`` fallback)."""

    def as_int(value: Any) -> int | None:
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    prompt = as_int(getattr(outcome, "prompt_tokens", None))
    completion = as_int(getattr(outcome, "completion_tokens", None))
    if prompt is not None or completion is not None:
        return (prompt or 0) + (completion or 0)
    total = as_int(getattr(outcome, "total_tokens", None))
    return total or 0


class _CountingInference:
    """S1 inference proxy that forwards calls and records reported token usage (D89)."""

    def __init__(self, delegate: Any, counter: _TokenCounter) -> None:
        self._delegate = delegate
        self._counter = counter

    async def generate(self, messages: Any, **kwargs: Any) -> Any:
        outcome = await self._delegate.generate(messages, **kwargs)
        self._counter.add(_reported_tokens(outcome))
        return outcome

    async def close(self) -> None:
        closer = getattr(self._delegate, "close", None)
        if callable(closer):
            result = closer()
            if inspect.isawaitable(result):
                await result

    def __getattr__(self, name: str) -> Any:
        return getattr(self._delegate, name)


# Demo-side read-only Cypher (D87-D3; the D61 inline-Cypher scan covers src/socius_engine only).
_LOCATIONS_QUERY = """
MATCH (l:Entity:Location)
RETURN l.key AS key, l.name AS name, l.kind AS kind, l.region AS region
ORDER BY l.key
"""
_AGENTS_QUERY = """
MATCH (a:Entity:Agent)
OPTIONAL MATCH (a)-[loc:LOCATED_IN]->(l:Entity:Location)
WHERE loc.valid_to_tick IS NULL
RETURN a.key AS key, a.name AS name, a.role AS role, l.key AS location_key,
       a.mood AS mood, a.energy AS energy, a.gold AS gold,
       a.moving_from AS moving_from, a.moving_to AS moving_to,
       a.arrival_tick AS arrival_tick, a.travel_ticks AS travel_ticks
ORDER BY a.key
"""
_KNOWS_QUERY = """
MATCH (a:Entity:Agent)-[r:KNOWS]->(b:Entity:Agent)
WHERE r.valid_to_tick IS NULL
RETURN a.key AS from_key, b.key AS to_key, r.trust AS trust, r.affinity AS affinity
ORDER BY from_key, to_key
"""
# D88-D3: temporal queries for world-at-tick (graph-at-tick is exact for LOCATED_IN/KNOWS).
_AGENTS_AT_TICK_QUERY = """
MATCH (a:Entity:Agent)
OPTIONAL MATCH (a)-[loc:LOCATED_IN]->(l:Entity:Location)
WHERE coalesce(loc.valid_from_tick, 0) <= $tick
  AND (loc.valid_to_tick IS NULL OR loc.valid_to_tick > $tick)
RETURN a.key AS key, a.name AS name, a.role AS role, l.key AS location_key,
       a.mood AS mood, a.energy AS energy, a.gold AS gold,
       a.moving_from AS moving_from, a.moving_to AS moving_to,
       a.arrival_tick AS arrival_tick, a.travel_ticks AS travel_ticks
ORDER BY a.key
"""
_KNOWS_AT_TICK_QUERY = """
MATCH (a:Entity:Agent)-[r:KNOWS]->(b:Entity:Agent)
WHERE coalesce(r.valid_from_tick, 0) <= $tick
  AND (r.valid_to_tick IS NULL OR r.valid_to_tick > $tick)
RETURN a.key AS from_key, b.key AS to_key, r.trust AS trust, r.affinity AS affinity
ORDER BY from_key, to_key
"""
# D88-D3: temporal LOCATED_IN history for in-transit windows (read-only, demo-side).
_AGENT_LOCATION_HISTORY_QUERY = """
MATCH (a:Entity:Agent)-[loc:LOCATED_IN]->(l:Entity:Location)
RETURN a.key AS agent_key, l.key AS location_key,
       coalesce(loc.valid_from_tick, 0) AS from_tick, loc.valid_to_tick AS to_tick
ORDER BY agent_key, from_tick, to_tick
"""
_ROUTES_QUERY = """
MATCH (a:Entity:Location)-[r:CONNECTS]->(b:Entity:Location)
RETURN a.key AS from_key, b.key AS to_key, r.travel_ticks AS travel_ticks
ORDER BY from_key, to_key
"""
_TASKS_QUERY = """
MATCH (t:Entity:Task)
RETURN t.status AS status, count(t) AS total
ORDER BY status
"""

_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
}

ROOT_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SOCIUS demos</title>
<style>
  body { font-family: system-ui, sans-serif; background: #11151c; color: #e8edf2;
         margin: 0; padding: 3rem 1.5rem; }
  main { max-width: 46rem; margin: 0 auto; }
  h1 { margin-top: 0; }
  a.card { display: block; margin: 1rem 0; padding: 1rem 1.25rem; border-radius: 10px;
           background: #1b2230; color: #9fd0ff; text-decoration: none; font-size: 1.15rem; }
  a.card:hover { background: #243045; }
  small { color: #93a1b3; }
</style>
</head>
<body>
<main>
  <h1>SOCIUS read-only demos</h1>
  <p>Two read-only viewers over one local bridge. The bridge binds 127.0.0.1 only and has no
     authentication; these are demos, not a thesis deliverable.</p>
  <a class="card" href="/town2d/">Town 2D &rarr;</a>
  <a class="card" href="/society/">Society view &rarr;</a>
  <small>Traces and session output stay under /tmp/socius-demo (never in the repo).</small>
</main>
</body>
</html>
"""


# -- fixture + layout helpers -------------------------------------------------


def load_fixture(scenario: str, *, repo_root: Path = REPO_ROOT) -> WorldFixture:
    """Resolve the demo fixture: ``demo`` or a JSON path relative to cwd / repo root."""
    if scenario == "demo":
        candidate = repo_root / "world" / "demo_v1.json"
    else:
        given = Path(scenario).expanduser()
        if given.is_absolute():
            candidate = given
        elif (Path.cwd() / given).exists():
            candidate = Path.cwd() / given
        else:
            candidate = repo_root / given
    if not candidate.is_file():
        raise ValueError(f"fixture not found for scenario {scenario!r} (looked at {candidate})")
    raw: Any = json.loads(candidate.read_text(encoding="utf-8"))
    return WorldFixture.model_validate(raw)


def _bfs_location_order(location_keys: list[str], routes: list[dict[str, Any]]) -> list[str]:
    keys = sorted(set(location_keys))
    known = set(keys)
    adjacency: dict[str, set[str]] = {key: set() for key in keys}
    for route in routes:
        left = route.get("from")
        right = route.get("to")
        if (
            isinstance(left, str)
            and isinstance(right, str)
            and left in known
            and right in known
            and left != right
        ):
            adjacency[left].add(right)
            adjacency[right].add(left)
    order: list[str] = []
    seen: set[str] = set()
    for start in keys:
        if start in seen:
            continue
        seen.add(start)
        queue: deque[str] = deque([start])
        while queue:
            node = queue.popleft()
            order.append(node)
            for neighbour in sorted(adjacency[node]):
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append(neighbour)
    return order


def layout_for(
    location_keys: list[str], routes: list[dict[str, Any]]
) -> dict[str, dict[str, float]]:
    """Deterministic demo-side layout: BFS over the undirected route graph, square grid.

    Locations are ordered by BFS from the lexicographically first key (sorted neighbours, then
    sorted leftover components) and placed row-major on a ``ceil(sqrt(n))``-column grid in
    normalized 0..1 coordinates. No coordinates come from the engine or fixtures.
    """
    keys = sorted(set(location_keys))
    if not keys:
        return {}
    order = _bfs_location_order(keys, routes)
    if len(order) == 1:
        return {order[0]: {"x": 0.5, "y": 0.5}}
    columns = math.ceil(math.sqrt(len(order)))
    rows = math.ceil(len(order) / columns)
    layout: dict[str, dict[str, float]] = {}
    for index, key in enumerate(order):
        column = index % columns
        row = index // columns
        layout[key] = {
            "x": round((column + 0.5) / columns, 4),
            "y": round((row + 0.5) / rows, 4),
        }
    return layout


def _canonical_routes(raw_routes: list[tuple[str, str, int]]) -> list[dict[str, Any]]:
    unique: dict[tuple[str, str], int] = {}
    for left, right, travel_ticks in raw_routes:
        if not left or not right or left == right:
            continue
        pair = (left, right) if left <= right else (right, left)
        unique.setdefault(pair, int(travel_ticks))
    return [
        {"from": left, "to": right, "travel_ticks": travel_ticks}
        for (left, right), travel_ticks in sorted(unique.items())
    ]


def _empty_task_counts() -> dict[str, int]:
    counts = {status: 0 for status in TASK_STATUSES}
    counts["total"] = 0
    return counts


def _task_counts_from_feed(
    fixture: WorldFixture, reports: list[TickReport], tick: int
) -> dict[str, int]:
    """Fixture-derived task counts by replaying BEGIN_TASK/COMPLETE_TASK rows up to ``tick``."""
    statuses: dict[str, str] = {task.key: "open" for task in fixture.tasks}
    for report in sorted(reports, key=lambda item: item.tick_id):
        if report.tick_id > tick:
            continue
        for command in report.commands:
            action = command.action
            payload = (
                action.model_dump(mode="json") if hasattr(action, "model_dump") else dict(action)
            )
            action_type = str(payload.get("type") or "")
            if action_type not in ("BEGIN_TASK", "COMPLETE_TASK"):
                continue
            raw_task = payload.get("task_id") or payload.get("target")
            if raw_task is None:
                continue
            task_key = _strip_handle(str(raw_task))
            if task_key not in statuses:
                statuses[task_key] = "open"
            status = str(payload.get("status") or "")
            if action_type == "BEGIN_TASK":
                if status == "BLOCKED":
                    statuses[task_key] = "blocked"
                elif status in ("COMPLETED", "FAILED", "ABANDONED"):
                    statuses[task_key] = {
                        "COMPLETED": "done",
                        "FAILED": "failed",
                        "ABANDONED": "cancelled",
                    }.get(status, "in_progress")
                else:
                    statuses[task_key] = "in_progress"
            else:
                outcome = str(payload.get("outcome") or "SUCCESS")
                if status == "ABANDONED":
                    statuses[task_key] = "cancelled"
                elif status == "BLOCKED":
                    statuses[task_key] = "blocked"
                elif status == "FAILED" or outcome == "FAILED":
                    statuses[task_key] = "failed"
                else:
                    statuses[task_key] = "done"
    counts = _empty_task_counts()
    for status in statuses.values():
        if status not in counts:
            status = "open"
        counts[status] += 1
        counts["total"] += 1
    return counts


def _fixture_snapshot(fixture: WorldFixture) -> dict[str, Any]:
    locations = [
        {
            "key": location.key,
            "name": location.name,
            "kind": location.kind,
            "region": location.region,
        }
        for location in sorted(fixture.locations, key=lambda item: item.key)
    ]
    route_rows: list[tuple[str, str, int]] = [
        (edge.from_key, edge.to, int(edge.travel_ticks))
        for edge in fixture.edges
        if edge.type == "CONNECTS" and edge.travel_ticks is not None
    ]
    located: dict[str, str] = {}
    for edge in sorted(
        (edge for edge in fixture.edges if edge.type == "LOCATED_IN"),
        key=lambda item: (item.since_tick, item.from_key, item.to),
    ):
        located[edge.from_key] = edge.to
    agents = [
        {
            "key": agent.key,
            "name": agent.name,
            "role": agent.role,
            "location_key": located.get(agent.key),
            "mood": agent.mood,
            "energy": agent.energy,
            "gold": agent.gold,
        }
        for agent in sorted(fixture.agents, key=lambda item: item.key)
    ]
    knows_rows: dict[tuple[str, str], tuple[float, float]] = {}
    for edge in fixture.edges:
        if edge.type != "KNOWS":
            continue
        trust = 0.0 if edge.trust is None else float(edge.trust)
        affinity = 0.5 if edge.affinity is None else float(edge.affinity)
        knows_rows.setdefault((edge.from_key, edge.to), (trust, affinity))
    knows = [
        {"from": left, "to": right, "trust": trust, "affinity": affinity}
        for (left, right), (trust, affinity) in sorted(knows_rows.items())
    ]
    tasks = _empty_task_counts()
    for _task in fixture.tasks:
        tasks["open"] += 1
        tasks["total"] += 1
    return {
        "locations": locations,
        "routes": _canonical_routes(route_rows),
        "agents": agents,
        "knows": knows,
        "tasks": tasks,
    }


def _trace_movement_at_tick(
    fixture: WorldFixture,
    reports: list[TickReport],
    tick: int,
    travel_by_pair: dict[tuple[str, str], int],
    *,
    initial_location: dict[str, str | None] | None = None,
) -> tuple[dict[str, str | None], dict[str, dict[str, Any]]]:
    """Replay MOVE_TO commands up to ``tick``: ``(location_by_agent, transit_by_agent)``.

    Each MOVE_TO at tick t departs at t and arrives at ``t + travel_ticks`` (route lookup from
    ``travel_by_pair``); the agent is in transit while ``departure <= tick < arrival``. When
    ``initial_location`` is None the starting locations are the fixture LOCATED_IN values.
    """
    if initial_location is None:
        located: dict[str, str] = {}
        for edge in sorted(
            (edge for edge in fixture.edges if edge.type == "LOCATED_IN"),
            key=lambda item: (item.since_tick, item.from_key, item.to),
        ):
            located[edge.from_key] = edge.to
        current_location: dict[str, str | None] = {
            agent.key: located.get(agent.key) for agent in fixture.agents
        }
    else:
        current_location = dict(initial_location)
    transit_by_agent: dict[str, dict[str, Any]] = {}
    for report in sorted(reports, key=lambda item: item.tick_id):
        if report.tick_id > tick:
            continue
        for command in report.commands:
            action = command.action
            payload = (
                action.model_dump(mode="json") if hasattr(action, "model_dump") else dict(action)
            )
            if str(payload.get("type") or "") != "MOVE_TO":
                continue
            target_raw = payload.get("target_location_id") or payload.get("target")
            if target_raw is None:
                continue
            agent_key = _strip_handle(getattr(command, "agent_id", ""))
            target_key = _strip_handle(str(target_raw))
            existing = transit_by_agent.get(agent_key)
            origin = current_location.get(agent_key)
            if origin is None and existing is not None:
                origin = existing["to"]
            departure = int(report.tick_id)
            travel_ticks = int(travel_by_pair.get((str(origin), target_key), 0)) if origin else 0
            arrival = departure + max(0, travel_ticks)
            if arrival <= tick:
                current_location[agent_key] = target_key
                transit_by_agent.pop(agent_key, None)
            elif departure <= tick < arrival:
                duration = max(1, arrival - departure)
                transit_by_agent[agent_key] = {
                    "from": origin,
                    "to": target_key,
                    "departure_tick": departure,
                    "arrival_tick": arrival,
                    "travel_ticks": travel_ticks,
                    "progress": round((tick - departure) / duration, 4),
                }
                current_location[agent_key] = None
    return current_location, transit_by_agent


def _journey_windows_by_agent(
    history_rows: list[Any],
) -> dict[str, list[dict[str, Any]]]:
    """Per-agent journey windows from temporal ``LOCATED_IN`` history rows (D88-D3).

    For two consecutive edges of the same agent ordered by ``from_tick``, the previous edge's
    ``to_tick`` is the departure D and the next edge's ``from_tick`` is the arrival A; ``A > D``
    yields a window ``D .. A``. Malformed rows (missing keys, non-int ticks) are skipped.
    """
    edges_by_agent: dict[str, list[tuple[int | None, int | None, str]]] = {}
    for row in history_rows:
        try:
            agent_key = row["agent_key"]
            location_key = row["location_key"]
            from_tick = row["from_tick"]
            to_tick = row["to_tick"]
        except (KeyError, IndexError, TypeError):
            continue
        if agent_key is None or location_key is None:
            continue
        if from_tick is not None and (
            isinstance(from_tick, bool) or not isinstance(from_tick, int)
        ):
            continue
        if to_tick is not None and (isinstance(to_tick, bool) or not isinstance(to_tick, int)):
            continue
        edges_by_agent.setdefault(str(agent_key), []).append(
            (from_tick, to_tick, str(location_key))
        )
    windows_by_agent: dict[str, list[dict[str, Any]]] = {}
    for agent_key, edges in edges_by_agent.items():
        ordered = sorted(
            edges,
            key=lambda item: (
                item[0] is None,
                item[0] if item[0] is not None else 0,
                item[1] is None,
                item[1] if item[1] is not None else 0,
            ),
        )
        windows: list[dict[str, Any]] = []
        for previous, following in pairwise(ordered):
            departure = previous[1]
            arrival = following[0]
            if departure is None or arrival is None or arrival <= departure:
                continue
            windows.append(
                {
                    "from": previous[2],
                    "to": following[2],
                    "departure_tick": departure,
                    "arrival_tick": arrival,
                    "travel_ticks": arrival - departure,
                }
            )
        windows_by_agent[agent_key] = windows
    return windows_by_agent


def _current_journey_window(row: Any) -> dict[str, Any] | None:
    """Current-journey window from an agent row's moving fields (only when moving, travel > 0)."""
    try:
        moving_from = row["moving_from"]
        moving_to = row["moving_to"]
        arrival_raw = row["arrival_tick"]
    except (KeyError, IndexError, TypeError):
        return None
    if not moving_to or arrival_raw is None:
        return None
    try:
        arrival = int(arrival_raw)
        travel = int(row["travel_ticks"] or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if travel <= 0:
        return None
    return {
        "from": moving_from,
        "to": str(moving_to),
        "departure_tick": arrival - travel,
        "arrival_tick": arrival,
        "travel_ticks": travel,
    }


def _window_at_tick(windows: list[dict[str, Any]], tick: int) -> dict[str, Any] | None:
    """First journey window containing ``tick`` (``departure_tick <= tick < arrival_tick``)."""
    for window in windows:
        if window["departure_tick"] <= tick < window["arrival_tick"]:
            return window
    return None


def _fixture_snapshot_at_tick(
    fixture: WorldFixture, reports: list[TickReport], tick: int
) -> dict[str, Any]:
    """Fixture-derived approximation of the world as of ``tick`` (no graph reachable).

    Starts from the fixture LOCATED_IN/KNOWS values and replays each MOVE_TO command at its tick
    using the route's ``travel_ticks`` (``arrival_tick = tick + travel_ticks``; in transit
    between). Task counts come from BEGIN_TASK/COMPLETE_TASK rows up to ``tick``. Trust stays at
    fixture values because System 2 deltas are not in the trace.
    """
    snapshot = _fixture_snapshot(fixture)
    travel_by_pair: dict[tuple[str, str], int] = {}
    for route in snapshot["routes"]:
        left, right, travel = route["from"], route["to"], int(route["travel_ticks"])
        travel_by_pair[(left, right)] = travel
        travel_by_pair[(right, left)] = travel
    initial_location: dict[str, str | None] = {
        agent["key"]: agent["location_key"] for agent in snapshot["agents"]
    }
    current_location, transit_by_agent = _trace_movement_at_tick(
        fixture, reports, tick, travel_by_pair, initial_location=initial_location
    )
    for agent in snapshot["agents"]:
        key = agent["key"]
        transit = transit_by_agent.get(key)
        agent["location_key"] = current_location.get(key)
        agent["transit"] = dict(transit) if transit is not None else None
    snapshot["tasks"] = _task_counts_from_feed(fixture, reports, tick)
    return snapshot


class _WorldProvider:
    """Read-only world source: graph if reachable/non-empty, else the fixture (labelled)."""

    def __init__(self, *, fixture: WorldFixture, settings: Settings, graph_enabled: bool) -> None:
        self._fixture = fixture
        self._settings = settings
        self._lock = threading.Lock()
        self._cache: dict[str, Any] | None = None
        self._cache_at = 0.0
        self._cache_tick: int | None = None
        self._driver: Any | None = None
        if graph_enabled:
            try:
                self._driver = GraphDatabase.driver(
                    settings.neo4j_uri,
                    auth=(settings.neo4j_read_user, settings.neo4j_read_password),
                    connection_timeout=GRAPH_CONNECT_TIMEOUT_SECONDS,
                )
            except Exception:
                self._driver = None

    def close(self) -> None:
        driver = self._driver
        self._driver = None
        if driver is not None:
            with suppress(Exception):
                driver.close()

    def _graph_snapshot(self, tick: int | None = None) -> dict[str, Any] | None:
        """Live graph state, including the same transit shape as ``_graph_snapshot_at`` (D92-D2).

        In-transit agents have no open ``LOCATED_IN`` edge; their journey window is derived from
        the temporal history plus the agent row's current moving fields. ``tick`` supplies the
        progress reference (the bridge passes the current trace tick in live mode).
        """
        driver = self._driver
        if driver is None:
            return None
        with driver.session(
            database=self._settings.neo4j_database,
            default_access_mode=READ_ACCESS,
        ) as session:
            location_rows = list(session.run(_LOCATIONS_QUERY))
            agent_rows = list(session.run(_AGENTS_QUERY))
            knows_rows = list(session.run(_KNOWS_QUERY))
            route_rows = list(session.run(_ROUTES_QUERY))
            task_rows = list(session.run(_TASKS_QUERY))
            history_rows = list(session.run(_AGENT_LOCATION_HISTORY_QUERY))
        locations = [
            {
                "key": str(row["key"]),
                "name": str(row["name"]) if row["name"] is not None else str(row["key"]),
                "kind": str(row["kind"]) if row["kind"] is not None else "room",
                "region": row["region"],
            }
            for row in location_rows
        ]
        if not locations or not agent_rows:
            return None
        windows_by_agent = _journey_windows_by_agent(history_rows)
        agents: list[dict[str, Any]] = []
        for row in agent_rows:
            key = str(row["key"])
            location_key = row["location_key"]
            transit = None
            if location_key is None:
                windows = list(windows_by_agent.get(key, ()))
                current_window = _current_journey_window(row)
                if current_window is not None:
                    windows.append(current_window)
                if tick is None:
                    window = current_window if current_window is not None else None
                    reference = int(window["departure_tick"]) if window is not None else 0
                else:
                    window = _window_at_tick(windows, tick)
                    reference = tick
                if window is not None:
                    departure = int(window["departure_tick"])
                    arrival = int(window["arrival_tick"])
                    travel = max(1, int(window["travel_ticks"]))
                    transit = {
                        "from": window["from"],
                        "to": window["to"],
                        "departure_tick": departure,
                        "arrival_tick": arrival,
                        "travel_ticks": int(window["travel_ticks"]),
                        "progress": round(max(0.0, min(1.0, (reference - departure) / travel)), 4),
                    }
            agents.append(
                {
                    "key": key,
                    "name": str(row["name"]) if row["name"] is not None else key,
                    "role": row["role"],
                    "location_key": location_key,
                    "mood": float(row["mood"]) if row["mood"] is not None else 0.0,
                    "energy": float(row["energy"]) if row["energy"] is not None else 0.0,
                    "gold": int(row["gold"]) if row["gold"] is not None else 0,
                    "transit": transit,
                }
            )
        knows = [
            {
                "from": str(row["from_key"]),
                "to": str(row["to_key"]),
                "trust": float(row["trust"]) if row["trust"] is not None else 0.0,
                "affinity": float(row["affinity"]) if row["affinity"] is not None else 0.5,
            }
            for row in knows_rows
        ]
        routes = _canonical_routes(
            [
                (str(row["from_key"]), str(row["to_key"]), int(row["travel_ticks"]))
                for row in route_rows
                if row["travel_ticks"] is not None
            ]
        )
        tasks = _empty_task_counts()
        for row in task_rows:
            status = str(row["status"]) if row["status"] is not None else "open"
            count = int(row["total"] or 0)
            if status in tasks:
                tasks[status] += count
            tasks["total"] += count
        return {
            "locations": locations,
            "routes": routes,
            "agents": agents,
            "knows": knows,
            "tasks": tasks,
        }

    def _graph_snapshot_at(
        self, tick: int, reports: list[TickReport] | None = None
    ) -> dict[str, Any] | None:
        """Graph state as of ``tick`` (D88-D3): temporal LOCATED_IN/KNOWS + temporal transit.

        ``LOCATED_IN``/``KNOWS`` come from the temporal queries. In-transit state is derived
        from the temporal ``LOCATED_IN`` history (previous edge ``valid_to_tick`` = departure D,
        next edge ``valid_from_tick`` = arrival A) plus the agent row's current journey fields
        (``departure = arrival_tick - travel_ticks`` only when moving and ``travel_ticks > 0``).
        When ``reports`` is given, a MOVE_TO trace replay fills transit for agents whose graph
        location is None and for which no graph window matched. Task counts are not read here;
        the caller fills them from the trace feed up to ``tick``.
        """
        driver = self._driver
        if driver is None:
            return None
        with driver.session(
            database=self._settings.neo4j_database,
            default_access_mode=READ_ACCESS,
        ) as session:
            location_rows = list(session.run(_LOCATIONS_QUERY))
            agent_rows = list(session.run(_AGENTS_AT_TICK_QUERY, tick=tick))
            knows_rows = list(session.run(_KNOWS_AT_TICK_QUERY, tick=tick))
            route_rows = list(session.run(_ROUTES_QUERY))
            history_rows = list(session.run(_AGENT_LOCATION_HISTORY_QUERY))
        locations = [
            {
                "key": str(row["key"]),
                "name": str(row["name"]) if row["name"] is not None else str(row["key"]),
                "kind": str(row["kind"]) if row["kind"] is not None else "room",
                "region": row["region"],
            }
            for row in location_rows
        ]
        if not locations or not agent_rows:
            return None
        knows = [
            {
                "from": str(row["from_key"]),
                "to": str(row["to_key"]),
                "trust": float(row["trust"]) if row["trust"] is not None else 0.0,
                "affinity": float(row["affinity"]) if row["affinity"] is not None else 0.5,
            }
            for row in knows_rows
        ]
        routes = _canonical_routes(
            [
                (str(row["from_key"]), str(row["to_key"]), int(row["travel_ticks"]))
                for row in route_rows
                if row["travel_ticks"] is not None
            ]
        )
        windows_by_agent = _journey_windows_by_agent(history_rows)
        agents: list[dict[str, Any]] = []
        for row in agent_rows:
            key = str(row["key"])
            location_key = row["location_key"]
            windows = list(windows_by_agent.get(key, ()))
            current_window = _current_journey_window(row)
            if current_window is not None:
                windows.append(current_window)
            transit = None
            if location_key is None:
                window = _window_at_tick(windows, tick)
                if window is not None:
                    departure = int(window["departure_tick"])
                    arrival = int(window["arrival_tick"])
                    travel = max(1, int(window["travel_ticks"]))
                    transit = {
                        "from": window["from"],
                        "to": window["to"],
                        "departure_tick": departure,
                        "arrival_tick": arrival,
                        "travel_ticks": int(window["travel_ticks"]),
                        "progress": round(max(0.0, min(1.0, (tick - departure) / travel)), 4),
                    }
            agents.append(
                {
                    "key": key,
                    "name": str(row["name"]) if row["name"] is not None else key,
                    "role": row["role"],
                    "location_key": location_key,
                    "mood": float(row["mood"]) if row["mood"] is not None else 0.0,
                    "energy": float(row["energy"]) if row["energy"] is not None else 0.0,
                    "gold": int(row["gold"]) if row["gold"] is not None else 0,
                    "transit": transit,
                }
            )
        if reports is not None:
            travel_by_pair: dict[tuple[str, str], int] = {}
            for route in routes:
                left, right, travel = route["from"], route["to"], int(route["travel_ticks"])
                travel_by_pair[(left, right)] = travel
                travel_by_pair[(right, left)] = travel
            _locations, trace_transit = _trace_movement_at_tick(
                self._fixture, reports, tick, travel_by_pair
            )
            for agent in agents:
                if agent["location_key"] is None and agent["transit"] is None:
                    fallback = trace_transit.get(agent["key"])
                    if fallback is not None:
                        agent["transit"] = dict(fallback)
        return {
            "locations": locations,
            "routes": routes,
            "agents": agents,
            "knows": knows,
        }

    def get(self, tick: int) -> dict[str, Any]:
        now = time.monotonic()
        with self._lock:
            if (
                self._cache is not None
                and self._cache_tick == tick
                and now - self._cache_at < WORLD_CACHE_TTL_SECONDS
            ):
                return copy.deepcopy(self._cache)
        snapshot: dict[str, Any] | None = None
        source = "fixture"
        if self._driver is not None:
            try:
                snapshot = self._graph_snapshot(tick)
            except Exception:
                snapshot = None
            if snapshot is not None:
                source = "graph"
        if snapshot is None:
            snapshot = _fixture_snapshot(self._fixture)
        snapshot["world_source"] = source
        snapshot["tick"] = tick
        snapshot["layout"] = layout_for(
            [location["key"] for location in snapshot["locations"]],
            snapshot["routes"],
        )
        with self._lock:
            self._cache = copy.deepcopy(snapshot)
            self._cache_at = time.monotonic()
            self._cache_tick = tick
        return snapshot

    def get_at(self, tick: int, reports: list[TickReport]) -> dict[str, Any]:
        """World as of ``tick``: exact ``graph-at-tick`` or labelled ``fixture-derived``."""
        snapshot: dict[str, Any] | None = None
        source = "fixture-derived"
        approximation = True
        if self._driver is not None:
            try:
                snapshot = self._graph_snapshot_at(tick, reports)
            except Exception:
                snapshot = None
            if snapshot is not None:
                source = "graph-at-tick"
                approximation = False
        if snapshot is None:
            snapshot = _fixture_snapshot_at_tick(self._fixture, reports, tick)
        snapshot["tasks"] = _task_counts_from_feed(self._fixture, reports, tick)
        snapshot["world_source"] = source
        snapshot["tick"] = tick
        snapshot["world_approximation"] = approximation
        if approximation:
            snapshot["world_approximation_detail"] = (
                "fixture LOCATED_IN/KNOWS + MOVE_TO commands (arrival_tick = tick + "
                "travel_ticks); tasks from BEGIN_TASK/COMPLETE_TASK rows; trust stays at "
                "fixture values because System 2 deltas are not in the trace"
            )
        snapshot["layout"] = layout_for(
            [location["key"] for location in snapshot["locations"]],
            snapshot["routes"],
        )
        return snapshot


# -- trace payload mapping ----------------------------------------------------


def _strip_handle(value: Any) -> str:
    if isinstance(value, str) and len(value) > 2 and value[:2] in ("a:", "l:", "i:", "t:"):
        return value[2:]
    return str(value) if value is not None else ""


def _speaker_label(value: Any) -> str:
    """D94-D6/TD-273: show a human speaker as ``you (<id>)``, never the raw ``player:*`` key."""
    speaker = _strip_handle(value)
    if speaker.startswith("player:"):
        player_id = speaker[len("player:") :]
        return f"you ({player_id})" if player_id else "you (player)"
    return speaker


def _command_row(command: Any) -> dict[str, Any]:
    action = command.action
    payload: dict[str, Any] = (
        action.model_dump(mode="json") if hasattr(action, "model_dump") else dict(action)
    )
    row: dict[str, Any] = {
        "agent": str(command.agent_id),
        "type": str(payload.get("type") or ""),
        "rationale": payload.get("rationale"),
    }
    target: Any = None
    for field_name in ("target_agent_id", "target_object_id", "task_id"):
        if payload.get(field_name):
            target = payload[field_name]
            break
    if target is None and payload.get("type") == "INTENT":
        intent = payload.get("intent")
        if isinstance(intent, dict):
            target = intent.get("target") or intent.get("object")
    if target is not None:
        row["target"] = target
    if payload.get("dialogue") is not None:
        row["dialogue"] = payload.get("dialogue")
    if payload.get("target_location_id") is not None:
        row["target_location"] = payload.get("target_location_id")
    return row


def _parse_system2_summary(text: str) -> tuple[str | None, str]:
    kind: str | None = None
    summary = text
    marker = " kind="
    if marker in text:
        _head, rest = text.split(marker, 1)
        if " summary=" in rest:
            kind_part, summary = rest.split(" summary=", 1)
            kind = kind_part.strip() or None
        else:
            kind = rest.strip() or None
            summary = ""
    return kind, summary


def _system2_proposal_id(text: str) -> str:
    """Proposal identifier prefix of ``system2_last_committed`` (D92-D5 timeline dedupe key)."""
    marker = " kind="
    if marker in text:
        return text.split(marker, 1)[0].strip()
    return text.strip()


def _int_query_param(query: dict[str, list[str]], name: str, default: int) -> int:
    values = query.get(name)
    if values is None:
        return default
    if len(values) != 1:
        raise ValueError(f"{name} must be a single integer")
    raw = values[0].strip()
    if not raw or not re.fullmatch(r"-?\d+", raw):
        raise ValueError(f"{name} must be an integer")
    return int(raw)


class DemoBridge:
    """State + endpoint handlers for one bridge process (live or replay)."""

    def __init__(
        self,
        *,
        mode: str,
        trace_path: Path,
        session_id: str,
        fixture: WorldFixture,
        settings: Settings,
        graph_enabled: bool = True,
        player: str = DEFAULT_PLAYER,
        agent: str = DEFAULT_AGENT,
        max_wall_minutes: float = 0.0,
        max_tokens: int = 0,
        token_counter: _TokenCounter | None = None,
        session_dir: Path | str | None = None,
        capture_rejections: bool = False,
        rejection_excerpt_chars: int = 2048,
    ) -> None:
        if mode not in ("live", "replay"):
            raise ValueError("mode must be 'live' or 'replay'")
        if max_wall_minutes < 0:
            raise ValueError("max_wall_minutes must be >= 0 (0 = unlimited)")
        if max_tokens < 0:
            raise ValueError("max_tokens must be >= 0 (0 = unlimited)")
        if not 0 <= int(rejection_excerpt_chars) <= 8192:
            raise ValueError("rejection_excerpt_chars must be in 0..8192")
        self.mode = mode
        self.trace_path = Path(trace_path)
        self.session_id = session_id
        self.settings = settings
        self.player = player
        self.agent = agent
        # D95-D3.2 (TD-287): the live trace records bounded, redacted rejection excerpts only when
        # this flag is on (off by default); exposed in /api/health for trace provenance.
        self.capture_rejections = bool(capture_rejections)
        self.rejection_excerpt_chars = int(rejection_excerpt_chars)
        self._max_wall_minutes = float(max_wall_minutes)
        self._max_tokens = int(max_tokens)
        self._token_counter = token_counter or _TokenCounter()
        self._started_monotonic = time.monotonic()
        self._fixture = fixture
        self._agent_names = {item.key: item.name for item in fixture.agents}
        # D96-a: one clock authority per session. Live mode replaces it with
        # ``engine.clock_config`` in ``attach_engine``; replay keeps the settings-derived config.
        self._clock_config = _clock_config_from_settings(settings)
        self._view = TraceView(
            self.trace_path, session_id=session_id, clock_config=self._clock_config
        )
        self._view_lock = threading.Lock()
        # D88-a: live rewind saves the D55 session bundle beside the trace (refreshed on every
        # rewind) and replays from it in-process.
        self._session_dir = (
            Path(session_dir) if session_dir is not None else self.trace_path.parent / "session"
        )
        self._world = _WorldProvider(
            fixture=fixture, settings=settings, graph_enabled=graph_enabled
        )
        self._engine: SociusEngine | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        # D88-D2 live control state (owned by the asyncio loop; HTTP threads signal it).
        self._control_lock = threading.Lock()
        self._running = False
        self._paused = False
        self._stopped = False
        self._ticks_completed = 0
        self._ticks_requested = 0
        self._step_budget = 0
        self._stopped_reason: str | None = "replay" if mode == "replay" else None
        self._wake: asyncio.Event | None = None
        self._rewind_count = 0
        self._step_in_flight = False
        self._step_loop_active = False
        self._loop_initialized = False
        self._stepping_config: dict[str, Any] | None = None
        self._restart_task: asyncio.Task[Any] | None = None

    def attach_engine(self, engine: SociusEngine, loop: asyncio.AbstractEventLoop) -> None:
        self._engine = engine
        self._loop = loop
        # D96-a-D2: the live clock authority is the engine's resolved ClockConfig; wire it into
        # the trace view too so ``world_state()`` stops defaulting to the built-in calendar.
        engine_clock = getattr(engine, "clock_config", None)
        if isinstance(engine_clock, ClockConfig) and engine_clock != self._clock_config:
            with self._view_lock:
                self._view.close()
                self._view = TraceView(
                    self.trace_path,
                    session_id=self.session_id,
                    clock_config=engine_clock,
                )
            self._clock_config = engine_clock

    def begin_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Initialise the live control state on the loop thread (called by the stepping loop)."""
        self._loop = loop
        self._wake = asyncio.Event()
        with self._control_lock:
            self._running = True
            self._step_loop_active = True
            if not self._loop_initialized:
                self._paused = False
                self._stopped = False
                self._step_budget = 0
                self._loop_initialized = True

    def _control_event(self) -> asyncio.Event:
        if self._wake is None:
            self._wake = asyncio.Event()
        return self._wake

    def control_state(self) -> dict[str, Any]:
        with self._control_lock:
            return {
                "running": self._running,
                "paused": self._paused,
                "stopped": self._stopped,
                "ticks_completed": self._ticks_completed,
                "ticks_requested": self._ticks_requested,
                "rewind_count": self._rewind_count,
            }

    def is_stopped(self) -> bool:
        with self._control_lock:
            return self._stopped

    def stopped_reason(self) -> str | None:
        with self._control_lock:
            return self._stopped_reason

    def _mark_stopped(self, reason: str) -> None:
        """Stop through the D88 stop path with a typed reason (first reason wins)."""
        with self._control_lock:
            self._stopped = True
            if self._stopped_reason is None:
                self._stopped_reason = reason
        self._control_event().set()

    @property
    def max_wall_minutes(self) -> float:
        return self._max_wall_minutes

    @property
    def max_tokens(self) -> int:
        return self._max_tokens

    @property
    def token_counter(self) -> _TokenCounter:
        return self._token_counter

    @property
    def ticks_per_day(self) -> int:
        engine_tpd = getattr(self._engine, "ticks_per_day", None)
        if isinstance(engine_tpd, int) and not isinstance(engine_tpd, bool) and engine_tpd > 0:
            return engine_tpd
        return int(self.settings.ticks_per_day)

    @property
    def clock_config(self) -> ClockConfig:
        """The one ClockConfig resolved for this session (D96-a-D2)."""
        return self._clock_config

    def _report_at(self, tick: int) -> TickReport | None:
        if tick < 0:
            return None
        with self._view_lock:
            page = self._view.read_after(TraceCursor(self.session_id, tick - 1), limit=1)
        if page.rows and int(page.rows[0].tick_id) == tick:
            return page.rows[0]
        return None

    def _clock_for_tick(self, tick: int, report: TickReport | None = None) -> dict[str, Any]:
        """Forwarded clock for ``tick`` (D96-a-D2).

        The row's own engine-derived fields win when the trace row carries them; otherwise
        (pre-D96 rows) derive with ``clock_for(tick, clock_config)``. No tick (``tick < 0``)
        yields the zero/empty clock.
        """
        if tick < 0:
            return dict(EMPTY_CLOCK)
        if report is None:
            report = self._report_at(tick)
        if report is not None and _report_carries_clock(report):
            return {field: getattr(report, field) for field in CLOCK_FIELDS}
        return _clock_payload(clock_for(tick, self._clock_config))

    def _trace_bytes(self) -> int:
        try:
            return int(self.trace_path.stat().st_size)
        except OSError:
            return 0

    def close(self) -> None:
        task = self._restart_task
        loop = self._loop
        if task is not None and not task.done():
            if loop is not None and loop.is_running():
                with suppress(RuntimeError):
                    loop.call_soon_threadsafe(task.cancel)
            else:
                task.cancel()
        with self._view_lock:
            self._view.close()
        self._world.close()

    # -- trace reads --------------------------------------------------------

    def _read_page(self, after: int, limit: int) -> Any:
        with self._view_lock:
            return self._view.read_after(TraceCursor(self.session_id, after), limit=limit)

    def _current_tick(self) -> int:
        with self._view_lock:
            return int(self._view.world_state().tick)

    def _all_reports(self) -> list[TickReport]:
        reports: list[TickReport] = []
        after = -1
        while True:
            page = self._read_page(after, MAX_FEED_LIMIT)
            reports.extend(page.rows)
            if not page.has_more or not page.rows:
                break
            after = page.cursor.tick_id
        return reports

    # -- endpoint handlers --------------------------------------------------

    def health(self) -> dict[str, Any]:
        tick = self._current_tick()
        clock = self._clock_for_tick(tick)
        payload: dict[str, Any] = {
            "ok": True,
            "mode": self.mode,
            "tick": tick,
            "session_id": self.session_id,
        }
        payload.update(self.control_state())
        payload.update(
            {
                "uptime_s": round(max(0.0, time.monotonic() - self._started_monotonic), 3),
                # D96-a: ``world_day`` stays as a compatibility alias of the forwarded clock day.
                "world_day": clock["day"],
                **clock,
                "trace_bytes": self._trace_bytes(),
                "rss_mb": _process_rss_mb(),
                "tokens": self._token_counter.total,
                "stopped_reason": self.stopped_reason(),
                "max_wall_minutes": self._max_wall_minutes,
                "max_tokens": self._max_tokens,
                "tokens_counted_scope": TOKENS_COUNTED_SCOPE,
                "capture_rejections": self.capture_rejections,
                "rejection_excerpt_chars": self.rejection_excerpt_chars,
                "player": self.player,
                "bound_agent": self.agent,
            }
        )
        return payload

    def feed(self, after: int, limit: int) -> dict[str, Any]:
        page = self._read_page(after, limit)
        return {
            "cursor": int(page.cursor.tick_id),
            "rows": [self._feed_row(report) for report in page.rows],
        }

    def feed_at(self, tick: int) -> dict[str, Any] | None:
        """D88-D3 random access: the feed row for exactly ``tick`` (None if absent)."""
        with self._view_lock:
            page = self._view.read_after(TraceCursor(self.session_id, tick - 1), limit=1)
        if not page.rows or int(page.rows[0].tick_id) != tick:
            return None
        return {"row": self._feed_row(page.rows[0])}

    def _feed_row(self, report: TickReport) -> dict[str, Any]:
        agents = []
        for turn in report.agents:
            state = getattr(turn.cognitive_state, "value", turn.cognitive_state)
            agents.append(
                {
                    "key": turn.agent_id,
                    "name": self._agent_names.get(turn.agent_id, turn.agent_id),
                    "action_type": turn.action_type,
                    "cognitive_state": str(state),
                    "attempts": turn.attempts,
                    "degraded": turn.degraded,
                    "fallback_reason": turn.fallback_reason,
                    "ttft_ms": turn.ttft_ms,
                    "context_tokens": turn.context_tokens,
                }
            )
        return {
            "tick": report.tick_id,
            "status": report.status,
            "degraded": report.degraded,
            "ticks_per_day": report.ticks_per_day,
            **self._clock_for_tick(int(report.tick_id), report),
            "active": report.cognitive_active,
            "deferred": report.deferred_turns,
            "duration_ms": report.tick_duration_ms,
            "agents": agents,
            "commands": [_command_row(command) for command in report.commands],
            "s2": {
                "calls": report.system2_calls,
                "committed": report.system2_committed,
                "last": report.system2_last_committed,
            },
            "conflicts": dict(report.conflicts),
        }

    def world(self, tick: int | None = None) -> dict[str, Any]:
        if tick is None:
            snapshot = self._world.get(self._current_tick())
            clock = self._clock_for_tick(int(snapshot["tick"]))
            return {
                "world_source": snapshot["world_source"],
                "tick": snapshot["tick"],
                "locations": snapshot["locations"],
                "routes": snapshot["routes"],
                "agents": snapshot["agents"],
                "knows": snapshot["knows"],
                "layout": snapshot["layout"],
                **clock,
            }
        reports = self._all_reports()
        snapshot = self._world.get_at(tick, reports)
        clock = self._clock_for_tick(tick, _find_report(reports, tick))
        payload: dict[str, Any] = {
            "world_source": snapshot["world_source"],
            "tick": snapshot["tick"],
            "locations": snapshot["locations"],
            "routes": snapshot["routes"],
            "agents": snapshot["agents"],
            "knows": snapshot["knows"],
            "layout": snapshot["layout"],
            "world_approximation": snapshot["world_approximation"],
            **clock,
        }
        if "world_approximation_detail" in snapshot:
            payload["world_approximation_detail"] = snapshot["world_approximation_detail"]
        return payload

    def society(self, tick: int | None = None) -> dict[str, Any]:
        if tick is None:
            snapshot = self._world.get(self._current_tick())
            reports = self._all_reports()
            clock = self._clock_for_tick(
                int(snapshot["tick"]), _find_report(reports, int(snapshot["tick"]))
            )
        else:
            reports = self._all_reports()
            snapshot = self._world.get_at(tick, reports)
            clock = self._clock_for_tick(tick, _find_report(reports, tick))
            reports = [report for report in reports if int(report.tick_id) <= tick]
        knows = snapshot["knows"]
        node_count = len(snapshot["agents"])
        edge_count = len(knows)
        trust = {
            "edges": edge_count,
            "density": round(edge_count / (node_count * (node_count - 1)), 4)
            if node_count > 1
            else 0.0,
            "mean_degree": round(edge_count / node_count, 4) if node_count > 0 else 0.0,
        }
        utterance_count = 0
        by_speaker: dict[str, int] = {}
        for report in reports:
            for command in report.commands:
                action = command.action
                if getattr(action, "type", None) != "SPEAK_TO":
                    continue
                dialogue = getattr(action, "dialogue", None)
                if not isinstance(dialogue, str) or not dialogue.strip():
                    continue
                speaker = _speaker_label(getattr(command, "agent_id", ""))
                utterance_count += 1
                by_speaker[speaker] = by_speaker.get(speaker, 0) + 1
        speech = {
            "utterances": utterance_count,
            "by_speaker": {key: by_speaker[key] for key in sorted(by_speaker)},
        }
        activation = {
            "active_per_tick": [int(report.cognitive_active) for report in reports],
            "routine": [len(report.routine) for report in reports],
        }
        timeline: list[dict[str, Any]] = []
        seen_proposals: set[str] = set()
        for report in reports:
            last = report.system2_last_committed
            if not isinstance(last, str) or not last:
                continue
            proposal_id = _system2_proposal_id(last)
            if proposal_id in seen_proposals:
                continue
            seen_proposals.add(proposal_id)
            kind, summary = _parse_system2_summary(last)
            timeline.append(
                {
                    "proposal_id": proposal_id,
                    "tick": report.tick_id,
                    "kind": kind,
                    "summary": summary,
                }
            )
        return {
            "trust": trust,
            "tasks": dict(snapshot["tasks"]),
            "speech": speech,
            "activation": activation,
            "s2": timeline,
            **clock,
        }

    def _run_on_engine(self, coro: Any) -> Any:
        engine = self._engine
        loop = self._loop
        if engine is None or loop is None:
            raise RuntimeError("engine not ready")
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        return future.result(timeout=30.0)

    def _run_on_loop(self, coro: Any) -> Any:
        loop = self._loop
        if loop is None:
            raise RuntimeError("engine not ready")
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        return future.result(timeout=30.0)

    async def _wait_until_idle(self) -> None:
        """Wait for an in-flight tick to finish before saving/rewinding the session."""
        while True:
            with self._control_lock:
                in_flight = self._step_in_flight
            if not in_flight:
                return
            await asyncio.sleep(0.005)

    def _schedule_loop_restart(self) -> None:
        """Restart the stepping loop after a rewind clears a previous stop (D88-a)."""
        loop = self._loop
        config = self._stepping_config
        if loop is None or config is None or loop.is_closed():
            return
        existing = self._restart_task
        if existing is not None and not existing.done():
            return
        self._restart_task = loop.create_task(run_stepping_loop(**config))

    async def _apply_rewind(self, tick: int) -> tuple[int, dict[str, Any]]:
        """D88-a: save the session bundle, rewind on the engine loop, and pause at ``tick``."""
        engine = self._engine
        if engine is None:
            return 503, {"error": "engine_not_ready", "detail": "live loop is not attached yet"}
        with self._control_lock:
            previous_stopped = self._stopped
            previous_paused = self._paused
            previous_reason = self._stopped_reason
            completed = self._ticks_completed
            self._paused = True
            self._step_budget = 0

        def restore_after_failure() -> None:
            with self._control_lock:
                if previous_stopped:
                    self._stopped = True
                    self._stopped_reason = previous_reason
                    self._paused = previous_paused
                else:
                    self._stopped = False
                    self._paused = True
                self._step_budget = 0
            self._control_event().set()

        if tick < 0 or tick >= completed:
            restore_after_failure()
            return 409, {
                "error": "tick_out_of_range",
                "detail": f"tick {tick} is outside 0..{completed - 1}",
            }
        self._control_event().set()
        await self._wait_until_idle()
        session_dir = self._session_dir

        try:
            await engine.save_session(session_dir)
            await engine.rewind(tick, session_dir=session_dir)
        except SessionError as exc:
            # SessionIntegrityError is a SessionError subclass (D55): both map to rewind_failed.
            restore_after_failure()
            return 409, {"error": "rewind_failed", "detail": str(exc)}
        except BaseException:
            restore_after_failure()
            raise
        with self._control_lock:
            self._ticks_completed = tick + 1
            self._ticks_requested = tick + 1
            self._stopped = False
            self._stopped_reason = None
            self._paused = True
            self._step_budget = 0
            self._rewind_count += 1
            need_restart = not self._step_loop_active
        if need_restart:
            self._schedule_loop_restart()
            with self._control_lock:
                if self._stepping_config is not None:
                    self._running = True
        self._control_event().set()
        state = self.control_state()
        state["tick"] = tick
        return 200, {"ok": True, "state": state}

    async def _apply_control(
        self, action: str, tick: int | None = None
    ) -> tuple[int, dict[str, Any]]:
        """Apply one control action on the asyncio loop thread (loop owns the state machine)."""
        if action == "rewind":
            if isinstance(tick, bool) or not isinstance(tick, int):
                return 400, {"error": "bad_tick", "detail": "tick must be an integer"}
            return await self._apply_rewind(tick)
        with self._control_lock:
            stopped = self._stopped
        if stopped and action != "stop":
            return 409, {
                "error": "stopped",
                "detail": "live run has stopped; scrub the recorded trace instead",
            }
        if action == "pause":
            with self._control_lock:
                self._paused = True
            self._control_event().set()
        elif action == "resume":
            with self._control_lock:
                self._paused = False
                self._step_budget = 0
            self._control_event().set()
        elif action == "step":
            with self._control_lock:
                if not self._paused:
                    return 409, {
                        "error": "not_paused",
                        "detail": "step is only valid while paused",
                    }
                self._step_budget = 1
            self._control_event().set()
        elif action == "stop":
            with self._control_lock:
                self._stopped = True
                if self._stopped_reason is None:
                    self._stopped_reason = "user_stop"
            self._control_event().set()
        else:
            return 400, {"error": "bad_action", "detail": f"unknown action {action!r}"}
        return 200, {"ok": True, "state": self.control_state()}

    def control(self, payload: Any) -> tuple[int, dict[str, Any]]:
        if self.mode == "replay":
            return 409, {
                "error": "replay_mode",
                "detail": "POST endpoints are disabled in replay mode",
            }
        if not isinstance(payload, dict):
            return 400, {"error": "bad_request", "detail": "body must be a JSON object"}
        action = payload.get("action")
        if not isinstance(action, str) or action not in (
            "pause",
            "resume",
            "step",
            "stop",
            "rewind",
        ):
            return 400, {
                "error": "bad_action",
                "detail": "action must be one of pause, resume, step, stop, rewind",
            }
        if self._loop is None:
            raise RuntimeError("engine not ready")
        if action == "rewind":
            tick = payload.get("tick")
            if isinstance(tick, bool) or not isinstance(tick, int):
                return 400, {"error": "bad_tick", "detail": "tick must be an integer"}
            with self._control_lock:
                completed = self._ticks_completed
            if tick < 0 or tick >= completed:
                return 409, {
                    "error": "tick_out_of_range",
                    "detail": f"tick {tick} is outside 0..{completed - 1}",
                }
            return self._run_on_loop(self._apply_rewind(tick))
        return self._run_on_loop(self._apply_control(action))

    def say(self, payload: Any) -> tuple[int, dict[str, Any]]:
        if self.mode == "replay":
            return 409, {
                "error": "replay_mode",
                "detail": "POST endpoints are disabled in replay mode",
            }
        if self.is_stopped():
            return 409, {
                "error": "stopped",
                "detail": "live run has stopped; POST endpoints are disabled",
            }
        if not isinstance(payload, dict):
            return 400, {"error": "bad_request", "detail": "body must be a JSON object"}
        target = payload.get("target")
        message = payload.get("message")
        if not isinstance(target, str) or not target.strip():
            return 400, {"error": "bad_request", "detail": "target must be a non-empty string"}
        if not isinstance(message, str) or not message.strip():
            return 400, {"error": "bad_request", "detail": "message must be a non-empty string"}
        engine = self._engine
        if engine is None:
            return 503, {"error": "engine_not_ready", "detail": "live loop is not attached yet"}
        receipt = self._run_on_engine(
            engine.submit_player_message(self.player, target.strip(), message)
        )
        return 200, receipt.model_dump(mode="json")

    def act(self, payload: Any) -> tuple[int, dict[str, Any]]:
        if self.mode == "replay":
            return 409, {
                "error": "replay_mode",
                "detail": "POST endpoints are disabled in replay mode",
            }
        if self.is_stopped():
            return 409, {
                "error": "stopped",
                "detail": "live run has stopped; POST endpoints are disabled",
            }
        if not isinstance(payload, dict):
            return 400, {"error": "bad_request", "detail": "body must be a JSON object"}
        raw_action = payload.get("action")
        if not isinstance(raw_action, dict):
            return 400, {"error": "bad_request", "detail": "action must be a JSON object"}
        action = dict(raw_action)
        if action.get("rationale") in (None, ""):
            action["rationale"] = DEFAULT_ACT_RATIONALE
        engine = self._engine
        if engine is None:
            return 503, {"error": "engine_not_ready", "detail": "live loop is not attached yet"}
        receipt = self._run_on_engine(engine.submit_player_action(self.player, action))
        return 200, receipt.model_dump(mode="json")


# -- HTTP server --------------------------------------------------------------


def _static_target(request_path: str) -> Path | None:
    for prefix, subdir in (("/town2d", "town2d"), ("/society", "society")):
        base = (EXAMPLES_DIR / subdir).resolve()
        if request_path in (prefix, prefix + "/"):
            return (base / "index.html").resolve()
        if request_path.startswith(prefix + "/"):
            relative = request_path[len(prefix) + 1 :]
            candidate = (base / relative).resolve()
            if candidate.is_relative_to(base):
                return candidate
    return None


class _BridgeHandler(BaseHTTPRequestHandler):
    server_version = "SociusDemoBridge/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: object) -> None:
        del format, args

    @property
    def _bridge(self) -> DemoBridge:
        return self.server.bridge  # type: ignore[attr-defined]

    def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, body, "application/json; charset=utf-8")

    def _send_static(self, candidate: Path) -> None:
        if not candidate.is_file():
            self._send_json(404, {"error": "not_found", "detail": "static file not found"})
            return
        content_type = _CONTENT_TYPES.get(candidate.suffix.lower(), "application/octet-stream")
        self._send_bytes(200, candidate.read_bytes(), content_type)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query, keep_blank_values=True)
        bridge = self._bridge
        try:
            if path == "/api/health":
                self._send_json(200, bridge.health())
                return
            if path == "/api/feed":
                if "tick" in query and "after" in query:
                    self._send_json(
                        400,
                        {
                            "error": "bad_request",
                            "detail": "tick and after are mutually exclusive",
                        },
                    )
                    return
                if "tick" in query:
                    try:
                        tick = _int_query_param(query, "tick", 0)
                        if tick < 0:
                            raise ValueError("tick must be >= 0")
                    except ValueError as exc:
                        self._send_json(400, {"error": "bad_request", "detail": str(exc)})
                        return
                    payload = bridge.feed_at(tick)
                    if payload is None:
                        self._send_json(
                            404,
                            {"error": "tick_not_found", "detail": f"no feed row for tick {tick}"},
                        )
                        return
                    self._send_json(200, payload)
                    return
                try:
                    after = _int_query_param(query, "after", -1)
                    limit = _int_query_param(query, "limit", MAX_FEED_LIMIT)
                    if after < -1:
                        raise ValueError("after must be >= -1")
                    if limit < 1 or limit > MAX_FEED_LIMIT:
                        raise ValueError(f"limit must be in 1..{MAX_FEED_LIMIT}")
                except ValueError as exc:
                    self._send_json(400, {"error": "bad_request", "detail": str(exc)})
                    return
                self._send_json(200, bridge.feed(after, limit))
                return
            if path in ("/api/world", "/api/society"):
                tick: int | None = None
                if "tick" in query:
                    try:
                        tick = _int_query_param(query, "tick", 0)
                        if tick < 0:
                            raise ValueError("tick must be >= 0")
                    except ValueError as exc:
                        self._send_json(400, {"error": "bad_request", "detail": str(exc)})
                        return
                if path == "/api/world":
                    self._send_json(200, bridge.world(tick))
                else:
                    self._send_json(200, bridge.society(tick))
                return
            if path == "/":
                self._send_bytes(200, ROOT_HTML.encode("utf-8"), "text/html; charset=utf-8")
                return
            candidate = _static_target(path)
            if candidate is not None:
                self._send_static(candidate)
                return
            self._send_json(404, {"error": "not_found", "path": path})
        except TraceViewError as exc:
            self._send_json(500, {"error": "trace_error", "detail": str(exc)})
        except Exception as exc:  # pragma: no cover - defensive handler guard
            self._send_json(500, {"error": "internal_error", "detail": str(exc)})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        bridge = self._bridge
        if path not in ("/api/say", "/api/act", "/api/control"):
            if path in ("/api/health", "/api/feed", "/api/world", "/api/society", "/"):
                self._send_json(405, {"error": "method_not_allowed", "path": path})
            else:
                self._send_json(404, {"error": "not_found", "path": path})
            return
        if bridge.mode == "replay":
            self._send_json(
                409,
                {"error": "replay_mode", "detail": "POST endpoints are disabled in replay mode"},
            )
            return
        if path in ("/api/say", "/api/act") and bridge.is_stopped():
            self._send_json(
                409,
                {"error": "stopped", "detail": "live run has stopped; POST endpoints are disabled"},
            )
            return
        try:
            length_header = self.headers.get("Content-Length")
            length = int(length_header) if length_header is not None else 0
        except ValueError:
            self._send_json(400, {"error": "bad_request", "detail": "invalid Content-Length"})
            return
        if length < 0 or length > MAX_POST_BYTES:
            self._send_json(400, {"error": "bad_request", "detail": "invalid body size"})
            return
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "bad_request", "detail": "body must be valid JSON"})
            return
        try:
            if path == "/api/say":
                status, body = bridge.say(payload)
            elif path == "/api/act":
                status, body = bridge.act(payload)
            else:
                status, body = bridge.control(payload)
        except RuntimeError as exc:
            self._send_json(503, {"error": "engine_not_ready", "detail": str(exc)})
            return
        except Exception as exc:  # pragma: no cover - defensive handler guard
            self._send_json(500, {"error": "internal_error", "detail": str(exc)})
            return
        self._send_json(status, body)


class _BridgeHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, bridge: DemoBridge, port: int) -> None:
        self.bridge = bridge
        super().__init__(("127.0.0.1", port), _BridgeHandler)


def create_server(bridge: DemoBridge, *, port: int = DEFAULT_PORT) -> _BridgeHTTPServer:
    """Bind the bridge HTTP server on 127.0.0.1 only (``port=0`` picks an ephemeral port)."""
    return _BridgeHTTPServer(bridge, port)


# -- CLI ----------------------------------------------------------------------


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="socius-demo-bridge",
        description="D87 read-only demo bridge (town 2D + society view) on 127.0.0.1.",
    )
    parser.add_argument(
        "--replay",
        metavar="TRACE",
        default=None,
        help="Replay an existing trace.jsonl (no engine, no LLM, no seed); POST returns 409.",
    )
    parser.add_argument(
        "--scenario",
        default=DEFAULT_SCENARIO,
        help="Fixture path (repo-relative) or 'demo'; default: scenarios/scale-20.json.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Session seed (live).")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Live mode with the deterministic mock inference backend (no provider).",
    )
    parser.add_argument(
        "--system2-every",
        type=int,
        default=10,
        help="System 2 cadence in ticks (live; ignored by mock).",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Opt into the interactive driver profile (D55).",
    )
    parser.add_argument(
        "--ticks",
        type=int,
        default=0,
        help="Stop after N live ticks (0 = run until stopped or a guard fires).",
    )
    parser.add_argument(
        "--max-wall-minutes",
        type=float,
        default=0.0,
        help="Wall-clock guard in minutes from the first step (0 = unlimited; covers S1+S2).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=0,
        help=(
            "S1 token guard: stop once reported prompt+completion tokens reach N "
            "(0 = unlimited; S2 usage is excluded, see /api/health)."
        ),
    )
    parser.add_argument(
        "--tick-pause",
        type=float,
        default=DEFAULT_TICK_PAUSE,
        help="Seconds to sleep between live ticks (default 1.0; 0 = no pause).",
    )
    parser.add_argument(
        "--deadline-ms",
        type=int,
        default=DEFAULT_DEADLINE_MS,
        help="Per-tick adapter deadline for engine.step() (default 120000).",
    )
    parser.add_argument("--player", default=DEFAULT_PLAYER, help="Bound participant client id.")
    parser.add_argument("--agent", default=DEFAULT_AGENT, help="Agent bound to the participant.")
    parser.add_argument(
        "--out",
        default=str(DEFAULT_OUT),
        help="Output root for live traces/sessions (default /tmp/socius-demo).",
    )
    parser.add_argument(
        "--session-id",
        default=None,
        help="Live session id (default demo:<seed>; same id + --out shares the driver lock).",
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="HTTP port on 127.0.0.1.")
    parser.add_argument(
        "--capture-rejections",
        action="store_true",
        default=False,
        help=(
            "D95-D3.2/TD-287: record bounded, redacted rejection payload excerpts in the live "
            "trace (default off)."
        ),
    )
    parser.add_argument(
        "--rejection-excerpt-chars",
        type=int,
        default=None,
        help="Max rejection excerpt length when --capture-rejections is on (0..8192; default 2048).",
    )
    return parser


def _resolve_replay_session_id(path: Path) -> str:
    with path.open("r", encoding="utf-8") as handle:
        for raw in handle:
            if not raw.endswith("\n"):
                break
            if not raw.strip():
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError:
                break
            if isinstance(record, dict):
                session_id = record.get("session_id")
                if isinstance(session_id, str) and session_id:
                    return session_id
            break
    return "replay"


def run_replay(args: argparse.Namespace) -> int:
    trace_path = Path(args.replay).expanduser()
    if not trace_path.is_file():
        raise ValueError(f"replay trace not found: {trace_path}")
    fixture = load_fixture(args.scenario)
    session_id = _resolve_replay_session_id(trace_path)
    settings = _apply_capture_settings(get_settings(), args)
    bridge = DemoBridge(
        mode="replay",
        trace_path=trace_path,
        session_id=session_id,
        fixture=fixture,
        settings=settings,
        capture_rejections=settings.capture_rejections,
        rejection_excerpt_chars=settings.rejection_excerpt_chars,
    )
    server = create_server(bridge, port=args.port)
    print(
        f"socius demo bridge (replay) http://127.0.0.1:{server.server_address[1]}/  "
        f"trace={trace_path}",
        flush=True,
    )
    try:
        server.serve_forever()
    finally:
        server.shutdown()
        server.server_close()
        bridge.close()
    return 0


def _scenario_label(scenario: str) -> str:
    if scenario in ("demo", "scale"):
        return scenario
    return Path(scenario).stem


async def run_stepping_loop(
    engine: Any,
    bridge: DemoBridge,
    *,
    deadline_ms: int = DEFAULT_DEADLINE_MS,
    tick_pause: float = 0.0,
    max_ticks: int = 0,
    max_wall_minutes: float | None = None,
    max_tokens: int | None = None,
) -> int:
    """D88-D2 live stepping loop; the asyncio loop owns pause/step/stop state.

    ``pause`` takes effect after the in-flight ``engine.step`` returns; while paused the loop
    waits on an ``asyncio.Event`` (no busy-wait), ``step`` runs exactly one tick and returns to
    paused, ``resume`` clears the pause, and ``stop`` exits after the in-flight tick. D89 guards
    (``max_wall_minutes`` measured from the first step and ``max_tokens`` over S1 reported usage)
    stop through the same path with a typed ``stopped_reason``; reaching ``max_ticks`` records
    ``"ticks"``. The HTTP server is deliberately left running by this function (the caller keeps
    serving the trace).
    """
    resolved_wall_minutes = (
        bridge.max_wall_minutes if max_wall_minutes is None else float(max_wall_minutes)
    )
    resolved_max_tokens = bridge.max_tokens if max_tokens is None else int(max_tokens)
    if resolved_wall_minutes < 0:
        raise ValueError("max_wall_minutes must be >= 0 (0 = unlimited)")
    if resolved_max_tokens < 0:
        raise ValueError("max_tokens must be >= 0 (0 = unlimited)")
    wall_limit_s = resolved_wall_minutes * 60.0 if resolved_wall_minutes > 0 else 0.0
    token_limit = resolved_max_tokens
    loop = asyncio.get_running_loop()
    bridge._stepping_config = {
        "engine": engine,
        "bridge": bridge,
        "deadline_ms": int(deadline_ms),
        "tick_pause": float(tick_pause),
        "max_ticks": int(max_ticks),
        "max_wall_minutes": resolved_wall_minutes,
        "max_tokens": resolved_max_tokens,
    }
    bridge.begin_loop(loop)
    event = bridge._control_event()
    completed = 0
    first_step_started: float | None = None
    try:
        while True:
            while True:
                with bridge._control_lock:
                    stopped = bridge._stopped
                    paused = bridge._paused
                    budget = bridge._step_budget
                if stopped:
                    return completed
                if (
                    wall_limit_s
                    and first_step_started is not None
                    and time.monotonic() - first_step_started >= wall_limit_s
                ):
                    bridge._mark_stopped("max_wall_minutes")
                    return completed
                if token_limit and bridge.token_counter.total >= token_limit:
                    bridge._mark_stopped("max_tokens")
                    return completed
                if paused and budget <= 0:
                    event.clear()
                    with bridge._control_lock:
                        stopped = bridge._stopped
                        paused = bridge._paused
                        budget = bridge._step_budget
                    if stopped or not paused or budget > 0:
                        continue
                    if wall_limit_s and first_step_started is not None:
                        remaining = wall_limit_s - (time.monotonic() - first_step_started)
                        if remaining <= 0:
                            bridge._mark_stopped("max_wall_minutes")
                            return completed
                        with suppress(asyncio.TimeoutError):
                            await asyncio.wait_for(event.wait(), timeout=remaining)
                    else:
                        await event.wait()
                    continue
                break
            with bridge._control_lock:
                if bridge._paused and bridge._step_budget > 0:
                    bridge._step_budget -= 1
                bridge._ticks_requested += 1
            if first_step_started is None:
                first_step_started = time.monotonic()
            with bridge._control_lock:
                bridge._step_in_flight = True
            try:
                await engine.step(deadline_ms=int(deadline_ms))
            finally:
                with bridge._control_lock:
                    bridge._step_in_flight = False
            with bridge._control_lock:
                bridge._ticks_completed += 1
            completed += 1
            if (
                wall_limit_s
                and first_step_started is not None
                and time.monotonic() - first_step_started >= wall_limit_s
            ):
                bridge._mark_stopped("max_wall_minutes")
                return completed
            if token_limit and bridge.token_counter.total >= token_limit:
                bridge._mark_stopped("max_tokens")
                return completed
            if max_ticks and completed >= max_ticks:
                bridge._mark_stopped("ticks")
                return completed
            with bridge._control_lock:
                stopped = bridge._stopped
                paused = bridge._paused
            if stopped:
                return completed
            if tick_pause > 0 and not paused:
                event.clear()
                with bridge._control_lock:
                    skip_sleep = bridge._paused or bridge._stopped
                if not skip_sleep:
                    with suppress(asyncio.TimeoutError):
                        await asyncio.wait_for(event.wait(), timeout=float(tick_pause))
    finally:
        with bridge._control_lock:
            bridge._running = False
            bridge._step_loop_active = False


def _apply_capture_settings(settings: Settings, args: argparse.Namespace) -> Settings:
    """D95-D3.2: resolve the live bridge --capture-rejections flag into engine settings."""
    update: dict[str, Any] = {}
    if bool(getattr(args, "capture_rejections", False)):
        update["capture_rejections"] = True
    excerpt = getattr(args, "rejection_excerpt_chars", None)
    if excerpt is not None:
        chars = int(excerpt)
        if not 0 <= chars <= 8192:
            raise ValueError("--rejection-excerpt-chars must be in 0..8192")
        update["rejection_excerpt_chars"] = chars
    if not update:
        return settings
    return settings.model_copy(update=update)


async def _run_live_async(args: argparse.Namespace) -> int:
    if float(args.max_wall_minutes) < 0:
        raise ValueError("--max-wall-minutes must be >= 0 (0 = unlimited)")
    if int(args.max_tokens) < 0:
        raise ValueError("--max-tokens must be >= 0 (0 = unlimited)")
    settings = _apply_capture_settings(get_settings(), args)
    fixture = load_fixture(args.scenario)
    agent_keys = [agent.key for agent in fixture.agents]
    if args.agent not in agent_keys:
        raise ValueError(f"unknown --agent {args.agent!r}; fixture agents: {', '.join(agent_keys)}")
    scenario_label = _scenario_label(args.scenario)
    session_id = args.session_id or f"demo:{args.seed}"
    trace_path = session_trace_path(
        args.out,
        scenario=scenario_label,
        seed=args.seed,
        session_id=session_id,
    )
    # Fail fast on the driver lock before touching the world (the engine re-acquires it).
    probe_lock = DriverLock.acquire(trace_path, session_id=session_id)
    try:
        if trace_path.exists():
            trace_path.unlink()
    finally:
        probe_lock.release()

    await seed_world(settings=settings, fixture=fixture, seed=args.seed, reset=True)
    token_counter = _TokenCounter()
    # D89-D2: --max-tokens counts S1 reported usage through the create_engine(inference=...)
    # override; System 2 builds its own client inside create_engine (excluded, disclosed in
    # /api/health as tokens_counted_scope="s1"). Mock inference reports no usage, so the guard
    # stays at 0 there.
    inference_override: Any | None = None
    if not args.mock:
        inference_override = _CountingInference(build_inference(settings, role="s1"), token_counter)
    engine = await create_engine(
        settings=settings,
        fixture=fixture,
        seed=args.seed,
        session_id=session_id,
        scenario=scenario_label,
        trace_path=trace_path,
        inference=inference_override,
        mock=bool(args.mock),
        system2_enabled=True,
        system2_every=max(1, int(args.system2_every)),
        interactive=bool(args.interactive),
    )
    bridge = DemoBridge(
        mode="live",
        trace_path=trace_path,
        session_id=session_id,
        fixture=fixture,
        settings=settings,
        player=args.player,
        agent=args.agent,
        max_wall_minutes=float(args.max_wall_minutes),
        max_tokens=int(args.max_tokens),
        token_counter=token_counter,
        capture_rejections=settings.capture_rejections,
        rejection_excerpt_chars=settings.rejection_excerpt_chars,
    )
    server: _BridgeHTTPServer | None = None
    try:
        async with engine:
            engine.bind_client(args.player, args.agent)
            bridge.attach_engine(engine, asyncio.get_running_loop())
            server = create_server(bridge, port=args.port)
            thread = threading.Thread(
                target=server.serve_forever,
                kwargs={"poll_interval": 0.2},
                daemon=True,
            )
            thread.start()
            print(
                f"socius demo bridge (live) http://127.0.0.1:{server.server_address[1]}/  "
                f"trace={trace_path}  session={session_id}  player={args.player}->{args.agent}",
                flush=True,
            )
            await run_stepping_loop(
                engine,
                bridge,
                deadline_ms=int(args.deadline_ms),
                tick_pause=float(args.tick_pause),
                max_ticks=int(args.ticks),
                max_wall_minutes=float(args.max_wall_minutes),
                max_tokens=int(args.max_tokens),
            )
            if bridge.is_stopped():
                # D88-D2: stop exits the stepping loop but keeps the HTTP server up serving the
                # recorded trace (feed/world/society/health) until the process is interrupted.
                print(
                    "socius demo bridge: stopped; serving recorded trace (Ctrl-C to exit)",
                    flush=True,
                )
                await asyncio.Event().wait()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
        bridge.close()
    return 0


def run_live(args: argparse.Namespace) -> int:
    try:
        return asyncio.run(_run_live_async(args))
    except KeyboardInterrupt:
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    try:
        if args.replay:
            return run_replay(args)
        return run_live(args)
    except DriverLockError as exc:
        print(f"bridge: driver lock error: {exc}", file=sys.stderr)
        return 2
    except SessionError as exc:
        print(f"bridge: session error: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(f"bridge: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
