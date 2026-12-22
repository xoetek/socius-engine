"""D71-T1/T2/T3 acceptance tests: measurement truth instruments, S2 counters, matrix pooling."""

from __future__ import annotations

import argparse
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
from benchmarks.harness.metrics import (
    ID_LEAKAGE_RE,
    answerhood_from_reports,
    degeneracy_from_reports,
    evaluation_from_reports,
    id_leakage_from_texts,
    metrics_from_reports,
    scenario_agent_names,
    scenario_effects,
    scenario_roster,
    society_from_reports,
)

from socius_engine.domain import (
    AgentTurnReport,
    CompleteTask,
    DispatchCommand,
    SpeakTo,
    TickReport,
)

ROOT = Path(__file__).resolve().parents[2]
SCALE_20 = ROOT / "scenarios" / "scale-20.json"
D56_SUMMARY = ROOT / "benchmarks" / "results" / "external" / "d56-scale-probe"


def _command(action: Any, *, agent: str, tick: int) -> DispatchCommand:
    return DispatchCommand(
        command_id=f"00000000-0000-4000-8000-{tick:012d}",
        tick_id=tick,
        session_id="d71",
        agent_id=agent,
        decision_id=f"00000000-0000-4000-9000-{tick:012d}",
        action=action,
        commit_tx_id=f"t{tick}",
        graph_version=tick,
        issued_at=datetime(2026, 1, 1, tzinfo=UTC),
        idempotency_key="0" * 64,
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
) -> TickReport:
    return TickReport(
        session_id="d71",
        tick_id=tick,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        agents=agents,
        commands=commands,
        trace_id=f"d71:{tick}",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _world() -> dict[str, Any]:
    return json.loads(SCALE_20.read_text(encoding="utf-8"))


def _effects_with_roster(world: dict[str, Any] | None = None) -> dict[str, Any]:
    data = world or _world()
    effects = scenario_effects(data, intended_task="", intended_fact="")
    effects["roster"] = scenario_roster(data)
    effects["roster_names"] = scenario_agent_names(data)
    return effects


def test_id_leakage_regex_catches_ids_and_handles_but_not_tick() -> None:
    texts = [
        "Widziałem agent_0011 i agenta 0019 na targu.",
        "Także agenta_0019, loc_0003, item_0002 i t_seed_debt.",
        "Handles: a:kael l:loc_0000 i:item_0002 t:t_seed_debt.",
        "Minęły dwa ticki, więc tick jest w porządku.",
    ]
    block = id_leakage_from_texts(texts)
    assert block["scanned"] == 4
    assert block["with_id_leakage"] == 3
    assert block["leakage_ratio"] == 0.75
    assert block["matches"] >= 10
    assert block["by_category"]["agent_id"] >= 3
    assert block["by_category"]["location_id"] >= 1
    assert block["by_category"]["item_id"] >= 1
    assert block["by_category"]["task_id"] >= 1
    assert block["by_category"]["handle"] >= 4
    assert not any("tick" in key.lower() for key in block["matched"])
    assert ID_LEAKAGE_RE.search("agent_0011")
    assert ID_LEAKAGE_RE.search("agenta 0019")
    assert ID_LEAKAGE_RE.search("agenta_0019")
    assert ID_LEAKAGE_RE.search("tick") is None


def test_id_leakage_in_degeneracy_and_s2_summaries_flags_recorded_d56_data() -> None:
    reports = [
        _tick(0, (_speak(0, "kael", "barris", "Widziałem agenta 0019 i agent_0011."),)),
    ]
    degeneracy = degeneracy_from_reports(reports)
    assert degeneracy["id_leakage"]["with_id_leakage"] == 1
    assert degeneracy["id_leakage"]["by_category"]["agent_id"] == 2

    # Recorded D56 data: dialogue rows carry agenta 0019 / agent_0011 and the S2 summary has loc_0000.
    summary = json.loads((D56_SUMMARY / "B_d56_s42" / "summary.json").read_text(encoding="utf-8"))
    dialogue_texts = [str(row.get("summary") or "") for row in summary["dialogue"]]
    dialogue_leak = id_leakage_from_texts(dialogue_texts)
    assert dialogue_leak["matches"] > 0
    assert any("agenta 0019" in matched for matched in dialogue_leak["matched"])
    s2_texts = [str(row.get("summary") or "") for row in summary["s2"]["committed"]]
    s2_leak = id_leakage_from_texts(s2_texts)
    assert s2_leak["matches"] >= 1
    assert any("loc_0000" in matched for matched in s2_leak["matched"])

    # _summary_result scans committed S2 summaries into s2.id_leakage too.
    args = argparse.Namespace(
        arm="B_d71",
        ticks=1,
        seed=42,
        s2=True,
        system2_every=5,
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
    metrics = metrics_from_reports(reports)
    result = ab_external._summary_result(
        args=args,
        settings=settings,
        caps=caps,
        s2_caps=caps,
        model_resolved=None,
        s2_resolved=None,
        s2_committed=[
            {"proposal_id": "p1", "kind": "REFLECTION", "tick": 0, "summary": "odbicie (loc_0000)"}
        ],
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
    assert result["s2"]["id_leakage"]["with_id_leakage"] == 1
    assert result["s2"]["id_leakage"]["by_category"]["location_id"] == 1


def test_answerhood_v2_lexical_any_question_reply_and_horizon_disclosure() -> None:
    reports = [
        _tick(0, (_speak(0, "kael", "barris", "Barris, kiedy oddasz dług?"),)),
        _tick(1, (_speak(1, "barris", "kael", "Oddam dług jutro."),)),
        _tick(10, (_speak(10, "kael", "barris", "Gdzie jest nóż?"),)),
        _tick(11, (_speak(11, "barris", "kael", "Czy wiesz, gdzie on jest?"),)),
        _tick(20, (_speak(20, "kael", "barris", "Ile masz monet?"),)),
    ]
    answerhood = answerhood_from_reports(reports)
    # Legacy D25 keys keep their meaning and shape.
    assert answerhood["questions"] == 4
    assert answerhood["answered_5"] == 2
    assert set(answerhood["windows"]["5"]) == {"count", "n", "ratio", "wilson_95"}
    # v2 additive keys.
    assert answerhood["answered_any"]["5"]["count"] == 2
    assert answerhood["answered_lexical"]["5"]["count"] == 1
    assert answerhood["answered_lexical"]["5"]["ratio"] == 0.25
    assert answerhood["reply_was_question"]["5"] == 1
    assert answerhood["tick_distance"]["5"] == {"1": 2}
    assert answerhood["questions_in_horizon_window"]["5"] == 1
    assert answerhood["answerable_questions"]["5"] == 3
    assert answerhood["lexical_overlap_rule"]
    assert "max_tick" in answerhood["horizon_window_rule"]


def test_dialogue_sample_selection_descriptor_is_honest() -> None:
    descriptor = ab_external._dialogue_sample_descriptor()
    assert descriptor["kind_filter"] == "mixed"
    assert descriptor["window"] == 40
    assert descriptor["limit_per_agent"] == 20
    assert descriptor["cap"] == 12
    assert "recent_events_targets" in descriptor["source_query"]
    assert descriptor["order"]
    assert descriptor["speech_only_filter"]


def test_society_fairness_with_20_key_roster_and_without_roster() -> None:
    world = _world()
    roster = scenario_roster(world)
    assert len(roster) == 20
    assert scenario_agent_names(world)["agent_0000"].startswith("Kael")

    reports = [
        _tick(0, (_speak(0, "agent_0000", "agent_0001", "Dzień dobry."),)),
        _tick(1, (_speak(1, "agent_0001", "agent_0000", "Dobry wieczór."),)),
    ]
    metrics = metrics_from_reports(reports, effects=_effects_with_roster(world))
    fairness = metrics["society"]["fairness"]
    assert fairness["available"] is True
    assert fairness["roster_size"] == 20
    assert fairness["silent_agents"] == 18
    assert len(fairness["agents_silent"]) == 18
    assert "agent_0002" in fairness["agents_silent"]
    assert fairness["speakers_in_roster"] == 2
    assert fairness["speech_share_max"] == 0.5
    assert fairness["speech_share_min"] == 0.0
    assert 0.0 < fairness["speech_entropy_normalised"] < 1.0

    without = metrics_from_reports(reports)
    no_roster = without["society"]["fairness"]
    assert no_roster["available"] is False
    assert no_roster["silent_agents"] is None
    assert no_roster["speech_share_max"] is None
    assert no_roster["agents_silent"] == []
    assert society_from_reports(reports)["fairness"] == no_roster


def test_evaluation_extras_thread_claim_address_and_opener() -> None:
    effects = {
        "intended_task": "t1",
        "intended_fact": "f1",
        "tasks": {"t1": "in_progress", "t2": "in_progress"},
        "facts": {"f1": "active"},
        "items": {},
        "roster": ["kael", "barris", "marta"],
        "roster_names": {
            "kael": "Kael z Karczmy",
            "barris": "Barris z Karczmy",
            "marta": "Marta z Karczmy",
        },
    }
    reports = [
        _tick(
            0,
            (
                _speak(0, "kael", "barris", "Barris, idź tam."),
                _complete(0, "barris", "t1", "SUCCESS"),
            ),
        ),
        _tick(
            2,
            (
                _speak(2, "kael", "barris", "Barris, stój."),
                _complete(2, "marta", "t2", "PARTIAL"),
            ),
        ),
        _tick(9, (_speak(9, "marta", "kael", "Kaelu, witaj."),)),
    ]
    evaluation = evaluation_from_reports(reports, effects=effects)
    assert evaluation["thread_count"] == 2
    assert evaluation["threads_with_a_commit"] == 1
    assert evaluation["thread_span_ratio"] == 0.3  # span 3 / run length 10 ticks (0..9)
    assert evaluation["claims_checked"] == 2
    assert evaluation["claims_with_matching_closure"] == 1
    assert evaluation["claims_with_failed_transition"] == 1
    # All 3 directed utterances match their target roster name (Barrisie/Barris/Kaelu stems).
    assert evaluation["addresses_checked"] == 3
    assert evaluation["named_matches"] == 3
    assert evaluation["name_match_ratio"] == 1.0
    assert evaluation["unresolvable_address_ratio"] == 0.0
    # First-content-token diversity skips the vocative; openers are all "barris"/"kael".
    assert evaluation["dialogue_degeneracy"]["distinct_opener_ratio"] == 0.6667
    assert evaluation["distinct_first_content_token_ratio"] == 1.0

    # Unresolvable address and missing name match are counted honestly.
    bad = [
        _tick(0, (_speak(0, "kael", "nieznany", "Hej, ktoś tu jest?"),)),
        _tick(1, (_speak(1, "kael", "marta", "Kaelu, witaj."),)),
    ]
    evaluation_bad = evaluation_from_reports(bad, effects=effects)
    assert evaluation_bad["addresses_checked"] == 2
    assert evaluation_bad["unresolvable_address_ratio"] == 0.5
    assert evaluation_bad["name_match_ratio"] == 0.0

    # Without roster the address ratios are honest None, never invented zeros.
    no_roster = evaluation_from_reports(bad)
    assert no_roster["name_match_ratio"] is None
    assert no_roster["unresolvable_address_ratio"] is None


def test_system2_every_flag_and_summary_counters() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "benchmarks" / "harness" / "ab_external.py"), "--help"],
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
        timeout=60,
    )
    assert "--system2-every" in result.stdout

    synth = SimpleNamespace(
        calls=3,
        skipped=2,
        barrier_skipped=1,
        committed=[],
        rejected=[],
        rejection_reasons={},
        last_rejection=None,
    )
    args = argparse.Namespace(
        arm="B_d71",
        ticks=1,
        seed=42,
        s2=True,
        system2_every=5,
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
    reports = [_tick(0, ())]
    summary = ab_external._summary_result(
        args=args,
        settings=settings,
        caps=caps,
        s2_caps=caps,
        model_resolved=None,
        s2_resolved=None,
        s2_committed=[],
        synthesizer=synth,
        reports=reports,
        dialogue=[],
        capture=False,
        capture_prompts=False,
        excerpt_chars=0,
        reset_verified=True,
        wall=1.0,
        database="neo4j",
        trace_path=Path("trace.jsonl"),
        metrics=metrics_from_reports(reports),
        meters=[],
        commit="a" * 40,
        dirty=False,
        command="cmd",
        timestamp="2026-01-01T00:00:00+00:00",
    )
    assert summary["system2_every"] == 5
    assert summary["s2"]["every_n_ticks"] == 5
    assert summary["s2"]["calls"] == 3
    assert summary["s2"]["skipped"] == 3
    assert summary["s2"]["barrier_skipped"] == 1

    specs = ab_external._validate_matrix_specs(
        [{"arm": "B_s42", "out": "arms/a", "system2_every": 5}]
    )
    assert specs[0]["system2_every"] == 5
    with pytest.raises(ValueError, match="system2_every"):
        ab_external._validate_matrix_specs([{"arm": "B_s42", "out": "arms/a", "system2_every": 0}])


def _matrix_summary_payload(
    arm: str, seed: int, *, include_d71: bool = True, silent: int = 2
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "arm": arm,
        "seed": seed,
        "evaluation": {
            "threads_with_a_commit": seed - 41,
            "thread_span_ratio": 0.25 if seed == 42 else 0.75,
            "claims_checked": 2,
            "claims_with_matching_closure": 1,
            "claims_with_failed_transition": 0 if seed == 42 else 1,
            "addresses_checked": 4,
            "named_matches": 3,
            "unresolvable_addresses": 1,
            "name_match_ratio": 0.75,
            "unresolvable_address_ratio": 0.25,
            "distinct_first_content_token_ratio": 0.5,
            "turns": 3,
            "degraded": 0,
        },
        "metrics": {
            "turns": 3,
            "degraded": 0,
            "degraded_rate": 0.0,
            "degeneracy": {
                "id_leakage": {
                    "leakage_ratio": 0.25 if seed == 42 else 0.5,
                    "matches": 1,
                    "with_id_leakage": 1,
                    "s2_summaries": {"leakage_ratio": 0.0, "matches": 0},
                }
            },
        },
        "s2": {"calls": 2, "skipped": 1},
    }
    if include_d71:
        payload["metrics"]["answerhood"] = {
            "questions": 4,
            "answered_any": {
                "5": {"count": 2, "n": 4, "ratio": 0.5},
                "15": {"count": 3, "n": 4, "ratio": 0.75},
            },
            "answered_lexical": {
                "5": {"count": 1, "n": 4, "ratio": 0.25},
                "15": {"count": 2, "n": 4, "ratio": 0.5},
            },
            "reply_was_question": {"5": 1, "15": 1},
            "tick_distance": {"5": {"1": 2}, "15": {"1": 2, "4": 1}},
            "questions_in_horizon_window": {"5": 2, "15": 0},
            "answerable_questions": {"5": 2, "15": 4},
            "same_tick_replies": {"5": 0, "15": 0},
        }
        payload["metrics"]["society"] = {
            "fairness": {
                "available": True,
                "silent_agents": silent,
                "utterances": 6,
                "speech_share_max": 0.5,
                "speech_share_min": 0.0,
                "speech_entropy_normalised": 0.3,
            }
        }
    return payload


def test_matrix_pooling_new_keys_answerhood_and_fairness_aggregation() -> None:
    summaries = [
        _matrix_summary_payload("B_d71_s42", 42, silent=2),
        _matrix_summary_payload("B_d71_s43", 43, silent=3),
    ]
    aggregate = ab_external.matrix_evaluation_aggregate(summaries)
    pooled = aggregate["pooled"]
    assert pooled["threads_with_a_commit"] == 3  # 1 + 2
    assert pooled["claims_with_matching_closure"] == 2
    assert pooled["claims_with_failed_transition"] == 1
    assert pooled["addresses_checked"] == 8
    assert pooled["named_matches"] == 6
    assert pooled["s2_calls"] == 4
    assert pooled["s2_skipped"] == 2
    assert pooled["id_leakage_utterance_matches"] == 2
    assert "thread_span_ratio" in aggregate["metric_names"]
    rows = {row["arm"]: row for row in aggregate["rows"]}
    assert rows["B_d71_s42"]["thread_span_ratio"] == 0.25
    assert rows["B_d71_s43"]["thread_span_ratio"] == 0.75

    answerhood = aggregate["answerhood"]
    assert answerhood["runs"] == 2
    window5 = answerhood["windows"]["5"]
    assert window5["questions"] == 8
    assert window5["answered_any"] == {
        "count": 4,
        "n": 8,
        "ratio": 0.5,
        "wilson_95": window5["answered_any"]["wilson_95"],
    }
    assert window5["answered_lexical"]["count"] == 2
    assert window5["answered_lexical"]["n"] == 8
    assert window5["answered_lexical"]["ratio"] == 0.25
    assert window5["reply_was_question"] == 2
    assert window5["questions_in_horizon_window"] == 4
    assert window5["tick_distance"] == {"1": 4}

    fairness = aggregate["fairness"]
    assert fairness["runs_with_roster"] == 2
    assert fairness["pooled"]["silent_agents"] == 5
    assert fairness["pooled"]["utterances"] == 12
    assert fairness["pooled"]["speech_share_max"] == {"median": 0.5, "min": 0.5, "max": 0.5}

    # Summaries that predate the D71 keys keep honest None/absent values, never invented zeros.
    old = ab_external.matrix_evaluation_aggregate(
        [_matrix_summary_payload("B_old_s42", 42, include_d71=False)]
    )
    assert old["answerhood"]["windows"] == {}
    assert old["fairness"]["runs"] == 0
    assert old["fairness"]["pooled"]["silent_agents"] is None
    assert "threads_with_a_commit" in old["pooled"]  # present in this synthetic evaluation block
    old_no_eval = ab_external.matrix_evaluation_aggregate([{"arm": "B_old_s42", "seed": 42}])
    assert old_no_eval["answerhood"]["runs"] == 0
    assert old_no_eval["fairness"]["runs"] == 0


def test_td_143_dead_social_threads_wrapper_is_gone() -> None:
    from benchmarks.harness import metrics as metrics_module

    assert not hasattr(metrics_module, "_social_threads")
