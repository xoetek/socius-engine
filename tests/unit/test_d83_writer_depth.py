"""D83 writer depth: commit/seal orchestration, guards, apply branches, param validators.

Behavioural tests for ``socius_engine.graph.writer`` driven through a scripted in-memory fake
driver/session/transaction (no Neo4j, no Docker, no network). The fake transaction identifies
queries by the static query text returned by ``write_query``/``read_query`` and records the exact
call order and bound parameters.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID

import pytest

from socius_engine.domain import (
    Conflict,
    ConflictPolicy,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WriteActionKind,
    WriteOutcome,
)
from socius_engine.graph.queries import READ_QUERIES, WRITE_QUERIES
from socius_engine.graph.writer import Writer

_QUERY_NAME_BY_TEXT: dict[str, str] = {text: name for name, text in WRITE_QUERIES.items()}
_QUERY_NAME_BY_TEXT.update({text: name for name, text in READ_QUERIES.items()})

_OMIT = object()


class _ScriptedResult:
    def __init__(self, rows: tuple[dict[str, Any], ...]) -> None:
        self._rows = rows

    async def single(self) -> dict[str, Any] | None:
        return self._rows[0] if self._rows else None

    def __aiter__(self) -> AsyncIterator[dict[str, Any]]:
        async def _iterate() -> AsyncIterator[dict[str, Any]]:
            for row in self._rows:
                yield row

        return _iterate()


def _rows_from(value: Any) -> tuple[dict[str, Any], ...]:
    if value is None:
        return ()
    if isinstance(value, dict):
        return (value,)
    if isinstance(value, (list, tuple)):
        return tuple(value)
    raise TypeError(f"unsupported scripted result: {value!r}")


class _ScriptedTx:
    def __init__(
        self,
        script: dict[str, list[Any]],
        defaults: dict[str, Any],
        calls: list[tuple[str, dict[str, Any]]],
    ) -> None:
        self._script = {name: list(values) for name, values in script.items()}
        self._defaults = defaults
        self._calls = calls

    async def run(self, query: str, **params: Any) -> _ScriptedResult:
        name = _QUERY_NAME_BY_TEXT.get(query)
        assert name is not None, f"unregistered query text: {query!r}"
        # D98-D6: the writer's commit-time dead-agent guard reads agent_core before every
        # non-death/non-ambient action. Treat an unscripted guard read as transparent so the
        # D83 call-order assertions remain about the template sequence under test.
        if name == "agent_core" and name not in self._script:
            return _ScriptedResult(_rows_from(self._defaults.get(name)))
        self._calls.append((name, params))
        if name in self._script:
            queued = self._script[name]
            if not queued:
                raise AssertionError(f"unexpected extra call to scripted query {name!r}")
            value = queued.pop(0)
        else:
            value = self._defaults.get(name)
        return _ScriptedResult(_rows_from(value))


class _FakeSession:
    def __init__(self, driver: _FakeDriver) -> None:
        self._driver = driver

    async def __aenter__(self) -> _FakeSession:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None

    async def execute_write(self, fn: Any, *args: Any) -> Any:
        self._driver.execute_calls.append((fn.__name__, args))
        tx = self._driver.tx()
        return await fn(tx, *args)


class _FakeDriver:
    def __init__(
        self,
        script: dict[str, list[Any]] | None = None,
        *,
        defaults: dict[str, Any] | None = None,
    ) -> None:
        self.script = script or {}
        self.defaults = defaults or {}
        self.session_calls: list[dict[str, Any]] = []
        self.execute_calls: list[tuple[str, tuple[Any, ...]]] = []
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def session(self, **kwargs: Any) -> _FakeSession:
        self.session_calls.append(kwargs)
        return _FakeSession(self)

    def tx(self) -> _ScriptedTx:
        return _ScriptedTx(self.script, self.defaults, self.calls)


def _turn(
    *actions: ValidatedAction,
    turn_id: str = "t:1:kael",
    session_id: str = "d83",
    tick: int = 1,
    agent_key: str = "kael",
    graph_version: int = 0,
    expected_versions: dict[str, int] | None = None,
    think_every: int = 5,
    strict_graph_version: bool = True,
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=turn_id,
        session_id=session_id,
        tick=tick,
        agent_key=agent_key,
        graph_version=graph_version,
        expected_versions={} if expected_versions is None else dict(expected_versions),
        think_every=think_every,
        strict_graph_version=strict_graph_version,
        actions=actions,
    )


def _action(kind: WriteActionKind, **params: Any) -> ValidatedAction:
    return ValidatedAction(kind=kind, params=params)


def _without(base: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    raw = dict(base)
    for key, value in overrides.items():
        if value is _OMIT:
            raw.pop(key, None)
        else:
            raw[key] = value
    return raw


def _move_raw(**overrides: Any) -> dict[str, Any]:
    return _without(
        {"to_key": "rynek", "travel_ticks": 2, "path": ["karczma", "rynek"]}, **overrides
    )


def _arrive_raw(**overrides: Any) -> dict[str, Any]:
    return _without({"to_key": "rynek", "arrival_tick": 2}, **overrides)


def _gold_raw(**overrides: Any) -> dict[str, Any]:
    return _without({"to_key": "barris", "amount": 5}, **overrides)


def _valid_player_speak(**overrides: Any) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "player_key": "player:alice",
        "target_key": "barris",
        "bound_agent_key": "kael",
        "player_id": "alice",
        "player_name": "Alice",
        "summary": "Dobry wieczór.",
        "private": False,
        "visibility": "PUBLIC",
    }
    raw.update(overrides)
    return raw


# -- commit_turn / seal_tick orchestration -----------------------------------


async def test_commit_turn_honours_database_and_delegates_to_execute_write() -> None:
    turn = _turn(
        _action(
            "create_task",
            task_key="t_new",
            assignee="barris",
            title="Zbierz zioła",
            priority=2,
            due_tick=5,
        ),
        session_id="d83:session",
    )
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            "G3_graph_version_eq": [{"gv": 0}],
            "T15_create_task": [{"task_key": "t_new"}],
            "G5_bump_graph_version": [{"gv": 5}],
        }
    )
    writer = Writer(driver, database="world42")
    outcome = await writer.commit_turn(
        turn, lease_owner="worker-a", lease_ttl_ticks=4, decision_id="dec-7"
    )
    assert writer.database == "world42"
    assert driver.session_calls == [{"database": "world42"}]
    assert driver.execute_calls == [("_commit", (turn, "worker-a", 4, "dec-7"))]
    assert outcome == WriteOutcome(turn_id=turn.turn_id, graph_version_after=5, events_created=1)


async def test_writer_defaults_to_neo4j_database() -> None:
    turn = _turn(_action("idle"))
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            "G3_graph_version_eq": [{"gv": 0}],
            "L1_guard_lease": [{"ok": True}],
            "T9_idle": [{"version": 1}],
            "G5_bump_graph_version": [{"gv": 1}],
        }
    )
    writer = Writer(driver)
    assert writer.database == "neo4j"
    await writer.commit_turn(turn)
    assert driver.session_calls == [{"database": "neo4j"}]


async def test_seal_tick_honours_database_delegates_and_runs_l5() -> None:
    driver = _FakeDriver()
    writer = Writer(driver, database="sealworld")
    await writer.seal_tick(12)
    assert driver.session_calls == [{"database": "sealworld"}]
    assert driver.execute_calls == [("_seal", (12,))]
    assert driver.calls == [("L5_seal_tick", {"tick": 12})]


async def test_replay_path_returns_replayed_outcome_without_any_write() -> None:
    turn = _turn(_action("idle"), turn_id="t:replay:1")
    driver = _FakeDriver(
        script={
            "G1_replay_check": [{"k": "t:replay:1"}],
            "G2_read_graph_version": [{"gv": 7}],
        }
    )
    writer = Writer(driver)
    outcome = await writer.commit_turn(turn)
    assert outcome == WriteOutcome(
        turn_id="t:replay:1",
        replayed=True,
        graph_version_after=7,
        events_created=0,
    )
    assert [name for name, _ in driver.calls] == ["G1_replay_check", "G2_read_graph_version"]
    assert driver.calls[0][1] == {"k": "t:replay:1"}
    assert driver.calls[1][1] == {}
    assert driver.execute_calls[0][0] == "_commit"


@pytest.mark.parametrize(
    ("strict", "guard_name", "guard_code", "g2_row", "expected_actual"),
    [
        (True, "G3_graph_version_eq", "G3", {"gv": 9}, 9),
        (False, "G4_graph_version_ge", "G4", {"gv": 9}, 9),
        (True, "G3_graph_version_eq", "G3", None, None),
        (False, "G4_graph_version_ge", "G4", None, None),
    ],
)
async def test_graph_version_guard_failure_reports_expected_actual_and_guard(
    strict: bool,
    guard_name: str,
    guard_code: str,
    g2_row: dict[str, Any] | None,
    expected_actual: int | None,
) -> None:
    turn = _turn(_action("idle"), graph_version=3, strict_graph_version=strict)
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            guard_name: [None],
            "G2_read_graph_version": [g2_row],
        }
    )
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver).commit_turn(turn)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert exc.policy is ConflictPolicy.REGENERATE
    assert exc.guard == guard_code
    assert exc.node == "graph_version"
    assert exc.details["expected"] == 3
    assert exc.details["actual"] == expected_actual
    assert [name for name, _ in driver.calls] == [
        "G1_replay_check",
        guard_name,
        "G2_read_graph_version",
    ]


@pytest.mark.parametrize(
    ("lease_owner", "g7_row", "expected_holder"),
    [
        ("worker-a", {"lease_owner": "worker-b"}, "worker-b"),
        ("worker-a", None, None),
        ("", {"lease_owner": ""}, None),
    ],
)
async def test_lease_guard_failure_reports_holder_actual_expected_and_node(
    lease_owner: str,
    g7_row: dict[str, Any] | None,
    expected_holder: str | None,
) -> None:
    turn = _turn(_action("idle"), agent_key="kael", tick=2)
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            "G3_graph_version_eq": [{"gv": 0}],
            "L1_guard_lease": [None],
            "G7_read_lease": [g7_row],
        }
    )
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver).commit_turn(turn, lease_owner=lease_owner, lease_ttl_ticks=4)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_LEASE_HELD
    assert exc.guard == "lease"
    assert exc.node == "kael"
    assert exc.details["expected"] == (lease_owner or None)
    assert exc.details["actual"] == expected_holder
    assert exc.details["holder"] == expected_holder
    assert [name for name, _ in driver.calls] == [
        "G1_replay_check",
        "G3_graph_version_eq",
        "L1_guard_lease",
        "G7_read_lease",
    ]
    assert driver.calls[2][1] == {
        "agent_key": "kael",
        "tick": 2,
        "lease_owner": lease_owner,
        "lease_ttl_ticks": 4,
    }
    assert driver.calls[3][1] == {"agent_key": "kael"}


async def test_agent_scoped_idle_turn_runs_full_commit_pipeline_in_order() -> None:
    turn = _turn(
        _action("idle", summary="Kael czeka"),
        turn_id="t:1:kael:0",
        session_id="d83:session",
        tick=4,
        agent_key="kael",
        graph_version=3,
        expected_versions={"Agent:kael": 4},
        think_every=3,
    )
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            "G3_graph_version_eq": [{"gv": 3}],
            "L1_guard_lease": [{"agent_key": "kael"}],
            "T9_idle": [{"version": 5}],
            "G5_bump_graph_version": [{"gv": 11}],
        }
    )
    outcome = await Writer(driver).commit_turn(
        turn, lease_owner="worker-1", lease_ttl_ticks=2, decision_id="dec-1"
    )
    assert outcome == WriteOutcome(
        turn_id="t:1:kael:0",
        replayed=False,
        graph_version_after=11,
        events_created=1,
    )
    assert [name for name, _ in driver.calls] == [
        "G1_replay_check",
        "G3_graph_version_eq",
        "L1_guard_lease",
        "T9_idle",
        "L4_think_clock",
        "L2_release_lease",
        "L3_create_audit",
        "G5_bump_graph_version",
    ]
    params = dict(driver.calls)
    assert params["G1_replay_check"] == {"k": "t:1:kael:0"}
    assert params["G3_graph_version_eq"] == {"gv": 3}
    assert params["L1_guard_lease"] == {
        "agent_key": "kael",
        "tick": 4,
        "lease_owner": "worker-1",
        "lease_ttl_ticks": 2,
    }
    idle = params["T9_idle"]
    assert idle["expected_version"] == 4
    assert idle["agent_key"] == "kael"
    assert idle["tick"] == 4
    assert idle["turn_id"] == "t:1:kael:0"
    assert idle["idx"] == "0"
    assert idle["summary"] == "Kael czeka"
    assert idle["requires_settled"] is False
    assert params["L4_think_clock"] == {"agent_key": "kael", "tick": 4, "think_every": 3}
    assert params["L2_release_lease"] == {"agent_key": "kael", "turn_id": "t:1:kael:0"}
    audit = params["L3_create_audit"]
    assert audit["turn_key"] == "t:1:kael:0"
    assert audit["session_id"] == "d83:session"
    assert audit["tick"] == 4
    assert audit["agent_key"] == "kael"
    assert audit["decision_id"] == "dec-1"
    assert UUID(audit["audit_id"]).hex == audit["audit_id"].replace("-", "")
    assert audit["audit_id"][14] == "7"
    assert isinstance(audit["created_at"], int)
    assert params["G5_bump_graph_version"] == {}


async def test_arrive_action_is_lease_guarded_but_skips_think_clock() -> None:
    turn = _turn(
        _action("arrive", to_key="rynek", arrival_tick=2, agent_name="Kael", to_name="Rynek"),
        tick=2,
        agent_key="kael",
    )
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            "G3_graph_version_eq": [{"gv": 0}],
            "L1_guard_lease": [{"ok": True}],
            "T19_arrive": [{"version": 1}],
            "G5_bump_graph_version": [{"gv": 3}],
        }
    )
    outcome = await Writer(driver).commit_turn(turn, lease_owner="arrive-worker")
    assert outcome == WriteOutcome(turn_id=turn.turn_id, graph_version_after=3, events_created=1)
    names = [name for name, _ in driver.calls]
    assert names == [
        "G1_replay_check",
        "G3_graph_version_eq",
        "L1_guard_lease",
        "T19_arrive",
        "L2_release_lease",
        "L3_create_audit",
        "G5_bump_graph_version",
    ]
    assert "L4_think_clock" not in names
    arrive_params = dict(driver.calls)["T19_arrive"]
    assert arrive_params["arrive_event_key"] == "e_move:kael:2:arrive"
    assert arrive_params["summary"] == "przybywa do Rynek"
    assert arrive_params["expected_version"] == 0


async def test_non_agent_scoped_create_task_skips_lease_and_think_clock() -> None:
    turn = _turn(
        _action(
            "create_task",
            task_key="t_new",
            assignee="barris",
            title="Zbierz zioła",
            priority=3,
            due_tick=9,
        ),
        tick=6,
        agent_key="kael",
        graph_version=2,
    )
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            "G3_graph_version_eq": [{"gv": 2}],
            "T15_create_task": [{"task_key": "t_new"}],
            "G5_bump_graph_version": [{"gv": 9}],
        }
    )
    outcome = await Writer(driver).commit_turn(turn)
    assert outcome == WriteOutcome(turn_id=turn.turn_id, graph_version_after=9, events_created=1)
    names = [name for name, _ in driver.calls]
    assert names == [
        "G1_replay_check",
        "G3_graph_version_eq",
        "T15_create_task",
        "L3_create_audit",
        "G5_bump_graph_version",
    ]
    for skipped in ("L1_guard_lease", "L4_think_clock", "L2_release_lease"):
        assert skipped not in names
    task_params = dict(driver.calls)["T15_create_task"]
    assert task_params["task_key"] == "t_new"
    assert task_params["assignee"] == "barris"
    assert "expected_version" not in task_params


async def test_multiple_same_node_actions_advance_expected_version_within_turn() -> None:
    turn = _turn(
        _action("idle", summary="pierwszy"),
        _action("idle", summary="drugi"),
        tick=3,
        agent_key="kael",
        graph_version=1,
        expected_versions={"Agent:kael": 7},
    )
    driver = _FakeDriver(
        script={
            "G1_replay_check": [None],
            "G3_graph_version_eq": [{"gv": 1}],
            "L1_guard_lease": [{"ok": True}],
            "T9_idle": [{"version": 8}, {"version": 9}],
            "G5_bump_graph_version": [{"gv": 4}],
        }
    )
    outcome = await Writer(driver).commit_turn(turn, lease_owner="worker")
    assert outcome.events_created == 2
    assert outcome.graph_version_after == 4
    assert [name for name, _ in driver.calls] == [
        "G1_replay_check",
        "G3_graph_version_eq",
        "L1_guard_lease",
        "T9_idle",
        "T9_idle",
        "L4_think_clock",
        "L2_release_lease",
        "L3_create_audit",
        "G5_bump_graph_version",
    ]
    idle_calls = [params for name, params in driver.calls if name == "T9_idle"]
    assert [call["expected_version"] for call in idle_calls] == [7, 8]
    assert [call["idx"] for call in idle_calls] == ["0", "1"]
    assert [call["summary"] for call in idle_calls] == ["pierwszy", "drugi"]


# -- _apply guard and result branches -----------------------------------------


async def test_update_task_requires_settled_guard_row_is_illegal_transition() -> None:
    action = _action(
        "update_task",
        task_key="t_1",
        status="DONE",
        progress=1.0,
        requires_settled=True,
    )
    turn = _turn(action, tick=2)
    driver = _FakeDriver(script={"T12_task_settled_guard": [{"task_key": "t_1"}]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_TASK_ILLEGAL_TRANSITION
    assert exc.policy is ConflictPolicy.REJECT
    assert exc.guard == "task_settled_guard"
    assert exc.node == "t_1"
    assert exc.details["expected"] == "settled"
    assert exc.details["actual"] == "unsettled"
    assert [name for name, _ in driver.calls] == ["T12_task_settled_guard"]
    assert driver.calls[0][1] == {"task_key": "t_1"}


@pytest.mark.parametrize(
    ("guard_template", "condition_kind"),
    [
        ("T22_condition_at", "at"),
        ("T23_condition_item_at", "item_at"),
        ("T24_condition_item_owned", "item_owned"),
        ("T25_condition_debt_amount", "debt_amount"),
    ],
)
async def test_update_task_requires_settled_unmet_condition_reports_guard(
    guard_template: str,
    condition_kind: str,
) -> None:
    action = _action(
        "update_task",
        task_key="t_1",
        status="DONE",
        progress=1.0,
        requires_settled=True,
    )
    turn = _turn(action, tick=9)
    script: dict[str, list[Any]] = {
        "T12_task_settled_guard": [None],
        "T22_condition_at": [None],
        "T23_condition_item_at": [None],
        "T24_condition_item_owned": [None],
        "T25_condition_debt_amount": [None],
        "T5_update_task": [{"version": 2}],
    }
    script[guard_template] = [{"task_key": "t_1"}]
    driver = _FakeDriver(script=script)
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_TASK_REQUIREMENT_UNMET
    assert exc.policy is ConflictPolicy.REJECT
    assert exc.guard == f"condition_{condition_kind}"
    assert exc.node == "t_1"
    assert exc.details["expected"] == "met"
    assert exc.details["actual"] == "unmet"
    expected_calls = ["T12_task_settled_guard"]
    for template in (
        "T22_condition_at",
        "T23_condition_item_at",
        "T24_condition_item_owned",
        "T25_condition_debt_amount",
    ):
        expected_calls.append(template)
        if template == guard_template:
            break
    assert [name for name, _ in driver.calls] == expected_calls
    for name, params in driver.calls:
        if name == "T12_task_settled_guard":
            assert params == {"task_key": "t_1"}
        else:
            assert params == {"task_key": "t_1", "tick": 9}


async def test_update_task_requires_settled_all_conditions_met_runs_t5() -> None:
    action = _action(
        "update_task",
        task_key="t_1",
        status="DONE",
        progress=1.0,
        requires_settled=True,
    )
    turn = _turn(action, tick=9, expected_versions={"Task:t_1": 3})
    driver = _FakeDriver(
        script={
            "T12_task_settled_guard": [None],
            "T22_condition_at": [None],
            "T23_condition_item_at": [None],
            "T24_condition_item_owned": [None],
            "T25_condition_debt_amount": [None],
            "T5_update_task": [{"version": 4}],
        }
    )
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == [
        "T12_task_settled_guard",
        "T22_condition_at",
        "T23_condition_item_at",
        "T24_condition_item_owned",
        "T25_condition_debt_amount",
        "T5_update_task",
    ]
    params = dict(driver.calls)["T5_update_task"]
    assert params["task_key"] == "t_1"
    assert params["status"] == "DONE"
    assert params["progress"] == 1.0
    assert params["requires_settled"] is True
    assert params["expected_version"] == 3


async def test_update_task_without_requires_settled_skips_guards() -> None:
    action = _action(
        "update_task",
        task_key="t_1",
        status="IN_PROGRESS",
        progress=0.2,
        requires_settled=False,
    )
    turn = _turn(action)
    driver = _FakeDriver(script={"T5_update_task": [{"version": 2}]})
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T5_update_task"]


async def test_speak_target_guard_present_checks_t26_then_commits_t2() -> None:
    action = _action("speak", target_key="barris", summary="Cześć.")
    turn = _turn(action, tick=3)
    driver = _FakeDriver(
        script={
            "T26_speak_target_present": [{"agent_key": "kael", "target_key": "barris"}],
            "T2_speak": [{"version": 1}],
        }
    )
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T26_speak_target_present", "T2_speak"]
    assert driver.calls[0][1] == {"agent_key": "kael", "target_key": "barris", "tick": 3}


async def test_speak_target_guard_departed_target_raises_regenerate() -> None:
    action = _action("speak", target_key="barris", summary="Cześć.")
    turn = _turn(action, tick=3)
    driver = _FakeDriver(script={"T26_speak_target_present": [None]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_TARGET_LEFT
    assert exc.policy is ConflictPolicy.REGENERATE
    assert exc.guard == "speak_target_present"
    assert exc.node == "barris"
    assert exc.details["expected"] == "co_located"
    assert exc.details["actual"] == "target_left"
    assert [name for name, _ in driver.calls] == ["T26_speak_target_present"]


@pytest.mark.parametrize("targets", [["barris", "marta"], ("barris",)])
async def test_speak_target_guard_derives_target_from_targets_first_entry(
    targets: list[str] | tuple[str, ...],
) -> None:
    action = _action("speak", targets=targets, summary="Cześć.")
    turn = _turn(action, tick=4)
    driver = _FakeDriver(
        script={
            "T26_speak_target_present": [{"agent_key": "kael"}],
            "T2_speak": [{"version": 1}],
        }
    )
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T26_speak_target_present", "T2_speak"]
    assert driver.calls[0][1] == {"agent_key": "kael", "target_key": "barris", "tick": 4}


@pytest.mark.parametrize("targets", [[], "barris", {"0": "barris"}, None])
async def test_speak_target_guard_without_usable_target_skips_guard_and_commits_t2(
    targets: Any,
) -> None:
    """D95-D2.2: a broadcast appended speak (no named addressee) has no target to co-location
    guard; the T26 guard is skipped and T2_speak commits the broadcast Event."""
    action = _action("speak", targets=targets, summary="Cześć.")
    turn = _turn(action, tick=5)
    driver = _FakeDriver(
        script={
            "T26_speak_target_present": [{"agent_key": "kael"}],
            "T2_speak": [{"version": 1}],
        }
    )
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T2_speak"]


async def test_player_speak_target_guard_uses_bound_agent_and_commits_t23() -> None:
    action = _action("player_speak", **_valid_player_speak())
    turn = _turn(action, agent_key="kael", tick=6)
    driver = _FakeDriver(
        script={
            "T26_speak_target_present": [{"agent_key": "kael"}],
            "T23_player_speak": [{"version": 1}],
        }
    )
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T26_speak_target_present", "T23_player_speak"]
    assert driver.calls[0][1] == {"agent_key": "kael", "target_key": "barris", "tick": 6}


async def test_player_speak_target_guard_departed_target_raises() -> None:
    action = _action("player_speak", **_valid_player_speak())
    turn = _turn(action, tick=7)
    driver = _FakeDriver(script={"T26_speak_target_present": [None]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_TARGET_LEFT
    assert exc.policy is ConflictPolicy.REGENERATE
    assert exc.guard == "speak_target_present"
    assert exc.node == "barris"
    assert exc.details["expected"] == "co_located"
    assert exc.details["actual"] == "target_left"
    assert [name for name, _ in driver.calls] == ["T26_speak_target_present"]


async def test_player_speak_target_guard_falls_back_to_turn_agent_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    action = _action("player_speak", target_key="barris")
    turn = _turn(action, agent_key="marta", tick=8)

    def _stub_params(
        _self: Writer, turn: ValidatedTurn, action: ValidatedAction, _idx: int
    ) -> dict[str, Any]:
        return {
            "agent_key": turn.agent_key,
            "tick": turn.tick,
            "target_key": action.params.get("target_key"),
        }

    monkeypatch.setattr(Writer, "_params", _stub_params)
    driver = _FakeDriver(
        script={
            "T26_speak_target_present": [{"agent_key": "marta"}],
            "T23_player_speak": [{"version": 1}],
        }
    )
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T26_speak_target_present", "T23_player_speak"]
    assert driver.calls[0][1] == {"agent_key": "marta", "target_key": "barris", "tick": 8}


@pytest.mark.parametrize(
    ("probe_row", "expected_actual"),
    [
        ({"version": 7}, 7),
        (None, None),
        ({}, None),
    ],
)
async def test_version_guarded_action_no_rows_probes_node_version(
    probe_row: dict[str, Any] | None,
    expected_actual: Any,
) -> None:
    action = _action("idle")
    turn = _turn(action, agent_key="kael", expected_versions={"Agent:kael": 4})
    driver = _FakeDriver(script={"T9_idle": [None], "G6_read_node_version": [probe_row]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert exc.guard == "node_cas"
    assert exc.node == "kael"
    assert exc.details["expected"] == 4
    assert exc.details["actual"] == expected_actual
    assert [name for name, _ in driver.calls] == ["T9_idle", "G6_read_node_version"]
    assert driver.calls[1][1] == {"node_key": "kael", "node_label": "Agent"}


async def test_version_guarded_action_without_node_key_skips_probe() -> None:
    action = _action("update_task", status="DONE")
    turn = _turn(action, agent_key="kael")
    driver = _FakeDriver(script={"T5_update_task": [None]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert exc.guard == "node_cas"
    assert exc.node is None
    assert exc.details["expected"] == 0
    assert exc.details["actual"] is None
    assert [name for name, _ in driver.calls] == ["T5_update_task"]


@pytest.mark.parametrize(
    ("kind", "template_name"),
    [("item_claim", "T7_item_claim"), ("use_item", "T19_use_item")],
)
async def test_item_claim_and_use_item_false_ok_is_not_colocated(
    kind: WriteActionKind,
    template_name: str,
) -> None:
    action = _action(kind, item_key="i_noz")
    turn = _turn(action, agent_key="kael", expected_versions={"Item:i_noz": 2})
    driver = _FakeDriver(script={template_name: [{"ok": False}]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_NOT_CO_LOCATED
    assert exc.policy is ConflictPolicy.REJECT
    assert exc.guard == "colocation"
    assert exc.node == "i_noz"
    assert exc.details["expected"] == "co_located"
    assert exc.details["actual"] == "not_co_located"
    assert [name for name, _ in driver.calls] == [template_name]


@pytest.mark.parametrize(
    ("kind", "template_name"),
    [("item_claim", "T7_item_claim"), ("use_item", "T19_use_item")],
)
@pytest.mark.parametrize("row", [{"ok": True}, {}])
async def test_item_claim_and_use_item_true_or_missing_ok_passes(
    kind: WriteActionKind,
    template_name: str,
    row: dict[str, Any],
) -> None:
    action = _action(kind, item_key="i_noz")
    turn = _turn(action, agent_key="kael", expected_versions={"Item:i_noz": 2})
    driver = _FakeDriver(script={template_name: [row]})
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == [template_name]


async def test_transfer_gold_not_colocated_status_raises_typed_conflict() -> None:
    action = _action("transfer_gold", to_key="barris", amount=5, summary="płaci 5")
    turn = _turn(action, agent_key="kael", expected_versions={"Agent:kael": 4})
    driver = _FakeDriver(script={"T20_transfer_gold": [{"status": "E_NOT_CO_LOCATED"}]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_NOT_CO_LOCATED
    assert exc.policy is ConflictPolicy.REJECT
    assert exc.guard == "colocation"
    assert exc.node == "barris"
    assert exc.details["expected"] == "co_located"
    assert exc.details["actual"] == "not_co_located"
    assert [name for name, _ in driver.calls] == ["T20_transfer_gold"]


@pytest.mark.parametrize(
    ("row", "expected_actual"),
    [
        ({"status": "E_GOLD_INSUFFICIENT", "gold": 2}, 2),
        ({"status": "E_GOLD_INSUFFICIENT"}, None),
    ],
)
async def test_transfer_gold_insufficient_status_reports_amount_and_gold(
    row: dict[str, Any],
    expected_actual: Any,
) -> None:
    action = _action("transfer_gold", to_key="barris", amount=5, summary="płaci 5")
    turn = _turn(action, agent_key="kael", expected_versions={"Agent:kael": 4})
    driver = _FakeDriver(script={"T20_transfer_gold": [row]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_GOLD_INSUFFICIENT
    assert exc.policy is ConflictPolicy.REJECT
    assert exc.guard == "gold_balance"
    assert exc.node == "kael"
    assert exc.details["expected"] == 5
    assert exc.details["actual"] == expected_actual
    assert [name for name, _ in driver.calls] == ["T20_transfer_gold"]


@pytest.mark.parametrize("row", [{}, {"status": "OK"}, {"status": None}])
async def test_transfer_gold_ok_or_missing_status_passes(row: dict[str, Any]) -> None:
    action = _action("transfer_gold", to_key="barris", amount=5, summary="płaci 5")
    turn = _turn(action, agent_key="kael", expected_versions={"Agent:kael": 4})
    driver = _FakeDriver(script={"T20_transfer_gold": [row]})
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T20_transfer_gold"]


async def test_transfer_gold_no_row_is_stale_snapshot_not_silent_pass() -> None:
    action = _action("transfer_gold", to_key="barris", amount=5, summary="płaci 5")
    turn = _turn(action, agent_key="kael", expected_versions={"Agent:kael": 4})
    driver = _FakeDriver(script={"T20_transfer_gold": [None]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is ErrorCode.E_STALE_SNAPSHOT
    assert exc.guard == "node_cas"
    assert exc.node == "kael"
    assert exc.details["expected"] == 4
    assert exc.details["actual"] is None
    assert [name for name, _ in driver.calls] == ["T20_transfer_gold", "G6_read_node_version"]


async def test_create_task_no_row_is_unknown_agent_and_row_succeeds() -> None:
    action = _action(
        "create_task",
        task_key="t_new",
        assignee="barris",
        title="Zadanie",
        priority=1,
        due_tick=3,
    )
    turn = _turn(action, agent_key="kael")
    rejected_driver = _FakeDriver(script={"T15_create_task": [None]})
    with pytest.raises(TurnRejected) as excinfo:
        await Writer(rejected_driver)._apply(rejected_driver.tx(), turn, action, 0)
    assert excinfo.value.code is ErrorCode.E_REF_UNKNOWN_AGENT
    assert [name for name, _ in rejected_driver.calls] == ["T15_create_task"]

    ok_driver = _FakeDriver(script={"T15_create_task": [{"task_key": "t_new"}]})
    await Writer(ok_driver)._apply(ok_driver.tx(), turn, action, 0)
    assert [name for name, _ in ok_driver.calls] == ["T15_create_task"]


async def test_ambient_beat_no_row_is_unknown_node_and_row_succeeds() -> None:
    action = _action("ambient_beat", summary="Dzwon bije", location_key="rynek")
    turn = _turn(action, tick=8, agent_key="kael")
    rejected_driver = _FakeDriver(script={"T16_ambient_beat": [None]})
    with pytest.raises(TurnRejected) as excinfo:
        await Writer(rejected_driver)._apply(rejected_driver.tx(), turn, action, 0)
    assert excinfo.value.code is ErrorCode.E_REF_UNKNOWN_NODE
    assert [name for name, _ in rejected_driver.calls] == ["T16_ambient_beat"]

    ok_driver = _FakeDriver(script={"T16_ambient_beat": [{"event_key": "ambient:8"}]})
    await Writer(ok_driver)._apply(ok_driver.tx(), turn, action, 0)
    assert [name for name, _ in ok_driver.calls] == ["T16_ambient_beat"]
    assert ok_driver.calls[0][1]["ambient_key"] == "ambient:8"
    assert ok_driver.calls[0][1]["tick"] == 8
    assert ok_driver.calls[0][1]["location_key"] == "rynek"


# -- parameter validation -----------------------------------------------------


def test_speak_params_public_and_private_normalisation() -> None:
    assert Writer._speak_params({}) == {
        "private": False,
        "visibility": "PUBLIC",
        "owner_id": None,
    }
    assert Writer._speak_params({"visibility": "PUBLIC"}) == {
        "private": False,
        "visibility": "PUBLIC",
        "owner_id": None,
    }
    assert Writer._speak_params({"private": False, "visibility": None}) == {
        "private": False,
        "visibility": "PUBLIC",
        "owner_id": None,
    }
    assert Writer._speak_params(
        {"private": True, "visibility": "PRIVATE", "owner_id": "barris"}
    ) == {"private": True, "visibility": "PRIVATE", "owner_id": "barris"}


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ({"private": "yes"}, ErrorCode.E_SCHEMA_TYPE),
        ({"private": None}, ErrorCode.E_SCHEMA_TYPE),
        ({"private": 1}, ErrorCode.E_SCHEMA_TYPE),
        ({"private": True}, ErrorCode.E_SCHEMA_MISSING_FIELD),
        ({"private": True, "visibility": "PUBLIC"}, ErrorCode.E_SCHEMA_TYPE),
        ({"private": True, "visibility": "PRIVATE"}, ErrorCode.E_SCHEMA_MISSING_FIELD),
        ({"private": True, "visibility": "PRIVATE", "owner_id": ""}, ErrorCode.E_SCHEMA_TYPE),
        ({"private": True, "visibility": "PRIVATE", "owner_id": 5}, ErrorCode.E_SCHEMA_TYPE),
        ({"visibility": "SECRET"}, ErrorCode.E_SCHEMA_TYPE),
        ({"private": False, "visibility": "PRIVATE"}, ErrorCode.E_SCHEMA_TYPE),
    ],
)
def test_speak_params_rejections(raw: dict[str, Any], code: ErrorCode) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._speak_params(raw)
    assert excinfo.value.code is code


def test_params_dispatches_speak_and_player_speak_and_rejects_bad_speak() -> None:
    writer = Writer(_FakeDriver())
    turn = _turn(agent_key="kael")

    speak = writer._params(
        turn,
        ValidatedAction(
            kind="speak",
            params={"private": True, "visibility": "PRIVATE", "owner_id": "barris"},
        ),
        0,
    )
    assert speak["private"] is True
    assert speak["visibility"] == "PRIVATE"
    assert speak["owner_id"] == "barris"

    public_speak = writer._params(turn, ValidatedAction(kind="speak", params={}), 0)
    assert public_speak["private"] is False
    assert public_speak["visibility"] == "PUBLIC"
    assert public_speak["owner_id"] is None

    private_raw = _valid_player_speak(
        private=True, visibility="PRIVATE", owner_id="barris", location_key="karczma"
    )
    player_speak = writer._params(turn, ValidatedAction(kind="player_speak", params=private_raw), 0)
    assert player_speak["player_key"] == "player:alice"
    assert player_speak["target_key"] == "barris"
    assert player_speak["owner_id"] == "barris"
    assert player_speak["visibility"] == "PRIVATE"
    assert player_speak["location_key"] == "karczma"

    with pytest.raises(TurnRejected) as excinfo:
        writer._params(
            turn,
            ValidatedAction(kind="speak", params={"private": "yes"}),
            0,
        )
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


_PLAYER_SPEAK_REQUIRED = (
    "player_key",
    "target_key",
    "bound_agent_key",
    "player_id",
    "player_name",
    "summary",
    "private",
    "visibility",
)


@pytest.mark.parametrize("field", _PLAYER_SPEAK_REQUIRED)
def test_player_speak_params_rejects_missing_required_field(field: str) -> None:
    raw = _valid_player_speak()
    raw.pop(field)
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(raw)
    assert excinfo.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("field", _PLAYER_SPEAK_REQUIRED)
def test_player_speak_params_rejects_none_required_field(field: str) -> None:
    raw = _valid_player_speak(**{field: None})
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(raw)
    assert excinfo.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("field", ("player_key", "target_key", "bound_agent_key"))
@pytest.mark.parametrize("bad", (123, "", "Bad Key!"))
def test_player_speak_params_rejects_invalid_entity_keys(field: str, bad: Any) -> None:
    raw = _valid_player_speak(**{field: bad})
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(raw)
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("bad", (123, "", "x" * 129))
def test_player_speak_params_rejects_bad_player_id(bad: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(player_id=bad))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("bad", (123, "", "   ", "x" * 129))
def test_player_speak_params_rejects_bad_player_name(bad: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(player_name=bad))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("bad", (123, "", "   ", "x" * 401))
def test_player_speak_params_rejects_bad_summary(bad: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(summary=bad))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("bad", ("false", 1))
def test_player_speak_params_rejects_non_bool_private(bad: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(private=bad))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize("bad", ("SECRET", 1, ""))
def test_player_speak_params_rejects_invalid_visibility(bad: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(visibility=bad))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


def test_player_speak_params_private_visibility_and_owner_rules() -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(
            _valid_player_speak(private=True, visibility="PUBLIC", owner_id="barris")
        )
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE

    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(private=True, visibility="PRIVATE"))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD

    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(
            _valid_player_speak(private=True, visibility="PRIVATE", owner_id=None)
        )
    assert excinfo.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD

    for bad_owner in ("", 123, "kael"):
        with pytest.raises(TurnRejected) as excinfo:
            Writer._player_speak_params(
                _valid_player_speak(
                    private=True,
                    visibility="PRIVATE",
                    owner_id=bad_owner,
                )
            )
        assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE

    valid_private = Writer._player_speak_params(
        _valid_player_speak(
            private=True,
            visibility="PRIVATE",
            owner_id="barris",
            location_key="karczma",
        )
    )
    assert valid_private == {
        "player_key": "player:alice",
        "player_name": "Alice",
        "player_id": "alice",
        "target_key": "barris",
        "bound_agent_key": "kael",
        "summary": "Dobry wieczór.",
        "location_key": "karczma",
        "private": True,
        "visibility": "PRIVATE",
        "owner_id": "barris",
    }


def test_player_speak_params_public_rules_and_normalisation() -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(private=False, visibility="PRIVATE"))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE

    for owner in ("barris", ""):
        with pytest.raises(TurnRejected) as excinfo:
            Writer._player_speak_params(
                _valid_player_speak(private=False, visibility="PUBLIC", owner_id=owner)
            )
        assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE

    normalised = Writer._player_speak_params(_valid_player_speak())
    assert normalised == {
        "player_key": "player:alice",
        "player_name": "Alice",
        "player_id": "alice",
        "target_key": "barris",
        "bound_agent_key": "kael",
        "summary": "Dobry wieczór.",
        "location_key": None,
        "private": False,
        "visibility": "PUBLIC",
        "owner_id": None,
    }
    with_location = Writer._player_speak_params(_valid_player_speak(location_key="karczma"))
    assert with_location["location_key"] == "karczma"


@pytest.mark.parametrize("bad_location", (123, "", "Bad Key!"))
def test_player_speak_params_rejects_invalid_location_key(bad_location: Any) -> None:
    with pytest.raises(TurnRejected) as excinfo:
        Writer._player_speak_params(_valid_player_speak(location_key=bad_location))
    assert excinfo.value.code is ErrorCode.E_SCHEMA_TYPE


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (_move_raw(to_key=_OMIT), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_move_raw(to_key=None), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_move_raw(to_key=""), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(to_key=123), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(to_key="Bad Key!"), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(travel_ticks=_OMIT), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_move_raw(travel_ticks=None), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_move_raw(travel_ticks=True), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(travel_ticks=0), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(travel_ticks=11), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(travel_ticks="2"), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(path=_OMIT), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_move_raw(path=None), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_move_raw(path="karczma,rynek"), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(path=b"karczma,rynek"), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(path=123), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(path=["rynek"]), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(path=["karczma", "brama"]), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(path=["karczma", "Bad Key!", "rynek"]), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(summary=""), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(summary="   "), ErrorCode.E_SCHEMA_TYPE),
        (_move_raw(summary=123), ErrorCode.E_SCHEMA_TYPE),
    ],
)
def test_move_params_rejections(raw: dict[str, Any], code: ErrorCode) -> None:
    turn = _turn(agent_key="kael", tick=5)
    with pytest.raises(TurnRejected) as excinfo:
        Writer._move_params(turn, ValidatedAction(kind="move", params=raw))
    assert excinfo.value.code is code


def test_params_dispatches_move_and_arrive_validators() -> None:
    writer = Writer(_FakeDriver())
    turn = _turn(agent_key="kael", tick=7)
    move = writer._params(
        turn,
        ValidatedAction(kind="move", params=_move_raw(agent_name="Kael", to_name="Rynek")),
        0,
    )
    assert move["to_key"] == "rynek"
    assert move["path"] == ["karczma", "rynek"]
    assert move["summary"] == "wyrusza do Rynek"
    assert move["expected_version"] == 0
    assert move["source"] == "llm"
    assert move["confidence"] == 1.0

    arrive = writer._params(turn, ValidatedAction(kind="arrive", params=_arrive_raw()), 0)
    assert arrive["arrive_event_key"] == "e_move:kael:2:arrive"
    assert arrive["arrival_tick"] == 2
    assert arrive["summary"] == "przybywa do rynek"
    assert arrive["expected_version"] == 0


def test_move_params_valid_defaults_hints_path_and_summary_truncation() -> None:
    turn = _turn(agent_key="kael", tick=5)
    base = Writer._move_params(turn, ValidatedAction(kind="move", params=_move_raw()))
    assert base == {
        "to_key": "rynek",
        "travel_ticks": 2,
        "path": ["karczma", "rynek"],
        "summary": "wyrusza do rynek",
    }

    hinted = Writer._move_params(
        turn,
        ValidatedAction(
            kind="move",
            params=_move_raw(agent_name="  Kael  ", to_name=" Rynek "),
        ),
    )
    assert hinted["summary"] == "wyrusza do Rynek"

    tuple_path = Writer._move_params(
        turn,
        ValidatedAction(kind="move", params=_move_raw(path=("karczma", "rynek"))),
    )
    assert tuple_path["path"] == ["karczma", "rynek"]

    explicit = Writer._move_params(
        turn,
        ValidatedAction(kind="move", params=_move_raw(summary="Kael idzie")),
    )
    assert explicit["summary"] == "Kael idzie"

    truncated = Writer._move_params(
        turn,
        ValidatedAction(kind="move", params=_move_raw(summary="x" * 450)),
    )
    assert truncated["summary"] == "x" * 400

    for ticks in (1, 10):
        boundary = Writer._move_params(
            turn,
            ValidatedAction(kind="move", params=_move_raw(travel_ticks=ticks)),
        )
        assert boundary["travel_ticks"] == ticks


@pytest.mark.parametrize(
    ("raw", "fallback", "expected"),
    [
        ({}, "kael", "kael"),
        ({"agent_name": None}, "kael", "kael"),
        ({"agent_name": 5}, "kael", "kael"),
        ({"agent_name": ""}, "kael", "kael"),
        ({"agent_name": "   "}, "kael", "kael"),
        ({"agent_name": "  Kael  "}, "kael", "Kael"),
        ({"agent_name": "Kael"}, "kael", "Kael"),
    ],
)
def test_name_hint_strips_nonblank_string_else_falls_back(
    raw: dict[str, Any],
    fallback: str,
    expected: str,
) -> None:
    assert Writer._name_hint(raw, "agent_name", fallback) == expected


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (_arrive_raw(to_key=_OMIT), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_arrive_raw(to_key=None), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_arrive_raw(to_key=""), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(to_key=123), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(to_key="Bad Key!"), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(arrival_tick=True), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(arrival_tick=-1), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(arrival_tick="2"), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(arrival_tick=None), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(summary=""), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(summary="   "), ErrorCode.E_SCHEMA_TYPE),
        (_arrive_raw(summary=123), ErrorCode.E_SCHEMA_TYPE),
    ],
)
def test_arrive_params_rejections(raw: dict[str, Any], code: ErrorCode) -> None:
    turn = _turn(agent_key="kael", tick=7)
    with pytest.raises(TurnRejected) as excinfo:
        Writer._arrive_params(turn, ValidatedAction(kind="arrive", params=raw))
    assert excinfo.value.code is code


def test_arrive_params_default_tick_hints_summary_and_event_key() -> None:
    turn = _turn(agent_key="kael", tick=7)
    defaulted = Writer._arrive_params(
        turn, ValidatedAction(kind="arrive", params={"to_key": "rynek"})
    )
    assert defaulted == {
        "to_key": "rynek",
        "summary": "przybywa do rynek",
        "arrive_event_key": "e_move:kael:7:arrive",
        "arrival_tick": 7,
    }

    hinted = Writer._arrive_params(
        turn,
        ValidatedAction(
            kind="arrive",
            params={
                "to_key": "rynek",
                "arrival_tick": 0,
                "agent_name": "  Kael  ",
                "to_name": " Rynek ",
            },
        ),
    )
    assert hinted["summary"] == "przybywa do Rynek"
    assert hinted["arrive_event_key"] == "e_move:kael:0:arrive"
    assert hinted["arrival_tick"] == 0

    explicit = Writer._arrive_params(
        turn,
        ValidatedAction(
            kind="arrive",
            params={"to_key": "rynek", "arrival_tick": 3, "summary": "Kael wchodzi"},
        ),
    )
    assert explicit["summary"] == "Kael wchodzi"
    assert explicit["arrive_event_key"] == "e_move:kael:3:arrive"

    truncated = Writer._arrive_params(
        turn,
        ValidatedAction(
            kind="arrive",
            params={"to_key": "rynek", "arrival_tick": 3, "summary": "x" * 450},
        ),
    )
    assert truncated["summary"] == "x" * 400


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (_gold_raw(to_key=_OMIT), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_gold_raw(to_key=None), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_gold_raw(to_key=""), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(to_key=123), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(to_key="Bad Key!"), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(to_key="kael"), ErrorCode.E_SELF_TARGET),
        (_gold_raw(amount=_OMIT), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_gold_raw(amount=None), ErrorCode.E_SCHEMA_MISSING_FIELD),
        (_gold_raw(amount=True), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(amount="5"), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(amount=5.0), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(amount=0), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(amount=1001), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(summary=""), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(summary="   "), ErrorCode.E_SCHEMA_TYPE),
        (_gold_raw(summary=123), ErrorCode.E_SCHEMA_TYPE),
    ],
)
def test_transfer_gold_params_rejections(raw: dict[str, Any], code: ErrorCode) -> None:
    turn = _turn(agent_key="kael")
    with pytest.raises(TurnRejected) as excinfo:
        Writer._transfer_gold_params(turn, ValidatedAction(kind="transfer_gold", params=raw))
    assert excinfo.value.code is code


def test_transfer_gold_params_defaults_hints_summary_and_amount_bounds() -> None:
    turn = _turn(agent_key="kael")
    base = Writer._transfer_gold_params(
        turn, ValidatedAction(kind="transfer_gold", params=_gold_raw())
    )
    assert base == {
        "to_key": "barris",
        "amount": 5,
        "summary": "płaci 5 grzywien",
    }

    hinted = Writer._transfer_gold_params(
        turn,
        ValidatedAction(
            kind="transfer_gold",
            params=_gold_raw(agent_name="  Kael  ", to_name=" Barris "),
        ),
    )
    assert hinted["summary"] == "płaci 5 grzywien"

    explicit = Writer._transfer_gold_params(
        turn,
        ValidatedAction(
            kind="transfer_gold",
            params=_gold_raw(summary="płaci 5 grzywien"),
        ),
    )
    assert explicit["summary"] == "płaci 5 grzywien"

    truncated = Writer._transfer_gold_params(
        turn,
        ValidatedAction(kind="transfer_gold", params=_gold_raw(summary="x" * 450)),
    )
    assert truncated["summary"] == "x" * 400

    for amount in (1, 1000):
        boundary = Writer._transfer_gold_params(
            turn,
            ValidatedAction(kind="transfer_gold", params=_gold_raw(amount=amount)),
        )
        assert boundary["amount"] == amount


def test_bump_keys_unmapped_and_mapped_kinds() -> None:
    turn = _turn(agent_key="kael")
    assert Writer._bump_keys(turn, _action("create_task")) == []
    assert Writer._bump_keys(turn, _action("ambient_beat")) == []
    assert Writer._bump_keys(turn, _action("idle")) == [("Agent", "kael")]
    assert Writer._bump_keys(turn, _action("update_task", task_key="t_1")) == [("Task", "t_1")]
    assert Writer._bump_keys(turn, _action("item_claim", item_key="i_noz")) == [("Item", "i_noz")]
    # Missing non-agent field falls back to the empty string key.
    assert Writer._bump_keys(turn, _action("update_task")) == [("Task", "")]


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"to_key": "barris"}, [("Agent", "kael"), ("Agent", "barris")]),
        ({"to_key": ""}, [("Agent", "kael")]),
        ({"to_key": 123}, [("Agent", "kael")]),
        ({"to_key": None}, [("Agent", "kael")]),
        ({}, [("Agent", "kael")]),
    ],
)
def test_bump_keys_transfer_gold_adds_valid_recipient_only(
    params: dict[str, Any],
    expected: list[tuple[str, str]],
) -> None:
    turn = _turn(agent_key="kael")
    assert Writer._bump_keys(turn, _action("transfer_gold", **params)) == expected


def test_params_transfer_gold_advances_payer_and_recipient_expected_versions() -> None:
    actions = (
        _action(
            "create_task",
            task_key="t_new",
            assignee="barris",
            title="Zadanie",
            priority=1,
            due_tick=4,
        ),
        _action("transfer_gold", to_key="barris", amount=5, summary="płaci 5"),
        _action("transfer_gold", to_key="barris", amount=3, summary="płaci 3"),
        _action("transfer_gold", to_key="marka", amount=2, summary="płaci 2"),
        _action("transfer_gold", to_key="nowak", amount=1, summary="płaci 1"),
    )
    turn = _turn(
        *actions,
        agent_key="kael",
        expected_versions={"Agent:kael": 4, "Agent:barris": 10, "Agent:marka": 20},
    )
    writer = Writer(_FakeDriver())

    create = writer._params(turn, actions[0], 0)
    assert "expected_version" not in create
    assert create["to_expected_version"] is None
    assert create["created_by"] == "planner"

    first_gold = writer._params(turn, actions[1], 1)
    assert first_gold["expected_version"] == 4
    assert first_gold["to_expected_version"] == 10

    same_recipient = writer._params(turn, actions[2], 2)
    assert same_recipient["expected_version"] == 5
    assert same_recipient["to_expected_version"] == 11

    other_recipient = writer._params(turn, actions[3], 3)
    assert other_recipient["expected_version"] == 6
    assert other_recipient["to_expected_version"] == 20

    fresh_recipient = writer._params(turn, actions[4], 4)
    assert fresh_recipient["expected_version"] == 7
    assert fresh_recipient["to_expected_version"] == 0


# -- D99 courtship / death param coverage ------------------------------------


def test_death_params_defaults_explicit_and_rejections() -> None:
    turn = _turn(agent_key="kael", tick=4)
    defaults = Writer._death_params(turn, {})
    assert defaults == {
        "summary": "umiera z powodu starosci",
        "ticks_per_day": 20,
        "adult_age_days": 16 * 20,
        "elder_age_days": 55 * 20,
    }
    explicit = Writer._death_params(
        turn,
        {
            "summary": "umarł",
            "ticks_per_day": 10,
            "adult_age_days": 100,
            "elder_age_days": 300,
        },
    )
    assert explicit == {
        "summary": "umarł",
        "ticks_per_day": 10,
        "adult_age_days": 100,
        "elder_age_days": 300,
    }
    for bad in (5, "", "   ", "x" * 401):
        with pytest.raises(TurnRejected) as exc:
            Writer._death_params(turn, {"summary": bad})
        assert exc.value.code is ErrorCode.E_SCHEMA_TYPE
    for name in ("ticks_per_day", "adult_age_days", "elder_age_days"):
        for bad in (True, 0, -1, "5", 1.5):
            with pytest.raises(TurnRejected) as exc:
                Writer._death_params(turn, {name: bad})
            assert exc.value.code is ErrorCode.E_SCHEMA_TYPE
    writer = Writer(_FakeDriver())
    params = writer._params(turn, _action("death", summary="umarł"), 0)
    assert params["summary"] == "umarł"
    assert params["ticks_per_day"] == 20


def test_courtship_params_valid_summary_and_bump_keys_variants() -> None:
    turn = _turn(agent_key="kael", tick=4, expected_versions={"Agent:kael": 2, "Agent:barris": 3})
    params = Writer._courtship_params(
        turn, _action("propose_partnership", target_key="barris", summary="zaloty")
    )
    assert params["summary"] == "zaloty"
    assert params["target_key"] == "barris"
    assert params["partner_min_affinity"] == 0.6
    assert params["partner_min_trust"] == 0.1
    assert params["courtship_window_ticks"] == 20

    assert Writer._bump_keys(turn, _action("accept_partnership", target_key="barris")) == [
        ("Agent", "kael"),
        ("Agent", "barris"),
    ]
    for bad in ("", 123, None):
        action = _action("accept_partnership")
        action.params["target_key"] = bad
        assert Writer._bump_keys(turn, action) == [("Agent", "kael")]


@pytest.mark.parametrize(
    ("status", "code", "guard"),
    [
        ("E_AGENT_DEAD", ErrorCode.E_AGENT_DEAD, "courtship:ineligible"),
        ("E_NOT_CO_LOCATED", ErrorCode.E_NOT_CO_LOCATED, "courtship:ineligible"),
        ("E_NO_PROPOSAL", ErrorCode.E_NO_PROPOSAL, "courtship:ineligible"),
        (
            "E_COURTSHIP_INELIGIBLE:child",
            ErrorCode.E_COURTSHIP_INELIGIBLE,
            "courtship:child",
        ),
        (
            "E_COURTSHIP_INELIGIBLE",
            ErrorCode.E_COURTSHIP_INELIGIBLE,
            "courtship:ineligible",
        ),
        ("WEIRD", ErrorCode.E_COURTSHIP_INELIGIBLE, "courtship:WEIRD"),
    ],
)
async def test_courtship_template_status_raises_typed_conflict(
    status: str, code: ErrorCode, guard: str
) -> None:
    action = _action("propose_partnership", target_key="barris", summary="zaloty")
    turn = _turn(action, agent_key="kael", tick=3, expected_versions={"Agent:kael": 1})
    driver = _FakeDriver(script={"T30_propose_partnership": [{"status": status}]})
    with pytest.raises(Conflict) as excinfo:
        await Writer(driver)._apply(driver.tx(), turn, action, 0)
    exc = excinfo.value
    assert exc.code is code
    assert exc.policy is ConflictPolicy.REJECT
    assert exc.guard == guard
    assert exc.node == "barris"
    assert exc.details["expected"] == "eligible"
    assert exc.details["actual"] == status
    assert [name for name, _ in driver.calls] == ["T30_propose_partnership"]


@pytest.mark.parametrize("row", [{"status": "OK"}, {}, {"status": None}])
async def test_courtship_template_ok_rows_pass(row: dict[str, Any]) -> None:
    action = _action("propose_partnership", target_key="barris", summary="zaloty")
    turn = _turn(action, agent_key="kael", tick=3, expected_versions={"Agent:kael": 1})
    driver = _FakeDriver(script={"T30_propose_partnership": [row]})
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T30_propose_partnership"]


async def test_courtship_dead_target_guard_branch_and_self_target_skip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    action = _action("propose_partnership", target_key="barris", summary="zaloty")
    turn = _turn(action, agent_key="kael", tick=3, expected_versions={"Agent:kael": 1})

    # Real target_key string: the new dead-target guard branch collects and checks it.
    driver = _FakeDriver(script={"T30_propose_partnership": [{"status": "OK"}]})
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T30_propose_partnership"]

    # Monkeypatched params returning None / actor key hit the false branches of the guard.
    def _stub_params(
        _self: Writer, turn_: ValidatedTurn, action_: ValidatedAction, _idx: int
    ) -> dict[str, Any]:
        return {
            "agent_key": turn_.agent_key,
            "tick": turn_.tick,
            "target_key": action_.params.get("target_key"),
        }

    monkeypatch.setattr(Writer, "_params", _stub_params)
    for value, expected_calls in (
        (None, "T30_propose_partnership"),
        ("kael", "T30_propose_partnership"),
    ):
        action_ = _action("propose_partnership")
        action_.params["target_key"] = value
        driver_ = _FakeDriver(script={"T30_propose_partnership": [{"status": "OK"}]})
        await Writer(driver_)._apply(driver_.tx(), turn, action_, 0)
        assert [name for name, _ in driver_.calls] == [expected_calls]


async def test_player_speak_empty_target_key_skips_target_guard_collection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    action = _action("player_speak", target_key="")
    turn = _turn(action, agent_key="kael", tick=4)

    def _stub_params(
        _self: Writer, turn_: ValidatedTurn, action_: ValidatedAction, _idx: int
    ) -> dict[str, Any]:
        return {
            "agent_key": turn_.agent_key,
            "tick": turn_.tick,
            "target_key": action_.params.get("target_key"),
        }

    monkeypatch.setattr(Writer, "_params", _stub_params)
    driver = _FakeDriver(
        script={
            "T26_speak_target_present": [{"agent_key": "kael"}],
            "T23_player_speak": [{"version": 1}],
        }
    )
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T26_speak_target_present", "T23_player_speak"]


async def test_guard_agent_alive_handles_missing_null_alive_dead_and_non_dict_nodes() -> None:
    async def guard(row: dict[str, Any] | None) -> None:
        driver = _FakeDriver(script={"agent_core": [row]})
        await Writer._guard_agent_alive(driver.tx(), "kael", role="act")

    await guard({})  # KeyError on row["agent"] -> transparent
    await guard({"agent": None})  # missing node -> transparent
    await guard({"agent": {"status": "alive"}})  # alive dict -> no conflict
    await guard({"agent": []})  # non-mapping node -> TypeError -> status None
    with pytest.raises(Conflict) as excinfo:
        await guard({"agent": {"status": "dead"}})
    assert excinfo.value.code is ErrorCode.E_AGENT_DEAD
    assert excinfo.value.guard == "agent_alive"


async def test_transfer_gold_empty_target_key_skips_dead_target_collection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    action = _action("transfer_gold", to_key="", amount=5, summary="płaci 5")
    turn = _turn(action, agent_key="kael", tick=4, expected_versions={"Agent:kael": 1})

    def _stub_params(
        _self: Writer, turn_: ValidatedTurn, action_: ValidatedAction, _idx: int
    ) -> dict[str, Any]:
        return {
            "agent_key": turn_.agent_key,
            "tick": turn_.tick,
            "to_key": action_.params.get("to_key"),
            "amount": action_.params.get("amount"),
        }

    monkeypatch.setattr(Writer, "_params", _stub_params)
    driver = _FakeDriver(script={"T20_transfer_gold": [{"status": "OK"}]})
    await Writer(driver)._apply(driver.tx(), turn, action, 0)
    assert [name for name, _ in driver.calls] == ["T20_transfer_gold"]
