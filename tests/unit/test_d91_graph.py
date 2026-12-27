"""D91 graph contracts (unit, no Neo4j): temporal stay history, relation_note, trust, signals."""

from __future__ import annotations

from typing import Any

import pytest

from socius_engine.domain import ErrorCode, TurnRejected, ValidatedAction, ValidatedTurn
from socius_engine.domain import trust as trust_module
from socius_engine.domain.trust import (
    ACQUAINTANCE_DELTAS,
    AFFINITY_MAX,
    AFFINITY_MIN,
    TRUST_DEAL_FLOOR,
    TRUST_MAX,
    TRUST_MIN,
    TRUST_SOCIAL_WEIGHT,
    acquaintance_delta,
    acquaintance_reason,
)
from socius_engine.graph.queries import read_query, write_query
from socius_engine.graph.writer import (
    _GUARD_BY_KIND,
    _LEASE_GUARDED,
    _VERSION_GUARDED,
    TEMPLATE_BY_KIND,
    Writer,
)


def _code(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))


def _turn(actions: tuple[ValidatedAction, ...] = (), *, agent_key: str = "kael") -> ValidatedTurn:
    return ValidatedTurn(
        turn_id="d91-turn",
        session_id="d91",
        tick=1,
        agent_key=agent_key,
        graph_version=0,
        actions=actions,
    )


def _writer() -> Writer:
    return Writer.__new__(Writer)


def _relation_note_params(raw: dict[str, Any], *, agent_key: str = "kael") -> dict[str, Any]:
    action = ValidatedAction(kind="relation_note", params=raw)
    turn = _turn((action,), agent_key=agent_key)
    return _writer()._relation_note_params(turn, raw)


def _relation_note_full_params(raw: dict[str, Any], *, agent_key: str = "kael") -> dict[str, Any]:
    action = ValidatedAction(kind="relation_note", params=raw)
    turn = _turn((action,), agent_key=agent_key)
    return _writer()._params(turn, action, 0)


# -- D91-D4: temporal LOCATED_IN history on arrival --------------------------


def test_t19_arrive_creates_fresh_stay_edge_and_keeps_cas_event_close():
    text = write_query("T19_arrive")
    code = _code(text)
    assert "MERGE (a)-[r:LOCATED_IN]->(dest)" not in code
    assert "CREATE (a)-[r:LOCATED_IN]->(dest)" in code
    assert "r.valid_from_tick = $tick" in code
    assert "r.since_tick = $tick" in code
    assert "r.version = 1" in code
    assert "r.valid_to_tick = NULL" in code
    assert "r.source = 'system'" in code and "r.confidence = 1.0" in code
    # Existing open stays are still closed before the fresh edge is created.
    assert "SET o.valid_to_tick = $tick" in code
    assert "WHERE a.version = $expected_version + 1" in code
    assert "MERGE (e:Entity:Event {key: $arrive_event_key})" in code
    assert "RETURN a.version AS version" in code


def test_t19_arrive_does_not_reopen_a_closed_stay():
    code = _code(write_query("T19_arrive"))
    # A return trip must never MERGE-match and reopen the earlier closed LOCATED_IN edge.
    assert "MERGE (a)-[r:LOCATED_IN]" not in code
    assert "ON MATCH" not in code
    create_at = code.index("CREATE (a)-[r:LOCATED_IN]->(dest)")
    reopen_at = code.index("r.valid_to_tick = NULL")
    assert create_at < reopen_at


# -- D91-D5.2: T24 relation_note template and writer wiring ------------------


def test_t24_relation_note_template_semantics_and_no_event_or_version_guard():
    assert TEMPLATE_BY_KIND["relation_note"] == "T24_relation_note"
    assert "relation_note" not in _VERSION_GUARDED
    assert "relation_note" not in _LEASE_GUARDED
    assert "relation_note" not in _GUARD_BY_KIND
    text = write_query("T24_relation_note")
    assert "MATCH (a:Entity:Agent {key: $agent_key})" in text
    assert "MATCH (b:Entity:Agent {key: $target_key})" in text
    assert "MERGE (a)-[r:KNOWS]->(b)" in text
    assert "ON CREATE" in text
    assert "r.trust = 0.0" in text and "r.affinity = 0.5" in text
    assert "r.since_tick = $tick" in text and "r.valid_from_tick = $tick" in text
    assert "1.0 THEN 1.0" in text and "-1.0 THEN -1.0" in text
    assert "1.0 THEN 1.0 WHEN cur_aff + ad < 0.0 THEN 0.0" in text
    assert "r.version = coalesce(r.version, 0) + 1" in text
    assert "last_interaction_tick" in text
    assert "last_reason" in text and "$reason" in text
    code = _code(text)
    assert "Event" not in code
    assert "expected_version" not in code


def test_relation_note_params_normalise_and_bind_no_expected_version():
    raw = {
        "target_key": "barris",
        "trust_delta": 1,
        "affinity_delta": -0.25,
        "reason": "speak:warm",
    }
    params = _relation_note_full_params(raw)
    assert params["target_key"] == "barris"
    assert isinstance(params["trust_delta"], float) and params["trust_delta"] == 1.0
    assert isinstance(params["affinity_delta"], float) and params["affinity_delta"] == -0.25
    assert params["reason"] == "speak:warm"
    assert "expected_version" not in params
    action = ValidatedAction(kind="relation_note", params=raw)
    assert _writer()._bump_keys(_turn((action,)), action) == []


def test_relation_note_reason_absent_binds_none():
    params = _relation_note_full_params(
        {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.0}
    )
    assert params["reason"] is None


@pytest.mark.parametrize("missing", ["trust_delta", "affinity_delta"])
def test_relation_note_missing_delta_is_missing_field(missing: str) -> None:
    raw: dict[str, Any] = {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.2}
    del raw[missing]
    with pytest.raises(TurnRejected) as exc:
        _relation_note_params(raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("missing", ["trust_delta", "affinity_delta"])
def test_relation_note_none_delta_is_missing_field(missing: str) -> None:
    raw: dict[str, Any] = {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.2}
    raw[missing] = None
    with pytest.raises(TurnRejected) as exc:
        _relation_note_params(raw)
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
def test_relation_note_invalid_delta_is_schema_type(field: str, bad: Any) -> None:
    raw: dict[str, Any] = {"target_key": "barris", "trust_delta": 0.1, "affinity_delta": 0.2}
    raw[field] = bad
    with pytest.raises(TurnRejected) as exc:
        _relation_note_params(raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_relation_note_target_key_missing_and_invalid() -> None:
    base: dict[str, Any] = {"trust_delta": 0.1, "affinity_delta": 0.2}
    with pytest.raises(TurnRejected) as exc:
        _relation_note_params(dict(base))
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD

    with pytest.raises(TurnRejected) as exc:
        _relation_note_params({**base, "target_key": None})
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD

    for bad in ("", 123, ["barris"]):
        with pytest.raises(TurnRejected) as exc:
            _relation_note_params({**base, "target_key": bad})
        assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


def test_relation_note_self_target_is_refused_c03() -> None:
    with pytest.raises(TurnRejected) as exc:
        _relation_note_params(
            {"target_key": "kael", "trust_delta": 0.1, "affinity_delta": 0.1}, agent_key="kael"
        )
    assert exc.value.code is ErrorCode.E_SELF_TARGET


@pytest.mark.parametrize("bad_reason", [123, "x" * 401, ["why"]])
def test_relation_note_invalid_reason_is_schema_type(bad_reason: Any) -> None:
    with pytest.raises(TurnRejected) as exc:
        _relation_note_params(
            {
                "target_key": "barris",
                "trust_delta": 0.1,
                "affinity_delta": 0.2,
                "reason": bad_reason,
            }
        )
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


# -- D91-D5.4: activation_signals trusted_company ----------------------------


def test_activation_signals_query_adds_active_trusted_company_and_keeps_fields():
    q = read_query("activation_signals")
    assert "trusted_company" in q
    assert "k.valid_to_tick IS NULL" in q
    assert "k.trust" in q
    assert "-[k:KNOWS]->" in q
    assert "LOCATED_IN" in q
    # Existing queries fields/clauses stay intact for tests and callers.
    assert "a.moving_to IS NOT NULL" in q
    assert "a.arrival_tick IS NOT NULL" in q
    assert "AS in_transit" in q
    assert "co_located AS co_located" in q
    assert "AS co_located" in q
    assert "AS mood_delta" in q
    assert "AS social" in q
    assert "AS purpose" in q
    assert "AS task_due_in" in q
    assert "AS last_think_tick" in q
    assert "AS next_think_tick" in q


# -- D91-D5: domain trust leaf and error code --------------------------------


def test_trust_constants_and_table_values() -> None:
    assert TRUST_DEAL_FLOOR == 0.0
    assert TRUST_SOCIAL_WEIGHT == 0.5
    assert TRUST_MIN == -1.0 and TRUST_MAX == 1.0
    assert AFFINITY_MIN == 0.0 and AFFINITY_MAX == 1.0
    assert ACQUAINTANCE_DELTAS == {
        ("SPEAK_TO", "neutral"): (0.05, 0.05),
        ("SPEAK_TO", "warm"): (0.10, 0.10),
        ("SPEAK_TO", "cold"): (-0.05, -0.05),
        ("SPEAK_TO", "hostile"): (-0.15, -0.15),
        ("SPEAK_TO", "pleading"): (0.02, 0.05),
        ("PAY_GOLD", ""): (0.10, 0.05),
    }
    for name in (
        "ACQUAINTANCE_DELTAS",
        "AFFINITY_MAX",
        "AFFINITY_MIN",
        "TRUST_DEAL_FLOOR",
        "TRUST_MAX",
        "TRUST_MIN",
        "TRUST_SOCIAL_WEIGHT",
        "acquaintance_delta",
        "acquaintance_reason",
    ):
        assert name in trust_module.__all__


@pytest.mark.parametrize(
    ("kind", "tone", "delta", "reason"),
    [
        ("SPEAK_TO", "neutral", (0.05, 0.05), "speak:neutral"),
        ("SPEAK_TO", "warm", (0.10, 0.10), "speak:warm"),
        ("SPEAK_TO", "cold", (-0.05, -0.05), "speak:cold"),
        ("SPEAK_TO", "hostile", (-0.15, -0.15), "speak:hostile"),
        ("SPEAK_TO", "pleading", (0.02, 0.05), "speak:pleading"),
        ("PAY_GOLD", "", (0.10, 0.05), "pay_gold"),
        ("PAY_GOLD", None, (0.10, 0.05), "pay_gold"),
    ],
)
def test_acquaintance_delta_and_reason_for_each_table_row(
    kind: str, tone: str | None, delta: tuple[float, float], reason: str
) -> None:
    assert acquaintance_delta(kind, tone) == delta
    assert acquaintance_reason(kind, tone) == reason


def test_acquaintance_delta_and_reason_defaults() -> None:
    assert acquaintance_delta("SPEAK_TO") == (0.05, 0.05)
    assert acquaintance_delta("SPEAK_TO", None) == (0.05, 0.05)
    assert acquaintance_delta("SPEAK_TO", "unknown-tone") == (0.05, 0.05)
    assert acquaintance_delta("PAY_GOLD") == (0.10, 0.05)
    assert acquaintance_delta("PAY_GOLD", "ignored") == (0.10, 0.05)
    assert acquaintance_reason("SPEAK_TO") == "speak:neutral"
    assert acquaintance_reason("PAY_GOLD") == "pay_gold"


def test_error_code_contains_e_distrust() -> None:
    assert ErrorCode.E_DISTRUST == "E_DISTRUST"
    assert "E_DISTRUST" in {code.value for code in ErrorCode}
