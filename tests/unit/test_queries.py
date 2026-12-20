"""Static query library: files load, depth validation, no input interpolation."""

from __future__ import annotations

import re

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


def test_all_query_files_load():
    assert {"agent_core", "tasks", "recent_events", "neighbours_s2"} <= set(READ_QUERIES)
    assert {"ego_vis_d1", "ego_vis_d2", "ego_vis_d3"} <= set(READ_QUERIES)
    assert len(CHECK_QUERIES) == 14
    assert {"T1_move", "T2_speak", "T5_update_task", "T9_idle"} <= set(WRITE_QUERIES)
    assert "T13_knows_about" in WRITE_QUERIES
    assert "T14_character_tick" in WRITE_QUERIES
    assert "T15_create_task" in WRITE_QUERIES
    assert "T3_assert_fact" not in WRITE_QUERIES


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
    assert q.count(":LOCATED_IN") == depth
    assert "$allowed_visibility" in q and "$group_keys" in q
    assert "{agent_key}" not in q and "{allowed_visibility}" not in q


@pytest.mark.parametrize("depth", EGO_DEPTHS)
def test_ego_queries_tighten_event_gate_at_every_hop(depth):
    q = read_query(f"ego_vis_d{depth}")
    for hop in range(1, depth + 1):
        n = f"n{hop}"
        match = re.search(rf"AND \(NOT {n}:Event OR .*?\n.*?\)\)", q, re.S)
        assert match is not None, f"missing Event guard for {n}"
        guard = match.group(0)
        assert f"AND EXISTS {{ MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->({n}) }}" in guard
        assert "$allowed_visibility" not in guard
        assert "LOCATION" not in guard
        old_bypass = f"{n}.visibility IN $allowed_visibility OR {n}.visibility = 'LOCATION'"
        assert old_bypass not in q
