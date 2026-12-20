"""D45 graph/domain storage contract tests (N2, no Neo4j required)."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.domain import (
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
)
from socius_engine.graph.queries import write_query
from socius_engine.graph.writer import (
    _GUARD_BY_KIND,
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
        turn_id="d45-turn",
        session_id="s",
        tick=1,
        agent_key=agent_key,
        graph_version=0,
        expected_versions=expected_versions or {},
        actions=actions,
    )


def _writer() -> Writer:
    return Writer.__new__(Writer)


def _valid_params() -> dict[str, Any]:
    return {
        "mood": 0.0,
        "energy": 0.5,
        "mood_delta": 0.15,
        "social": 0.5,
        "purpose": 0.5,
    }


def _character_tick_params(params: dict[str, Any]) -> dict[str, Any]:
    action = ValidatedAction(kind="character_tick", params=params)
    turn = _turn((action,))
    return _writer()._params(turn, action, 0)


# --------------------------------------------------------------------------- template contract


def test_t14_template_writes_social_and_purpose_with_coalesce_default():
    text = write_query("T14_character_tick")
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))
    assert "a.social = coalesce($social, 0.5)" in code
    assert "a.purpose = coalesce($purpose, 0.5)" in code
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


def test_t14_stays_the_only_character_template_and_guard_route():
    assert TEMPLATE_BY_KIND["character_tick"] == "T14_character_tick"
    assert [k for k, v in TEMPLATE_BY_KIND.items() if v == "T14_character_tick"] == [
        "character_tick"
    ]
    assert "character_tick" in _VERSION_GUARDED
    assert _GUARD_BY_KIND["character_tick"] == ("Agent", "agent")


# --------------------------------------------------------------------------- params validation


def test_valid_params_are_normalised_and_version_wired():
    action = ValidatedAction(
        kind="character_tick",
        params={
            "mood": 0,
            "energy": 1,
            "mood_delta": 0.15,
            "social": 0,
            "purpose": 1,
        },
    )
    turn = _turn((action,), agent_key="kael", expected_versions={"Agent:kael": 3})
    params = _writer()._params(turn, action, 0)
    for key in ("mood", "energy", "mood_delta", "social", "purpose"):
        assert isinstance(params[key], float)
    assert params["mood"] == 0.0
    assert params["energy"] == 1.0
    assert params["mood_delta"] == 0.15
    assert params["social"] == 0.0
    assert params["purpose"] == 1.0
    assert params["expected_version"] == 3
    assert params["agent_key"] == "kael"
    assert params["tick"] == 1


@pytest.mark.parametrize("missing", ["social", "purpose"])
def test_missing_need_param_raises_typed_missing_field(missing: str):
    params = _valid_params()
    del params[missing]
    with pytest.raises(TurnRejected) as exc:
        Writer._character_tick_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("missing", ["social", "purpose"])
def test_none_need_param_raises_typed_missing_field(missing: str):
    params = _valid_params()
    params[missing] = None
    with pytest.raises(TurnRejected) as exc:
        Writer._character_tick_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize(
    "bad",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        "0.1",
        True,
        False,
        [0.1],
    ],
)
@pytest.mark.parametrize("field", ["social", "purpose"])
def test_invalid_need_param_raises_typed_schema_type(field: str, bad: Any):
    params = _valid_params()
    params[field] = bad
    with pytest.raises(TurnRejected) as exc:
        Writer._character_tick_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("field", ["social", "purpose"])
@pytest.mark.parametrize("bad", [-0.01, 1.01, -1.0, 2.0])
def test_out_of_range_need_param_raises_typed_schema_type(field: str, bad: float):
    params = _valid_params()
    params[field] = bad
    with pytest.raises(TurnRejected) as exc:
        Writer._character_tick_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


async def test_apply_rejects_missing_need_before_touching_transaction():
    params = _valid_params()
    del params["social"]
    action = ValidatedAction(kind="character_tick", params=params)
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


async def test_apply_rejects_bad_need_before_touching_transaction():
    params = _valid_params()
    params["purpose"] = float("nan")
    action = ValidatedAction(kind="character_tick", params=params)
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


async def test_apply_rejects_out_of_range_need_before_touching_transaction():
    params = _valid_params()
    params["social"] = 1.5
    action = ValidatedAction(kind="character_tick", params=params)
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE
