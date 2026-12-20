"""D46-T2/T3 unit tests: ambient fixture, enum, template, validation and rendering."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any, get_args

import pytest

from socius_engine.domain import (
    AmbientBeat,
    ErrorCode,
    EventKind,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WorldFixture,
    WriteActionKind,
)
from socius_engine.graph.queries import read_query, write_query
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.graph.writer import (
    _GUARD_BY_KIND,
    _LEASE_GUARDED,
    _VERSION_GUARDED,
    TEMPLATE_BY_KIND,
    Writer,
)
from socius_engine.orchestrator import ContextBuilder

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"


class _ForbiddenTx:
    async def run(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("tx must not be used when params are invalid")


def _raw_fixture() -> dict[str, Any]:
    return json.loads(WORLD.read_text(encoding="utf-8"))


def _turn(tick: int = 2) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=f"d46-ambient-{tick}",
        session_id="s",
        tick=tick,
        agent_key="world",
        graph_version=0,
        actions=(),
    )


def _writer() -> Writer:
    return Writer.__new__(Writer)


def _valid_params() -> dict[str, Any]:
    return {"summary": "Deszcz pada nad karczmą.", "location_key": "karczma"}


def _template_code() -> str:
    text = write_query("T16_ambient_beat")
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))


# --------------------------------------------------------------------------- fixture + enum


def test_ambient_beat_fixture_field_defaults_empty_and_accepts_valid_fixture():
    raw = _raw_fixture()
    raw.pop("ambient_beats", None)
    assert WorldFixture.model_validate(raw).ambient_beats == []

    raw["ambient_beats"] = [
        {"text": "Deszcz pada nad karczmą.", "location": "karczma"},
        {"text": "Kupcy wołają na rynku.", "location": "rynek"},
    ]
    fixture = WorldFixture.model_validate(raw)
    assert [beat.text for beat in fixture.ambient_beats] == [
        "Deszcz pada nad karczmą.",
        "Kupcy wołają na rynku.",
    ]
    assert [beat.location for beat in fixture.ambient_beats] == ["karczma", "rynek"]


def test_demo_fixture_declares_4_to_6_ambient_beats_with_fixture_locations_and_no_roster():
    fixture = WorldFixture.model_validate(_raw_fixture())
    assert 4 <= len(fixture.ambient_beats) <= 6
    locations = {location.key for location in fixture.locations}
    roster_tokens = {agent.key.casefold() for agent in fixture.agents} | {
        agent.name.casefold() for agent in fixture.agents
    }
    for beat in fixture.ambient_beats:
        assert 1 <= len(beat.text) <= 120
        assert beat.location in locations
        lowered = beat.text.casefold()
        assert not any(token in lowered for token in roster_tokens), beat.text
    assert {beat.location for beat in fixture.ambient_beats} == locations


def test_ambient_beat_rejects_unknown_location_and_overlong_text():
    raw = _raw_fixture()
    raw["ambient_beats"] = [{"text": "Duch idzie.", "location": "nieistnieje"}]
    with pytest.raises(ValueError, match="not a fixture location"):
        WorldFixture.model_validate(raw)

    overlong = _raw_fixture()
    overlong["ambient_beats"] = [{"text": "x" * 121, "location": "karczma"}]
    with pytest.raises(ValueError):
        WorldFixture.model_validate(overlong)

    bad_key = _raw_fixture()
    bad_key["ambient_beats"] = [{"text": "Duch idzie.", "location": "Bad Key"}]
    with pytest.raises(ValueError):
        WorldFixture.model_validate(bad_key)


def test_event_kind_has_ambient_and_event_seed_accepts_the_literal():
    assert EventKind.AMBIENT == "ambient"
    raw = _raw_fixture()
    seed = copy.deepcopy(raw["events"][0])
    seed["kind"] = "ambient"
    fixture = WorldFixture.model_validate({**raw, "events": [seed]})
    assert fixture.events[0].kind == "ambient"


# --------------------------------------------------------------------------- template / maps


def test_t16_template_contract_writes_ambient_event_at_location_without_participants():
    code = _template_code()
    flat = " ".join(code.split())
    assert "MATCH (l:Entity:Location {key: $location_key})" in code
    assert "MERGE (e:Entity:Event {key: $ambient_key})" in code
    for fragment in (
        "e.kind = 'ambient'",
        "e.visibility = 'PUBLIC'",
        "e.tick = $tick",
        "e.summary = $summary",
        "e.location_key = $location_key",
        "e.source = 'world'",
        "e.id = 'event_' + $ambient_key",
    ):
        assert fragment in flat, f"missing ambient field assignment: {fragment}"
    assert "MERGE (e)-[:OCCURRED_AT]->(l)" in code
    assert "RETURN e.key AS key, e.version AS version" in code
    # No agent actor, no PARTICIPATED_IN, no optimistic guard for a MERGE-create.
    assert "PARTICIPATED_IN" not in code
    assert "actor_key" not in code
    assert ":Agent" not in code
    assert "$expected_version" not in code


def test_template_maps_route_ambient_beat_to_t16():
    assert TEMPLATE_BY_KIND["ambient_beat"] == "T16_ambient_beat"
    assert "ambient_beat" in get_args(WriteActionKind)
    assert "ambient_beat" not in _VERSION_GUARDED
    assert "ambient_beat" not in _LEASE_GUARDED
    assert "ambient_beat" not in _GUARD_BY_KIND


def test_event_participants_query_excludes_speaker_and_keeps_listeners_witnesses():
    query = read_query("event_participants")
    assert "MATCH (e:Entity:Event {key: $event_key})<-[r:PARTICIPATED_IN]-(a:Entity:Agent)" in query
    assert "a.key <> $speaker_key" in query
    assert "coalesce(r.role, '') IN ['listener', 'witness']" in query
    assert "ORDER BY agent" in query


# --------------------------------------------------------------------------- params validation


def test_valid_params_build_tick_derived_ambient_key_and_bind_every_template_parameter():
    action = ValidatedAction(kind="ambient_beat", params=_valid_params())
    turn = _turn(2)
    params = _writer()._params(turn, action, 0)
    assert params["ambient_key"] == "ambient:2"
    assert params["tick"] == 2
    assert params["summary"] == "Deszcz pada nad karczmą."
    assert params["location_key"] == "karczma"
    referenced = set(re.findall(r"\$([A-Za-z_][A-Za-z0-9_]*)", write_query("T16_ambient_beat")))
    assert referenced
    assert referenced <= params.keys()


@pytest.mark.parametrize("missing", ["summary", "location_key"])
def test_missing_ambient_param_raises_typed_missing_field(missing: str):
    raw = _valid_params()
    del raw[missing]
    with pytest.raises(TurnRejected) as exc:
        Writer._ambient_beat_params(_turn(), raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("missing", ["summary", "location_key"])
def test_none_ambient_param_raises_typed_missing_field(missing: str):
    raw = _valid_params()
    raw[missing] = None
    with pytest.raises(TurnRejected) as exc:
        Writer._ambient_beat_params(_turn(), raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("summary", ""),
        ("summary", "   "),
        ("summary", "x" * 121),
        ("summary", 123),
        ("summary", ["x"]),
        ("location_key", ""),
        ("location_key", "Bad Key"),
        ("location_key", 7),
    ],
)
def test_invalid_ambient_param_raises_typed_schema_type(field: str, bad: Any):
    raw = _valid_params()
    raw[field] = bad
    with pytest.raises(TurnRejected) as exc:
        Writer._ambient_beat_params(_turn(), raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ({"location_key": "karczma"}, ErrorCode.E_SCHEMA_MISSING_FIELD),
        ({"summary": "", "location_key": "karczma"}, ErrorCode.E_SCHEMA_TYPE),
        ({"summary": "Deszcz.", "location_key": "Bad Key"}, ErrorCode.E_SCHEMA_TYPE),
    ],
)
async def test_apply_rejects_bad_ambient_params_before_touching_transaction(raw, code):
    action = ValidatedAction(kind="ambient_beat", params=raw)
    turn = _turn()
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is code


# --------------------------------------------------------------------------- rendering


def test_context_builder_renders_ambient_event_in_world_voice_not_as_kraw():
    ctx = GraphContext(
        root_key="kael",
        tick=2,
        depth=2,
        graph_version=1,
        nodes=(
            GraphNode(
                key="kael",
                label="Agent",
                props={"name": "Kael", "visibility": "PUBLIC"},
            ),
            GraphNode(
                key="ambient:2",
                label="Event",
                props={
                    "kind": "ambient",
                    "tick": 2,
                    "summary": "Deszcz pada nad karczmą.",
                    "visibility": "PUBLIC",
                },
            ),
        ),
        edges=(),
    )
    built = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="kael")
    assert 'ZDARZ t=2 swiat: "Deszcz pada nad karczmą."' in built.text
    assert built.sections["ZDARZENIA"] == ('ZDARZ t=2 swiat: "Deszcz pada nad karczmą."',)
    assert "ambient:2" not in "\n".join(built.sections["PRAWDA"])
    assert "ambient:2" not in "\n".join(built.sections["PRZEKONANIA"])
    assert not any(
        line.startswith("KRAW") and "ambient:2" in line for line in built.text.splitlines()
    )
    # Deterministic/byte-identical re-render.
    again = ContextBuilder(budget_tokens=1200).build(ctx, agent_key="kael")
    assert again.text == built.text and again.prompt_hash == built.prompt_hash


def test_ambient_beat_model_is_not_exposed_in_the_llm_action_schema():
    from socius_engine.domain import AgentDecision

    rendered = json.dumps(AgentDecision.model_json_schema(mode="validation"))
    assert "ambient_beat" not in rendered
    assert "AmbientBeat" not in rendered


def test_ambient_beat_text_boundary_is_120_chars():
    assert AmbientBeat(text="x" * 120, location="karczma").text
    with pytest.raises(ValueError):
        AmbientBeat(text="x" * 121, location="karczma")
