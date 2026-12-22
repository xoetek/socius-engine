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
    assert len(CHECK_QUERIES) == 14
    assert {"T18_move", "T19_arrive", "T2_speak", "T5_update_task", "T9_idle"} <= set(WRITE_QUERIES)
    assert "T1_move" not in WRITE_QUERIES
    assert "routes" in READ_QUERIES and "arrivals" in READ_QUERIES
    assert "T13_knows_about" in WRITE_QUERIES
    assert "T14_character_tick" in WRITE_QUERIES
    assert "T15_create_task" in WRITE_QUERIES
    assert "T16_ambient_beat" in WRITE_QUERIES
    assert "T3_assert_fact" not in WRITE_QUERIES


def test_recent_events_targets_query_is_harness_only():
    # D71: harness-only query resolves the named listener target; recent_events stays untouched.
    assert "recent_events_targets" in READ_QUERIES
    assert "recent_events" in READ_QUERIES
    new_q = read_query("recent_events_targets")
    assert "Harness-only" in new_q
    assert "PARTICIPATED_IN {role: 'listener'}" in new_q
    assert "AS event" in new_q
    assert "collect(DISTINCT t.key) AS targets" in new_q
    assert "ORDER BY e.tick DESC, e.key DESC LIMIT $limit" in new_q
    for placeholder in ("$agent_key", "$tick", "$window", "$limit"):
        assert placeholder in new_q

    old_q = read_query("recent_events")
    assert "listener" not in old_q
    assert "targets" not in old_q
    assert (
        old_q == "// Q-D \u2014 recent events the agent participated in (A \u00a71.5(d)).\n"
        "MATCH (a:Entity:Agent {key: $agent_key})-[:PARTICIPATED_IN]->(e:Event)\n"
        "WHERE e.tick <= $tick AND e.tick > $tick - $window\n"
        "WITH DISTINCT e\n"
        "RETURN e{.key, .kind, .tick, .summary, .actor_key, .location_key} AS event\n"
        "ORDER BY e.tick DESC, e.key DESC LIMIT $limit;\n"
    )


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


async def test_recent_events_with_targets_returns_scalar_target():
    driver = _FakeDriver(
        [
            {
                "event": {"key": "evt-1", "kind": "dialogue", "tick": 5},
                "targets": ["marta"],
            },
            {
                "event": {"key": "evt-2", "kind": "ambient", "tick": 4},
                "targets": ["barris", "marta"],
            },
            {
                "event": {"key": "evt-3", "kind": "ambient", "tick": 3},
                "targets": [],
            },
        ]
    )
    repo = GraphRepository(driver)  # type: ignore[arg-type]
    rows = await repo.recent_events_with_targets("kael", 6, window=10, limit=3)

    assert [r["key"] for r in rows] == ["evt-1", "evt-2", "evt-3"]
    assert rows[0]["targets"] == ["marta"] and rows[0]["target"] == "marta"
    assert rows[1]["targets"] == ["barris", "marta"] and rows[1]["target"] == "barris"
    assert rows[2]["targets"] == [] and rows[2]["target"] is None

    query, params = driver.calls[0]
    assert query == read_query("recent_events_targets")
    assert params == {"agent_key": "kael", "tick": 6, "window": 10, "limit": 3}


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


def test_checks_cover_c01_to_c14():
    keys = set(CHECK_QUERIES)
    for i in range(1, 15):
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
