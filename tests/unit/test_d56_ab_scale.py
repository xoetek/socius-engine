"""D56-T3/T4 harness pieces: fixture resolution, budget shaping and scale knob (pure unit tests)."""

from __future__ import annotations

import argparse
import inspect
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness import scale
from benchmarks.harness.ab_external import (
    WORLD,
    _matrix_entries,
    _meters_total_tokens,
    _resolve_fixture,
    _scenario_effects,
    _scenario_label,
    _summary_metrics,
    _summary_result,
    _summary_shaping,
)

from socius_engine.domain import (
    AgentTurnReport,
    RoutineRecord,
    TickReport,
    WorldFixture,
)
from socius_engine.orchestrator import ActivationScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
SCALE_20 = REPO_ROOT / "scenarios" / "scale-20.json"


class _FakeMeter:
    """Minimal usage meter exposing only ``snapshot()`` (no provider, no network)."""

    def __init__(self, total_tokens: int | None, *, calls: int = 1) -> None:
        self._total_tokens = total_tokens
        self._calls = calls

    def snapshot(self) -> dict[str, Any]:
        return {
            "calls": self._calls,
            "attempts": self._calls,
            "prompt_tokens": None,
            "completion_tokens": None,
            "total_tokens": self._total_tokens,
            "tokens_reported": self._total_tokens is not None,
        }


def test_resolve_fixture_and_scenario_label() -> None:
    assert _resolve_fixture("", 42) == WORLD
    assert _scenario_label("", WORLD, 42) == "demo-42"
    assert _scenario_label("demo", WORLD, 42) == "demo-42"

    fixture_path = _resolve_fixture("scenarios/scale-20.json", 42)
    assert fixture_path.resolve() == SCALE_20.resolve()
    assert _scenario_label("scenarios/scale-20.json", fixture_path, 42) == "scale-20-42"
    fixture = WorldFixture.model_validate_json(fixture_path.read_text(encoding="utf-8"))
    assert len(fixture.agents) == 20


def test_scenario_effects_works_on_scale_20_fixture() -> None:
    effects = _scenario_effects(SCALE_20)
    fixture = WorldFixture.model_validate_json(SCALE_20.read_text(encoding="utf-8"))
    assert effects["intended_task"] == fixture.tasks[0].key
    assert effects["intended_fact"] == fixture.facts[0].key
    assert fixture.tasks[0].key in effects["tasks"]
    assert fixture.facts[0].key in effects["facts"]
    assert set(effects["movement"]) == {"connections", "initial_locations"}
    assert effects["movement"]["initial_locations"]
    assert effects["movement"]["connections"]


def test_summary_shaping_budget_under_over_and_none() -> None:
    reports = [SimpleNamespace(agents=())]
    metrics: dict[str, Any] = {"degraded": 0, "turns": 1, "conflict_retry": 0}

    under = _summary_shaping(
        reports=reports,
        ticks_requested=1,
        metrics=metrics,
        meters=[_FakeMeter(40)],
        wall_s=1.0,
        declared_budget_tokens=100,
    )
    assert under["declared_budget_tokens"] == 100
    assert under["budget_tokens_used"] == 40
    assert under["budget_ok"] is True
    assert under["incomplete"] is False
    assert under["incomplete_reason"] is None

    over = _summary_shaping(
        reports=reports,
        ticks_requested=1,
        metrics=metrics,
        meters=[_FakeMeter(150)],
        wall_s=1.0,
        declared_budget_tokens=100,
    )
    assert over["declared_budget_tokens"] == 100
    assert over["budget_tokens_used"] == 150
    assert over["budget_ok"] is False
    assert over["incomplete"] is True
    assert over["incomplete_reason"] is not None
    assert "token budget exceeded" in over["incomplete_reason"]

    unbudgeted = _summary_shaping(
        reports=reports,
        ticks_requested=1,
        metrics=metrics,
        meters=[_FakeMeter(150)],
        wall_s=1.0,
    )
    assert unbudgeted["declared_budget_tokens"] is None
    assert unbudgeted["budget_tokens_used"] == 150
    assert unbudgeted["budget_ok"] is True
    assert unbudgeted["incomplete"] is False


def test_meters_total_tokens_sums_known_and_returns_none_when_unreported() -> None:
    assert _meters_total_tokens([_FakeMeter(10), _FakeMeter(20)]) == 30
    assert _meters_total_tokens([_FakeMeter(None), _FakeMeter(None)]) is None
    assert _meters_total_tokens([]) is None
    assert _meters_total_tokens([_FakeMeter(None), _FakeMeter(25)]) == 25


def test_summary_result_additive_keys_preserve_previous_summary() -> None:
    report = TickReport(
        session_id="d56-summary",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="agent_0000", action_type="WAIT"),),
        routine=(
            RoutineRecord(
                tick_id=0,
                agent_id="agent_0001",
                routine_kind="rest",
            ),
        ),
        cognitive_active=1,
        deferred_turns=1,
        activation_ratio=0.5,
        tick_duration_ms=5,
        trace_id="trace-d56-summary",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    metrics = _summary_metrics([report])
    args = argparse.Namespace(
        arm="B_d56",
        ticks=1,
        seed=42,
        s2=False,
        context_tokens=1200,
        ttft_deadline_ms=30_000,
        pause=0.0,
        planner=True,
    )
    settings = SimpleNamespace(
        llm_base_url="https://api.deepseek.com/v1",
        llm_system2_base_url="https://api.deepseek.com/v1",
        llm_max_retries=2,
        llm_timeout_ms=60_000,
    )
    caps = SimpleNamespace(
        model="deepseek-flash",
        supports_json_schema=True,
        supports_json_object=False,
        supports_grammar=False,
    )
    s2_caps = SimpleNamespace(
        model="deepseek-flash-s2",
        supports_json_schema=True,
        supports_json_object=False,
        supports_grammar=False,
    )
    roster = ["agent_0000", "agent_0001"]
    summary = _summary_result(
        args=args,
        settings=settings,
        caps=caps,
        s2_caps=s2_caps,
        model_resolved={"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
        s2_resolved={"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
        s2_committed=[],
        synthesizer=None,
        reports=[report],
        dialogue=[],
        capture=False,
        capture_prompts=False,
        excerpt_chars=0,
        reset_verified=True,
        wall=12.345,
        database="neo4j",
        trace_path=Path("trace.jsonl"),
        metrics=metrics,
        meters=[_FakeMeter(50)],
        commit="a" * 40,
        dirty=False,
        command="cmd",
        timestamp="2026-01-01T00:00:00+00:00",
        agents=roster,
        scenario="scale-20-42",
        batch_size=16,
        declared_budget_tokens=100,
    )

    previous_keys = {
        "arm",
        "commit",
        "dirty",
        "command",
        "timestamp",
        "ticks_requested",
        "ticks_completed",
        "seed",
        "agents",
        "scenario",
        "provider",
        "endpoint",
        "model",
        "model_resolved",
        "capabilities",
        "s2",
        "capture_rejections",
        "capture_prompts",
        "prompt_sidecar",
        "rejection_excerpt_chars",
        "max_context_tokens",
        "max_decision_tokens",
        "retries",
        "ttft_deadline_ms",
        "timeout_ms",
        "reset_verified",
        "wall_s",
        "pause_s",
        "metrics",
        "evaluation",
        "degradation",
        "dialogue",
        "trace",
        "usage",
        "incomplete",
        "incomplete_reason",
        "degraded",
        "turns",
        "degraded_rate",
        "degraded_reasons",
        "conflict_retry",
    }
    assert previous_keys <= set(summary)
    assert summary["agents"] == roster
    assert summary["scenario"] == "scale-20-42"
    assert summary["batch_size"] == 16
    assert summary["declared_budget_tokens"] == 100
    assert summary["budget_tokens_used"] == 50
    assert summary["budget_ok"] is True
    assert summary["model_tiers"] == {
        "s1": {
            "model": "deepseek-flash",
            "resolved": {"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
        },
        "s2": {
            "model": "deepseek-flash-s2",
            "resolved": {"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
        },
    }
    assert summary["cost"]["unit"] == "tokens"
    assert summary["cost"]["prompt_tokens"] is None
    assert summary["cost"]["completion_tokens"] is None
    assert summary["cost"]["total_tokens"] == 50
    assert summary["cost"]["wall_s"] == 12.35
    assert summary["cost"]["usd"] is None
    assert "token usage" in summary["cost"]["note"]
    assert summary["society"] == metrics["society"]
    assert summary["society"]["activation_routine"]["routine_per_tick"] == [1]


def test_ab_external_help_exposes_new_flags() -> None:
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "benchmarks" / "harness" / "ab_external.py"), "--help"],
        capture_output=True,
        text=True,
        check=True,
        cwd=REPO_ROOT,
        timeout=60,
    )
    for flag in ("--scenario", "--batch-size", "--budget-tokens"):
        assert flag in result.stdout


def test_scale_scheduler_uses_cognitive_budget_and_default_stays_160() -> None:
    scheduler = scale._scheduler(7)
    assert isinstance(scheduler, ActivationScheduler)
    assert scheduler.cognitive_budget == 7
    source = inspect.getsource(scale)
    assert "scheduler=_scheduler(cognitive_budget)" in source
    assert re.search(r'"--cognitive-budget"[^)]*default=160', source, re.DOTALL)


def test_matrix_entries_allows_shared_database_only_for_serial_workers() -> None:
    args = argparse.Namespace(
        arm="B",
        out="unused",
        ticks=1,
        seed=42,
        s2=False,
        planner=True,
        context_tokens=1200,
        capture_rejections=False,
        capture_prompts=False,
        pause=0.0,
        ttft_deadline_ms=30_000,
        force=True,
        database=None,
    )
    specs = [
        {"arm": "B_s42", "out": "arms/s42", "seed": 42, "database": "neo4j"},
        {"arm": "B_s43", "out": "arms/s43", "seed": 43, "database": "neo4j"},
    ]
    serial = _matrix_entries(specs, args, base_database="neo4j", workers=1)
    assert [entry[0].seed for entry in serial] == [42, 43]
    assert [entry[1] for entry in serial] == ["neo4j", "neo4j"]
    with pytest.raises(ValueError, match="both map to database"):
        _matrix_entries(specs, args, base_database="neo4j", workers=2)
