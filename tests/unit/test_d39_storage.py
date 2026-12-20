"""D39 graph/domain storage contract tests (no Neo4j required)."""

from __future__ import annotations

from typing import Any, get_args

import pytest

from socius_engine.domain import (
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WriteActionKind,
)
from socius_engine.graph.queries import write_query
from socius_engine.graph.writer import (
    _GUARD_BY_KIND,
    _LEASE_GUARDED,
    _VERSION_GUARDED,
    TEMPLATE_BY_KIND,
    Writer,
)


class _ForbiddenTx:
    """A transaction that fails the test if the writer touches it before validating."""

    async def run(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("tx must not be used when params are invalid")


def _turn(
    actions: tuple[ValidatedAction, ...] = (),
    *,
    agent_key: str = "kael",
    expected_versions: dict[str, int] | None = None,
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id="d39-turn",
        session_id="s",
        tick=1,
        agent_key=agent_key,
        graph_version=0,
        expected_versions=expected_versions or {},
        actions=actions,
    )


def _writer() -> Writer:
    return Writer.__new__(Writer)


def _character_tick_params(params: dict[str, Any]) -> dict[str, Any]:
    action = ValidatedAction(kind="character_tick", params=params)
    turn = _turn((action,))
    return _writer()._params(turn, action, 0)


# --------------------------------------------------------------------------- template / maps


def test_t14_template_contract():
    text = write_query("T14_character_tick")
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))
    assert "MATCH (a:Entity:Agent {key: $agent_key})" in code
    assert "SET a.version = a.version + 1" in code
    assert "WITH a" in code
    assert "WHERE a.version = $expected_version + 1" in code
    assert "SET a.mood = $mood" in code
    assert "a.energy = $energy" in code
    assert "a.mood_delta = $mood_delta" in code
    assert "a.updated_tick = $tick" in code
    assert "RETURN a.version AS version" in code


def test_t14_template_writes_no_event_fact_or_traits():
    text = write_query("T14_character_tick")
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))
    for forbidden in ("MERGE", "CREATE", "Event", "Fact", "traits"):
        assert forbidden not in code
    assert "PARTICIPATED_IN" not in code and "PRODUCED" not in code


def test_template_and_guard_maps_route_character_tick_to_t14():
    assert TEMPLATE_BY_KIND["character_tick"] == "T14_character_tick"
    assert "character_tick" in _VERSION_GUARDED
    assert _GUARD_BY_KIND["character_tick"] == ("Agent", "agent")
    # Deliberately no per-turn lease / L4 think-clock mutation: character writes run every tick.
    assert "character_tick" not in _LEASE_GUARDED


def test_write_action_kind_includes_character_tick():
    assert "character_tick" in get_args(WriteActionKind)


# --------------------------------------------------------------------------- params


def test_valid_params_are_normalised_and_version_wired():
    action = ValidatedAction(
        kind="character_tick",
        params={
            "mood": 0,
            "energy": 1,
            "mood_delta": 0.15,
            "social": 0.5,
            "purpose": 0.5,
        },
    )
    turn = _turn((action,), agent_key="kael", expected_versions={"Agent:kael": 3})
    params = _writer()._params(turn, action, 0)
    assert isinstance(params["mood"], float) and params["mood"] == 0.0
    assert isinstance(params["energy"], float) and params["energy"] == 1.0
    assert isinstance(params["mood_delta"], float) and params["mood_delta"] == 0.15
    assert isinstance(params["social"], float) and params["social"] == 0.5
    assert isinstance(params["purpose"], float) and params["purpose"] == 0.5
    assert params["expected_version"] == 3
    assert params["agent_key"] == "kael"
    assert params["tick"] == 1


@pytest.mark.parametrize("missing", ["mood", "energy", "mood_delta"])
def test_missing_param_raises_typed_missing_field(missing: str):
    params: dict[str, Any] = {
        "mood": 0.0,
        "energy": 0.5,
        "mood_delta": 0.15,
        "social": 0.5,
        "purpose": 0.5,
    }
    del params[missing]
    with pytest.raises(TurnRejected) as exc:
        Writer._character_tick_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("missing", ["mood", "energy", "mood_delta"])
def test_none_param_raises_typed_missing_field(missing: str):
    params: dict[str, Any] = {
        "mood": 0.0,
        "energy": 0.5,
        "mood_delta": 0.15,
        "social": 0.5,
        "purpose": 0.5,
    }
    params[missing] = None
    with pytest.raises(TurnRejected) as exc:
        Writer._character_tick_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


_OUT_OF_RANGE = {
    "mood": [1.5, -1.5],
    "energy": [1.5, -0.01],
    "mood_delta": [2.5, -2.5],
}


@pytest.mark.parametrize(
    "bad",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        "0.1",
        True,
        [0.1],
    ],
)
@pytest.mark.parametrize("field", ["mood", "energy", "mood_delta"])
def test_invalid_param_raises_typed_schema_type(field: str, bad: Any):
    params: dict[str, Any] = {
        "mood": 0.0,
        "energy": 0.5,
        "mood_delta": 0.15,
        "social": 0.5,
        "purpose": 0.5,
    }
    params[field] = bad
    with pytest.raises(TurnRejected) as exc:
        Writer._character_tick_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("field", ["mood", "energy", "mood_delta"])
def test_out_of_range_param_raises_typed_schema_type(field: str):
    for bad in _OUT_OF_RANGE[field]:
        params: dict[str, Any] = {
            "mood": 0.0,
            "energy": 0.5,
            "mood_delta": 0.15,
            "social": 0.5,
            "purpose": 0.5,
        }
        params[field] = bad
        with pytest.raises(TurnRejected) as exc:
            _character_tick_params(params)
        assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_valid_params_through_params_hook():
    params = _character_tick_params(
        {"mood": -1, "energy": 0, "mood_delta": -0.15, "social": 0.5, "purpose": 0.5}
    )
    assert params["mood"] == -1.0
    assert params["energy"] == 0.0
    assert params["mood_delta"] == -0.15
    assert params["expected_version"] == 0


async def test_apply_rejects_before_touching_transaction():
    action = ValidatedAction(
        kind="character_tick",
        params={
            "mood": float("nan"),
            "energy": 0.5,
            "mood_delta": 0.0,
            "social": 0.5,
            "purpose": 0.5,
        },
    )
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


async def test_apply_rejects_missing_param_before_touching_transaction():
    action = ValidatedAction(
        kind="character_tick",
        params={"mood": 0.0, "energy": 0.5, "social": 0.5, "purpose": 0.5},
    )
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD
