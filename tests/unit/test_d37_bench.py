"""D37-T3/T4: honest benchmark matrix helpers (dirty stamp, plan, fixture agents, S2 label)."""

from __future__ import annotations

import csv
import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from socius_engine.cli.commands import bench
from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.config import Settings
from socius_engine.domain import AgentTurnReport, TickReport
from socius_engine.simulation.worldgen import generate_fixture

BENCH_SOURCE = (
    Path(__file__).resolve().parents[2] / "src" / "socius_engine" / "cli" / "commands" / "bench.py"
)


def _tick_report(
    *,
    tick: int = 0,
    active: int = 2,
    duration_ms: int = 100,
    agents: tuple[AgentTurnReport, ...] = (),
) -> TickReport:
    return TickReport(
        session_id="bench",
        tick_id=tick,
        status="COMMIT",
        rng_seed=7,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        cognitive_active=active,
        tick_duration_ms=duration_ms,
        agents=agents,
        trace_id=f"bench:{tick}",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


# --- T3: dirty stamp excludes results/traces only ------------------------------


def test_dirty_flags_harness_edits_and_excludes_only_results_and_traces(monkeypatch):
    calls: list[tuple[str, ...]] = []

    def fake_git(*args: str) -> str:
        calls.append(args)
        return " M benchmarks/harness/metrics.py"

    monkeypatch.setattr(bench, "_git", fake_git)

    assert bench._dirty() is True
    assert len(calls) == 1
    args = calls[0]
    assert "status" in args
    assert "--porcelain" in args
    assert ":(exclude)benchmarks/results" in args
    assert ":(exclude)traces" in args
    # Excluding the whole benchmarks tree would silently hide harness edits.
    assert ":(exclude)benchmarks" not in args


def test_dirty_is_false_when_git_reports_clean_tree(monkeypatch):
    captured: dict[str, tuple[str, ...]] = {}

    def fake_git(*args: str) -> str:
        captured["args"] = args
        return ""

    monkeypatch.setattr(bench, "_git", fake_git)

    assert bench._dirty() is False
    args = captured["args"]
    assert ":(exclude)benchmarks/results" in args
    assert ":(exclude)traces" in args
    assert ":(exclude)benchmarks" not in args


def test_dirty_real_repo_counts_harness_but_not_results_or_traces(tmp_path, monkeypatch):
    if shutil.which("git") is None:
        pytest.skip("git not available")

    def run_git(*args: str) -> None:
        subprocess.run(
            ["git", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        )

    run_git("init", "-q")
    run_git("config", "user.email", "test@example.com")
    run_git("config", "user.name", "Test")
    harness = tmp_path / "benchmarks" / "harness" / "probe.py"
    results = tmp_path / "benchmarks" / "results" / "probe.json"
    trace = tmp_path / "traces" / "probe.jsonl"
    for path in (harness, results, trace):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("original\n", encoding="utf-8")
    run_git("add", "-A")
    run_git("commit", "-qm", "fixture")

    monkeypatch.chdir(tmp_path)
    assert bench._dirty() is False

    harness.write_text("changed\n", encoding="utf-8")
    assert bench._dirty() is True
    harness.write_text("original\n", encoding="utf-8")

    results.write_text("changed\n", encoding="utf-8")
    assert bench._dirty() is False
    results.write_text("original\n", encoding="utf-8")

    trace.write_text("changed\n", encoding="utf-8")
    assert bench._dirty() is False


# --- T3: plan honours every scenario ------------------------------------------


def test_build_plan_single_scenario_matches_legacy_order():
    plan = bench._build_plan(
        ["demo"],
        ["graphrag", "vector"],
        [1, 2],
        [5],
        ["batching"],
    )
    assert plan == [
        ("demo", "graphrag", 1, 5, ""),
        ("demo", "graphrag", 2, 5, ""),
        ("demo", "vector", 1, 5, ""),
        ("demo", "vector", 2, 5, ""),
        ("demo", "graphrag", 1, 5, "batching"),
        ("demo", "graphrag", 2, 5, "batching"),
    ]


def test_build_plan_honours_every_scenario():
    plan = bench._build_plan(
        ["demo", "scale"],
        ["graphrag", "vector"],
        [1],
        [5],
        ["batching"],
    )
    assert len(plan) == 6
    assert {row[0] for row in plan} == {"demo", "scale"}
    assert plan == [
        ("demo", "graphrag", 1, 5, ""),
        ("demo", "vector", 1, 5, ""),
        ("demo", "graphrag", 1, 5, "batching"),
        ("scale", "graphrag", 1, 5, ""),
        ("scale", "vector", 1, 5, ""),
        ("scale", "graphrag", 1, 5, "batching"),
    ]


# --- T3: fixture-derived agents -----------------------------------------------


def test_agents_from_fixture_demo_uses_fixture_order():
    fixture = load_world_fixture("demo", seed=1)
    assert bench._agents_from_fixture(fixture) == [agent.key for agent in fixture.agents]


def test_agents_from_fixture_generated_never_falls_back_to_demo_roster():
    fixture = generate_fixture(4, seed=7)
    keys = bench._agents_from_fixture(fixture)
    assert keys == ["agent_0000", "agent_0001", "agent_0002", "agent_0003"]
    assert keys != ["kael", "barris", "marta"]


# --- T3: honest model/system2/consistency fields ------------------------------


def test_system2_block_is_disabled_and_explained():
    block = bench._system2_block()
    assert block["enabled"] is False
    assert isinstance(block["note"], str)
    assert "System 2" in block["note"]
    assert "out of scope" in block["note"]


def test_model_label_names_the_actual_backend():
    settings = Settings(llm_model_alias="qwen2.5-7b-instruct")
    assert bench._model_label("mock", settings) == "scripted-inference"
    assert bench._model_label("external", settings) == "qwen2.5-7b-instruct"


def test_summary_row_emits_honesty_fields_from_arguments():
    reports = [
        _tick_report(
            tick=0,
            active=2,
            agents=(
                AgentTurnReport(agent_id="a", action_type="WAIT", attempts=1, context_tokens=400),
                AgentTurnReport(
                    agent_id="b",
                    action_type="WAIT",
                    attempts=1,
                    context_tokens=200,
                    degraded=True,
                ),
            ),
        )
    ]
    row = bench._summary_row(
        commit="abc123",
        dirty=False,
        scenario="generated-4",
        config="graphrag",
        ablation="",
        seed=7,
        horizon=2,
        reports=reports,
        agent_ticks=8,
        batched=True,
        structured_mode="json_schema",
        notes="",
        consistency_ok=False,
        provider="mock",
        model=bench._model_label("mock", None),
        hardware="test-hw",
    )

    # False stays False: the row never hard-codes a clean consistency result.
    assert row["consistency_ok"] is False
    assert row["scenario"] == "generated-4"
    assert row["agent_ticks"] == 8
    assert row["activation_ratio"] == 0.25
    assert row["ablation"] == "-"
    assert row["degraded"] == 1
    assert row["context_tokens_mean"] == 300.0
    assert row["system2"] == bench._system2_block()
    assert row["system2"]["enabled"] is False
    assert row["model"] == "scripted-inference"
    assert row["provider"] == "mock"


def test_write_csv_serialises_structured_cells_as_compact_json(tmp_path):
    row = {
        "config": "graphrag",
        "system2": bench._system2_block(),
        "flag": False,
        "n": 3,
    }
    path = tmp_path / "summary.csv"
    bench._write_csv([row], path)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "config,system2,flag,n"
    parsed = next(csv.DictReader(lines))
    assert json.loads(parsed["system2"]) == bench._system2_block()
    assert parsed["config"] == "graphrag"
    assert parsed["flag"] == "False"
    assert parsed["n"] == "3"


# --- T3: source-level guards --------------------------------------------------


def test_bench_source_has_no_hardcoded_consistency_true_and_uses_checker():
    source = BENCH_SOURCE.read_text(encoding="utf-8")
    assert '"consistency_ok": True' not in source
    assert "ConsistencyChecker" in source
    assert "load_world_fixture" in source
    assert "scenarios[0]" not in source
