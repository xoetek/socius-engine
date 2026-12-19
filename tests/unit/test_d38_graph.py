"""D38 graph/domain contract tests (no Neo4j required)."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.domain import (
    ErrorCode,
    RelationshipDelta,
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


def _turn(actions: tuple[ValidatedAction, ...] = (), *, agent_key: str = "kael") -> ValidatedTurn:
    return ValidatedTurn(
        turn_id="d38-turn",
        session_id="s",
        tick=1,
        agent_key=agent_key,
        graph_version=0,
        actions=actions,
    )


def _writer() -> Writer:
    return Writer.__new__(Writer)


def _change_relation_params(params: dict[str, Any], *, agent_key: str = "kael") -> dict:
    action = ValidatedAction(kind="change_relation", params=params)
    turn = _turn((action,), agent_key=agent_key)
    return _writer()._params(turn, action, 0)


# --------------------------------------------------------------------------- template / maps


def test_t8_template_persists_reason_and_keeps_commutable_semantics():
    text = write_query("T8_change_relation")
    assert "MERGE (a)-[r:KNOWS]->(b)" in text
    assert "last_reason" in text and "$reason" in text
    assert "last_interaction_tick" in text
    assert "r.version = coalesce(r.version, 0) + 1" in text
    # Clamp semantics: trust [-1, 1], affinity [0, 1].
    assert "1.0 THEN 1.0" in text and "-1.0 THEN -1.0" in text
    assert "1.0 THEN 1.0 WHEN cur_aff + ad < 0.0 THEN 0.0" in text
    # No independent expected_version guard and no Event write (ignore comments).
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))
    assert "expected_version" not in code
    assert "Event" not in code


def test_template_map_routes_change_relation_to_t8_without_version_guard():
    assert TEMPLATE_BY_KIND["change_relation"] == "T8_change_relation"
    assert "change_relation" not in _VERSION_GUARDED
    assert "change_relation" not in _GUARD_BY_KIND


# --------------------------------------------------------------------------- writer guards


@pytest.mark.parametrize("missing", ["trust_delta", "affinity_delta"])
def test_missing_delta_raises_typed_missing_field(missing: str):
    params: dict[str, Any] = {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.2}
    del params[missing]
    with pytest.raises(TurnRejected) as exc:
        _change_relation_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("missing", ["trust_delta", "affinity_delta"])
def test_none_delta_raises_typed_missing_field(missing: str):
    params: dict[str, Any] = {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.2}
    params[missing] = None
    with pytest.raises(TurnRejected) as exc:
        _change_relation_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize(
    "bad",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        1.5,
        -1.5,
        "0.1",
        True,
        [0.1],
    ],
)
@pytest.mark.parametrize("field", ["trust_delta", "affinity_delta"])
def test_invalid_delta_raises_typed_schema_type(field: str, bad: Any):
    params: dict[str, Any] = {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.2}
    params[field] = bad
    with pytest.raises(TurnRejected) as exc:
        _change_relation_params(params)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_target_key_missing_and_invalid():
    base: dict[str, Any] = {"trust_delta": 0.1, "affinity_delta": 0.2}
    with pytest.raises(TurnRejected) as exc:
        _change_relation_params(dict(base))
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD

    with pytest.raises(TurnRejected) as exc:
        _change_relation_params({**base, "target_key": None})
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD

    for bad in ("", 123, ["barris"]):
        with pytest.raises(TurnRejected) as exc:
            _change_relation_params({**base, "target_key": bad})
        assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_self_loop_is_refused_before_write_c03():
    with pytest.raises(TurnRejected) as exc:
        _change_relation_params(
            {"target_key": "kael", "trust_delta": 0.1, "affinity_delta": 0.1}, agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SELF_TARGET


@pytest.mark.parametrize("bad_reason", [123, "x" * 401, ["why"]])
def test_invalid_reason_raises_typed_schema_type(bad_reason: Any):
    with pytest.raises(TurnRejected) as exc:
        _change_relation_params(
            {
                "target_key": "barris",
                "trust_delta": 0.1,
                "affinity_delta": 0.2,
                "reason": bad_reason,
            }
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_valid_change_relation_params_are_normalised():
    params = _change_relation_params(
        {
            "target_key": "barris",
            "trust_delta": 1,
            "affinity_delta": -0.25,
            "reason": "shared a meal",
        }
    )
    assert params["target_key"] == "barris"
    assert isinstance(params["trust_delta"], float) and params["trust_delta"] == 1.0
    assert isinstance(params["affinity_delta"], float) and params["affinity_delta"] == -0.25
    assert isinstance(params["reason"], str) and params["reason"] == "shared a meal"
    # No expected_version guard for change_relation (deltas commute).
    assert "expected_version" not in params


def test_reason_absent_binds_none():
    params = _change_relation_params(
        {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.0}
    )
    assert params["reason"] is None


async def test_apply_rejects_before_touching_transaction():
    action = ValidatedAction(
        kind="change_relation",
        params={"target_key": "barris", "trust_delta": float("nan"), "affinity_delta": 0.0},
    )
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


async def test_apply_rejects_self_loop_before_touching_transaction():
    action = ValidatedAction(
        kind="change_relation",
        params={"target_key": "kael", "trust_delta": 0.1, "affinity_delta": 0.0},
    )
    turn = _turn((action,), agent_key="kael")
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SELF_TARGET


# --------------------------------------------------------------------------- domain model


def test_relationship_delta_accepts_affinity_delta_and_existing_fields():
    full = RelationshipDelta(
        source_id="kael",
        target_id="barris",
        type="KNOWS",
        trust_delta=0.3,
        affinity_delta=-0.2,
        reason="argument",
    )
    assert full.affinity_delta == -0.2
    assert full.trust_delta == 0.3

    compat = RelationshipDelta(
        source_id="kael",
        target_id="barris",
        type="KNOWS",
        trust_delta=0.1,
        reason="compliment",
    )
    assert compat.affinity_delta == 0.0

    with pytest.raises(ValueError):
        RelationshipDelta(
            source_id="kael",
            target_id="barris",
            type="KNOWS",
            trust_delta=0.1,
            affinity_delta=1.5,
            reason="too much",
        )
