"""D60 unit tests: adapter-owned coordinates, capability/conformance and core purity."""

from __future__ import annotations

import copy
import json
from dataclasses import FrozenInstanceError, asdict
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    AgentDecision,
    ErrorCode,
    LocationSeed,
    MoveTo,
    WorldFixture,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.orchestrator import SemanticValidator
from socius_engine.simulation import (
    DEMO_COORDINATES,
    AdapterCapabilities,
    CoordinateReferenceAdapter,
    NullAdapter,
    ScriptedAdapter,
    WorldCommand,
)
from socius_engine.testing import AdapterSkeleton, run_adapter_conformance

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")


def _decision(action: Any, *, agent: str = "kael") -> AgentDecision:
    return AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000001"),
        session_id="d60",
        tick_id=1,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        rationale="ruch",
    )


def _fixture_payload() -> dict[str, Any]:
    return {
        "agents": [
            {"key": "aga", "name": "Aga", "location": "brama", "gold": 4},
            {"key": "bolek", "name": "Bolek", "location": "kuznia", "gold": 2},
        ],
        "locations": [
            {"key": "brama", "name": "Brama", "kind": "road"},
            {"key": "kuznia", "name": "Kuźnia", "kind": "room"},
        ],
        "edges": [],
    }


# -- A1: capability flag + conformance ----------------------------------------


def test_supports_coordinates_defaults_false_and_capabilities_stay_frozen() -> None:
    defaults = AdapterCapabilities()
    assert defaults.supports_coordinates is False
    assert ScriptedAdapter.capabilities.supports_coordinates is False
    assert NullAdapter.capabilities.supports_coordinates is False
    assert AdapterSkeleton.capabilities.supports_coordinates is False
    assert CoordinateReferenceAdapter.capabilities.supports_coordinates is True

    # Existing capability fields/defaults are unchanged by the additive field.
    assert defaults.supports_partial_observation is True
    assert defaults.supports_external_events is True
    assert defaults.supports_world_snapshot is True
    assert defaults.supports_rollback is False
    assert defaults.supports_async_apply is False
    assert defaults.deterministic_ordering is True
    assert defaults.max_agents is None
    assert defaults.protocol_version == "1.0"

    with pytest.raises(FrozenInstanceError):
        defaults.supports_coordinates = True  # type: ignore[misc]


@pytest.mark.parametrize(
    "adapter",
    [NullAdapter, ScriptedAdapter, AdapterSkeleton, CoordinateReferenceAdapter],
)
async def test_conformance_passes_default_and_coordinate_adapters(adapter: type[Any]) -> None:
    report = await run_adapter_conformance(adapter)
    assert report.passed is True, report.failures
    assert report.ok is True
    assert "coordinates" in report.checks
    report.raise_for_status()


async def test_conformance_rejects_coordinate_capability_without_contract() -> None:
    class _MissingContract(AdapterSkeleton):
        capabilities = AdapterCapabilities(
            supports_world_snapshot=True,
            supports_external_events=True,
            supports_coordinates=True,
        )

    report = await run_adapter_conformance(_MissingContract, name="missing-contract")
    assert report.passed is False
    failures = {failure.check: failure.message for failure in report.failures}
    assert "coordinates" in failures
    assert "location_coordinates" in failures["coordinates"]
    assert "location_key_for_position" in failures["coordinates"]


async def test_conformance_rejects_coordinate_adapter_with_invalid_mapping() -> None:
    class _BadCoordinates(AdapterSkeleton):
        capabilities = AdapterCapabilities(
            supports_world_snapshot=True,
            supports_external_events=True,
            supports_coordinates=True,
        )

        async def _get_snapshot(self) -> Any:
            from socius_engine.simulation import WorldSnapshot

            return WorldSnapshot(
                tick=self._tick,
                agents={},
                locations={"brama": {"key": "brama"}},
                edges=(),
            )

        def location_coordinates(self, location_key: str) -> tuple[float, float, float]:
            del location_key
            return (1.0, float("nan"), 3.0)

        def location_key_for_position(self, position: Any) -> str | None:
            del position
            return "brama"

    report = await run_adapter_conformance(_BadCoordinates, name="bad-coordinates")
    failures = {failure.check for failure in report.failures}
    assert report.passed is False
    assert "coordinates" in failures


# -- A2: reference adapter, private state, unknown payload keys ----------------


async def test_reference_adapter_maps_locations_bidirectionally_and_privately() -> None:
    adapter = CoordinateReferenceAdapter()
    await adapter.initialize_world({}, seed=42)

    for key, point in DEMO_COORDINATES.items():
        assert adapter.location_coordinates(key) == point
        assert adapter.location_coordinates(f"l:{key}") == point
        assert adapter.location_key_for_position(point) == key
    assert adapter.location_coordinates("nowhere") is None
    assert adapter.location_key_for_position((100.0, 200.0, 300.0)) is None
    assert adapter.location_key_for_position((1.0, 2.0)) is None  # type: ignore[arg-type]
    assert adapter.location_key_for_position(("a", 2.0, 3.0)) is None  # type: ignore[arg-type]

    # Initial positions come from the initial locations, adapter-private.
    assert adapter.agent_position("kael") == DEMO_COORDINATES["karczma"]
    assert adapter.agent_position("marta") == DEMO_COORDINATES["rynek"]
    assert adapter.agent_position("nobody") is None

    snapshot = await adapter.get_world_snapshot()
    blob = json.dumps(asdict(snapshot), sort_keys=True)
    assert "position" not in blob and "coordinates" not in blob
    assert all("position" not in props for props in snapshot.locations.values())


async def test_reference_adapter_move_handles_target_position_and_ignores_unknown_keys() -> None:
    adapter = CoordinateReferenceAdapter(
        coordinates={"brama": (1.0, 2.0, 3.0), "kuznia": (4.0, 5.0, 6.0)}
    )
    await adapter.initialize_world(_fixture_payload(), seed=42)
    assert adapter.agent_position("aga") == (1.0, 2.0, 3.0)

    ids = await adapter.apply_actions(
        0,
        [
            WorldCommand(
                tick=0,
                agent_id="aga",
                action_type="MOVE",
                target_id="l:kuznia",
                payload={"target_position": (7.5, 8.5, 9.5), "unknown_key": {"ignored": True}},
                correlation_id="c0",
            ),
            WorldCommand(
                tick=0,
                agent_id="bolek",
                action_type="MOVE",
                target_id="brama",
                payload={"some_future_key": [1, 2, 3]},
                correlation_id="c1",
            ),
        ],
    )
    assert ids == ["c0", "c1"]
    snapshot = await adapter.get_world_snapshot()
    assert snapshot.agents["aga"]["location"] == "kuznia"
    assert snapshot.agents["bolek"]["location"] == "brama"
    assert adapter.agent_position("aga") == (7.5, 8.5, 9.5)
    assert adapter.agent_position("bolek") == (1.0, 2.0, 3.0)
    # The supplied point stayed adapter-private and never entered the snapshot.
    assert "7.5" not in json.dumps(asdict(snapshot), sort_keys=True)

    # Malformed target_position is ignored (falls back to the mapped location point) and the
    # MOVE still happens by Location.key; unknown payload keys never abort the command.
    await adapter.apply_actions(
        1,
        [
            WorldCommand(
                tick=1,
                agent_id="aga",
                action_type="MOVE",
                target_id="l:brama",
                payload={"target_position": [float("nan"), 0.0, 0.0], "extra": "ok"},
                correlation_id="c2",
            )
        ],
    )
    assert (await adapter.get_world_snapshot()).agents["aga"]["location"] == "brama"
    assert adapter.agent_position("aga") == (1.0, 2.0, 3.0)

    # Unknown MOVE target leaves location and position unchanged (ScriptedAdapter semantics).
    await adapter.apply_actions(
        2,
        [WorldCommand(tick=2, agent_id="aga", action_type="MOVE", target_id="l:nowhere")],
    )
    assert (await adapter.get_world_snapshot()).agents["aga"]["location"] == "brama"
    assert adapter.agent_position("aga") == (1.0, 2.0, 3.0)


async def test_reference_adapter_missing_coordinates_never_block_move_by_key() -> None:
    adapter = CoordinateReferenceAdapter()  # demo map only; fixture keys brama/kuznia unmapped
    await adapter.initialize_world(_fixture_payload(), seed=42)
    assert adapter.location_coordinates("brama") is None
    assert adapter.agent_position("aga") is None

    await adapter.apply_actions(
        0,
        [
            WorldCommand(
                tick=0,
                agent_id="aga",
                action_type="MOVE",
                target_id="l:kuznia",
                payload={"target_position": (1.0, 2.0, 3.0)},
            )
        ],
    )
    snapshot = await adapter.get_world_snapshot()
    assert snapshot.agents["aga"]["location"] == "kuznia"
    assert adapter.agent_position("aga") == (1.0, 2.0, 3.0)


def test_reference_adapter_rejects_malformed_constructor_coordinates() -> None:
    for bad in (
        {"brama": (1.0, 2.0)},
        {"brama": (1.0, 2.0, 3.0, 4.0)},
        {"brama": (1.0, float("inf"), 3.0)},
        {"brama": (True, 2.0, 3.0)},
        {"brama": "123"},
    ):
        with pytest.raises(ValueError):
            CoordinateReferenceAdapter(coordinates=bad)  # type: ignore[arg-type]


# -- A2/A3: core purity, schema and graph refusal ------------------------------


def test_world_fixture_stays_extra_forbid_and_has_no_coordinate_fields() -> None:
    raw = json.loads(WORLD.read_text(encoding="utf-8"))
    WorldFixture.model_validate(raw)  # baseline valid

    with_position = copy.deepcopy(raw)
    with_position["locations"][0]["position"] = [1.0, 2.0, 3.0]
    with pytest.raises(ValidationError):
        WorldFixture.model_validate(with_position)

    with_coords = copy.deepcopy(raw)
    with_coords["locations"][0]["coordinates"] = [1.0, 2.0, 3.0]
    with pytest.raises(ValidationError):
        WorldFixture.model_validate(with_coords)

    with_agent_position = copy.deepcopy(raw)
    with_agent_position["agents"][0]["position"] = [1.0, 2.0, 3.0]
    with pytest.raises(ValidationError):
        WorldFixture.model_validate(with_agent_position)

    with pytest.raises(ValidationError):
        LocationSeed.model_validate({"key": "brama", "coordinates": [1.0, 2.0, 3.0]})


def test_move_to_and_agent_decision_schemas_have_no_geometry_fields() -> None:
    assert set(MoveTo.model_fields) == {"rationale", "type", "target_location_id"}
    schema_text = json.dumps(AgentDecision.model_json_schema(mode="validation"), sort_keys=True)
    for token in ("target_position", "coordinates", '"position"', '"geometry"'):
        assert token not in schema_text
    assert "target_position" not in schema_text


def test_unreachable_move_to_is_still_refused_when_coordinates_exist() -> None:
    adapter = CoordinateReferenceAdapter()
    # The adapter maps both demo locations, but the graph snapshot has no CONNECTS route.
    assert adapter.location_coordinates("karczma") is not None
    assert adapter.location_coordinates("rynek") is not None
    ctx = GraphContext(
        root_key="kael",
        tick=1,
        depth=2,
        graph_version=1,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"name": "Kael"}),
            GraphNode(key="karczma", label="Location", props={"name": "Karczma"}),
            GraphNode(key="rynek", label="Location", props={"name": "Rynek"}),
        ),
        edges=(GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),),
    )
    result = SemanticValidator().validate(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę")),
        ctx,
        agent_id="kael",
    )
    assert result.ok is False
    assert result.report is not None
    assert result.report.code is ErrorCode.E_LOCATION_UNREACHABLE

    connected_ctx = ctx.model_copy(
        update={
            "edges": (
                *ctx.edges,
                GraphEdge(
                    type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}
                ),
            )
        }
    )
    ok = SemanticValidator().validate(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę")),
        connected_ctx,
        agent_id="kael",
    )
    assert ok.ok is True
