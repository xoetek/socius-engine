"""D56-T2: ``socius bench`` rows carry the shared society block and graph shape."""

from __future__ import annotations

from datetime import UTC, datetime

from socius_engine.cli.commands import bench
from socius_engine.domain import AgentTurnReport, RoutineRecord, TickReport


def _report() -> TickReport:
    return TickReport(
        session_id="bench",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="a", action_type="WAIT"),),
        cognitive_active=1,
        deferred_turns=1,
        activation_ratio=0.5,
        routine=(RoutineRecord(tick_id=0, agent_id="b", routine_kind="rest"),),
        trace_id="bench:0",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


def test_summary_row_carries_society_block_and_injected_trust_graph() -> None:
    row = bench._summary_row(
        commit="abc",
        dirty=False,
        scenario="demo",
        config="graphrag",
        ablation="",
        seed=1,
        horizon=1,
        reports=[_report()],
        agent_ticks=2,
        batched=True,
        structured_mode="json_schema",
        notes="",
        consistency_ok=True,
        provider="mock",
        model="scripted-inference",
        hardware="hw",
        trust_graph={"nodes": 4, "edges": 3, "source": "test graph"},
    )
    society = row["society"]
    assert society["turns_per_tick"] == 1.0
    assert society["activation_routine"]["mean_activation_ratio"] == 0.5
    assert society["activation_routine"]["routine_per_tick"] == [1]
    assert society["trust_graph"]["available"] is True
    assert society["trust_graph"]["nodes"] == 4
    assert society["trust_graph"]["edges"] == 3
    assert society["speech"]["utterances"] == 0
    # existing honesty fields are untouched
    assert row["activation_ratio"] == 0.5
    assert row["system2"]["enabled"] is False


def test_summary_row_society_unavailable_without_graph_shape() -> None:
    row = bench._summary_row(
        commit="abc",
        dirty=False,
        scenario="demo",
        config="graphrag",
        ablation="",
        seed=1,
        horizon=1,
        reports=[_report()],
        agent_ticks=2,
        batched=False,
        structured_mode="none",
        notes="",
        consistency_ok=True,
        provider="mock",
        model="scripted-inference",
        hardware="hw",
    )
    assert row["society"]["trust_graph"]["available"] is False
    assert row["society"]["trust_graph"]["source"] == "unavailable_from_reports_alone"
