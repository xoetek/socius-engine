"""GraphRepository — typed reads over the ``socius_ro`` session.

There is **no** generic ``execute()``: every method maps to one static ``.cypher`` template and
returns a typed result (WF_01, INV-07). Product wiring supplies the read-only ``socius_ro``
connection from :func:`socius_engine.graph.connection.open_role_connections`; mutation lives only
in :mod:`socius_engine.graph.writer`. Defense in depth: every session this repository opens is
pinned to ``READ_ACCESS``, so a write fails with ``Neo.ClientError.Statement.AccessMode`` even if
the repository is handed a write-capable driver.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from neo4j import READ_ACCESS, AsyncDriver, AsyncSession

from ..domain import PREDICATES, RouteEdge
from .queries import check_query, ego_subgraph_params, read_query
from .snapshot import GraphContext, GraphEdge, GraphNode, LockToken

__all__ = ["GraphRepository"]


class GraphRepository:
    def __init__(self, driver: AsyncDriver, *, database: str = "neo4j") -> None:
        self._driver = driver
        self.database = database

    def _session(self) -> AsyncSession:
        """Private: typed readers only, pinned to ``READ_ACCESS`` (no ``execute``/``run``)."""
        return self._driver.session(database=self.database, default_access_mode=READ_ACCESS)

    # -- helpers ---------------------------------------------------------------

    @staticmethod
    def _node_key(node: Any) -> str:
        return str(node.get("key"))

    @staticmethod
    def _node_label(node: Any) -> str:
        label = node.get("label")
        if label:
            return str(label)
        for candidate in node.labels:  # fallback; label order is not contractual
            if candidate != "Entity":
                return str(candidate)
        return "Entity"

    @staticmethod
    def _node_props(node: Any) -> dict[str, Any]:
        return dict(node)

    @staticmethod
    def _rel_type(rel: Any) -> str:
        t = rel.type
        return t if isinstance(t, str) else str(t)

    @staticmethod
    def _rel_props(rel: Any) -> dict[str, Any]:
        return dict(rel)

    def _add_node(self, nodes: dict[str, GraphNode], raw: Any) -> None:
        if raw is None:
            return
        key = self._node_key(raw)
        if key not in nodes:
            nodes[key] = GraphNode(
                key=key, label=self._node_label(raw), props=self._node_props(raw)
            )

    def _add_edge(self, edges: dict[tuple[str, str, str], GraphEdge], raw: Any) -> None:
        if raw is None:
            return
        etype = self._rel_type(raw)
        source = self._node_key(raw.start_node)
        target = self._node_key(raw.end_node)
        key = (etype, source, target)
        if key not in edges:
            edges[key] = GraphEdge(
                type=etype, source=source, target=target, props=self._rel_props(raw)
            )

    # -- typed reads -----------------------------------------------------------

    async def routes(self) -> list[RouteEdge]:
        """D49-K2: committed CONNECTS route edges (static ``routes.cypher`` read)."""
        query = read_query("routes")
        async with self._session() as session:
            result = await session.run(query)
            return [
                RouteEdge(
                    from_key=str(record["from_key"]),
                    to_key=str(record["to_key"]),
                    travel_ticks=int(record["travel_ticks"]),
                )
                async for record in result
            ]

    async def due_arrivals(self, tick: int) -> list[dict[str, Any]]:
        """D49-K4: agents whose journey arrival tick is due (static ``arrivals.cypher`` read)."""
        query = read_query("arrivals")
        async with self._session() as session:
            result = await session.run(query, tick=tick)
            return [dict(record) async for record in result]

    async def world_state(self) -> dict[str, Any]:
        query = read_query("world_state")
        async with self._session() as session:
            result = await session.run(query)
            record = await result.single()
            if record is None:
                return {"tick": 0, "graph_version": 0, "seed": None}
            return dict(record)

    async def graph_shape(self) -> dict[str, int]:
        """D56: KNOWN relationship graph shape — agent nodes and active KNOWS edges."""
        async with self._session() as session:
            result = await session.run(read_query("graph_shape"))
            record = await result.single()
            if record is None:
                return {"nodes": 0, "edges": 0}
            return {
                "nodes": int(record["nodes"] or 0),
                "edges": int(record["edges"] or 0),
            }

    async def agent_core(self, agent_key: str, *, neighbour_cap: int = 16) -> dict[str, Any]:
        async with self._session() as session:
            result = await session.run(
                read_query("agent_core"), agent_key=agent_key, neighbour_cap=neighbour_cap
            )
            record = await result.single()
            if record is None:
                return {"agent": None, "location": None, "neighbours": []}
            agent = record["agent"]
            location = record["location"]
            return {
                "agent": self._node_props(agent) if agent else None,
                "location": self._node_props(location) if location else None,
                "neighbours": record["neighbours"] or [],
            }

    async def player_nodes(self, player_keys: Iterable[str]) -> list[dict[str, Any]]:
        """D94-D2: Player nodes by key, sorted by key (static ``player_nodes`` read)."""
        keys = [str(key) for key in player_keys]
        if not keys:
            return []
        query = read_query("player_nodes")
        async with self._session() as session:
            result = await session.run(query, player_keys=keys)
            rows = [self._node_props(record["p"]) async for record in result]
        return sorted(rows, key=lambda props: str(props.get("key", "")))

    async def agent_names(self) -> dict[str, str]:
        """D93: all agent keys → true names, for world-wide observer-scoped redaction."""
        query = read_query("agent_names")
        async with self._session() as session:
            result = await session.run(query)
            names: dict[str, str] = {}
            async for record in result:
                name = record["name"]
                if name is None or not str(name).strip():
                    continue
                names[str(record["key"])] = str(name)
            return names

    async def ego_subgraph(
        self,
        agent_key: str,
        tick: int,
        *,
        depth: int = 2,
        allowed_visibility: Iterable[str] = ("PUBLIC",),
        group_keys: Iterable[str] = (),
        raw_limit: int | None = None,
    ) -> GraphContext:
        params = ego_subgraph_params(
            agent_key,
            tick,
            allowed_visibility,
            depth=depth,
            group_keys=group_keys,
            raw_limit=raw_limit,
        )
        query = read_query(f"ego_vis_d{depth}")

        async def read_tx(
            tx: Any,
        ) -> tuple[dict[str, GraphNode], dict[tuple[str, str, str], GraphEdge], int]:
            nodes: dict[str, GraphNode] = {}
            edges: dict[tuple[str, str, str], GraphEdge] = {}
            result = await tx.run(query, **params)
            async for record in result:
                self._add_node(nodes, record.get("root"))
                for hop in (1, 2, 3):
                    rel = record.get(f"r{hop}")
                    nxt = record.get(f"n{hop}")
                    if rel is not None and nxt is not None:
                        self._add_node(nodes, nxt)
                        self._add_edge(edges, rel)
            version_result = await tx.run(read_query("graph_version"))
            version_record = await version_result.single()
            gv = int(version_record["gv"]) if version_record else 0
            return nodes, edges, gv

        async with self._session() as session:
            nodes, edges, gv = await session.execute_read(read_tx)

        lock_tokens = {
            f"{node.label}:{node.key}": LockToken(
                version=int(node.props.get("version", 1)),
                updated_tick=int(node.props.get("updated_tick", 0)),
                writer_turn_id=node.props.get("writer_turn_id"),
            )
            for node in nodes.values()
        }
        return GraphContext(
            root_key=agent_key,
            tick=tick,
            depth=depth,
            graph_version=gv,
            nodes=tuple(sorted(nodes.values(), key=lambda n: n.key)),
            edges=tuple(sorted(edges.values(), key=lambda e: (e.type, e.source, e.target))),
            lock_tokens=lock_tokens,
        )

    async def open_tasks(
        self,
        agent_key: str,
        *,
        statuses: Iterable[str] = ("open", "in_progress", "blocked"),
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        async with self._session() as session:
            result = await session.run(
                read_query("tasks"), agent_key=agent_key, statuses=list(statuses), limit=limit
            )
            return [dict(record["task"]) async for record in result]

    async def recent_events(
        self, agent_key: str, tick: int, *, window: int = 20, limit: int = 15
    ) -> list[dict[str, Any]]:
        """Recent events with D93-D2 listener/target(s) and visibility/private metadata."""
        async with self._session() as session:
            result = await session.run(
                read_query("recent_events"),
                agent_key=agent_key,
                tick=tick,
                window=window,
                limit=limit,
            )
            rows: list[dict[str, Any]] = []
            async for record in result:
                event = dict(record["event"])
                try:
                    raw_targets = record["targets"]
                except (KeyError, IndexError):
                    raw_targets = []
                targets = sorted(str(t) for t in (raw_targets or []) if t is not None)
                event["targets"] = targets
                event["target"] = targets[0] if targets else None
                event["private"] = str(event.get("visibility") or "").upper() == "PRIVATE"
                rows.append(event)
            return rows

    async def recent_events_with_targets(
        self, agent_key: str, tick: int, *, window: int = 20, limit: int = 15
    ) -> list[dict[str, Any]]:
        """Harness reader (D71/D93): same query and row shape as the S1 prompt path."""
        return await self.recent_events(agent_key, tick, window=window, limit=limit)

    async def event_participants(self, event_key: str, *, speaker_key: str) -> list[str]:
        """Participants (listeners + witnesses) of a committed Event, speaker excluded (D46-T1)."""
        async with self._session() as session:
            result = await session.run(
                read_query("event_participants"),
                event_key=event_key,
                speaker_key=speaker_key,
            )
            return [str(record["agent"]) async for record in result]

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        """Per-agent activation inputs for one tick (M6-T1), one bounded read per agent."""
        query = read_query("agent_keys")
        async with self._session() as session:
            result = await session.run(query)
            keys = [record["agent"] async for record in result]
            rows: list[dict[str, Any]] = []
            for key in keys:
                record = await (
                    await session.run(read_query("activation_signals"), agent_key=key, tick=tick)
                ).single()
                if record is not None:
                    rows.append(dict(record))
            return rows

    async def run_check(self, name: str) -> list[dict[str, Any]]:
        """Run a consistency check (C01..C14); returns the offending rows (empty = pass)."""
        params: Mapping[str, Any] = (
            {"whitelist": list(PREDICATES)} if name == "C06_predicate_whitelist" else {}
        )
        async with self._session() as session:
            result = await session.run(check_query(name), **params)
            return [dict(record) async for record in result]
