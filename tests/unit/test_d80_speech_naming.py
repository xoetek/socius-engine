"""D80: id-leakage guards for planner titles and FAKT subject/object rendering."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

from socius_engine.domain import AgentTurnReport
from socius_engine.domain.day_clock import plan_daily_task
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.orchestrator import ContextBuilder, EventQueue, TickEngine
from socius_engine.telemetry import TraceWriter

AGENTS = ("marta", "kael", "barris")
AGENT_NAMES = {"marta": "Marta", "kael": "Kael", "barris": "Barris"}
LOCATION_NAMES = {"rynek": "Rynek", "karczma": "Karczma"}


# -- FAKT subject/object display names -----------------------------------------


def _fact_context(*, names: bool = True, unauthorised: bool = False) -> GraphContext:
    agent_props: dict[str, Any] = {"visibility": "PUBLIC"}
    location_props: dict[str, Any] = {"visibility": "PUBLIC"}
    if names:
        agent_props["name"] = "Kael"
        location_props["name"] = "Karczma pod Lipą"
    nodes = [
        GraphNode(key="agent_0000", label="Agent", props=agent_props),
        GraphNode(key="loc_0000", label="Location", props=location_props),
        GraphNode(
            key="fact_0000",
            label="Fact",
            props={
                "subject_key": "agent_0000",
                "predicate": "JEST_W",
                "object_key": "loc_0000",
                "confidence": 0.9,
                "truth": "objective",
                "visibility": "PUBLIC",
                "source": "llm",
                "observed_tick": 1,
            },
        ),
    ]
    if unauthorised:
        nodes.append(
            GraphNode(
                key="secret_0000",
                label="Agent",
                props={"name": "Tajny", "visibility": "SECRET"},
            )
        )
        nodes.append(
            GraphNode(
                key="fact_secret",
                label="Fact",
                props={
                    "subject_key": "secret_0000",
                    "predicate": "ZNA",
                    "object_key": "loc_0000",
                    "confidence": 0.9,
                    "truth": "objective",
                    "visibility": "PUBLIC",
                    "source": "llm",
                    "observed_tick": 1,
                },
            )
        )
    return GraphContext(
        root_key="agent_0000",
        tick=1,
        depth=1,
        graph_version=0,
        nodes=tuple(nodes),
        edges=(),
    )


def test_fakt_line_renders_display_names_in_subject_and_object_fields() -> None:
    built = ContextBuilder(budget_tokens=3200).build(_fact_context(), agent_key="agent_0000")
    line = next(x for x in built.text.splitlines() if x.startswith("FAKT fact_0000|"))
    fields = line.split("|")
    assert fields[0] == "FAKT fact_0000"
    assert "s=a:agent_0000 (Kael)" in fields
    assert "o=Karczma pod Lipą" in fields
    assert "loc_0000" not in line
    assert "p=JEST_W" in fields


def test_fakt_line_falls_back_to_raw_keys_when_names_are_absent() -> None:
    built = ContextBuilder(budget_tokens=3200).build(
        _fact_context(names=False), agent_key="agent_0000"
    )
    line = next(x for x in built.text.splitlines() if x.startswith("FAKT fact_0000|"))
    assert "|s=a:agent_0000|" in line
    assert "|o=loc_0000|" in line


def test_fakt_line_never_resolves_an_unauthorised_node_name() -> None:
    built = ContextBuilder(budget_tokens=3200).build(
        _fact_context(unauthorised=True), agent_key="agent_0000"
    )
    line = next(x for x in built.text.splitlines() if x.startswith("FAKT fact_secret|"))
    assert "|s=secret_0000|" in line
    assert "Tajny" not in line
    assert "|o=Karczma pod Lipą|" in line


# -- planner refs carry snapshot display names ---------------------------------


class _PlannerRepo:
    def __init__(self, *, graph_version: int = 5) -> None:
        self.graph_version = graph_version

    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []

    async def world_state(self) -> dict[str, Any]:
        return {"tick": 0, "graph_version": self.graph_version, "seed": 1337}

    async def open_tasks(self, agent_key: str, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return []


@dataclass
class _PlannerCall:
    ctx: Any
    decision: Any
    kwargs: dict[str, Any]


class _SpyGatekeeper:
    def __init__(self, repo: _PlannerRepo) -> None:
        self.calls: list[_PlannerCall] = []
        self.repo = repo

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append(_PlannerCall(ctx=ctx, decision=decision, kwargs=dict(kwargs)))
        self.repo.graph_version += 1
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id=f"{decision.session_id}:planner:{decision.tick_id}:{decision.agent_id}",
                graph_version_after=int(ctx.graph_version) + 1,
            )
        )


class _SealWriter:
    def __init__(self) -> None:
        self.sealed: list[int] = []

    async def seal_tick(self, tick: int) -> None:
        self.sealed.append(tick)


class _FakeTurnRunner:
    def __init__(self, gatekeeper: Any) -> None:
        self.gatekeeper = gatekeeper
        self.turns: list[tuple[str, int]] = []

    async def run(self, agent_id: str, tick_id: int, *, observations: Sequence[Any] = ()) -> Any:
        self.turns.append((agent_id, tick_id))
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=None)


class _NamedSnapshotAdapter:
    def __init__(
        self,
        *,
        agents: Mapping[str, Any],
        locations: Mapping[str, Any],
    ) -> None:
        self.capabilities = SimpleNamespace(supports_world_snapshot=True)
        self.agents = dict(agents)
        self.locations = dict(locations)
        self.snapshot_calls = 0

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        return ()

    async def get_world_snapshot(self) -> Any:
        self.snapshot_calls += 1
        return SimpleNamespace(
            tick=0,
            agents=dict(self.agents),
            locations=dict(self.locations),
            edges=(),
        )

    async def apply_actions(self, tick: int, commands: Sequence[Any]) -> Sequence[str]:
        return []


async def test_snapshot_names_reach_planner_titles_not_raw_keys(tmp_path: Any) -> None:
    """Seed 24 day 1 plans talk (barris->marta, marta->barris) and visit (kael->rynek)."""
    repo = _PlannerRepo()
    gatekeeper = _SpyGatekeeper(repo)
    adapter = _NamedSnapshotAdapter(
        agents={key: {"name": name} for key, name in AGENT_NAMES.items()},
        locations={key: {"name": name} for key, name in LOCATION_NAMES.items()},
    )
    engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=TraceWriter(tmp_path / "trace.jsonl"),
        session_seed=24,
        agents=list(AGENTS),
        repository=repo,
        writer=_SealWriter(),
        session_id="session",
        turn_runner=_FakeTurnRunner(gatekeeper),
        fixture_refs=None,
        enable_planner=True,
    )
    try:
        report = await engine.run_tick(0)
    finally:
        engine.trace.close()

    assert report.status == "COMMIT"
    assert adapter.snapshot_calls == 1
    assert engine.planner_errors == []
    assert len(gatekeeper.calls) == 1

    # Raw-key plans give the deterministic targets; the titles must use the display names.
    raw_refs = {"agents": list(AGENTS), "locations": sorted(LOCATION_NAMES)}
    expected_refs = {
        "agents": [{"key": key, "name": name} for key, name in sorted(AGENT_NAMES.items())],
        "locations": [{"key": key, "name": name} for key, name in sorted(LOCATION_NAMES.items())],
    }
    agent_names = {**AGENT_NAMES, **LOCATION_NAMES}
    expected_titles: list[str] = []
    for agent in sorted(AGENTS):
        raw_plan = plan_daily_task(24, 1, agent, raw_refs)
        named_plan = plan_daily_task(24, 1, agent, expected_refs)
        assert raw_plan is not None and named_plan is not None
        assert raw_plan.archetype == named_plan.archetype
        assert raw_plan.target == named_plan.target
        assert raw_plan.target is not None
        if raw_plan.archetype == "talk":
            expected_titles.append("Porozmawiaj z kimś")
        else:
            expected_titles.append("Odwiedź " + agent_names[raw_plan.target])

    actions = gatekeeper.calls[0].kwargs["actions"]
    titles = [action.params["title"] for action in actions]
    assert titles == expected_titles
    assert titles == ["Porozmawiaj z kimś", "Odwiedź Rynek", "Porozmawiaj z kimś"]
    for title in titles:
        for raw_key in (*AGENT_NAMES, *LOCATION_NAMES):
            assert raw_key not in title

    # The cached fixture refs record stays JSON-safe and carries the names beside the keys.
    cached = engine.last_fixture_refs
    assert isinstance(cached, dict)
    assert cached["locations"] == [
        {"key": "rynek", "name": "Rynek"},
        {"key": "karczma", "name": "Karczma"},
    ]
    assert all(isinstance(entry, (str, dict)) for entry in cached["agents"])
