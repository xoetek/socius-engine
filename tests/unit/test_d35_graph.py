"""D35 graph/domain contract tests (no Neo4j required)."""

from __future__ import annotations

import re
from typing import get_args

import pytest

from socius_engine.domain import (
    INVARIANTS,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WriteActionKind,
)
from socius_engine.graph.queries import write_query
from socius_engine.graph.writer import TEMPLATE_BY_KIND, Writer


def _invariant(code: str):
    return next(inv for inv in INVARIANTS if inv.code == code)


def test_writer_template_map_reflects_d35():
    assert TEMPLATE_BY_KIND["knows_about"] == "T13_knows_about"
    assert "assert_fact" not in TEMPLATE_BY_KIND


def test_write_action_kind_includes_knows_about_and_assert_fact():
    kinds = get_args(WriteActionKind)
    assert "knows_about" in kinds
    assert "assert_fact" in kinds


def test_t13_is_belief_only():
    text = write_query("T13_knows_about")
    assert "KNOWS_ABOUT" in text
    assert ":Fact" not in text
    assert ":Event" not in text
    assert not re.search(r"\b(?:CREATE|MERGE)\b[^\n]*(?::Fact|:Event)\b", text)
    assert "learned_tick" in text and "MERGE (a)-[r:KNOWS_ABOUT]->(t)" in text


def test_t2_records_witnesses_and_location():
    text = write_query("T2_speak")
    assert "PARTICIPATED_IN {role: 'witness'}" in text
    assert "OCCURRED_AT" in text
    assert "valid_from_tick" in text and "valid_to_tick" in text
    assert "LOCATED_IN" in text
    assert "collect(DISTINCT w)" in text


def test_invariants_reconciled_with_tree():
    inv2 = _invariant("INV-02")
    assert "assert_fact always creates" not in inv2.enforcement
    assert "world_init" in inv2.enforcement
    assert "E_UNSUPPORTED_KIND" in inv2.enforcement

    inv15 = _invariant("INV-15")
    combined = f"{inv15.description} {inv15.enforcement}"
    assert "T3/T10" not in combined
    assert "CONFLICTS_WITH" not in combined
    assert "DOUBTS" not in combined
    assert "C14" in inv15.enforcement
    assert "claim Facts" in inv15.enforcement
    assert "D35 removed assert_fact" in inv15.enforcement
    assert "Contradiction" in inv15.enforcement


async def test_validated_action_knows_about_and_refused_assert_fact():
    knows = ValidatedAction(
        kind="knows_about",
        params={
            "target_key": "f_seed_debt",
            "confidence": 0.7,
            "stance": "believe",
            "source": "llm",
        },
    )
    assert knows.kind == "knows_about"

    refused = ValidatedAction(kind="assert_fact", params={})
    assert refused.kind == "assert_fact"
    turn = ValidatedTurn(turn_id="t", session_id="s", tick=1, agent_key="kael", graph_version=0)
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(Writer.__new__(Writer), None, turn, refused, 0)
    assert exc.value.code is ErrorCode.E_UNSUPPORTED_KIND
