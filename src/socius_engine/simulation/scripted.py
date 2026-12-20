"""Reference environment: the deterministic zero-player village (M7-T1).

Kael (szynkarz), Barris (najemnik) and Marta (gończyni) in Karczma / Rynek, with scripted
external events. No wall clock, no randomness outside the seeded substream, so the same seed always
produces the same observations, snapshot and checksum.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from .adapter import (
    AbstractEnvironmentAdapter,
    AdapterCapabilities,
    Observation,
    Tick,
    WorldCommand,
    WorldSnapshot,
)
from .rng import derive_seed, make_rng

__all__ = ["ScriptedAdapter", "DEMO_AGENTS", "DEMO_LOCATIONS", "DEFAULT_SCRIPT"]

DEMO_LOCATIONS: dict[str, dict[str, Any]] = {
    "karczma": {"key": "karczma", "name": "Karczma", "kind": "tavern", "region": "Stare Miasto"},
    "rynek": {"key": "rynek", "name": "Rynek", "kind": "market", "region": "Stare Miasto"},
}

DEMO_AGENTS: dict[str, dict[str, Any]] = {
    "kael": {
        "key": "kael",
        "name": "Kael",
        "role": "szynkarz",
        "location": "karczma",
        "mood": 0.6,
        "energy": 0.8,
        "gold": 14,
    },
    "barris": {
        "key": "barris",
        "name": "Barris",
        "role": "najemnik",
        "location": "karczma",
        "mood": -0.2,
        "energy": 0.55,
        "gold": 3,
    },
    "marta": {
        "key": "marta",
        "name": "Marta",
        "role": "gończyni",
        "location": "rynek",
        "mood": 0.4,
        "energy": 0.9,
        "gold": 9,
    },
}


def _payload_rows(value: Any) -> list[dict[str, Any]]:
    """Normalise a fixture list/mapping of rows into a list of dicts (§ fixture dump shape)."""
    rows: list[dict[str, Any]] = []
    if isinstance(value, Mapping):
        for key, raw in value.items():
            if isinstance(raw, Mapping):
                row = {str(k): v for k, v in raw.items()}
                row.setdefault("key", str(key))
                rows.append(row)
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for raw in value:
            if isinstance(raw, Mapping):
                rows.append({str(k): v for k, v in raw.items()})
    return rows


def _located_in_targets(edges: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """Map agent key → location key from ``LOCATED_IN`` edges (``from`` or legacy ``from_key``)."""
    targets: dict[str, str] = {}
    for edge in edges:
        if edge.get("type") != "LOCATED_IN":
            continue
        source = edge.get("from") or edge.get("from_key")
        target = edge.get("to")
        if isinstance(source, str) and isinstance(target, str):
            targets.setdefault(source, target)
    return targets


def _build_locations(payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    rows = _payload_rows(payload.get("locations"))
    if not rows:
        return {k: dict(v) for k, v in DEMO_LOCATIONS.items()}
    locations: dict[str, dict[str, Any]] = {}
    for row in rows:
        key = str(row["key"])
        location = dict(row)
        location["key"] = key
        location.setdefault("name", key)
        location.setdefault("kind", "room")
        location.setdefault("region", None)
        locations[key] = location
    return locations


def _build_agents(
    payload: Mapping[str, Any], locations: Mapping[str, dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    rows = _payload_rows(payload.get("agents"))
    if not rows:
        return {k: dict(v) for k, v in DEMO_AGENTS.items()}
    located = _located_in_targets(_payload_rows(payload.get("edges")))
    fallback_location = next(iter(locations), None)
    agents: dict[str, dict[str, Any]] = {}
    for row in rows:
        key = str(row["key"])
        agent = dict(row)
        agent["key"] = key
        agent.setdefault("name", key)
        agent.setdefault("role", None)
        agent.setdefault("mood", 0.5)
        agent.setdefault("energy", 1.0)
        agent.setdefault("gold", 0)
        location: str | None = None
        for candidate in (located.get(key), row.get("location"), fallback_location):
            if isinstance(candidate, str) and candidate in locations:
                location = candidate
                break
        if location is None:
            raise ValueError(f"agent {key!r} has no location in the world fixture")
        agent["location"] = location
        agents[key] = agent
    return agents


# (tick, agent, location, summary) — deterministic scripted external events.
DEFAULT_SCRIPT: tuple[tuple[int, str, str, str], ...] = (
    (10, "marta", "rynek", "Marta słyszy plotkę o długu Barrisa"),
    (20, "kael", "karczma", "Zbliża się termin spłaty długu"),
    (35, "barris", "karczma", "Barris szuka kupca na nóż"),
)


class ScriptedAdapter(AbstractEnvironmentAdapter):
    """Deterministic reference world behind the standard adapter contract."""

    capabilities = AdapterCapabilities(
        supports_world_snapshot=True,
        supports_external_events=True,
        max_agents=None,
    )

    def __init__(self, *, script: Sequence[tuple[int, str, str, str]] = DEFAULT_SCRIPT) -> None:
        super().__init__()
        self._script = tuple(script)
        self._seed = 0
        self._agents: dict[str, dict[str, Any]] = {}
        self._locations: dict[str, dict[str, Any]] = {}
        self._event_cursor = 0
        self._tick = 0

    # -- contract --------------------------------------------------------------

    async def _initialize(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot:
        self._seed = seed
        self._tick = 0
        self._event_cursor = 0
        locations = _build_locations(world)
        agents = _build_agents(world, locations)
        for agent in agents.values():
            # seeded but deterministic per-agent jitter keeps the demo from being a constant
            rng = make_rng(derive_seed(seed, 0, agent["key"]))
            agent["mood"] = round(float(agent["mood"]) + rng.uniform(-0.05, 0.05), 3)
        self._agents = agents
        self._locations = locations
        return await self._get_snapshot()

    async def _get_observations(
        self, tick: Tick, *, agent_ids: Sequence[str] | None
    ) -> Sequence[Observation]:
        wanted = list(agent_ids) if agent_ids is not None else sorted(self._agents)
        upcoming = self._events_for(tick)
        out: list[Observation] = []
        for key in sorted(wanted):
            agent = self._agents.get(key)
            if agent is None:
                continue
            location = agent["location"]
            co_located = tuple(
                other
                for other, data in sorted(self._agents.items())
                if other != key and data["location"] == location
            )
            percepts = [f"{agent['name']} jest w {self._locations[location]['name']}"]
            percepts.extend(f"Widzisz {self._agents[o]['name']}" for o in co_located)
            percepts.extend(summary for _t, actor, summary in upcoming if actor == key)
            out.append(
                Observation(
                    tick=tick,
                    agent_id=key,
                    location_id=location,
                    percepts=tuple(percepts),
                    visible_agents=co_located,
                    events=tuple(f"script:{t}:{a}" for t, a, _s in upcoming),
                    meta={"role": agent["role"], "mood": agent["mood"], "gold": agent["gold"]},
                )
            )
        return out

    async def _apply_commands(self, tick: Tick, commands: Sequence[WorldCommand]) -> Sequence[str]:
        applied: list[str] = []
        for command in commands:
            agent = self._agents.get(command.agent_id)
            if agent is None:
                raise ValueError(f"unknown agent {command.agent_id!r}")
            if command.action_type == "MOVE" and command.target_id in self._locations:
                agent["location"] = str(command.target_id)
            elif command.action_type == "TRADE" and command.target_id:
                agent["gold"] = max(0, int(agent["gold"]) - 1)
            applied.append(command.correlation_id or f"{tick}:{command.agent_id}")
        self._tick = tick
        return applied

    async def _get_snapshot(self) -> WorldSnapshot:
        edges: list[tuple[str, str, str, Mapping[str, Any]]] = [
            (key, "LOCATED_IN", str(agent["location"]), {})
            for key, agent in sorted(self._agents.items())
        ]
        payload = {
            "tick": self._tick,
            "agents": {k: dict(v) for k, v in sorted(self._agents.items())},
            "locations": {k: dict(v) for k, v in sorted(self._locations.items())},
            "edges": [[s, r, d] for s, r, d, _ in edges],
        }
        checksum = hashlib.sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        return WorldSnapshot(
            tick=self._tick,
            agents={k: dict(v) for k, v in sorted(self._agents.items())},
            locations={k: dict(v) for k, v in sorted(self._locations.items())},
            edges=tuple(edges),
            checksum=checksum,
        )

    async def drain_external_events(self, tick: Tick) -> Sequence[Mapping[str, Any]]:
        if not self.capabilities.supports_external_events:
            return ()
        return [
            {"tick": tick, "agent_id": agent, "summary": summary}
            for _t, agent, summary in self._events_for(tick)
        ]

    async def on_tick_end(self, tick: Tick, *, committed: Sequence[WorldCommand]) -> None:
        self._tick = tick

    # -- helpers ---------------------------------------------------------------

    def _events_for(self, tick: Tick) -> list[tuple[int, str, str]]:
        """Events due exactly at ``tick`` (deterministic, script order)."""
        return [(t, agent, summary) for t, agent, _location, summary in self._script if t == tick]

    def world_fixture_payload(self) -> dict[str, Any]:
        """Initial-state payload for ``graph/seed.py`` (one seed source for tests and the CLI)."""
        return {
            "agents": [dict(a) for a in DEMO_AGENTS.values()],
            "locations": [dict(location) for location in DEMO_LOCATIONS.values()],
        }
