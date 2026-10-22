"""ActionExecutor: deterministic command ids, environment command mapping."""

from __future__ import annotations

from uuid import uuid4

from socius_engine.domain import AgentDecision, MoveTo, SpeakTo, WaitAction
from socius_engine.orchestrator import ActionExecutor, strip_handle, to_validated_actions


def _decision(action):
    return AgentDecision(
        decision_id=uuid4(),
        session_id="s",
        tick_id=0,
        agent_id="kael",
        context_id=uuid4(),
        action=action,
        rationale="r",
    )


def test_command_id_deterministic():
    d = _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="r"))
    executor = ActionExecutor()
    c1 = executor.to_command(d, commit_tx_id="tx1", graph_version=1)
    c2 = executor.to_command(d, commit_tx_id="tx1", graph_version=1)
    assert c1.command_id == c2.command_id
    assert c1.idempotency_key == c2.idempotency_key


def test_world_command_mapping():
    executor = ActionExecutor()
    d = _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="r"))
    command = executor.to_command(d, commit_tx_id="tx1", graph_version=1)
    wc = executor.to_world_command(command)
    assert wc.action_type == "MOVE"
    assert wc.target_id == "l:rynek"
    assert wc.idempotency_key == command.idempotency_key


def test_speak_world_command_carries_dialogue():
    executor = ActionExecutor()
    d = _decision(
        SpeakTo(type="SPEAK_TO", target_agent_id="a:barris", dialogue="Oddaj dług", rationale="r")
    )
    command = executor.to_command(d, commit_tx_id="tx1", graph_version=1)
    wc = executor.to_world_command(command)
    assert wc.action_type == "SPEAK"
    assert wc.payload["dialogue"] == "Oddaj dług"


def test_strip_handle():
    assert strip_handle("a:kael") == "kael"
    assert strip_handle("l:rynek") == "rynek"
    assert strip_handle("i_noz") == "i_noz"


def test_to_validated_actions_move():
    d = _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="r"))
    actions = to_validated_actions(d)
    assert actions[0].kind == "move"
    assert actions[0].params["to_key"] == "rynek"


def test_to_validated_actions_wait():
    d = _decision(WaitAction(type="WAIT", duration_ticks=1, rationale="r"))
    assert to_validated_actions(d)[0].kind == "idle"
