"""D39-T3: engine-initiated per-tick character updates through the gatekeeper."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from socius_engine.domain import (
    ActivationPlan,
    AgentTurnReport,
    CognitiveState,
    CompleteTask,
    DispatchCommand,
    ErrorCode,
    SpeakTo,
    TurnRejected,
)
from socius_engine.domain.character import character_needs_tick
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.orchestrator.activation import ActivationScheduler, AgentSignals
from socius_engine.orchestrator.gatekeeper import turn_id_for
from socius_engine.orchestrator.tick_engine import (
    CHARACTER_LEASE_OWNER,
    CHARACTER_TURN_NAMESPACE,
)
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

AGENTS = ("marta", "kael", "barris")  # deliberately unsorted: the update loop must sort keys


class _FakeRepo:
    """Repo-backed engine stand-in: activation signals, world state, agent core."""

    def __init__(
        self,
        agents: Mapping[str, Mapping[str, Any]],
        *,
        graph_version: int = 7,
    ) -> None:
        self.agents = {key: dict(props) for key, props in agents.items()}
        self.graph_version = graph_version
        self.agent_core_reads: list[str] = []

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": key,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
            }
            for key in sorted(self.agents)
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"tick": 0, "graph_version": self.graph_version, "seed": 1337}

    async def agent_core(self, agent_key: str, *, neighbour_cap: int = 16) -> dict[str, Any]:
        self.agent_core_reads.append(agent_key)
        props = self.agents.get(agent_key)
        return {
            "agent": dict(props) if props is not None else None,
            "location": None,
            "neighbours": [],
        }


class _NoAgentCoreRepo:
    """Fake repo with signals/world_state but no ``agent_core`` (harness-only path)."""

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return [
            {
                "agent": key,
                "last_think_tick": 0,
                "next_think_tick": 0,
                "task_due_in": None,
                "mood_delta": 0.0,
                "co_located": 0,
            }
            for key in sorted(AGENTS)
        ]

    async def world_state(self) -> dict[str, Any]:
        return {"graph_version": 0}


class _PlanScheduler(ActivationScheduler):
    """Return an explicit ACTIVE/deferred plan so the test controls turn vs asleep."""

    def __init__(self, active: Sequence[str], deferred: Sequence[str]) -> None:
        super().__init__()
        self._active = tuple(active)
        self._deferred = tuple(deferred)

    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[Any],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        state = {
            agent: (CognitiveState.ACTIVE if agent in self._active else CognitiveState.ASLEEP)
            for agent in agents
        }
        return ActivationPlan(
            state=state,
            active=self._active,
            deferred=self._deferred,
            stats={},
            reasons={},
        )


@dataclass
class _CharCall:
    ctx: Any
    decision: Any
    kwargs: dict[str, Any]


class _SpyGatekeeper:
    """Records every ``commit_turn`` call; optionally rejects selected agents."""

    def __init__(
        self,
        *,
        reject: set[str] | None = None,
        order: list[str] | None = None,
    ) -> None:
        self.calls: list[_CharCall] = []
        self.reject = set(reject or ())
        self.order = order if order is not None else []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append(_CharCall(ctx=ctx, decision=decision, kwargs=dict(kwargs)))
        self.order.append(f"char:{decision.agent_id}")
        if decision.agent_id in self.reject:
            raise TurnRejected(ErrorCode.E_STALE_SNAPSHOT)
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id="char-turn",
                graph_version_after=int(ctx.graph_version) + 1,
            )
        )


class _FakeWriter:
    def __init__(self, order: list[str] | None = None) -> None:
        self.order = order if order is not None else []
        self.sealed: list[int] = []

    async def seal_tick(self, tick: int) -> None:
        self.sealed.append(tick)
        self.order.append("seal")


class _FakeTurnRunner:
    """Serial S1 runner stand-in carrying a spy gatekeeper and per-agent commands."""

    def __init__(
        self,
        gatekeeper: Any,
        commands: Mapping[str, DispatchCommand] | None = None,
        order: list[str] | None = None,
    ) -> None:
        self.gatekeeper = gatekeeper
        self.commands = dict(commands or {})
        self.order = order if order is not None else []
        self.turns: list[str] = []

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[Any] = (),
    ) -> Any:
        self.turns.append(agent_id)
        self.order.append(f"turn:{agent_id}")
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=self.commands.get(agent_id))


def _command(agent_id: str, action: Any, *, tick: int = 0) -> DispatchCommand:
    decision_id = uuid4()
    return DispatchCommand(
        command_id=uuid4(),
        tick_id=tick,
        session_id="session",
        agent_id=agent_id,
        decision_id=decision_id,
        action=action,
        commit_tx_id="tx",
        graph_version=0,
        issued_at=datetime.now(UTC),
        idempotency_key=hashlib.sha256(str(decision_id).encode()).hexdigest(),
    )


def _initial_agents() -> dict[str, dict[str, Any]]:
    return {
        "kael": {"mood": 0.6, "energy": 0.8, "version": 3, "updated_tick": 2},
        "barris": {"mood": -0.2, "energy": 0.55, "version": 5, "updated_tick": 4},
        "marta": {"mood": 0.4, "energy": 0.9, "version": 2, "updated_tick": 1},
    }


def _engine(
    tmp_path: Any,
    *,
    repo: Any,
    gatekeeper: _SpyGatekeeper,
    scheduler: ActivationScheduler,
    writer: Any | None,
    commands: Mapping[str, DispatchCommand] | None = None,
    order: list[str] | None = None,
) -> TickEngine:
    runner = _FakeTurnRunner(gatekeeper, commands, order)
    return TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=42,
        agents=list(AGENTS),
        scheduler=scheduler,
        repository=repo,
        writer=writer,
        session_id="session",
        turn_runner=runner,
    )


async def test_character_update_commits_for_all_agents_with_c2_params_and_gatekeeper_contract(
    tmp_path: Any,
) -> None:
    order: list[str] = []
    repo = _FakeRepo(_initial_agents(), graph_version=7)
    gatekeeper = _SpyGatekeeper(order=order)
    writer = _FakeWriter(order=order)
    commands = {
        # Committed SPEAK_TO names marta (asleep) as the target; handle form must be stripped.
        "kael": _command(
            "kael",
            SpeakTo(
                type="SPEAK_TO",
                target_agent_id="a:marta",
                dialogue="hej",
                rationale="test",
            ),
        ),
        # Committed COMPLETE_TASK by barris (active).
        "barris": _command(
            "barris",
            CompleteTask(type="COMPLETE_TASK", task_id="t:x", outcome="SUCCESS", rationale="test"),
        ),
    }
    engine = _engine(
        tmp_path,
        repo=repo,
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael", "barris"), deferred=("marta",)),
        writer=writer,
        commands=commands,
        order=order,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert engine.character_errors == []
    # Both ACTIVE and ASLEEP agents are updated, in sorted key order.
    assert [c.decision.agent_id for c in gatekeeper.calls] == ["barris", "kael", "marta"]
    assert repo.agent_core_reads == ["barris", "kael", "marta", "barris", "kael", "marta"]

    initial = _initial_agents()
    expected_params = {
        "kael": character_needs_tick(
            0.6,
            0.8,
            0.5,
            0.5,
            was_active=True,
            spoke_target_of_agent=False,
            completed_task_by_agent=False,
            spoke_involved=True,
            began_task=False,
            completed_task=False,
            is_night=True,
        ),
        "barris": character_needs_tick(
            -0.2,
            0.55,
            0.5,
            0.5,
            was_active=True,
            spoke_target_of_agent=False,
            completed_task_by_agent=True,
            spoke_involved=False,
            began_task=False,
            completed_task=True,
            is_night=True,
        ),
        "marta": character_needs_tick(
            0.4,
            0.9,
            0.5,
            0.5,
            was_active=False,
            spoke_target_of_agent=True,
            completed_task_by_agent=False,
            spoke_involved=True,
            began_task=False,
            completed_task=False,
            is_night=True,
        ),
    }
    # Tick 0 is a night tick (hour 0 falls in the 21..05 window): ACTIVE decays by 0.03 and
    # ASLEEP recovers by 0.06 under the D97-D6 circadian rule.
    assert expected_params["kael"][1] == 0.77
    assert expected_params["barris"][1] == 0.52
    assert expected_params["marta"][1] == 0.96
    # SPEAK_TO target and COMPLETE_TASK agent each get the +0.15 mood term.
    assert expected_params["marta"][2] == 0.13  # 0.4 - 0.02 + 0.15
    assert expected_params["barris"][2] == 0.16  # -0.2 + 0.01 + 0.15
    assert expected_params["kael"][2] == -0.03  # 0.6 - 0.03 drift only

    for call in gatekeeper.calls:
        agent = call.decision.agent_id
        kwargs = call.kwargs
        assert kwargs["strict_graph_version"] is False
        assert kwargs["turn_namespace"] == CHARACTER_TURN_NAMESPACE == "char"
        assert kwargs["lease_owner"] == CHARACTER_LEASE_OWNER == "char-worker"
        assert call.decision.session_id == "session"
        assert call.decision.tick_id == 0
        assert call.decision.action.type == "WAIT"
        assert (
            turn_id_for(call.decision, namespace=kwargs["turn_namespace"])
            == f"session:char:0:{agent}"
        )
        actions = kwargs["actions"]
        assert len(actions) == 1
        assert actions[0].kind == "character_tick"
        mood_prime, energy_prime, mood_delta, social_prime, purpose_prime = expected_params[agent]
        assert actions[0].params == {
            "mood": mood_prime,
            "energy": energy_prime,
            "mood_delta": mood_delta,
            "social": social_prime,
            "purpose": purpose_prime,
        }
        # expected_version comes from the per-node lock token carrying the current version.
        lock = call.ctx.lock_tokens[f"Agent:{agent}"]
        assert lock.version == initial[agent]["version"]
        assert lock.updated_tick == initial[agent]["updated_tick"]
        assert call.ctx.graph_version == 7

    # S1 turns run first, then all character commits, then the tick seal.
    assert all(order.index(f"turn:{a}") < order.index("char:barris") for a in ("kael", "barris"))
    assert order[-4:] == ["char:barris", "char:kael", "char:marta", "seal"]
    assert writer.sealed == [0]


async def test_character_decision_identity_is_deterministic(tmp_path: Any) -> None:
    first_gate = _SpyGatekeeper()
    second_gate = _SpyGatekeeper()
    for gate in (first_gate, second_gate):
        engine = _engine(
            tmp_path,
            repo=_FakeRepo(_initial_agents()),
            gatekeeper=gate,
            scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
            writer=_FakeWriter(),
        )
        try:
            await engine.run_tick(4)
        finally:
            engine.trace.close()
    first_decisions = [
        (str(c.decision.decision_id), str(c.decision.context_id)) for c in first_gate.calls
    ]
    second_decisions = [
        (str(c.decision.decision_id), str(c.decision.context_id)) for c in second_gate.calls
    ]
    assert first_decisions == second_decisions
    assert len(first_decisions) == 3


async def test_turn_rejected_for_one_agent_is_recorded_and_tick_still_completes(
    tmp_path: Any,
) -> None:
    gatekeeper = _SpyGatekeeper(reject={"kael"})
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(_initial_agents()),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=_FakeWriter(),
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert [c.decision.agent_id for c in gatekeeper.calls] == ["barris", "kael", "marta"]
    assert len(engine.character_errors) == 1
    assert "kael" in engine.character_errors[0]
    assert ErrorCode.E_STALE_SNAPSHOT.value in engine.character_errors[0]


async def test_missing_repository_is_a_clean_noop(tmp_path: Any) -> None:
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=None,
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=None,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert gatekeeper.calls == []
    assert engine.character_errors == []


async def test_missing_writer_is_a_clean_noop(tmp_path: Any) -> None:
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_FakeRepo(_initial_agents()),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=None,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert gatekeeper.calls == []
    assert engine.character_errors == []


async def test_fake_repo_without_agent_core_is_a_clean_noop(tmp_path: Any) -> None:
    gatekeeper = _SpyGatekeeper()
    engine = _engine(
        tmp_path,
        repo=_NoAgentCoreRepo(),
        gatekeeper=gatekeeper,
        scheduler=_PlanScheduler(active=("kael",), deferred=("barris", "marta")),
        writer=_FakeWriter(),
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()
    assert report.status == "COMMIT"
    assert gatekeeper.calls == []
    assert engine.character_errors == []
