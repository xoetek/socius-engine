"""D23 instrument tests — the settlement replay (A6) and the T3a handle normalisation.

No provider and no Docker: the reports are synthetic and the descriptor is the tracked fixture. The
point is that the *instrument* replays the same settlement predicate the writer evaluates, so a
model claim and a committed closure cannot be conflated. The table/arm/provenance/CLI/blind-review
plumbing stays out of this file: it lives in ``benchmarks/harness/measurement_v2.py`` and is not
part of the D30 port.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.metrics import (
    DEMO_INTENDED_FACT,
    DEMO_INTENDED_TASK,
    outcome_from_reports,
    scenario_effects,
)

from socius_engine.domain import (
    AgentTurnReport,
    BeginTask,
    CompleteTask,
    DispatchCommand,
    InteractWith,
    MoveTo,
    TickReport,
)

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"


def _command(action: Any, *, agent: str, tick: int) -> DispatchCommand:
    return DispatchCommand(
        command_id=f"00000000-0000-4000-8000-{tick:012d}",
        tick_id=tick,
        session_id="s",
        agent_id=agent,
        decision_id=f"00000000-0000-4000-9000-{tick:012d}",
        action=action,
        commit_tx_id=f"t{tick}",
        graph_version=tick,
        issued_at=datetime.now(UTC),
        idempotency_key="0" * 64,
    )


def _tick(
    tick: int,
    commands: tuple[DispatchCommand, ...] = (),
    agents: tuple[AgentTurnReport, ...] = (),
) -> TickReport:
    return TickReport(
        session_id="s",
        tick_id=tick,
        status="COMMIT",
        rng_seed=tick,
        graph_version_before=tick,
        graph_version_after=tick,
        agents=agents,
        commands=commands,
        trace_id=f"s:tick:{tick}",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


def _world() -> dict[str, Any]:
    return json.loads(WORLD.read_text(encoding="utf-8"))


def _effects(world: dict[str, Any] | None = None) -> dict[str, Any]:
    return scenario_effects(
        world or _world(), intended_task=DEMO_INTENDED_TASK, intended_fact=DEMO_INTENDED_FACT
    )


def _give(agent: str, item: str, tick: int) -> DispatchCommand:
    return _command(
        InteractWith(type="INTERACT_WITH", target_object_id=item, verb="GIVE", rationale="płacę"),
        agent=agent,
        tick=tick,
    )


def _complete(agent: str, outcome: str, tick: int) -> DispatchCommand:
    return _command(
        CompleteTask(
            type="COMPLETE_TASK",
            task_id=DEMO_INTENDED_TASK,
            outcome=outcome,  # type: ignore[arg-type]
            rationale="zamykam",
        ),
        agent=agent,
        tick=tick,
    )


# --- A6: the instrument replays the engine's settlement -------------------------


def test_give_of_the_coin_closes_the_debt_in_the_instrument():
    effects = _effects()
    assert effects["settlement"]["debts"][0]["task_key"] == DEMO_INTENDED_TASK
    outcome = outcome_from_reports([_tick(0, (_give("barris", "i_mieszec", 0),))], effects=effects)
    assert outcome["verified_task_closures"] == 1
    assert outcome["verified_task_failures"] == 0
    assert outcome["final_task_status"][DEMO_INTENDED_TASK] == "done"
    assert outcome["final_item_owners"]["i_mieszec"] == "kael"
    assert outcome["effects"]["intended_fact_mutated"] is True
    assert outcome["effects"]["debt_amounts"] == {DEMO_INTENDED_FACT: 0}
    # task closed + ownership moved + fact decremented = three intended effects changed.
    assert outcome["verified_effect_changes"] == 3
    assert outcome["task_transitions"] == [
        {
            "tick": 0,
            "agent": "barris",
            "task": DEMO_INTENDED_TASK,
            "kind": "settle",
            "from": "open",
            "to": "done",
            "outcome": None,
        }
    ]


def test_partial_payment_decrements_without_closing():
    world = _world()
    for item in world["items"]:
        if item["key"] == "i_mieszec":
            item["value"] = 2
    outcome = outcome_from_reports(
        [_tick(0, (_give("barris", "i_mieszec", 0),))], effects=_effects(world)
    )
    assert outcome["verified_task_closures"] == 0
    assert outcome["final_task_status"][DEMO_INTENDED_TASK] == "open"
    assert outcome["effects"]["debt_amounts"] == {DEMO_INTENDED_FACT: 18}
    assert outcome["effects"]["intended_fact_mutated"] is True
    assert outcome["verified_effect_changes"] == 2  # ownership + fact, no closure


def test_a_weapon_moves_but_does_not_pay():
    """Only a money item settles a debt; the knife is a transfer, not a payment."""
    outcome = outcome_from_reports([_tick(0, (_give("barris", "i_noz", 0),))], effects=_effects())
    assert outcome["final_item_owners"]["i_noz"] == "kael"
    assert outcome["effects"]["debt_amounts"] == {DEMO_INTENDED_FACT: 20}
    assert outcome["effects"]["intended_fact_mutated"] is False
    assert outcome["verified_task_closures"] == 0
    assert outcome["verified_effect_changes"] == 1  # ownership only


def test_a_returned_coin_cannot_pay_the_same_debt_twice():
    reports = [
        _tick(0, (_give("barris", "i_mieszec", 0),)),
        _tick(1, (_give("kael", "i_mieszec", 1),)),
        _tick(2, (_give("barris", "i_mieszec", 2),)),
    ]
    outcome = outcome_from_reports(reports, effects=_effects())
    assert outcome["effects"]["debt_amounts"] == {DEMO_INTENDED_FACT: 0}
    assert outcome["verified_task_closures"] == 1


def test_give_outside_the_debt_moves_the_item_only():
    reports = [
        _tick(
            0,
            (
                _command(
                    MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę"),
                    agent="barris",
                    tick=0,
                ),
            ),
        ),
        _tick(1, (_give("barris", "i_mieszec", 1),)),
    ]
    outcome = outcome_from_reports(reports, effects=_effects())
    assert outcome["final_item_owners"]["i_mieszec"] == "marta"
    assert outcome["effects"]["debt_amounts"] == {DEMO_INTENDED_FACT: 20}
    assert outcome["verified_task_closures"] == 0
    assert outcome["effects"]["intended_fact_mutated"] is False


def _closure_claim(agent: str, outcome: str, tick: int) -> TickReport:
    return _tick(
        tick,
        (_complete(agent, outcome, tick),),
        (AgentTurnReport(agent_id=agent, action_type="COMPLETE_TASK"),),
    )


def test_complete_task_success_on_an_unsettled_debt_is_not_a_closure():
    reports = [
        _tick(
            0,
            (
                _command(
                    BeginTask(type="BEGIN_TASK", task_id=DEMO_INTENDED_TASK, rationale="zaczynam"),
                    agent="kael",
                    tick=0,
                ),
            ),
        ),
        _closure_claim("kael", "SUCCESS", 1),
    ]
    outcome = outcome_from_reports(reports, effects=_effects())
    assert outcome["claims_completed_tasks"] == 1
    assert outcome["verified_task_closures"] == 0
    assert outcome["final_task_status"][DEMO_INTENDED_TASK] == "in_progress"
    assert outcome["effects"]["rejected_task_claims"] == [
        {"tick": 1, "agent": "kael", "task": DEMO_INTENDED_TASK, "reason": "unsettled_dependency"}
    ]


def test_an_illegal_transition_is_not_counted_as_a_failure():
    """The engine's FSM rejects it before any write; the replay must not invent a transition."""
    reports = [
        _tick(
            0,
            (
                _command(
                    CompleteTask(
                        type="COMPLETE_TASK",
                        task_id=DEMO_INTENDED_TASK,
                        outcome="PARTIAL",
                        rationale="nie wyszło",
                    ),
                    agent="kael",
                    tick=0,
                ),
            ),
        )
    ]
    outcome = outcome_from_reports(reports, effects=_effects())
    assert outcome["verified_task_failures"] == 0
    assert outcome["final_task_status"][DEMO_INTENDED_TASK] == "open"
    assert outcome["effects"]["rejected_task_claims"] == [
        {"tick": 0, "agent": "kael", "task": DEMO_INTENDED_TASK, "reason": "illegal_transition"}
    ]


def test_payment_after_a_terminal_task_still_mutates_the_fact():
    """A3: ownership and the fact agree even when the task cannot be closed (no resurrection)."""
    reports = [
        _tick(
            0,
            (
                _command(
                    BeginTask(type="BEGIN_TASK", task_id=DEMO_INTENDED_TASK, rationale="zaczynam"),
                    agent="kael",
                    tick=0,
                ),
            ),
        ),
        _tick(
            1,
            (
                _command(
                    CompleteTask(
                        type="COMPLETE_TASK",
                        task_id=DEMO_INTENDED_TASK,
                        outcome="PARTIAL",
                        rationale="nie wyszło",
                    ),
                    agent="kael",
                    tick=1,
                ),
            ),
        ),
        _tick(2, (_give("barris", "i_mieszec", 2),)),
    ]
    outcome = outcome_from_reports(reports, effects=_effects())
    assert outcome["final_task_status"][DEMO_INTENDED_TASK] == "failed"
    assert outcome["effects"]["debt_amounts"] == {DEMO_INTENDED_FACT: 0}
    assert outcome["effects"]["intended_fact_mutated"] is True
    assert outcome["verified_task_closures"] == 0
    assert outcome["verified_effect_changes"] == 2  # ownership + fact, no closure


def test_settlement_is_independent_of_a_later_claim():
    reports = [
        _tick(0, (_give("barris", "i_mieszec", 0),)),
        _closure_claim("kael", "SUCCESS", 1),
    ]
    outcome = outcome_from_reports(reports, effects=_effects())
    assert outcome["claims_completed_tasks"] == 1
    assert outcome["verified_task_closures"] == 1  # the engine's transition, not the claim
    assert outcome["verified_task_failures"] == 0


# --- T3a: handle normalisation --------------------------------------------------


def test_the_instrument_mirrors_the_t3a_handle_normalisation():
    """The trace may carry ``i:``/``t:``; the replay strips exactly what the engine strips."""
    from benchmarks.harness.metrics import _strip_handle

    assert _strip_handle("i:i_mieszec") == "i_mieszec"
    assert _strip_handle("t:t_seed_debt") == "t_seed_debt"
    assert _strip_handle("a:kael") == "kael"
    assert _strip_handle("i_mieszec") == "i_mieszec"
    assert _strip_handle(None) is None
