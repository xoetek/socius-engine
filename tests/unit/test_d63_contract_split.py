"""D63: module split, structured TurnDiagnostics, Polish prompts module and comment hygiene.

Behaviour-neutral refactor proofs: the public facades stay intact, diagnostics are excluded from
the deterministic digest by construction (a new sub-model field is excluded automatically), the
Polish prompt strings render byte-identically from one module, and touched modules carry no
ticket-only comments without a reason.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from pydantic import Field
from tests.helpers import REPO_ROOT, is_ticket_only_comment, iter_python_comments, read_repo_text

from socius_engine.domain import (
    AgentTurnReport,
    TickReport,
    TurnDiagnostics,
    day_clock,
    predicates,
    questions,
    routine,
)
from socius_engine.domain.prompts_pl import (
    AFFORDANCE_LEGEND,
    DAY_PHASES,
    EVENT_SUMMARY_TEMPLATES,
    MA_DLUG,
    QUESTION_ANSWER_CLAUSE,
    QUESTION_TOKENS,
    REPEAT_REPAIR_HINT,
    ROUTINE_KINDS,
    S2_CONTRACT_HINT_TEMPLATE,
    S2_SYSTEM_PROMPT,
    STRUCTURED_HINT_TEXT,
    SYSTEM_PROMPT,
    render_s2_contract_hint,
)
from socius_engine.orchestrator import TurnRunner, context_builder, synthesizer
from socius_engine.orchestrator import tick_engine as tick_engine_module
from socius_engine.orchestrator import turn as turn_module

DIAGNOSTIC_FIELDS = (
    "attempted_action_type",
    "raw_intent",
    "resolved_action",
    "rejected_attempts",
    "dropped_keys",
    "dropped_key_histogram",
    "hoisted_keys",
    "hoisted_key_histogram",
    "repetitions_blocked",
    "aliased_key_histogram",
    "inferred_type_histogram",
    "unwrapped_action_wrapper",
    "tone_unknown",
    "dropped_proposals",
    "dropped_proposal_reasons",
    "transport_cause",
    "finish_reason",
    "conflict_retry",
    "repair_applications",
    "target_name_repairs",
    "appended_speech",
)

TOUCHED_MODULES = (
    "src/socius_engine/domain/__init__.py",
    "src/socius_engine/domain/day_clock.py",
    "src/socius_engine/domain/decision.py",
    "src/socius_engine/domain/diagnostics.py",
    "src/socius_engine/domain/invariants.py",
    "src/socius_engine/domain/ontology.py",
    "src/socius_engine/domain/predicates.py",
    "src/socius_engine/domain/prompts_pl.py",
    "src/socius_engine/domain/questions.py",
    "src/socius_engine/domain/routine.py",
    "src/socius_engine/api/mock.py",
    "src/socius_engine/cli/commands/bench.py",
    "src/socius_engine/graph/serializer.py",
    "src/socius_engine/graph/writer.py",
    "src/socius_engine/orchestrator/consistency.py",
    "src/socius_engine/orchestrator/context_builder.py",
    "src/socius_engine/orchestrator/gatekeeper.py",
    "src/socius_engine/orchestrator/prompt_assembly.py",
    "src/socius_engine/orchestrator/synthesizer.py",
    "src/socius_engine/orchestrator/tick_arrivals.py",
    "src/socius_engine/orchestrator/tick_base.py",
    "src/socius_engine/orchestrator/tick_constants.py",
    "src/socius_engine/orchestrator/tick_engine.py",
    "src/socius_engine/orchestrator/tick_helpers.py",
    "src/socius_engine/orchestrator/tick_ingress.py",
    "src/socius_engine/orchestrator/tick_lifecycle.py",
    "src/socius_engine/orchestrator/tick_player.py",
    "src/socius_engine/orchestrator/tick_prompts.py",
    "src/socius_engine/orchestrator/tick_turns.py",
    "src/socius_engine/orchestrator/tick_world.py",
    "src/socius_engine/orchestrator/turn.py",
    "src/socius_engine/orchestrator/turn_constants.py",
    "src/socius_engine/orchestrator/turn_envelope.py",
    "src/socius_engine/orchestrator/turn_models.py",
    "src/socius_engine/orchestrator/turn_player.py",
    "src/socius_engine/orchestrator/turn_repair.py",
    "src/socius_engine/orchestrator/validators.py",
)

PROMPT_HASHES = {
    "system_prompt": "19c4f8e11bcd0c73e6fcb9ba7c581e2b50be535387f68bc0c0c40d7d3ee85c66",
    "repeat_hint": "02162af2f8afbcd4856db91a0815a73ba6fac5df88101ae6d073bb9eed0a469b",
    "s2_system_prompt": "278469f681c2346ebea6c4bc40a08ef520a5f2023af9eb7957bbb09ef090f09a",
    "structured_hint_json_object": "fa6db1c7c06e8f34df24dd53b4db1eaa4a493423b9e80306bf8fa9752420f77b",
    "s2_contract_hint": "43d8679a15d16b082802155c19063c3902784e1e7e658966935f9ac668ccb885",
}


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _tick_report(agents: tuple[AgentTurnReport, ...]) -> TickReport:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return TickReport(
        session_id="d63",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=agents,
        trace_id="d63:tick:0",
        started_at=now,
        finished_at=now,
    )


# -- A1: module split behind unchanged facades ---------------------------------


def test_turn_and_tick_engine_are_split_into_cohesive_modules() -> None:
    expected_new_modules = (
        "src/socius_engine/domain/prompts_pl.py",
        "src/socius_engine/orchestrator/prompt_assembly.py",
        "src/socius_engine/orchestrator/turn_constants.py",
        "src/socius_engine/orchestrator/turn_envelope.py",
        "src/socius_engine/orchestrator/turn_models.py",
        "src/socius_engine/orchestrator/turn_player.py",
        "src/socius_engine/orchestrator/turn_repair.py",
        "src/socius_engine/orchestrator/tick_base.py",
        "src/socius_engine/orchestrator/tick_constants.py",
        "src/socius_engine/orchestrator/tick_helpers.py",
        "src/socius_engine/orchestrator/tick_ingress.py",
        "src/socius_engine/orchestrator/tick_arrivals.py",
        "src/socius_engine/orchestrator/tick_lifecycle.py",
        "src/socius_engine/orchestrator/tick_player.py",
        "src/socius_engine/orchestrator/tick_prompts.py",
        "src/socius_engine/orchestrator/tick_turns.py",
        "src/socius_engine/orchestrator/tick_world.py",
    )
    for rel in expected_new_modules:
        assert (REPO_ROOT / rel).is_file(), rel
    turn_source = read_repo_text("src/socius_engine/orchestrator/turn.py")
    tick_source = read_repo_text("src/socius_engine/orchestrator/tick_engine.py")
    for moved in (
        "def normalise_action_envelope(",
        "def normalise_decision_payload(",
        "def _repair_instruction(",
        "def transport_cause_text(",
    ):
        assert moved not in turn_source
    for moved in (
        "def _adapter_call(",
        "def _arrival_pass(",
        "def _ambient_beat(",
        "def _daily_plans(",
        "def _process_player_dialogues(",
        "def _signals(",
        "def _character_updates(",
        "def _ingest_speech_stimuli(",
        "def _commit_system2_barrier(",
        "def reset_for_replay(",
    ):
        assert moved not in tick_source
    assert len(turn_source.splitlines()) < 1200
    assert len(tick_source.splitlines()) < 900


def test_facade_reexports_and_method_surfaces_stay_intact() -> None:
    from socius_engine.orchestrator import prompt_assembly, turn_envelope, turn_models, turn_repair
    from socius_engine.orchestrator.tick_constants import (
        AMBIENT_LEASE_OWNER,
        CHARACTER_TURN_NAMESPACE,
        EXTERNAL_EVENT_EPOCH,
        MOVE_LEASE_OWNER,
        PLANNER_TURN_NAMESPACE,
    )

    assert turn_module.TurnRunner is TurnRunner
    assert turn_module.normalise_action_envelope is turn_envelope.normalise_action_envelope
    assert turn_module.normalise_decision_payload is turn_envelope.normalise_decision_payload
    assert turn_module.normalise_dialogue is turn_envelope.normalise_dialogue
    assert turn_module.action_field_names is turn_envelope.action_field_names
    assert turn_module._repair_instruction is turn_repair._repair_instruction
    assert turn_module.transport_cause_text is turn_repair.transport_cause_text
    assert turn_module.SYSTEM_PROMPT == SYSTEM_PROMPT
    assert turn_module.QUESTION_ANSWER_CLAUSE == QUESTION_ANSWER_CLAUSE
    assert turn_module.build_turn_messages is prompt_assembly.build_turn_messages
    assert turn_module.PreparedTurn is turn_models.PreparedTurn
    assert turn_module.TurnResult is turn_models.TurnResult
    assert turn_module.PlayerValidation is turn_models.PlayerValidation
    for method in (
        "prepare",
        "validate_player_action",
        "validate_player_dialogue",
        "run",
        "run_recorded",
        "run_prepared",
        "reset_for_replay",
    ):
        assert callable(getattr(TurnRunner, method))

    engine = tick_engine_module.TickEngine
    for method in (
        "_adapter_call",
        "_ingest_external_rows",
        "_external_row",
        "_arrival_pass",
        "_due_arrivals",
        "_commit_system2_barrier",
        "_turn",
        "_ingest_speech_stimuli",
        "_ambient_beat",
        "_routine_records",
        "_character_updates",
        "_daily_plans",
        "_daily_fixture_refs",
        "_planner_task_rows",
        "_signals",
        "_graph_version",
        "_process_player_dialogues",
        "_run_player_action_turn",
        "_note_conflict",
        "_system2_runs_on_tick",
        "reset_for_replay",
        "run",
        "run_tick",
    ):
        assert callable(getattr(engine, method)), method
    assert tick_engine_module.AMBIENT_LEASE_OWNER == AMBIENT_LEASE_OWNER
    assert tick_engine_module.CHARACTER_TURN_NAMESPACE == CHARACTER_TURN_NAMESPACE
    assert tick_engine_module.EXTERNAL_EVENT_EPOCH == EXTERNAL_EVENT_EPOCH
    assert tick_engine_module.MOVE_LEASE_OWNER == MOVE_LEASE_OWNER
    assert tick_engine_module.PLANNER_TURN_NAMESPACE == PLANNER_TURN_NAMESPACE
    assert tick_engine_module._DEMO_FIXTURE_PATH.is_file()


# -- A2: TurnDiagnostics, flat serialization, exclusion by construction ---------


def test_diagnostics_submodel_gathers_all_fields_and_serializes_flat() -> None:
    assert tuple(TurnDiagnostics.model_fields) == DIAGNOSTIC_FIELDS
    assert "diagnostics" in AgentTurnReport.model_fields
    assert not (set(DIAGNOSTIC_FIELDS) & set(AgentTurnReport.model_fields))

    report = AgentTurnReport(
        agent_id="kael",
        action_type="SPEAK_TO",
        attempts=2,
        degraded=True,
        attempted_action_type="SPEAK_TO",
        raw_intent={"verb": "mów"},
        resolved_action={"type": "SPEAK_TO", "rule_id": "mów"},
        dropped_keys=2,
        dropped_key_histogram={"tone": 2},
        hoisted_keys=1,
        hoisted_key_histogram={"rationale": 1},
        repetitions_blocked=3,
        aliased_key_histogram={"action.target->target_agent_id": 1},
        inferred_type_histogram={"SPEAK_TO": 1},
        unwrapped_action_wrapper={"SPEAK_TO": 1},
        tone_unknown=1,
        dropped_proposals=1,
        dropped_proposal_reasons={"E_SCHEMA_TYPE": 1},
        transport_cause="TimeoutError: timeout",
        finish_reason="stop",
        conflict_retry=1,
        repair_applications={"empty_speak_to": 1},
        target_name_repairs=2,
        appended_speech={"e_s:1:kael:speak:1": "Cześć."},
    )
    assert report.attempted_action_type == "SPEAK_TO"
    assert report.raw_intent == {"verb": "mów"}
    assert report.resolved_action == {"type": "SPEAK_TO", "rule_id": "mów"}
    assert report.dropped_keys == 2
    assert report.hoisted_key_histogram == {"rationale": 1}
    assert report.repetitions_blocked == 3
    assert report.tone_unknown == 1
    assert report.dropped_proposal_reasons == {"E_SCHEMA_TYPE": 1}
    assert report.transport_cause == "TimeoutError: timeout"
    assert report.finish_reason == "stop"
    assert report.conflict_retry == 1
    assert report.repair_applications == {"empty_speak_to": 1}
    assert report.target_name_repairs == 2
    assert report.appended_speech == {"e_s:1:kael:speak:1": "Cześć."}

    dumped = report.model_dump(mode="json")
    assert "diagnostics" not in dumped
    for name in DIAGNOSTIC_FIELDS:
        assert name in dumped, name
    assert dumped["dropped_keys"] == 2
    assert dumped["finish_reason"] == "stop"

    dumped_json = json.loads(report.model_dump_json())
    assert "diagnostics" not in dumped_json
    assert dumped_json["hoisted_keys"] == 1
    assert dumped_json["conflict_retry"] == 1

    roundtrip = AgentTurnReport.model_validate(dumped)
    assert roundtrip == report
    copied = report.model_copy(update={"hoisted_keys": 9, "repetitions_blocked": 4})
    assert copied.hoisted_keys == 9
    assert copied.repetitions_blocked == 4
    assert copied.dropped_keys == 2


def test_diagnostics_are_digest_excluded_by_construction() -> None:
    base = AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1)
    changed = AgentTurnReport(
        agent_id="kael",
        action_type="WAIT",
        attempts=1,
        attempted_action_type="IMPROVISE",
        raw_intent={"verb": "x"},
        resolved_action={"type": "WAIT"},
        dropped_keys=5,
        dropped_key_histogram={"extra": 5},
        hoisted_keys=4,
        hoisted_key_histogram={"rationale": 4},
        repetitions_blocked=2,
        aliased_key_histogram={"action.target->target_agent_id": 2},
        inferred_type_histogram={"WAIT": 2},
        unwrapped_action_wrapper={"WAIT": 2},
        tone_unknown=2,
        dropped_proposals=2,
        dropped_proposal_reasons={"E_SCHEMA_TYPE": 2},
        transport_cause="TimeoutError: timeout",
        finish_reason="length",
        conflict_retry=1,
    )
    assert _tick_report((base,)).deterministic_digest() == (
        _tick_report((changed,)).deterministic_digest()
    )
    control = AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1, degraded=True)
    assert _tick_report((control,)).deterministic_digest() != (
        _tick_report((base,)).deterministic_digest()
    )

    digest_source = inspect.getsource(TickReport.deterministic_digest)
    assert '"diagnostics"' in digest_source
    for name in DIAGNOSTIC_FIELDS:
        assert f'"{name}"' not in digest_source, name


def test_new_diagnostics_field_is_excluded_without_touching_the_digest() -> None:
    class ExtendedDiagnostics(TurnDiagnostics):
        new_probe: int = 0

    class ExtendedAgentTurnReport(AgentTurnReport):
        diagnostics: ExtendedDiagnostics = Field(default_factory=ExtendedDiagnostics)

    first = ExtendedAgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1)
    second = ExtendedAgentTurnReport(
        agent_id="kael",
        action_type="WAIT",
        attempts=1,
        diagnostics=ExtendedDiagnostics(new_probe=99),
    )
    assert second.model_dump(mode="json")["new_probe"] == 99
    assert _tick_report((first,)).deterministic_digest() == (
        _tick_report((second,)).deterministic_digest()
    )


# -- A3: Polish prompt/domain strings live in one module ------------------------


def test_prompt_constants_live_in_prompts_module_with_identical_bytes() -> None:
    assert turn_module.SYSTEM_PROMPT == SYSTEM_PROMPT
    assert turn_module.QUESTION_ANSWER_CLAUSE == QUESTION_ANSWER_CLAUSE
    assert turn_module._REPEAT_REPAIR_HINT == REPEAT_REPAIR_HINT
    assert synthesizer.S2_SYSTEM_PROMPT == S2_SYSTEM_PROMPT
    assert render_s2_contract_hint(20) == synthesizer.S2_CONTRACT_HINT
    assert context_builder.AFFORDANCE_LEGEND == AFFORDANCE_LEGEND
    assert predicates.MA_DLUG == MA_DLUG
    assert questions.QUESTION_TOKENS == QUESTION_TOKENS
    assert day_clock.PHASES == DAY_PHASES
    assert routine.ROUTINE_KINDS == ROUTINE_KINDS
    assert len(EVENT_SUMMARY_TEMPLATES) >= 8
    assert S2_CONTRACT_HINT_TEMPLATE.startswith("\n\nKontrakt")

    assert _sha256(SYSTEM_PROMPT) == PROMPT_HASHES["system_prompt"]
    assert _sha256(REPEAT_REPAIR_HINT) == PROMPT_HASHES["repeat_hint"]
    assert _sha256(S2_SYSTEM_PROMPT) == PROMPT_HASHES["s2_system_prompt"]
    assert _sha256(STRUCTURED_HINT_TEXT) == PROMPT_HASHES["structured_hint_json_object"]
    assert _sha256(render_s2_contract_hint(20)) == PROMPT_HASHES["s2_contract_hint"]


def _string_literals_with_polish_chars(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    docstrings: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                docstrings.add(id(body[0].value))
    polish = re.compile("[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]")
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in docstrings
            and polish.search(node.value)
        ):
            found.append((getattr(node, "lineno", 0), node.value[:80]))
    return found


def test_polish_string_literals_live_only_in_prompts_module_and_fixture_data() -> None:
    allowed = {
        "domain/prompts_pl.py",
        "simulation/worldgen.py",
        "simulation/scripted.py",
        "simulation/scripted_inference.py",
        "graph/seed.py",  # static Cypher write template, not a rendered prompt/summary
    }
    offenders: list[str] = []
    src_root = REPO_ROOT / "src" / "socius_engine"
    for path in sorted(src_root.rglob("*.py")):
        rel = path.relative_to(src_root).as_posix()
        if rel in allowed:
            continue
        for lineno, literal in _string_literals_with_polish_chars(path):
            offenders.append(f"{rel}:{lineno}: {literal!r}")
    assert offenders == []


# -- A4: touched modules carry no bare ticket-only comments --------------------


def test_touched_modules_have_no_ticket_only_comments() -> None:
    bare: list[str] = []
    for rel in TOUCHED_MODULES:
        path = REPO_ROOT / rel
        assert path.is_file(), rel
        for lineno, comment in iter_python_comments(path):
            if is_ticket_only_comment(comment):
                bare.append(f"{rel}:{lineno}: {comment}")
    assert bare == []
