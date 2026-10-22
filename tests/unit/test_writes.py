"""Validated write contracts."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from socius_engine.domain import ValidatedAction, ValidatedTurn


def test_validated_turn_roundtrip():
    turn = ValidatedTurn(
        turn_id="run:7:tick:42:kael",
        session_id="s",
        tick=42,
        agent_key="kael",
        graph_version=17,
        expected_versions={"Agent:kael": 3},
        actions=(ValidatedAction(kind="move", params={"to_key": "rynek", "summary": "idzie"}),),
    )
    assert turn.expected_version("Agent", "kael") == 3
    assert turn.expected_version("Task", "t_x") == 0


def test_invalid_kind_rejected():
    with pytest.raises(ValidationError):
        ValidatedAction(kind="run_query", params={})


def test_negative_tick_rejected():
    with pytest.raises(ValidationError):
        ValidatedTurn(turn_id="t", session_id="s", tick=-1, agent_key="a", graph_version=0)
