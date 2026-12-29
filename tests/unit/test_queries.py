"""Static query library: files load, depth validation, no input interpolation."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.graph.queries import (
    CHECK_QUERIES,
    EGO_DEPTHS,
    READ_QUERIES,
    WRITE_QUERIES,
    check_query,
    ego_subgraph_params,
    read_query,
    write_query,
)
from socius_engine.graph.repository import GraphRepository


def test_all_query_files_load():
    assert {"agent_core", "tasks", "recent_events"} <= set(READ_QUERIES)
    assert "event_participants" in READ_QUERIES
    assert {"ego_vis_d1", "ego_vis_d2", "ego_vis_d3"} <= set(READ_QUERIES)
    assert len(CHECK_QUERIES) == 19
    assert {"T18_move", "T19_arrive", "T2_speak", "T5_update_task", "T9_idle"} <= set(WRITE_QUERIES)
    assert "T25_introduce" in WRITE_QUERIES
    assert "T26_speak_target_present" in READ_QUERIES
    assert "T1_move" not in WRITE_QUERIES
    assert "routes" in READ_QUERIES and "arrivals" in READ_QUERIES
    assert "T13_knows_about" in WRITE_QUERIES
    assert "T14_character_tick" in WRITE_QUERIES
    assert "T15_create_task" in WRITE_QUERIES
    assert "T16_ambient_beat" in WRITE_QUERIES
    assert "T29_partner" in WRITE_QUERIES
    assert "T30_propose_partnership" in WRITE_QUERIES
    assert "T31_decline_partnership" in WRITE_QUERIES
    assert "C19_partner" in CHECK_QUERIES
    assert "T3_assert_fact" not in WRITE_QUERIES


def test_recent_events_query_carries_listener_targets_and_visibility():
    # D93-D2: the single prompt-path query carries listener/target keys and visibility.
    assert "recent_events_targets" not in READ_QUERIES
    assert "recent_events" in READ_QUERIES
    q = read_query("recent_events")
    assert "PARTICIPATED_IN" in q and "p.role IN ['listener', 'target']" in q
    assert "collect(DISTINCT t.key) AS targets" in q
    assert ".visibility" in q and ".owner_id" in q
    assert "ORDER BY e.tick DESC, e.key DESC LIMIT $limit" in q
    for placeholder in ("$agent_key", "$tick", "$window", "$limit"):
        assert placeholder in q


class _FakeSession:
    def __init__(self, records: list[dict[str, Any]], calls: list[tuple[str, dict[str, Any]]]):
        self._records = records
        self._calls = calls

    async def __aenter__(self) -> _FakeSession:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        return None

    async def run(self, query: str, **params: Any):
        self._calls.append((query, params))

        async def _records():
            for record in self._records:
                yield record

        return _records()


class _FakeDriver:
    def __init__(self, records: list[dict[str, Any]]):
        self._records = records
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def session(self, **_kwargs: Any) -> _FakeSession:
        return _FakeSession(self._records, self.calls)


async def test_recent_events_returns_targets_and_visibility_for_both_readers():
    driver = _FakeDriver(
        [
            {
                "event": {
                    "key": "evt-1",
                    "kind": "dialogue",
                    "tick": 5,
                    "visibility": "PUBLIC",
                },
                "targets": ["marta"],
            },
            {
                "event": {
                    "key": "evt-2",
                    "kind": "dialogue",
                    "tick": 4,
                    "visibility": "PRIVATE",
                    "owner_id": "kael",
                },
                "targets": ["barris", "marta"],
            },
            {
                "event": {"key": "evt-3", "kind": "ambient", "tick": 3, "visibility": "PUBLIC"},
                "targets": [],
            },
        ]
    )
    repo = GraphRepository(driver)  # type: ignore[arg-type]
    rows = await repo.recent_events("kael", 6, window=10, limit=3)
    assert [r["key"] for r in rows] == ["evt-1", "evt-2", "evt-3"]
    assert rows[0]["targets"] == ["marta"] and rows[0]["target"] == "marta"
    assert rows[0]["private"] is False
    assert rows[1]["targets"] == ["barris", "marta"] and rows[1]["target"] == "barris"
    assert rows[1]["private"] is True
    assert rows[2]["targets"] == [] and rows[2]["target"] is None
    query, params = driver.calls[0]
    assert query == read_query("recent_events")
    assert params == {"agent_key": "kael", "tick": 6, "window": 10, "limit": 3}

    # The harness reader reuses the same single prompt-path query.
    harness_driver = _FakeDriver([{"event": {"key": "e", "kind": "dialogue"}, "targets": ["b"]}])
    harness_rows = await GraphRepository(harness_driver).recent_events_with_targets(  # type: ignore[arg-type]
        "kael", 6, window=10, limit=3
    )
    assert harness_rows[0]["targets"] == ["b"] and harness_rows[0]["target"] == "b"
    assert harness_driver.calls[0][0] == read_query("recent_events")


async def test_agent_names_query_is_static_and_repository_returns_mapping():
    # D93: world-wide true-name map for observer-scoped redaction.
    assert "agent_names" in READ_QUERIES
    q = read_query("agent_names")
    assert q == READ_QUERIES["agent_names"]
    assert "MATCH (a:Entity:Agent)" in q
    assert "RETURN a.key AS key, a.name AS name" in q
    assert "{" not in q and "$" not in q

    driver = _FakeDriver(
        [
            {"key": "barris", "name": "Barris"},
            {"key": "kael", "name": "Kael"},
            {"key": "no_name", "name": None},
            {"key": "blank", "name": "   "},
        ]
    )
    repo = GraphRepository(driver)  # type: ignore[arg-type]
    assert await repo.agent_names() == {"barris": "Barris", "kael": "Kael"}
    query, params = driver.calls[0]
    assert query == read_query("agent_names")
    assert params == {}


def test_query_text_is_static_parameterized():
    q = read_query("ego_vis_d2")
    assert "$agent_key" in q
    assert "$allowed_visibility" in q
    assert "$hop1_types" in q and "$hop2_types" in q
    # no Python .format()/f-string placeholders — only $parameters (EXISTS { ... } is legal Cypher)
    assert "{agent_key}" not in q and "{allowed_visibility}" not in q


def test_ego_depth_validation():
    with pytest.raises(ValueError):
        ego_subgraph_params("kael", 1, ["PUBLIC"], depth=4)
    for depth in EGO_DEPTHS:
        params = ego_subgraph_params("kael", 1, ["PUBLIC"], depth=depth)
        assert params["agent_key"] == "kael"
        assert isinstance(params["hop1_types"], list)
        assert isinstance(params["hop2_types"], dict)


def test_unknown_query_names_raise():
    with pytest.raises(KeyError):
        read_query("does_not_exist")
    with pytest.raises(KeyError):
        check_query("does_not_exist")
    with pytest.raises(KeyError):
        write_query("does_not_exist")


def test_checks_cover_c01_to_c19():
    keys = set(CHECK_QUERIES)
    for i in range(1, 20):
        assert any(k.startswith(f"C{i:02d}") for k in keys), f"missing check C{i:02d}"


@pytest.mark.parametrize("depth", EGO_DEPTHS)
def test_ego_queries_scope_location_at_every_hop(depth):
    q = read_query(f"ego_vis_d{depth}")
    for hop in range(1, depth + 1):
        n = f"n{hop}"
        assert q.count(f"({n}.visibility = 'LOCATION' AND EXISTS") == 1
        assert q.count(f"({n}.visibility <> 'LOCATION' AND (") == 1
        assert q.count(f"{n}.location_key") == 1
        assert f"MATCH (root)-[loc{hop}:LOCATED_IN]->(lnode{hop}:Location)" in q
        assert f"coalesce(loc{hop}.valid_from_tick, 0) <= $tick" in q
        assert f"(loc{hop}.valid_to_tick IS NULL OR loc{hop}.valid_to_tick > $tick)" in q
    # D46-T3 adds one root LOCATED_IN check per hop for the ambient Event guard.
    assert q.count(":LOCATED_IN") == depth * 2
    assert "$allowed_visibility" in q and "$group_keys" in q
    assert "{agent_key}" not in q and "{allowed_visibility}" not in q


@pytest.mark.parametrize("depth", EGO_DEPTHS)
def test_ego_queries_tighten_event_gate_at_every_hop(depth):
    q = read_query(f"ego_vis_d{depth}")
    for hop in range(1, depth + 1):
        n = f"n{hop}"
        marker = f"AND (NOT {n}:Event OR"
        assert marker in q, f"missing Event guard for {n}"
        start = q.index(marker)
        ends = [
            pos
            for pos in (q.find("\nOPTIONAL MATCH", start), q.find("\nRETURN", start))
            if pos != -1
        ]
        assert ends, f"guard for {n} is not terminated"
        guard = q[start : min(ends)]
        assert f"EXISTS {{ MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->({n}) }}" in guard
        # D46-T3: ambient Events are admitted via OCCURRED_AT from the agent's current location.
        assert f"{n}.kind = 'ambient'" in guard
        assert (
            f"MATCH (root)-[eloc{hop}:LOCATED_IN]->(elocnode{hop}:Location)<-[:OCCURRED_AT]-({n})"
        ) in guard
        assert f"coalesce(eloc{hop}.valid_from_tick, 0) <= $tick" in guard
        assert f"(eloc{hop}.valid_to_tick IS NULL OR eloc{hop}.valid_to_tick > $tick)" in guard
        assert "$allowed_visibility" not in guard
        assert "LOCATION" not in guard
        old_bypass = f"{n}.visibility IN $allowed_visibility OR {n}.visibility = 'LOCATION'"
        assert old_bypass not in q
