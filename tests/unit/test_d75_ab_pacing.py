"""D75-T1/T2 benchmark wiring: cognitive_budget resolution, summary pacing block, matrix spec."""

from __future__ import annotations

import argparse
import inspect
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness import ab_external
from benchmarks.harness.ab_external import (
    _matrix_entries,
    _resolved_cognitive_budget,
    _summary_metrics,
    _summary_result,
    _validate_matrix_specs,
)

from socius_engine.domain import AgentTurnReport, TickReport

REPO_ROOT = Path(__file__).resolve().parents[2]


def _summary_args(**overrides: Any) -> argparse.Namespace:
    values: dict[str, Any] = {
        "arm": "B_d75",
        "ticks": 1,
        "seed": 42,
        "s2": False,
        "context_tokens": 1200,
        "ttft_deadline_ms": 30_000,
        "pause": 0.0,
        "planner": True,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


def _summary_settings(**overrides: Any) -> SimpleNamespace:
    values: dict[str, Any] = {
        "llm_base_url": "https://api.deepseek.com/v1",
        "llm_system2_base_url": "https://api.deepseek.com/v1",
        "llm_max_retries": 2,
        "llm_timeout_ms": 60_000,
        "cognitive_budget": 8,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _reports(active_counts: list[int]) -> list[TickReport]:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return [
        TickReport(
            session_id="d75-summary",
            tick_id=index,
            status="COMMIT",
            rng_seed=42,
            graph_version_before=index,
            graph_version_after=index + 1,
            agents=(AgentTurnReport(agent_id="kael", action_type="WAIT"),),
            cognitive_active=active_count,
            tick_duration_ms=5,
            trace_id=f"trace-d75-{index}",
            started_at=now,
            finished_at=now,
        )
        for index, active_count in enumerate(active_counts)
    ]


def _summary(
    reports: list[TickReport],
    *,
    args: argparse.Namespace | None = None,
    settings: SimpleNamespace | None = None,
    **overrides: Any,
) -> dict[str, Any]:
    resolved_args = args or _summary_args(ticks=len(reports))
    resolved_settings = settings or _summary_settings()
    caps = SimpleNamespace(
        model="deepseek-flash",
        supports_json_schema=True,
        supports_json_object=False,
        supports_grammar=False,
    )
    params: dict[str, Any] = {
        "args": resolved_args,
        "settings": resolved_settings,
        "caps": caps,
        "s2_caps": None,
        "model_resolved": None,
        "s2_resolved": None,
        "s2_committed": [],
        "synthesizer": None,
        "reports": reports,
        "dialogue": [],
        "capture": False,
        "capture_prompts": False,
        "excerpt_chars": 0,
        "reset_verified": True,
        "wall": 1.0,
        "database": "neo4j",
        "trace_path": Path("trace.jsonl"),
        "metrics": _summary_metrics(reports),
        "meters": [],
        "commit": "a" * 40,
        "dirty": False,
        "command": "cmd",
        "timestamp": "2026-01-01T00:00:00+00:00",
    }
    params.update(overrides)
    return _summary_result(**params)


def _matrix_args(**overrides: Any) -> argparse.Namespace:
    values: dict[str, Any] = {
        "arm": "B",
        "out": "unused",
        "ticks": 2,
        "seed": 42,
        "s2": False,
        "planner": True,
        "context_tokens": 1200,
        "cognitive_budget": 0,
        "database": None,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


# -- cognitive_budget resolution --------------------------------------------------------------


def test_resolved_cognitive_budget_precedence_and_default() -> None:
    assert (
        _resolved_cognitive_budget(
            SimpleNamespace(cognitive_budget=5), SimpleNamespace(cognitive_budget=11)
        )
        == 5
    )
    assert (
        _resolved_cognitive_budget(
            SimpleNamespace(cognitive_budget=0), SimpleNamespace(cognitive_budget=6)
        )
        == 6
    )
    assert _resolved_cognitive_budget(SimpleNamespace(), SimpleNamespace(cognitive_budget=7)) == 7
    # Invalid/missing settings fall back to the Settings default (8).
    for settings in (
        SimpleNamespace(cognitive_budget=0),
        SimpleNamespace(cognitive_budget=True),
        SimpleNamespace(cognitive_budget=None),
        SimpleNamespace(),
    ):
        assert _resolved_cognitive_budget(SimpleNamespace(cognitive_budget=0), settings) == 8
    assert _resolved_cognitive_budget(SimpleNamespace(cognitive_budget=0)) == 8
    assert _resolved_cognitive_budget(SimpleNamespace()) == 8


def test_resolved_cognitive_budget_rejects_negative_request() -> None:
    with pytest.raises(ValueError, match="cognitive-budget"):
        _resolved_cognitive_budget(
            SimpleNamespace(cognitive_budget=-1), SimpleNamespace(cognitive_budget=7)
        )


@pytest.mark.parametrize("value", [True, False, 8.0, "8", None])
def test_resolved_cognitive_budget_ignores_non_int_request_and_falls_back(value: Any) -> None:
    assert (
        _resolved_cognitive_budget(
            SimpleNamespace(cognitive_budget=value), SimpleNamespace(cognitive_budget=6)
        )
        == 6
    )


# -- summary activation_scheduler block -------------------------------------------------------


def test_summary_result_records_activation_scheduler_and_histogram() -> None:
    reports = _reports([10, 2, 2, 8, 0])
    summary = _summary(
        reports,
        args=_summary_args(ticks=5, cognitive_budget=8),
        settings=_summary_settings(cognitive_budget=8),
    )

    block = summary["activation_scheduler"]
    assert block == {
        "setting": "Settings.cognitive_budget",
        "cognitive_budget": 8,
        "ticks": 5,
        "per_tick_active": [10, 2, 2, 8, 0],
        "active_histogram": {"0": 1, "2": 2, "8": 1, "10": 1},
        "max_active_observed": 10,
        "ticks_at_cap": 2,
    }
    # Histogram keys are strings sorted numerically (not lexicographically: "10" stays last).
    assert list(block["active_histogram"]) == ["0", "2", "8", "10"]


def test_summary_result_cognitive_budget_sources_and_ticks_at_cap() -> None:
    reports = _reports([8, 5, 3])

    via_settings = _summary(
        reports,
        args=_summary_args(ticks=3, cognitive_budget=0),
        settings=_summary_settings(cognitive_budget=6),
    )["activation_scheduler"]
    assert via_settings["cognitive_budget"] == 6
    assert via_settings["ticks_at_cap"] == 1

    via_explicit = _summary(
        reports,
        args=_summary_args(ticks=3),
        settings=_summary_settings(cognitive_budget=11),
        cognitive_budget=4,
    )["activation_scheduler"]
    assert via_explicit["cognitive_budget"] == 4
    assert via_explicit["ticks_at_cap"] == 2

    via_default = _summary(
        reports,
        args=_summary_args(ticks=3, cognitive_budget=0),
        settings=_summary_settings(cognitive_budget=0),
    )["activation_scheduler"]
    assert via_default["cognitive_budget"] == 8
    assert via_default["ticks_at_cap"] == 1


def test_summary_result_empty_reports_has_honest_zero_activation_block() -> None:
    block = _summary([], args=_summary_args(ticks=0))["activation_scheduler"]
    assert block["ticks"] == 0
    assert block["per_tick_active"] == []
    assert block["active_histogram"] == {}
    assert block["max_active_observed"] == 0
    assert block["ticks_at_cap"] == 0


# -- CLI flag and _run wiring -----------------------------------------------------------------


def test_cli_help_exposes_cognitive_budget_flag() -> None:
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "benchmarks" / "harness" / "ab_external.py"), "--help"],
        capture_output=True,
        text=True,
        check=True,
        cwd=REPO_ROOT,
        timeout=60,
    )
    assert "--cognitive-budget" in result.stdout


def test_cli_rejects_negative_cognitive_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["ab_external.py", "--cognitive-budget", "-1"])
    with pytest.raises(SystemExit) as exc:
        ab_external.main()
    assert exc.value.code != 0


def test_run_wires_activation_scheduler_budget_into_tick_engine() -> None:
    run_source = inspect.getsource(ab_external._run)
    assert "cognitive_budget = _resolved_cognitive_budget(args, settings)" in run_source
    assert "scheduler=ActivationScheduler(cognitive_budget=cognitive_budget)" in run_source
    # The scheduler call is part of the TickEngine(...) construction, not a stray statement.
    engine_index = run_source.index("engine = TickEngine(")
    scheduler_index = run_source.index(
        "scheduler=ActivationScheduler(cognitive_budget=cognitive_budget)"
    )
    assert scheduler_index > engine_index


# -- matrix spec validation, merge and record -------------------------------------------------


def test_matrix_spec_accepts_cognitive_budget_and_merges_over_cli_default() -> None:
    specs = _validate_matrix_specs(
        [
            {"arm": "A", "out": "arms/a", "cognitive_budget": 6},
            {"arm": "B", "out": "arms/b"},
        ]
    )
    assert specs[0]["cognitive_budget"] == 6
    assert "cognitive_budget" not in specs[1]

    entries = _matrix_entries(specs, _matrix_args(cognitive_budget=0), base_database="neo4j")
    assert entries[0][0].cognitive_budget == 6
    assert entries[1][0].cognitive_budget == 0

    inherited = _matrix_entries([specs[1]], _matrix_args(cognitive_budget=4), base_database="neo4j")
    assert inherited[0][0].cognitive_budget == 4


@pytest.mark.parametrize("value", [0, -1, True, False, "6", 6.0, None])
def test_matrix_spec_rejects_invalid_cognitive_budget(value: Any) -> None:
    with pytest.raises(ValueError, match="cognitive_budget"):
        _validate_matrix_specs([{"arm": "A", "out": "arms/a", "cognitive_budget": value}])


def test_matrix_spec_unknown_key_is_still_rejected() -> None:
    with pytest.raises(ValueError, match="unknown keys"):
        _validate_matrix_specs([{"arm": "A", "out": "arms/a", "not_a_key": 1}])


async def test_matrix_record_carries_cognitive_budget_and_matches_assemble(tmp_path: Path) -> None:
    specs = [
        {
            "arm": "A_s42",
            "out": str(tmp_path / "arms" / "a"),
            "ticks": 2,
            "seed": 42,
            "cognitive_budget": 6,
        },
        {"arm": "B_s42", "out": str(tmp_path / "arms" / "b"), "ticks": 2, "seed": 42},
    ]

    async def run_one(namespace: argparse.Namespace, database: str) -> int:
        out = Path(namespace.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "summary.json").write_text(
            json.dumps(
                {
                    "arm": namespace.arm,
                    "seed": namespace.seed,
                    "database": database,
                    "ticks_requested": namespace.ticks,
                    "ticks_completed": namespace.ticks,
                    "incomplete": False,
                    "incomplete_reason": None,
                }
            ),
            encoding="utf-8",
        )
        return 0

    base_args = _matrix_args(cognitive_budget=0)
    ran = await ab_external.run_matrix(
        specs,
        base_args,
        workers=1,
        run_one=run_one,
        base_database="neo4j",
        matrix_out=tmp_path,
    )
    by_arm = {record["arm"]: record for record in ran["arms"]}
    assert by_arm["A_s42"]["cognitive_budget"] == 6
    assert by_arm["B_s42"]["cognitive_budget"] == 8

    ran_bytes = (tmp_path / "matrix-summary.json").read_bytes()
    assembled = ab_external.assemble_matrix(
        specs, base_args, base_database="neo4j", matrix_out=tmp_path
    )
    assert assembled == ran
    assert (tmp_path / "matrix-summary.json").read_bytes() == ran_bytes
