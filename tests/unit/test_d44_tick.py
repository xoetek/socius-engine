"""D44-T4: day-boundary deterministic planner hook through the gatekeeper (A5)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest

from socius_engine.domain import (
    AgentTurnReport,
    ErrorCode,
    TurnRejected,
    ValidatedTurn,
    WriteOutcome,
)
from socius_engine.domain.day_clock import day_for, plan_daily_task
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator.tick_engine import (
    PLANNER_LEASE_OWNER,
    PLANNER_TURN_NAMESPACE,
)
from socius_engine.simulation import NullAdapter, deterministic_uuid
from socius_engine.telemetry import TraceWriter

AGENTS = ("marta", "kael", "barris")  # deliberately unsorted: planner loop must sort keys
FIXTURE_REFS = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
OPEN_TASK_STATUSES = ("open", "in_progress", "blocked", "done", "failed", "cancelled")


class _PlannerRepo:
    """Fake repo-backed engine stand-in with world state and per-agent task rows."""

    def __init__(
        self,
        *,
        graph_version: int = 5,
        tasks: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
        fail_agents: set[str] | None = None,
        legacy_open_tasks: bool = False,
    ) -> None:
        self.graph_version = graph_version
        self.tasks: dict[str, list[dict[str, Any]]] = {
            key: [dict(row) for row in rows] for key, rows in (tasks or {}).items()
        }
        self.fail_agents = set(fail_agents or ())
        self.legacy_open_tasks = legacy_open_tasks
        self.open_tasks_calls: list[tuple[str, dict[str, Any]]] = []
        self.world_state_calls = 0

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []

    async def world_state(self) -> dict[str, Any]:
        self.world_state_calls += 1
        return {"tick": 0, "graph_version": self.graph_version, "seed": 1337}

    async def open_tasks(self, agent_key: str, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        if agent_key in self.fail_agents:
            raise RuntimeError(f"read failed: {agent_key}")
        if self.legacy_open_tasks and (args or kwargs):
            raise TypeError("legacy open_tasks takes only agent_key")
        self.open_tasks_calls.append((agent_key, dict(kwargs)))
        return [dict(row) for row in self.tasks.get(agent_key, [])]


@dataclass
class _PlannerCall:
    ctx: Any
    decision: Any
    kwargs: dict[str, Any]


class _SpyGatekeeper:
    """Records planner commits; optionally raises or persists created tasks into the repo."""

    def __init__(
        self,
        *,
        error: Exception | None = None,
        repo: _PlannerRepo | None = None,
        persist: bool = False,
    ) -> None:
        self.calls: list[_PlannerCall] = []
        self.error = error
        self.repo = repo
        self.persist = persist

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append(_PlannerCall(ctx=ctx, decision=decision, kwargs=dict(kwargs)))
        if self.error is not None:
            raise self.error
        if self.repo is not None:
            if self.persist:
                for action in kwargs.get("actions", ()):
                    if action.kind == "create_task":
                        params = action.params
                        self.repo.tasks.setdefault(params["assignee"], []).append(
                            {
                                "key": params["task_key"],
                                "title": params["title"],
                                "status": "open",
                                "priority": params["priority"],
                                "due_tick": params["due_tick"],
                                "created_by": params["created_by"],
                            }
                        )
            self.repo.graph_version += 1
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id=f"{decision.session_id}:{PLANNER_TURN_NAMESPACE}:"
                f"{decision.tick_id}:{decision.agent_id}",
                graph_version_after=int(ctx.graph_version) + 1,
            )
        )


class _RecordingWriter:
    """Writer-shaped fake for the real ``TransactionGatekeeper`` path (no Neo4j)."""

    def __init__(self, repo: _PlannerRepo, *, persist: bool = True) -> None:
        self.repo = repo
        self.persist = persist
        self.turns: list[ValidatedTurn] = []
        self.turn_ids: list[str] = []
        self.lease_owners: list[str] = []
        self.committed_task_keys: list[str] = []
        self.replays = 0
        self.sealed: list[int] = []
        self._committed: set[str] = set()

    async def commit_turn(
        self,
        turn: ValidatedTurn,
        *,
        lease_owner: str = "",
        lease_ttl_ticks: int = 2,
        decision_id: str | None = None,
    ) -> WriteOutcome:
        del lease_ttl_ticks, decision_id
        if turn.turn_id in self._committed:
            self.replays += 1
            return WriteOutcome(
                turn_id=turn.turn_id,
                replayed=True,
                graph_version_after=self.repo.graph_version,
                events_created=0,
            )
        self._committed.add(turn.turn_id)
        self.turns.append(turn)
        self.turn_ids.append(turn.turn_id)
        self.lease_owners.append(lease_owner)
        for action in turn.actions:
            if action.kind == "create_task":
                params = action.params
                self.committed_task_keys.append(params["task_key"])
                if self.persist:
                    self.repo.tasks.setdefault(params["assignee"], []).append(
                        {
                            "key": params["task_key"],
                            "title": params["title"],
                            "status": "open",
                            "priority": params["priority"],
                            "due_tick": params["due_tick"],
                            "created_by": params["created_by"],
                        }
                    )
        self.repo.graph_version += 1
        return WriteOutcome(
            turn_id=turn.turn_id,
            replayed=False,
            graph_version_after=self.repo.graph_version,
            events_created=len(turn.actions),
        )

    async def seal_tick(self, tick: int) -> None:
        self.sealed.append(tick)


class _SealWriter:
    def __init__(self) -> None:
        self.sealed: list[int] = []

    async def seal_tick(self, tick: int) -> None:
        self.sealed.append(tick)


class _FakeTurnRunner:
    """Serial S1 runner; the planner gatekeeper is only exposed when one is supplied."""

    def __init__(self, gatekeeper: Any | None = None) -> None:
        if gatekeeper is not None:
            self.gatekeeper = gatekeeper
        self.turns: list[tuple[str, int]] = []

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        self.turns.append((agent_id, tick_id))
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=None)


class _SnapshotAdapter:
    def __init__(
        self,
        locations: Mapping[str, Any] | None = None,
        *,
        supports: bool = True,
        error: Exception | None = None,
    ) -> None:
        self.capabilities = SimpleNamespace(supports_world_snapshot=supports)
        self.locations = dict(locations or {})
        self.error = error
        self.snapshot_calls = 0

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        return ()

    async def get_world_snapshot(self) -> Any:
        self.snapshot_calls += 1
        if self.error is not None:
            raise self.error
        return SimpleNamespace(tick=0, agents={}, locations=dict(self.locations), edges=())

    async def apply_actions(self, tick: int, commands: Sequence[Any]) -> Sequence[str]:
        return []


def _engine(
    tmp_path: Any,
    *,
    repo: Any,
    writer: Any,
    gatekeeper: Any | None = None,
    adapter: Any | None = None,
    seed: int = 42,
    enable_planner: bool = True,
    fixture_refs: object | None = FIXTURE_REFS,
    runner: _FakeTurnRunner | None = None,
) -> TickEngine:
    return TickEngine(
        adapter=adapter or NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=seed,
        agents=list(AGENTS),
        repository=repo,
        writer=writer,
        session_id="session",
        turn_runner=runner if runner is not None else _FakeTurnRunner(gatekeeper),
        fixture_refs=fixture_refs,
        enable_planner=enable_planner,
    )


# --------------------------------------------------------------------------- day boundaries


@pytest.mark.parametrize("tick", [0, 20, 40])
async def test_day_boundary_plans_for_all_agents_in_one_planner_turn(
    tmp_path: Any, tick: int
) -> None:
    repo = _PlannerRepo(graph_version=10)
    gatekeeper = _SpyGatekeeper(repo=repo)
    writer = _SealWriter()
    engine = _engine(tmp_path, repo=repo, writer=writer, gatekeeper=gatekeeper, seed=42)
    try:
        report = await engine.run_tick(tick)
    finally:
        engine.trace.close()

    day = day_for(tick)
    expected_plans = [
        plan
        for agent in sorted(AGENTS)
        if (plan := plan_daily_task(42, day, agent, FIXTURE_REFS)) is not None
    ]
    assert expected_plans, "expected at least one non-free plan at this boundary"
    assert report.status == "COMMIT"
    assert engine.planner_errors == []
    assert len(gatekeeper.calls) == 1

    call = gatekeeper.calls[0]
    assert call.decision.agent_id == "planner"
    assert call.decision.session_id == "session"
    assert call.decision.tick_id == tick
    assert str(call.decision.decision_id) == deterministic_uuid(
        "session", PLANNER_TURN_NAMESPACE, str(tick), "planner", "decision"
    )
    assert str(call.decision.context_id) == deterministic_uuid(
        "session", PLANNER_TURN_NAMESPACE, str(tick), "planner", "context"
    )
    assert call.decision.action.type == "WAIT"
    assert call.decision.action.rationale == "daily plan"

    kwargs = call.kwargs
    assert kwargs["strict_graph_version"] is True
    assert kwargs["turn_namespace"] == PLANNER_TURN_NAMESPACE == "planner"
    assert kwargs["lease_owner"] == PLANNER_LEASE_OWNER == "planner-worker"
    actions = kwargs["actions"]
    assert all(action.kind == "create_task" for action in actions)
    assert [action.params["assignee"] for action in actions] == [
        plan.assignee for plan in expected_plans
    ]
    for action, plan in zip(actions, expected_plans, strict=True):
        params = action.params
        assert params["task_key"] == f"daily:{day}:{plan.assignee}:0" == plan.task_key
        assert params["assignee"] == plan.assignee
        assert params["title"] == plan.title
        assert params["priority"] == 5
        assert params["due_tick"] == day * 20 - 1
        assert params["created_by"] == "planner"
        assert params["source"] == "system"
        if plan.archetype == "talk":
            assert plan.target in FIXTURE_REFS["agents"]
            assert plan.target != plan.assignee
            assert params["title"] == f"Porozmawiaj z {plan.target}"
        else:
            assert plan.archetype == "visit"
            assert plan.target in FIXTURE_REFS["locations"]
            assert params["title"] == f"Odwiedź {plan.target}"

    ctx = call.ctx
    assert ctx.root_key == "planner"
    assert ctx.tick == tick
    assert ctx.depth == 1
    assert ctx.graph_version == 10
    assert ctx.nodes == () and ctx.edges == () and ctx.lock_tokens == {}
    # report.graph_version_before is captured before the planner commit.
    assert report.graph_version_before == 10
    assert report.graph_version_after == 11


async def test_cap_and_seeded_tasks_are_respected(tmp_path: Any) -> None:
    repo = _PlannerRepo(
        graph_version=3,
        tasks={
            "barris": [
                {"key": "daily:0:barris:0", "status": "open", "created_by": "planner"},
                {"key": "daily:0:barris:1", "status": "in_progress", "created_by": "planner"},
            ],
            "kael": [
                {"key": "t_seed_debt", "status": "open", "created_by": "world_init"},
                {"key": "t_seed_herbs", "status": "in_progress"},
                {"key": "t_seed_roof", "status": "blocked", "created_by": "narrator"},
            ],
        },
    )
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(tmp_path, repo=repo, writer=_SealWriter(), gatekeeper=gatekeeper, seed=7)
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert len(gatekeeper.calls) == 1
    actions = gatekeeper.calls[0].kwargs["actions"]
    # seed 7 day 1 would plan all three; barris is capped at >=2 open planner tasks and kael's
    # seeded/world_init tasks do not count, so only barris is skipped.
    assert [action.params["assignee"] for action in actions] == ["kael", "marta"]
    assert all(action.kind == "create_task" for action in actions)
    assert repo.open_tasks_calls[0][1] == {
        "statuses": OPEN_TASK_STATUSES,
        "limit": 200,
    }
    assert [agent for agent, _ in repo.open_tasks_calls] == ["barris", "kael", "marta"]


async def test_free_archetype_creates_no_action(tmp_path: Any) -> None:
    repo = _PlannerRepo(graph_version=4)
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(tmp_path, repo=repo, writer=_SealWriter(), gatekeeper=gatekeeper, seed=42)
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert len(gatekeeper.calls) == 1
    # seed 42 day 1: kael is a free day; barris and marta get plans.
    assert [action.params["assignee"] for action in gatekeeper.calls[0].kwargs["actions"]] == [
        "barris",
        "marta",
    ]


@pytest.mark.parametrize("tick", [1, 19, 21])
async def test_non_boundary_ticks_do_not_call_planner(tmp_path: Any, tick: int) -> None:
    repo = _PlannerRepo(graph_version=5)
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(tmp_path, repo=repo, writer=_SealWriter(), gatekeeper=gatekeeper, seed=7)
    try:
        report = await engine.run_tick(tick)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert gatekeeper.calls == []
    assert repo.open_tasks_calls == []
    assert engine.planner_errors == []
    assert report.graph_version_before == 5
    assert report.graph_version_after == 5


# --------------------------------------------------------------------------- replay idempotency


async def test_replay_same_boundary_tick_is_idempotent_by_existing_key(tmp_path: Any) -> None:
    repo = _PlannerRepo(graph_version=5)
    writer = _RecordingWriter(repo, persist=True)
    engine = _engine(
        tmp_path,
        repo=repo,
        writer=writer,
        gatekeeper=None,
        seed=42,
        fixture_refs=FIXTURE_REFS,
        runner=_FakeTurnRunner(),
    )
    try:
        first = await engine.run_tick(0)
        assert first.status == "COMMIT"
        assert first.graph_version_before == 5
        assert first.graph_version_after == 6
        assert len(writer.turns) == 1
        turn = writer.turns[0]
        assert turn.agent_key == "planner"
        assert turn.strict_graph_version is True
        assert turn.turn_id == f"session:{PLANNER_TURN_NAMESPACE}:0:planner"
        assert writer.lease_owners == [PLANNER_LEASE_OWNER]
        assert [action.kind for action in turn.actions] == ["create_task", "create_task"]
        assert sorted(writer.committed_task_keys) == ["daily:1:barris:0", "daily:1:marta:0"]
        assert repo.graph_version == 6

        second = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert second.status == "COMMIT"
    # The planner read the persisted day keys and produced no action, so no commit happened.
    assert len(writer.turns) == 1
    assert writer.replays == 0
    assert len(writer.committed_task_keys) == 2
    assert repo.graph_version == 6
    assert second.graph_version_before == 6
    assert second.graph_version_after == 6
    assert engine.planner_errors == []


async def test_replay_same_boundary_tick_replays_identical_turn_id(tmp_path: Any) -> None:
    repo = _PlannerRepo(graph_version=5)
    # No persistence into the repo task rows: the planner regenerates the same deterministic
    # action set, and the writer's turn-id ledger turns the second commit into a no-op replay.
    writer = _RecordingWriter(repo, persist=False)
    engine = _engine(
        tmp_path,
        repo=repo,
        writer=writer,
        gatekeeper=None,
        seed=42,
        fixture_refs=FIXTURE_REFS,
        runner=_FakeTurnRunner(),
    )
    try:
        first = await engine.run_tick(0)
        second = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert first.status == second.status == "COMMIT"
    assert len(writer.turns) == 1
    assert writer.replays == 1
    assert len(writer.committed_task_keys) == 2
    assert repo.graph_version == 6
    assert second.graph_version_before == 6
    assert second.graph_version_after == 6


# --------------------------------------------------------------------------- no-op switches


async def test_enable_planner_false_is_a_clean_noop(tmp_path: Any) -> None:
    repo = _PlannerRepo(graph_version=9)
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(
        tmp_path,
        repo=repo,
        writer=_SealWriter(),
        gatekeeper=gatekeeper,
        seed=7,
        enable_planner=False,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert gatekeeper.calls == []
    assert repo.open_tasks_calls == []
    assert engine.planner_errors == []
    assert report.graph_version_before == 9
    assert report.graph_version_after == 9


async def test_missing_repository_is_a_clean_noop(tmp_path: Any) -> None:
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=None,
        writer=_SealWriter(),
        gatekeeper=gatekeeper,
        seed=7,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert gatekeeper.calls == []
    assert engine.planner_errors == []
    assert report.graph_version_before == 0
    assert report.graph_version_after == 0


async def test_missing_writer_is_a_clean_noop(tmp_path: Any) -> None:
    repo = _PlannerRepo(graph_version=9)
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(
        tmp_path,
        repo=repo,
        writer=None,
        gatekeeper=gatekeeper,
        seed=7,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert gatekeeper.calls == []
    assert repo.open_tasks_calls == []
    assert engine.planner_errors == []
    assert report.graph_version_before == 9
    assert report.graph_version_after == 9


# --------------------------------------------------------------------------- failures


@pytest.mark.parametrize("error_kind", ["turn_rejected", "runtime"])
async def test_planner_failure_is_recorded_and_tick_still_commits(
    tmp_path: Any, error_kind: str
) -> None:
    repo = _PlannerRepo(graph_version=5)
    if error_kind == "turn_rejected":
        error: Exception = TurnRejected(ErrorCode.E_STALE_SNAPSHOT)
        expected = f"0: {ErrorCode.E_STALE_SNAPSHOT.value}"
    else:
        error = RuntimeError("planner boom")
        expected = repr(error)
    gatekeeper = _SpyGatekeeper(error=error, repo=repo)
    engine = _engine(tmp_path, repo=repo, writer=_SealWriter(), gatekeeper=gatekeeper, seed=7)
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert len(gatekeeper.calls) == 1
    assert engine.planner_errors == [expected]
    assert report.graph_version_before == 5
    assert report.graph_version_after == 5


async def test_open_tasks_read_failure_is_recorded_for_that_agent_only(tmp_path: Any) -> None:
    repo = _PlannerRepo(graph_version=5, fail_agents={"kael"})
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(tmp_path, repo=repo, writer=_SealWriter(), gatekeeper=gatekeeper, seed=7)
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.planner_errors == ["0: kael: RuntimeError('read failed: kael')"]
    assert len(gatekeeper.calls) == 1
    assert [action.params["assignee"] for action in gatekeeper.calls[0].kwargs["actions"]] == [
        "barris",
        "marta",
    ]


async def test_legacy_open_tasks_signature_falls_back_to_positional_call(tmp_path: Any) -> None:
    repo = _PlannerRepo(
        graph_version=5,
        tasks={"kael": [{"key": "daily:1:kael:0", "status": "open"}]},
        legacy_open_tasks=True,
    )
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(tmp_path, repo=repo, writer=_SealWriter(), gatekeeper=gatekeeper, seed=7)
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.planner_errors == []
    assert [agent for agent, _ in repo.open_tasks_calls] == ["barris", "kael", "marta"]
    assert all(kwargs == {} for _, kwargs in repo.open_tasks_calls)
    assert [action.params["assignee"] for action in gatekeeper.calls[0].kwargs["actions"]] == [
        "barris",
        "marta",
    ]


# --------------------------------------------------------------------------- fixture refs


async def test_adapter_snapshot_supplies_locations_when_fixture_refs_is_none(
    tmp_path: Any,
) -> None:
    repo = _PlannerRepo(graph_version=5)
    gatekeeper = _SpyGatekeeper(repo=repo)
    adapter = _SnapshotAdapter({"rynek": {"name": "Rynek"}, "karczma": {"name": "Karczma"}})
    engine = _engine(
        tmp_path,
        repo=repo,
        writer=_SealWriter(),
        gatekeeper=gatekeeper,
        adapter=adapter,
        seed=42,
        fixture_refs=None,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert adapter.snapshot_calls == 1
    assert len(gatekeeper.calls) == 1
    actions = gatekeeper.calls[0].kwargs["actions"]
    # D80: the snapshot supplies display names beside keys, so titles use the names.
    expected_refs = {"agents": list(AGENTS), "locations": ["rynek", "karczma"]}
    location_names = {"rynek": "Rynek", "karczma": "Karczma"}
    expected_titles = [
        "Odwiedź " + location_names[plan.target]
        for agent in sorted(AGENTS)
        if (plan := plan_daily_task(42, 1, agent, expected_refs)) is not None
    ]
    assert [action.params["title"] for action in actions] == expected_titles
    for action in actions:
        title = action.params["title"]
        assert title.startswith("Odwiedź ")
        assert title.removeprefix("Odwiedź ") in {"Rynek", "Karczma"}


async def test_null_adapter_and_failing_snapshot_produce_no_visit_tasks(tmp_path: Any) -> None:
    repo = _PlannerRepo(graph_version=5)
    gatekeeper = _SpyGatekeeper(repo=repo)
    engine = _engine(
        tmp_path,
        repo=repo,
        writer=_SealWriter(),
        gatekeeper=gatekeeper,
        adapter=NullAdapter(),
        seed=7,
        fixture_refs=None,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.planner_errors == []
    assert len(gatekeeper.calls) == 1
    actions = gatekeeper.calls[0].kwargs["actions"]
    assert len(actions) == len(AGENTS)
    assert all(action.params["title"].startswith("Porozmawiaj z ") for action in actions)

    # Seed 42 day 1 picks visit for barris and marta; without locations those plans vanish.
    no_snapshot_repo = _PlannerRepo(graph_version=5)
    no_snapshot_gate = _SpyGatekeeper(repo=no_snapshot_repo)
    no_snapshot_engine = _engine(
        tmp_path / "null",
        repo=no_snapshot_repo,
        writer=_SealWriter(),
        gatekeeper=no_snapshot_gate,
        adapter=NullAdapter(),
        seed=42,
        fixture_refs=None,
    )
    try:
        report = await no_snapshot_engine.run_tick(0)
    finally:
        no_snapshot_engine.trace.close()
    assert report.status == "COMMIT"
    assert no_snapshot_gate.calls == []
    assert no_snapshot_engine.planner_errors == []

    # A failing snapshot degrades to empty locations, never aborting the tick.
    failing_repo = _PlannerRepo(graph_version=5)
    failing_gate = _SpyGatekeeper(repo=failing_repo)
    failing_adapter = _SnapshotAdapter(
        {"rynek": {}}, supports=True, error=RuntimeError("snapshot down")
    )
    failing_engine = _engine(
        tmp_path / "failing",
        repo=failing_repo,
        writer=_SealWriter(),
        gatekeeper=failing_gate,
        adapter=failing_adapter,
        seed=7,
        fixture_refs=None,
    )
    try:
        report = await failing_engine.run_tick(0)
    finally:
        failing_engine.trace.close()
    assert report.status == "COMMIT"
    assert failing_adapter.snapshot_calls == 1
    assert failing_engine.planner_errors == []
    assert len(failing_gate.calls) == 1
    assert all(
        action.params["title"].startswith("Porozmawiaj z ")
        for action in failing_gate.calls[0].kwargs["actions"]
    )
