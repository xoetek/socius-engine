"""D94 graph/domain contracts: the human player as a distinct, contactable speaker.

No Neo4j required: asserts the static Cypher templates (T2/T23/T26/T27, recent_events, C15 and
the new ``player_nodes`` read), the writer param validation/wiring for ``player_introduce``, the
repository Player-node read with a fake driver, INV-16 wording and the ``is_player_key`` helper.
"""

from __future__ import annotations

from typing import Any, get_args

import pytest

from socius_engine.domain import (
    INVARIANTS,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WriteActionKind,
    ontology,
)
from socius_engine.domain.ontology import is_player_key
from socius_engine.graph.queries import (
    CHECK_QUERIES,
    READ_QUERIES,
    WRITE_QUERIES,
    read_query,
    write_query,
)
from socius_engine.graph.repository import GraphRepository
from socius_engine.graph.writer import TEMPLATE_BY_KIND, Writer


def _turn(turn_id: str = "d94:1:kael", tick: int = 4) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=turn_id,
        session_id="d94",
        tick=tick,
        agent_key="kael",
        graph_version=0,
    )


# -- static Cypher template contracts -----------------------------------------


def test_t23_player_speak_sets_and_refreshes_bound_agent_key() -> None:
    t23 = write_query("T23_player_speak")
    # The binding is stamped on create and refreshed when a re-bound client speaks again.
    assert t23.count("p.bound_agent_key = $bound_agent_key") >= 2
    create_block = t23.split("ON CREATE SET", 1)[1].split("ON MATCH SET", 1)[0]
    assert "p.bound_agent_key = $bound_agent_key" in create_block
    match_block = t23.split("ON MATCH SET", 1)[1].split("MERGE (e:Entity:Event", 1)[0]
    assert "p.bound_agent_key = $bound_agent_key" in match_block
    # Everything else about the Player/Event write surface is unchanged.
    assert "MERGE (p:Entity:Player {key: $player_key})" in t23
    assert "ON MATCH SET p.bound_agent_key = $bound_agent_key" in t23


def test_t2_speak_matches_existing_agent_or_player_listener_without_phantom_agent() -> None:
    t2 = write_query("T2_speak")
    # The old MERGE-created phantom Agent target is gone; listeners are matched, never created.
    assert "MERGE (t:Entity:Agent" not in t2
    assert "WHERE t:Agent OR t:Player" in t2
    assert (
        "UNWIND (CASE WHEN $targets IS NULL OR size($targets) = 0 THEN [null] ELSE $targets END)"
        in t2
    )
    assert "FOREACH (_ IN CASE WHEN t IS NULL THEN [] ELSE [1] END |" in t2
    assert "MERGE (t)-[l:PARTICIPATED_IN {role: 'listener'}]->(e)" in t2
    assert "WITH DISTINCT a, e" in t2
    # The actor edge, event/location/witness logic and the return value are preserved.
    assert "MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)" in t2
    assert "MERGE (e)-[:OCCURRED_AT]->(loc)" in t2
    assert "PARTICIPATED_IN {role: 'witness'}" in t2
    assert "LOCATED_IN" in t2 and "coalesce(sloc.valid_from_tick, 0) <= $tick" in t2
    assert "NOT w.key IN coalesce($targets, [])" in t2
    assert "SET a.updated_tick = $tick" in t2
    assert "RETURN a.version AS version;" in t2
    assert "WHERE a.version = $expected_version + 1" in t2


def test_t26_speak_target_present_resolves_player_via_bound_agent_location() -> None:
    t26 = read_query("T26_speak_target_present")
    assert "MATCH (a:Entity:Agent {key: $agent_key})-[al:LOCATED_IN]->(loc:Location)" in t26
    assert "MATCH (t:Entity {key: $target_key})" in t26
    assert "WHERE t:Agent OR t:Player" in t26
    # Agent target: its own open stay at the actor's location (unchanged).
    assert "OPTIONAL MATCH (t)-[tl:LOCATED_IN]->(loc)" in t26
    assert "WHERE t:Agent" in t26
    # Player target: no LOCATED_IN of its own; use the bound agent's open stay.
    assert "OPTIONAL MATCH (b:Entity:Agent {key: t.bound_agent_key})-[bl:LOCATED_IN]->(loc)" in t26
    assert "WHERE t:Player" in t26
    assert "valid_from_tick" in t26 and "valid_to_tick" in t26
    assert "WHERE (t:Agent AND tl IS NOT NULL) OR (t:Player AND bl IS NOT NULL)" in t26
    assert "RETURN t.key AS target_key LIMIT 1;" in t26
    assert "MERGE" not in t26 and "CREATE" not in t26


def test_t27_player_introduce_writes_per_observer_calls_claims_to_the_player() -> None:
    assert "T27_player_introduce" in WRITE_QUERIES
    t27 = write_query("T27_player_introduce")
    assert (
        "MATCH (e:Entity:Event {key: $evidence_event_id})<-[p:PARTICIPATED_IN]-(o:Entity:Agent)"
        in t27
    )
    assert "p.role IN ['listener', 'witness']" in t27
    assert "MATCH (pl:Entity:Player {key: $player_key})" in t27
    assert "MERGE (o)-[r:CALLS]->(pl)" in t27
    assert "ON CREATE SET" in t27 and "ON MATCH SET" in t27
    assert "r.version = coalesce(r.version, 0) + 1" in t27
    assert "r.source_key = $player_key" in t27
    for field in ("r.name", "r.learned_tick", "r.evidence_event_id", "r.valid_from_tick"):
        assert field in t27
    assert "RETURN count(r) AS claims;" in t27


def test_recent_events_collects_agent_and_player_listener_targets() -> None:
    q = read_query("recent_events")
    assert "OPTIONAL MATCH (t:Entity)-[p:PARTICIPATED_IN]->(e)" in q
    assert "OPTIONAL MATCH (t:Entity:Agent)-[p:PARTICIPATED_IN]->(e)" not in q
    assert "(t:Agent OR t:Player) AND p.role IN ['listener', 'target']" in q
    assert "collect(DISTINCT t.key) AS targets" in q
    # Visibility/owner projection and ordering are unchanged.
    assert ".visibility" in q and ".owner_id" in q
    assert "ORDER BY e.tick DESC, e.key DESC LIMIT $limit" in q


def test_player_nodes_read_query_is_static_and_parameterized() -> None:
    assert "player_nodes" in READ_QUERIES
    q = read_query("player_nodes")
    assert "MATCH (p:Entity:Player)" in q
    assert "WHERE p.key IN $player_keys" in q
    assert "RETURN p;" in q
    assert "{" not in q and ".format" not in q


def test_c15_and_inv16_accept_player_as_calls_target_only() -> None:
    c15 = CHECK_QUERIES["C15_calls_integrity"]
    assert "NOT o:Agent" in c15  # observer stays Agent-only
    assert "NOT (t:Agent OR t:Player)" in c15
    assert "OR NOT t:Agent" not in c15
    inv16 = next(inv for inv in INVARIANTS if inv.code == "INV-16")
    assert inv16.check == "C15"
    assert "Agent observer" in inv16.description
    assert "Agent or Player target" in inv16.description
    assert "Agent endpoints" not in inv16.description
    assert "T27_player_introduce" in inv16.enforcement
    assert "Player" in inv16.enforcement


def test_write_action_kind_and_template_mapping_include_player_introduce() -> None:
    assert "player_introduce" in get_args(WriteActionKind)
    assert TEMPLATE_BY_KIND["player_introduce"] == "T27_player_introduce"
    assert set(TEMPLATE_BY_KIND.values()) <= set(WRITE_QUERIES)


# -- writer param validation and wiring ---------------------------------------


@pytest.mark.parametrize("field", ("player_key", "introduces_as"))
def test_player_introduce_params_missing_and_none_are_schema_missing_field(field: str) -> None:
    raw: dict[str, Any] = {"player_key": "player:alice", "introduces_as": "Alicja"}
    raw.pop(field)
    with pytest.raises(TurnRejected) as missing:
        Writer._player_introduce_params(_turn(), raw)
    assert missing.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD
    with pytest.raises(TurnRejected) as none_value:
        Writer._player_introduce_params(_turn(), {**raw, field: None})
    assert none_value.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("bad", (123, "", "Bad Key!", "Bad Key"))
def test_player_introduce_params_rejects_bad_player_key(bad: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_introduce_params(_turn(), {"player_key": bad, "introduces_as": "Alicja"})
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("bad", (123, "", "   ", "x" * 41))
def test_player_introduce_params_rejects_bad_introduces_as(bad: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_introduce_params(
            _turn(), {"player_key": "player:alice", "introduces_as": bad}
        )
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


def test_player_introduce_params_evidence_event_id_default_and_validation() -> None:
    turn = _turn("d94:2:kael", 6)
    default = Writer._player_introduce_params(
        turn, {"player_key": "player:alice", "introduces_as": "  Alicja  "}
    )
    assert default == {
        "player_key": "player:alice",
        "introduces_as": "Alicja",
        "evidence_event_id": "e_d94:2:kael:speak:0",
    }
    fallback = Writer._player_introduce_params(
        turn, {"player_key": "player:alice", "introduces_as": "Alicja", "evidence_event_id": ""}
    )
    assert fallback["evidence_event_id"] == "e_d94:2:kael:speak:0"
    explicit = Writer._player_introduce_params(
        turn,
        {"player_key": "player:alice", "introduces_as": "Alicja", "evidence_event_id": "e_x"},
    )
    assert explicit["evidence_event_id"] == "e_x"
    with pytest.raises(TurnRejected) as bad:
        Writer._player_introduce_params(
            turn,
            {"player_key": "player:alice", "introduces_as": "Alicja", "evidence_event_id": 123},
        )
    assert bad.value.code is ErrorCode.E_SCHEMA_TYPE


def test_params_binds_player_introduce_defaults_and_validates() -> None:
    writer = Writer.__new__(Writer)
    turn = _turn("d94:3:kael", 7)
    params = writer._params(
        turn,
        ValidatedAction(
            kind="player_introduce",
            params={"player_key": "player:alice", "introduces_as": "  Alicja  "},
        ),
        0,
    )
    assert params["player_key"] == "player:alice"
    assert params["introduces_as"] == "Alicja"
    assert params["evidence_event_id"] == "e_d94:3:kael:speak:0"
    assert params["tick"] == 7
    assert params["agent_key"] == "kael"

    with pytest.raises(TurnRejected) as missing:
        writer._params(turn, ValidatedAction(kind="player_introduce", params={}), 0)
    assert missing.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD
    with pytest.raises(TurnRejected) as blank:
        writer._params(
            turn,
            ValidatedAction(
                kind="player_introduce",
                params={"player_key": "player:alice", "introduces_as": "   "},
            ),
            0,
        )
    assert blank.value.code is ErrorCode.E_SCHEMA_TYPE


# -- repository read + ontology helper ----------------------------------------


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


async def test_player_nodes_repository_returns_sorted_props_and_skips_empty_input() -> None:
    driver = _FakeDriver(
        [
            {"p": {"key": "player:bob", "name": "Bob", "bound_agent_key": "barris"}},
            {"p": {"key": "player:alice", "name": "Alice", "bound_agent_key": "kael"}},
        ]
    )
    repo = GraphRepository(driver)  # type: ignore[arg-type]
    # Accepts any Iterable (generator here) and sorts the rows by node key.
    rows = await repo.player_nodes(key for key in ("player:bob", "player:alice"))
    assert [row["key"] for row in rows] == ["player:alice", "player:bob"]
    assert rows[0] == {"key": "player:alice", "name": "Alice", "bound_agent_key": "kael"}
    assert rows[1]["bound_agent_key"] == "barris"
    query, params = driver.calls[0]
    assert query == read_query("player_nodes")
    assert params == {"player_keys": ["player:bob", "player:alice"]}

    # Empty input returns [] without touching the driver.
    assert await repo.player_nodes([]) == []
    assert len(driver.calls) == 1


def test_is_player_key_helper_and_export() -> None:
    assert is_player_key("player:alice") is True
    assert is_player_key("player:alice:deadbeef") is True
    assert is_player_key("kael") is False
    assert is_player_key("my_player:alice") is False
    assert is_player_key("PLAYER:alice") is False
    assert is_player_key("") is False
    assert is_player_key(None) is False
    assert is_player_key(123) is False
    assert "is_player_key" in ontology.__all__
    assert ontology.is_player_key is is_player_key
