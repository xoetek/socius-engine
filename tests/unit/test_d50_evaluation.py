"""D50-T1/T2/T4 acceptance tests: evaluation block, matrix wiring and degradation reporting."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness import ab_external
from benchmarks.harness.ab_external import assemble_matrix, run_matrix
from benchmarks.harness.metrics import (
    D70_BASELINE_DEGRADED_RATE,
    DEGRADATION_REGRESSION_MARGIN,
    TRANSPORT_DEGRADED_REASONS,
    assert_deterministic_zero,
    degeneracy_from_reports,
    degradation_from_summaries,
    evaluation_from_reports,
    metrics_from_reports,
    outcome_from_reports,
    scenario_effects,
    scenario_movement,
)

from socius_engine.domain import (
    AgentTurnReport,
    CompleteTask,
    DispatchCommand,
    MoveTo,
    SpeakTo,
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


def _move(tick: int, agent: str, target: str) -> DispatchCommand:
    return _command(
        MoveTo(type="MOVE_TO", target_location_id=target, rationale="idę"),
        agent=agent,
        tick=tick,
    )


def _speak(tick: int, agent: str, target: str, dialogue: str) -> DispatchCommand:
    return _command(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id=f"a:{target}",
            dialogue=dialogue,
            rationale="mówię",
        ),
        agent=agent,
        tick=tick,
    )


def _complete(tick: int, agent: str, task: str, outcome: str = "SUCCESS") -> DispatchCommand:
    return _command(
        CompleteTask(
            type="COMPLETE_TASK",
            task_id=task,
            outcome=outcome,  # type: ignore[arg-type]
            rationale="kończę",
        ),
        agent=agent,
        tick=tick,
    )


def _tick(
    tick: int,
    commands: tuple[DispatchCommand, ...] = (),
    agents: tuple[AgentTurnReport, ...] = (),
    *,
    arrival_errors: int = 0,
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
        arrival_errors=arrival_errors,
        trace_id=f"s:tick:{tick}",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


def _movement_effects() -> dict[str, Any]:
    return {
        "intended_task": "t1",
        "intended_fact": "f1",
        "tasks": {"t1": "in_progress", "t2": "in_progress"},
        "facts": {"f1": "active"},
        "items": {},
        "movement": {
            "connections": [
                {"from": "a", "to": "b", "travel_ticks": 2},
                {"from": "b", "to": "c", "travel_ticks": 1},
            ],
            "initial_locations": {"kael": "a", "barris": "a"},
        },
    }


def test_evaluation_task_precision_and_non_wait_counts() -> None:
    effects = _movement_effects()
    reports = [
        _tick(
            0,
            (_complete(0, "kael", "t1"), _complete(0, "barris", "t2")),
            (
                AgentTurnReport(agent_id="kael", action_type="COMPLETE_TASK"),
                AgentTurnReport(agent_id="barris", action_type="WAIT"),
                AgentTurnReport(agent_id="marta", action_type="ROUTINE"),
            ),
        ),
        _tick(
            1,
            (_complete(1, "kael", "t2", "PARTIAL"),),
            (AgentTurnReport(agent_id="kael", action_type="COMPLETE_TASK"),),
        ),
    ]
    evaluation = evaluation_from_reports(reports, effects=effects)
    assert evaluation["turns"] == 3  # ROUTINE excluded
    assert evaluation["verified_task_closures"] == 2
    assert evaluation["claims_completed_tasks"] == 2
    assert evaluation["task_claim_precision"] == 1.0
    assert evaluation["non_wait_turns"] == 2  # WAIT excluded
    assert evaluation["non_wait_rate"] == 0.6667

    only_claim = evaluation_from_reports(
        [
            _tick(
                0,
                (_complete(0, "kael", "t1"), _complete(0, "barris", "t2")),
                (AgentTurnReport(agent_id="kael", action_type="COMPLETE_TASK"),),
            )
        ],
        effects=effects,
    )
    assert only_claim["verified_task_closures"] == 2
    assert only_claim["claims_completed_tasks"] == 1
    assert only_claim["task_claim_precision"] == 2.0

    no_effects = evaluation_from_reports(
        [
            _tick(
                0,
                (),
                (AgentTurnReport(agent_id="kael", action_type="COMPLETE_TASK"),),
            )
        ]
    )
    assert no_effects["verified_task_closures"] is None
    assert no_effects["task_claim_precision"] is None
    assert no_effects["claims_completed_tasks"] == 1


def test_evaluation_movement_replay_transit_and_cumulative_arrival_errors() -> None:
    effects = _movement_effects()
    reports = [
        _tick(0, (_move(0, "kael", "b"),), arrival_errors=0),
        _tick(
            1,
            (_move(1, "barris", "c"), _move(1, "marta", "nowhere")),
            arrival_errors=2,
        ),
        _tick(2, (), arrival_errors=2),
        _tick(3, (), arrival_errors=2),
    ]
    evaluation = evaluation_from_reports(reports, effects=effects)
    # kael (a -> b, 2 ticks) arrives at tick 2 <= horizon 3; barris (a -> c, 3 ticks) arrives at 4.
    assert evaluation["move_commits"] == 3
    assert evaluation["arrival_errors"] == 2  # max of cumulative field, never sum (would be 6)
    assert evaluation["agents_in_transit_at_horizon"] == 1
    assert evaluation["in_transit_agents"] == ["barris"]

    no_movement = evaluation_from_reports(reports)
    assert no_movement["agents_in_transit_at_horizon"] is None
    assert no_movement["in_transit_agents"] == []
    assert no_movement["move_commits"] == 3


def test_evaluation_speech_and_stimulus_followups() -> None:
    reports = [
        _tick(
            1,
            (
                _speak(1, "kael", "barris", "Barris, wstawaj."),
                _speak(1, "kael", "marta", "Marto, cisza."),
                _speak(1, "kael", "kael", "Sam do siebie."),
            ),
        ),
        _tick(
            2,
            (),
            (
                AgentTurnReport(agent_id="barris", action_type="SPEAK_TO"),
                AgentTurnReport(agent_id="marta", action_type="ROUTINE"),
                AgentTurnReport(agent_id="kael", action_type="WAIT"),
            ),
        ),
        _tick(
            3,
            (_speak(3, "barris", "marta", "Nikt nie odpowiada."),),
        ),
    ]
    evaluation = evaluation_from_reports(reports)
    assert evaluation["speak_commits"] == 4
    # Only kael->barris wakes a named non-ROUTINE target at T+1; marta is ROUTINE and self is excluded.
    assert evaluation["stimulus_followups"] == 1


def test_evaluation_social_threads_gap_rule_and_two_way_counts() -> None:
    reports = [
        _tick(1, (_speak(1, "kael", "barris", "Cześć."),)),
        _tick(2, (_speak(2, "marta", "kael", "Hej."),)),
        _tick(4, (_speak(4, "barris", "kael", "Witaj."),)),
        _tick(10, (_speak(10, "kael", "barris", "Wracam."),)),
        _tick(12, (_speak(12, "kael", "marta", "Późno."),)),
        _tick(20, (_speak(20, "barris", "marta", "Dobrze."),)),
        _tick(25, (_speak(25, "marta", "barris", "Tak."),)),
    ]
    evaluation = evaluation_from_reports(reports)
    # (barris, kael): [1, 4] run span 4 two-way + [10] run span 1.
    # (kael, marta): [2] and [12] separate runs (gap 10) span 1 each.
    # (barris, marta): [20, 25] gap == 5 merges into one run, inclusive span 6, two-way.
    assert evaluation["thread_count"] == 5
    assert evaluation["longest_thread_ticks"] == 6
    assert evaluation["threads_with_both_speakers"] == 2


def test_evaluation_reuses_outcome_degeneracy_and_keeps_metrics_keys() -> None:
    effects = _movement_effects()
    reports = [
        _tick(0, (_speak(0, "kael", "barris", "Barris, słyszysz mnie?"),)),
        _tick(
            1,
            (_speak(1, "barris", "kael", "Słyszę i odpowiadam."),),
            (AgentTurnReport(agent_id="barris", action_type="SPEAK_TO"),),
        ),
    ]
    evaluation = evaluation_from_reports(reports, effects=effects)
    outcome = outcome_from_reports(reports, effects=effects)
    degeneracy = degeneracy_from_reports(reports)
    assert evaluation["effect_changes"] == outcome["verified_effect_changes"]
    assert evaluation["dialogue_degeneracy"] == {
        "six_gram_reuse": degeneracy["six_gram_reuse"],
        "distinct_opener_ratio": degeneracy["distinct_opener_ratio"],
        "engine_vocabulary": degeneracy["engine_vocabulary"],
    }

    metrics = metrics_from_reports(reports, effects=effects)
    assert metrics["evaluation"] == evaluation_from_reports(
        reports,
        effects=effects,
        outcome=metrics["outcome"],
        degeneracy=metrics["degeneracy"],
    )
    assert metrics["outcome"] == outcome
    assert metrics["degeneracy"] == degeneracy
    for key in (
        "turns",
        "degraded",
        "actions",
        "answerhood",
        "outcome",
        "degeneracy",
        "evaluation",
        "repair_outcomes",
        "ttft_p50_ms",
    ):
        assert key in metrics


def test_scenario_movement_reads_fixture_without_touching_scenario_effects() -> None:
    world = json.loads(WORLD.read_text(encoding="utf-8"))
    movement = scenario_movement(world)
    assert movement == {
        "connections": [{"from": "karczma", "to": "rynek", "travel_ticks": 2}],
        "initial_locations": {
            "barris": "karczma",
            "kael": "karczma",
            "marta": "rynek",
        },
    }
    effects = scenario_effects(world, intended_task="t_seed_debt", intended_fact="f_seed_debt")
    assert "movement" not in effects


def test_degradation_split_pooling_order_and_baseline_report() -> None:
    assert (
        frozenset({"InferenceClientError", "CapabilityError", "E_EMPTY_RESPONSE"})
        == TRANSPORT_DEGRADED_REASONS
    )
    summaries = [
        {
            "arm": "B_det_s43",
            "seed": 43,
            "metrics": {
                "turns": 10,
                "degraded": 4,
                "degraded_reasons": {
                    "InferenceClientError": 1,
                    "CapabilityError": 1,
                    "E_EMPTY_RESPONSE": 1,
                    "E_STALE_SNAPSHOT": 1,
                },
                "transport_failures": 2,
                "transport_causes": {"RetryableError: retryable HTTP 429": 1},
            },
        },
        {
            # Top-level metric keys (no metrics mapping) are accepted too.
            "arm": "B_det_s42",
            "seed": 42,
            "turns": 10,
            "degraded": 1,
            "degraded_reasons": {"E_STALE_SNAPSHOT": 1},
            "transport_failures": 0,
            "transport_causes": {},
        },
        {
            "arm": "A_none_s42",
            "seed": 42,
            "metrics": {
                "turns": 10,
                "degraded": 3,
                "degraded_reasons": {"E_STALE_SNAPSHOT": 3},
                "transport_failures": 1,
                "transport_causes": {"RetryableError: timeout": 1},
            },
        },
    ]
    report = degradation_from_summaries(summaries)
    entries = report["per_arm_seed"]
    assert [entry["arm"] for entry in entries] == [
        "A_none_s42",
        "B_det_s42",
        "B_det_s43",
    ]
    assert [entry["group"] for entry in entries] == ["A_none", "B_det", "B_det"]

    first = entries[2]
    assert first["reducible_degraded"] == 1
    assert first["reducible_rate"] == 0.1
    assert first["reducible_reasons"] == {"E_STALE_SNAPSHOT": 1}
    assert first["transport_degraded"] == 3
    assert first["transport_reasons"] == {
        "CapabilityError": 1,
        "E_EMPTY_RESPONSE": 1,
        "InferenceClientError": 1,
    }
    assert first["transport_failures"] == 2
    assert first["transport_causes"] == {"RetryableError: retryable HTTP 429": 1}

    b_det = report["per_arm"]["B_det"]
    assert b_det["seeds"] == [42, 43]
    assert b_det["runs"] == 2
    assert b_det["turns"] == 20
    assert b_det["degraded"] == 5
    assert b_det["degraded_rate"] == 0.25
    assert b_det["reducible_degraded"] == 2
    assert b_det["reducible_rate"] == 0.1
    assert b_det["reducible_reasons"] == {"E_STALE_SNAPSHOT": 2}
    assert b_det["transport_degraded"] == 3
    assert b_det["transport_failures"] == 2

    pooled = report["pooled"]
    assert pooled["runs"] == 3
    assert pooled["turns"] == 30
    assert pooled["degraded"] == 8
    assert pooled["degraded_rate"] == 0.2667
    assert pooled["reducible_degraded"] == 5
    assert pooled["reducible_rate"] == 0.1667
    assert pooled["reducible_reasons"] == {"E_STALE_SNAPSHOT": 5}
    assert pooled["transport_degraded"] == 3
    assert pooled["transport_failures"] == 3
    assert pooled["transport_causes"] == {
        "RetryableError: retryable HTTP 429": 1,
        "RetryableError: timeout": 1,
    }
    assert report["baseline"]["d70_treatment_reducible_rate"] == D70_BASELINE_DEGRADED_RATE
    assert report["baseline"]["margin"] == DEGRADATION_REGRESSION_MARGIN
    assert report["baseline"]["pooled_above_threshold"] is False
    assert report["baseline"]["must_name_cause"] is False
    assert report["threshold_policy"] == (
        "reported, never enforced; no numeric per-run threshold fails a run"
    )
    assert report["deterministic_zero"] == {
        "rule": "deterministic/scripted runs assert 0 degraded",
        "asserted_by": "assert_deterministic_zero",
    }

    exact = degradation_from_summaries(
        [
            {
                "arm": "B_det_s42",
                "seed": 42,
                "metrics": {
                    "turns": 10000,
                    "degraded": 2688,
                    "degraded_reasons": {"E_STALE_SNAPSHOT": 2688},
                },
            }
        ]
    )
    assert exact["pooled"]["reducible_rate"] == 0.2688
    assert exact["baseline"]["pooled_above_threshold"] is False
    above = degradation_from_summaries(
        [
            {
                "arm": "B_det_s42",
                "seed": 42,
                "metrics": {
                    "turns": 10000,
                    "degraded": 2689,
                    "degraded_reasons": {"E_STALE_SNAPSHOT": 2689},
                },
            }
        ]
    )
    assert above["pooled"]["reducible_rate"] == 0.2689
    assert above["baseline"]["pooled_delta"] == 0.0501
    assert above["baseline"]["pooled_above_threshold"] is True
    assert above["baseline"]["must_name_cause"] is True
    assert not any("fail" in key for key in above)


def test_assert_deterministic_zero() -> None:
    assert assert_deterministic_zero({"turns": 3, "degraded": 0, "degraded_reasons": {}}) is None
    with pytest.raises(AssertionError) as exc:
        assert_deterministic_zero({"degraded": 2, "degraded_reasons": {"E_STALE_SNAPSHOT": 2}})
    message = str(exc.value)
    assert "2" in message
    assert "E_STALE_SNAPSHOT" in message


# --- D50-T2 matrix wiring and deterministic aggregate -----------------------------------------


def _base_args(**overrides: Any) -> argparse.Namespace:
    values: dict[str, Any] = {
        "arm": "B_det",
        "out": "unused",
        "ticks": 5,
        "seed": 42,
        "s2": False,
        "planner": True,
        "context_tokens": 1200,
        "capture_rejections": False,
        "capture_prompts": False,
        "pause": 0.0,
        "ttft_deadline_ms": 30_000,
        "force": True,
        "database": None,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


def _matrix_summary_payload(arm: str, seed: int, database: str, ticks: int = 5) -> dict[str, Any]:
    degraded = 1 if seed == 43 else 0
    return {
        "arm": arm,
        "seed": seed,
        "database": database,
        "ticks_requested": ticks,
        "ticks_completed": ticks,
        "incomplete": False,
        "incomplete_reason": None,
        "evaluation": {
            "verified_task_closures": seed - 42,
            "claims_completed_tasks": 2,
            "task_claim_precision": round((seed - 42) / 2, 4),
            "non_wait_turns": 2,
            "non_wait_rate": 0.6667,
            "move_commits": seed - 42,
            "arrival_errors": 0,
            "agents_in_transit_at_horizon": 1,
            "speak_commits": 2,
            "effect_changes": seed - 42,
            "stimulus_followups": 1,
            "thread_count": 2,
            "longest_thread_ticks": seed - 40,
            "threads_with_both_speakers": 1,
        },
        "metrics": {
            "turns": 3,
            "degraded": degraded,
            "degraded_rate": round(degraded / 3, 4),
            "degraded_reasons": {"E_STALE_SNAPSHOT": 1} if degraded else {},
            "transport_failures": 0,
            "transport_causes": {},
            "ttft_p50_ms": 10,
            "truncated": 0,
            "events_kept": 5,
            "events_dropped": 1,
            "context_tokens_mean": 100.0,
            "repetitions_blocked": 0,
            "degeneracy": {
                "six_gram_reuse": {"reused_ratio": 0.1},
                "distinct_opener_ratio": 0.5,
                "engine_vocabulary": {"leakage_ratio": 0.0},
            },
        },
    }


def test_matrix_spec_validates_planner_bool_and_propagates_namespace() -> None:
    specs = ab_external._validate_matrix_specs(
        [
            {"arm": "A_none", "out": "arms/a", "planner": False},
            {"arm": "B_det", "out": "arms/b", "planner": True},
            {"arm": "C_narr", "out": "arms/c"},
        ]
    )
    assert specs[0]["planner"] is False
    assert specs[1]["planner"] is True
    assert "planner" not in specs[2]
    for value in ("yes", 1, None):
        with pytest.raises(ValueError, match="planner"):
            ab_external._validate_matrix_specs(
                [{"arm": "A_none", "out": "arms/a", "planner": value}]
            )
    entries = ab_external._matrix_entries(specs, _base_args(planner=True), base_database="neo4j")
    assert entries[0][0].planner is False
    assert entries[1][0].planner is True
    assert entries[2][0].planner is True
    inherited = ab_external._matrix_entries(
        specs[2:], _base_args(planner=False), base_database="neo4j"
    )
    assert inherited[0][0].planner is False


async def test_run_matrix_evaluation_and_degradation_aggregate_deterministic(
    tmp_path: Path,
) -> None:
    specs = [
        {
            "arm": f"B_det_s{seed}",
            "out": str(tmp_path / "arms" / f"b_det_s{seed}"),
            "seed": seed,
            "ticks": 5,
        }
        for seed in (42, 43, 44)
    ]
    orders: dict[str, list[int]] = {"serial": [], "parallel": []}

    def make_runner(kind: str) -> Any:
        async def run_one(namespace: argparse.Namespace, database: str) -> int:
            seed = int(namespace.seed)
            await asyncio.sleep(0.02 if seed == 42 else 0.0)
            out = Path(namespace.out)
            out.mkdir(parents=True, exist_ok=True)
            payload = _matrix_summary_payload(namespace.arm, seed, database, namespace.ticks)
            (out / "summary.json").write_text(json.dumps(payload), encoding="utf-8")
            orders[kind].append(seed)
            return 0

        return run_one

    serial = await run_matrix(
        specs,
        _base_args(),
        workers=1,
        run_one=make_runner("serial"),
        base_database="neo4j",
        matrix_out=tmp_path,
    )
    serial_bytes = (tmp_path / "matrix-summary.json").read_bytes()
    parallel = await run_matrix(
        specs,
        _base_args(),
        workers=2,
        run_one=make_runner("parallel"),
        base_database="neo4j",
        matrix_out=tmp_path,
    )
    assert orders["serial"] == [42, 43, 44]
    assert orders["parallel"] == [43, 44, 42]
    assert serial["evaluation"] == parallel["evaluation"]
    assert serial["degradation"] == parallel["degradation"]
    assert {k: v for k, v in serial.items() if k != "workers"} == {
        k: v for k, v in parallel.items() if k != "workers"
    }
    assert serial_bytes != b"" and parallel["workers"] == 2

    evaluation = serial["evaluation"]
    group = evaluation["per_arm"]["B_det"]
    assert group["seeds"] == [42, 43, 44]
    assert group["runs"] == 3
    assert group["metrics"]["move_commits"] == {"median": 1.0, "min": 0.0, "max": 2.0}
    assert group["metrics"]["longest_thread_ticks"] == {"median": 3.0, "min": 2.0, "max": 4.0}
    pooled = evaluation["pooled"]
    assert pooled["runs"] == 3
    assert pooled["turns"] == 9
    assert pooled["degraded"] == 1
    assert pooled["degraded_rate"] == 0.1111
    assert pooled["move_commits"] == 3
    assert pooled["non_wait_turns"] == 6
    assert pooled["non_wait_rate"] == 0.6667
    assert pooled["verified_task_closures"] == 3
    assert pooled["claims_completed_tasks"] == 6
    assert pooled["task_claim_precision"] == 0.5
    assert pooled["metrics"]["turns"] == {"median": 3.0, "min": 3.0, "max": 3.0}
    assert "move_commits" in evaluation["metric_names"]
    assert "turns" in evaluation["metric_names"]
    assert "six_gram_reuse_reused_ratio" in evaluation["metric_names"]
    assert [row["seed"] for row in evaluation["rows"]] == [42, 43, 44]
    assert [row["arm"] for row in evaluation["rows"]] == [
        "B_det_s42",
        "B_det_s43",
        "B_det_s44",
    ]
    assert all(row["group"] == "B_det" for row in evaluation["rows"])
    assert evaluation["rows"][1]["move_commits"] == 1

    degradation = serial["degradation"]
    assert [entry["seed"] for entry in degradation["per_arm_seed"]] == [42, 43, 44]
    assert degradation["per_arm"]["B_det"]["seeds"] == [42, 43, 44]
    assert degradation["per_arm"]["B_det"]["runs"] == 3
    assert degradation["per_arm"]["B_det"]["turns"] == 9
    assert degradation["per_arm"]["B_det"]["degraded"] == 1
    assert degradation["per_arm"]["B_det"]["reducible_reasons"] == {"E_STALE_SNAPSHOT": 1}
    assert degradation["pooled"]["runs"] == 3
    assert degradation["baseline"]["pooled_above_threshold"] is False


def test_assemble_matrix_records_missing_and_completed_deterministically(
    tmp_path: Path,
) -> None:
    done_dir = tmp_path / "arms" / "a_done"
    done_dir.mkdir(parents=True)
    payload = _matrix_summary_payload("A_none_s42", 42, "neo4j__a_none_s42")
    (done_dir / "summary.json").write_text(json.dumps(payload), encoding="utf-8")
    missing_dir = tmp_path / "arms" / "z_missing"
    specs = [
        {"arm": "Z_missing", "out": str(missing_dir), "ticks": 5, "planner": True},
        {"arm": "A_none_s42", "out": str(done_dir), "ticks": 5, "planner": False},
    ]
    summary = assemble_matrix(specs, _base_args(), base_database="neo4j", matrix_out=tmp_path)
    assert [record["arm"] for record in summary["arms"]] == ["A_none_s42", "Z_missing"]
    by_arm = {record["arm"]: record for record in summary["arms"]}
    done = by_arm["A_none_s42"]
    assert done["status"] == "completed"
    assert done["incomplete"] is False
    assert done["reason"] is None
    assert done["summary"] == "arms/a_done/summary.json"
    assert done["database"] == "neo4j__a_none_s42"
    assert done["planner"] is False
    missing = by_arm["Z_missing"]
    assert missing["status"] == "failed"
    assert missing["reason"] == "summary.json missing or unreadable"
    assert missing["incomplete"] is True
    assert missing["incomplete_reason"] == "summary.json missing or unreadable"
    assert missing["summary"] is None
    assert missing["database"] == "neo4j__z_missing"
    assert missing["planner"] is True
    assert summary["workers"] == 1
    assert summary["completed"] == 1
    assert summary["failed"] == 1
    assert summary["evaluation"]["per_arm"]["A_none"]["runs"] == 1
    assert summary["degradation"]["per_arm"]["A_none"]["runs"] == 1
    written = (tmp_path / "matrix-summary.json").read_bytes()
    assert written == json.dumps(summary, indent=1, ensure_ascii=False).encode("utf-8")
    again = assemble_matrix(specs, _base_args(), base_database="neo4j", matrix_out=tmp_path)
    assert (tmp_path / "matrix-summary.json").read_bytes() == written
    assert again == summary


async def test_assemble_matrix_matches_run_matrix_bytes_for_identical_summaries(
    tmp_path: Path,
) -> None:
    specs: list[dict[str, Any]] = []
    for arm, seed in (("B_det_s42", 42), ("B_det_s43", 43)):
        arm_dir = tmp_path / "arms" / arm.lower()
        arm_dir.mkdir(parents=True)
        database = f"neo4j__{arm.lower()}"
        (arm_dir / "summary.json").write_text(
            json.dumps(_matrix_summary_payload(arm, seed, database)), encoding="utf-8"
        )
        specs.append({"arm": arm, "out": str(arm_dir), "seed": seed, "ticks": 5, "planner": True})

    assembled = assemble_matrix(specs, _base_args(), base_database="neo4j", matrix_out=tmp_path)
    assembled_bytes = (tmp_path / "matrix-summary.json").read_bytes()

    async def run_one(namespace: argparse.Namespace, database: str) -> int:
        return 0

    ran = await run_matrix(
        specs,
        _base_args(),
        workers=1,
        run_one=run_one,
        base_database="neo4j",
        matrix_out=tmp_path,
    )
    assert ran == assembled
    assert (tmp_path / "matrix-summary.json").read_bytes() == assembled_bytes


def test_assemble_includes_matrix_evaluation_and_degradation_blocks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    trace_path = tmp_path / "trace.jsonl"
    now = datetime.now(UTC)
    report = TickReport(
        session_id="assemble-d50",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="kael", action_type="WAIT"),),
        trace_id="assemble-trace",
        started_at=now,
        finished_at=now,
    )
    record = report.model_dump(mode="json")
    record["recorded_digest"] = TickReport.model_validate(record).deterministic_digest()
    trace_path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    missing = tmp_path / "missing.jsonl"
    monkeypatch.setattr(ab_external, "ARM_A_TRACE", str(trace_path))
    for name in (
        "ARM_B_TRACE",
        "ARM_B_S2_TRACE",
        "ARM_B_D20_TRACE",
        "ARM_B_S2_D20_TRACE",
        "ARM_B_D21_BASE_TRACE",
        "ARM_B_D21_TRACE",
        "X2_ARM_B_TRACE",
        "X2_ARM_B_S2_TRACE",
        "POSTFIX_TRACE",
    ):
        monkeypatch.setattr(ab_external, name, str(missing))
    base = tmp_path / "base"
    base.mkdir()
    (base / "ab-summary.json").write_text(
        json.dumps({"config": {"seed": 42}, "A_baseline": {"ticks_completed": 1}}),
        encoding="utf-8",
    )
    evaluation = {
        "per_arm": {},
        "pooled": {"runs": 0, "metrics": {}},
        "rows": [],
        "metric_names": [],
    }
    degradation = {
        "per_arm_seed": [],
        "per_arm": {},
        "pooled": {"runs": 0},
        "baseline": {},
    }
    (base / "matrix-summary.json").write_text(
        json.dumps(
            {
                "arms": [
                    {
                        "arm": "A_none",
                        "out": "arms/a",
                        "status": "completed",
                        "reason": None,
                        "database": "neo4j__a_none",
                        "incomplete": False,
                        "incomplete_reason": None,
                        "summary": "arms/a/summary.json",
                        "planner": False,
                    }
                ],
                "workers": 1,
                "completed": 1,
                "failed": 0,
                "evaluation": evaluation,
                "degradation": degradation,
            }
        ),
        encoding="utf-8",
    )
    summary = ab_external._assemble(base)
    matrix = summary["matrix"]
    assert matrix["evaluation"] == evaluation
    assert matrix["degradation"] == degradation
    assert matrix["arms"][0]["planner"] is False
    assert "workers" not in matrix


def test_summary_result_planner_evaluation_and_degradation_keys() -> None:
    reports = [
        _tick(
            0,
            (_speak(0, "kael", "barris", "Dzień dobry."),),
            (
                AgentTurnReport(agent_id="kael", action_type="SPEAK_TO"),
                AgentTurnReport(agent_id="barris", action_type="WAIT"),
            ),
        )
    ]
    metrics = metrics_from_reports(
        reports,
        effects=scenario_effects(
            json.loads(WORLD.read_text(encoding="utf-8")),
            intended_task="t_seed_debt",
            intended_fact="f_seed_debt",
        ),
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
    args = _base_args(
        arm="B_det_s42",
        seed=42,
        ticks=1,
        planner=False,
        s2=False,
        pause=0.0,
        ttft_deadline_ms=30_000,
    )
    summary = ab_external._summary_result(
        args=args,
        settings=settings,
        caps=caps,
        s2_caps=None,
        model_resolved=None,
        s2_resolved=None,
        s2_committed=[],
        synthesizer=None,
        reports=reports,
        dialogue=[],
        capture=False,
        capture_prompts=False,
        excerpt_chars=0,
        reset_verified=True,
        wall=1.0,
        database="neo4j",
        trace_path=Path("trace.jsonl"),
        metrics=metrics,
        meters=[],
        commit="a" * 40,
        dirty=False,
        command="cmd",
        timestamp="2026-01-01T00:00:00+00:00",
    )
    assert summary["planner"] is False
    assert summary["evaluation"] == metrics["evaluation"]
    assert (
        summary["degradation"]
        == degradation_from_summaries([{"arm": "B_det_s42", "seed": 42, "metrics": metrics}])[
            "per_arm_seed"
        ][0]
    )
    assert summary["degradation"]["group"] == "B_det"
    block = ab_external._arm_block(summary, fallback_trace="trace.jsonl")
    assert block["planner"] is False
    placeholder = ab_external._arm_block(None, fallback_trace="trace.jsonl")
    assert placeholder["planner"] is None
