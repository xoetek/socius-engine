"""X2-T5: the A/B metric block must report degraded-turn reasons, not only rejections."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from bench.metrics import metrics_from_reports

from socius_engine.domain import AgentTurnReport, RejectedAttempt, TickReport


def _report(agents: tuple[AgentTurnReport, ...]) -> TickReport:
    return TickReport(
        session_id="s",
        tick_id=0,
        status="COMMIT",
        rng_seed=1,
        graph_version_before=0,
        graph_version_after=1,
        agents=agents,
        trace_id="t",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


def test_degraded_turn_reasons_and_stale_snapshot_are_counted():
    """`E_STALE_SNAPSHOT` lives in fallback_reason/errors, not in rejected_attempts."""
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="barris",
                    action_type="WAIT",
                    degraded=True,
                    fallback_reason="E_STALE_SNAPSHOT",
                    errors=("E_STALE_SNAPSHOT",),
                ),
                AgentTurnReport(
                    agent_id="marta",
                    action_type="WAIT",
                    degraded=True,
                    fallback_reason="E_CYPHER_LEAK:E_CYPHER_LEAK",
                    errors=("E_CYPHER_LEAK:E_CYPHER_LEAK",),
                ),
                AgentTurnReport(
                    agent_id="kael",
                    action_type="SPEAK_TO",
                    attempts=2,
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_SCHEMA_MISSING_FIELD",
                            error_detail="Field required [rationale]",
                        ),
                    ),
                ),
                AgentTurnReport(
                    agent_id="marta2",
                    action_type="WAIT",
                    attempts=2,
                    # one failed provider response, one repair: the turn errors also carry the
                    # downstream E_UNKNOWN_ACTION echo (Round-37 table reconciliation).
                    errors=("E_JSON_PARSE:Unterminated string", "E_UNKNOWN_ACTION:unknown action"),
                    rejected_attempts=(
                        RejectedAttempt(attempt=1, error_code="E_JSON_PARSE", error_detail="cut"),
                    ),
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["degraded"] == 2
    assert metrics["degraded_reasons"] == {"E_CYPHER_LEAK": 1, "E_STALE_SNAPSHOT": 1}
    assert metrics["turn_errors"] == {
        "E_CYPHER_LEAK": 1,
        "E_JSON_PARSE": 1,
        "E_STALE_SNAPSHOT": 1,
        "E_UNKNOWN_ACTION": 1,
    }
    # `errors` is rejection-only; `turn_errors` is the per-turn view used by the thesis table.
    assert metrics["errors"] == {"E_JSON_PARSE": 1, "E_SCHEMA_MISSING_FIELD": 1}
    assert metrics["stale_snapshot"] == 1
    # Actions count every turn, including degraded WAITs (A: 20 WAIT, not 4).
    assert metrics["actions"] == {"SPEAK_TO": 1, "WAIT": 3}
    assert metrics["repairs"] == 2


def test_metrics_split_schema_repairs_from_transport_failures():
    """D16-T3/R2: one repair number had two meanings; each keeps its own predicate and denominator."""
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="kael",
                    action_type="WAIT",
                    degraded=True,
                    fallback_reason="InferenceClientError",
                    transport_cause="RetryableError: retryable HTTP 429",
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="InferenceClientError",
                            error_detail="RetryableError: retryable HTTP 429",
                        ),
                    ),
                ),
                AgentTurnReport(
                    agent_id="barris",
                    action_type="SPEAK_TO",
                    attempts=2,
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_SCHEMA_MISSING_FIELD",
                            error_detail="Field required [action.SPEAK_TO.dialogue]",
                        ),
                    ),
                ),
                AgentTurnReport(
                    agent_id="marta",
                    action_type="WAIT",
                    attempts=2,
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1, error_code="E_JSON_PARSE", error_detail="Unterminated string"
                        ),
                    ),
                ),
                AgentTurnReport(agent_id="kael2", action_type="WAIT", attempts=1),
                # A turn that repaired once and then lost the retry to the provider: it is a
                # transport failure, not evidence that the schema needed a second repair.
                AgentTurnReport(
                    agent_id="barris2",
                    action_type="WAIT",
                    attempts=2,
                    degraded=True,
                    fallback_reason="InferenceClientError",
                    transport_cause="RetryableError: response-header deadline exceeded",
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_SCHEMA_MISSING_FIELD",
                            error_detail="Field required [rationale]",
                        ),
                        RejectedAttempt(
                            attempt=2,
                            error_code="InferenceClientError",
                            error_detail="RetryableError: response-header deadline exceeded",
                        ),
                    ),
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["turn_count"] == 5
    assert metrics["schema_repairs"] == 2
    assert metrics["transport_failures"] == 2
    assert metrics["turns_without_transport"] == 3
    # 2 schema repairs over the 3 turns that reached the model (both transport-failed turns
    # excluded, including the one that repaired before the provider died) ...
    assert metrics["schema_repair_rate"] == 0.6667
    assert metrics["schema_repair_rate_all_turns"] == 0.4
    # ... versus the transport failures over every turn, and the raw per-turn share.
    assert metrics["transport_failure_rate"] == 0.4
    # D16-R2: the multi-attempt quantity is wider than the schema-repair count -- the turn that
    # repaired and was then lost to the provider is a multi-attempt turn, not a schema repair.
    assert metrics["multi_attempt_turns"] == 3
    assert metrics["multi_attempt_rate"] == 1.0
    assert metrics["multi_attempt_rate_all_turns"] == 0.6
    assert metrics["repair_rate_all_turns"] == 0.6
    assert metrics["unclassified_multi_attempt_turns"] == 0
    # The X2 key names survive as aliases of the historical multi-attempt quantity, and are
    # explicitly *not* the T3 schema-repair count (D16-R2).
    assert metrics["repairs"] == metrics["multi_attempt_turns"]
    assert metrics["repair_rate"] == metrics["multi_attempt_rate"]
    assert metrics["repairs"] != metrics["schema_repairs"]
    assert metrics["transport_causes"] == {
        "RetryableError: response-header deadline exceeded": 1,
        "RetryableError: retryable HTTP 429": 1,
    }


def test_multi_attempt_turn_without_a_rejection_is_not_a_schema_repair():
    """D16-R2 / audit B2: the B+S2 tick-61 shape must not be counted as a schema repair.

    `tick 61 marta`: attempts=3, degraded=True, fallback_reason="E_STALE_SNAPSHOT" and no rejection
    record at all. It is a parked D15 contention failure, so the class cannot be decided from the
    trace: it is a multi-attempt turn (reported) and zero schema repairs (never guessed).
    """
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="marta",
                    action_type="WAIT",
                    attempts=3,
                    degraded=True,
                    fallback_reason="E_STALE_SNAPSHOT",
                    errors=("E_STALE_SNAPSHOT",),
                    rejected_attempts=(),
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["schema_repairs"] == 0
    assert metrics["schema_repair_rate"] == 0.0
    assert metrics["multi_attempt_turns"] == 1
    assert metrics["multi_attempt_rate"] == 1.0
    assert metrics["unclassified_multi_attempt_turns"] == 1
    # The X2 alias follows the multi-attempt quantity, not the strict repair count.
    assert metrics["repairs"] == 1
    assert metrics["schema_repairs"] == 0


def test_historical_multi_attempt_turns_are_not_called_schema_repairs():
    """D16-R2: an arm-A-shaped turn (attempts=2, no rejection record) stays labelled, not repaired.

    The `4386cac` trace predates `rejected_attempts`, so its 17 multi-attempt turns must be reported
    as multi-attempt/unclassified and must not be conflated with the T3 schema-repair count, which
    is decidable only from a rejection record.
    """
    reports = [
        _report(
            (
                # Arm-A shape: two attempts, no rejection diagnostics, not degraded.
                AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=2),
                # A decidable strict repair: attempts>1 with a non-transport rejection.
                AgentTurnReport(
                    agent_id="barris",
                    action_type="SPEAK_TO",
                    attempts=2,
                    rejected_attempts=(
                        RejectedAttempt(
                            attempt=1,
                            error_code="E_SCHEMA_MISSING_FIELD",
                            error_detail="Field required [rationale]",
                        ),
                    ),
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["multi_attempt_turns"] == 2
    assert metrics["schema_repairs"] == 1
    assert metrics["unclassified_multi_attempt_turns"] == 1
    assert metrics["multi_attempt_rate"] == 1.0
    assert metrics["schema_repair_rate"] == 0.5
    # The historical X2 key is the multi-attempt count and deliberately differs from the T3 count.
    assert metrics["repairs"] == metrics["multi_attempt_turns"]
    assert metrics["repairs"] != metrics["schema_repairs"]


def test_dropped_key_telemetry_is_aggregated_per_arm():
    """D16-T3: per-turn dropped-key telemetry is summed and merged into one arm histogram."""
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="kael",
                    action_type="WAIT",
                    dropped_keys=2,
                    dropped_key_histogram={"action.tone": 1, "target": 1},
                ),
                AgentTurnReport(
                    agent_id="marta",
                    action_type="WAIT",
                    dropped_keys=1,
                    dropped_key_histogram={"target": 1},
                ),
                # A turn without normalisation telemetry (old trace) contributes nothing.
                AgentTurnReport(agent_id="barris", action_type="WAIT"),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["dropped_keys"] == 3
    assert metrics["dropped_key_histogram"] == {"action.tone": 1, "target": 2}


def test_missing_field_and_extra_key_residuals_are_counted():
    """A8: the residual classes are counted by class, not hand-summed from error_details."""
    rejected = (
        RejectedAttempt(
            attempt=1,
            error_code="E_SCHEMA_MISSING_FIELD",
            error_detail="Field required [action.SPEAK_TO.dialogue]",
        ),
        RejectedAttempt(
            attempt=2,
            error_code="E_SCHEMA_MISSING_FIELD",
            error_detail="Field required [rationale]",
        ),
        RejectedAttempt(
            attempt=1,
            error_code="E_SCHEMA_TYPE",
            error_detail="Extra inputs are not permitted [agent]",
        ),
        RejectedAttempt(
            attempt=2,
            error_code="E_SCHEMA_TYPE",
            error_detail="extra_forbidden at /action",
        ),
        RejectedAttempt(attempt=1, error_code="E_JSON_PARSE", error_detail="Unterminated string"),
    )
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="kael",
                    action_type="SPEAK_TO",
                    attempts=3,
                    rejected_attempts=rejected,
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    # Every trailing JSON pointer is counted, whatever the error class (the extra-key rejection
    # names `agent`, which is also the field the model invented).
    assert metrics["missing_fields"] == {
        "action.SPEAK_TO.dialogue": 1,
        "agent": 1,
        "rationale": 1,
    }
    assert metrics["extra_key_rejections"] == 2  # "extra inputs" + "extra_forbidden"
    assert metrics["missing_rationale_rejections"] == 1
    assert metrics["missing_dialogue_rejections"] == 1


def test_finish_reason_histogram_is_reported():
    """D16-T4: a truncated provider stop (`length`) must be visible next to `stop`."""
    reports = [
        _report(
            (
                AgentTurnReport(agent_id="kael", action_type="WAIT", finish_reason="length"),
                AgentTurnReport(agent_id="barris", action_type="WAIT", finish_reason="stop"),
                AgentTurnReport(agent_id="marta", action_type="WAIT"),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["finish_reason"] == {"length": 1, "none": 1, "stop": 1}


def _missing_field_rejection(attempt: int, detail: str, excerpt: str | None) -> RejectedAttempt:
    """One rejected provider attempt, optionally with the recorded payload excerpt."""
    return RejectedAttempt(
        attempt=attempt,
        error_code="E_SCHEMA_MISSING_FIELD",
        error_detail=detail,
        payload_excerpt=excerpt,
    )


def test_rationale_rejection_classes_are_distinguished():
    """D16-R2: the excerpt decides hoistable vs decision-level gap vs undecidable.

    The three shapes are the ones D16-R2 separates: a decision-level value D16-T1 could hoist, an
    action-only value with nothing to hoist from (the measured fresh residual), and a rejection
    with no excerpt (capture disabled or a pre-X2 trace) whose class must stay undecided.
    """
    rejected = (
        # (a) the decision level carries the value, the action does not: D16-T1 hoists this.
        _missing_field_rejection(
            1,
            "Field required [rationale]",
            '{"action": {"type": "WAIT", "duration_ticks": 1}, "rationale": "waiting"}',
        ),
        # (b) only the action carries it: nothing to hoist from.
        _missing_field_rejection(
            2,
            "Field required [rationale]",
            '{"action": {"type": "WAIT", "rationale": "waiting"}}',
        ),
        # (c) no excerpt: the class cannot be decided, so it is not guessed.
        _missing_field_rejection(1, "Field required [rationale]", None),
    )
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="kael",
                    action_type="WAIT",
                    attempts=3,
                    rejected_attempts=rejected,
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["hoistable_rationale_rejections"] == 1
    assert metrics["decision_rationale_missing_rejections"] == 1
    # The excerpt is absent, so the attempt is neither hoistable nor a decision-level gap.
    assert metrics["unclassified_rationale_rejections"] == 1
    # The umbrella keeps its X2 meaning: every rejection whose pointer names `rationale` counts.
    assert metrics["missing_rationale_rejections"] == 3
    assert (
        metrics["hoistable_rationale_rejections"]
        + metrics["decision_rationale_missing_rejections"]
        + metrics["unclassified_rationale_rejections"]
        == metrics["missing_rationale_rejections"]
    )
    assert metrics["hoistable_dialogue_rejections"] == 0
    assert metrics["decision_dialogue_missing_rejections"] == 0


def test_dialogue_rejection_classes_are_distinguished():
    """D16-R2: the same three classes for `action.SPEAK_TO.dialogue`.

    The pointer in the fresh traces is `[action.SPEAK_TO.dialogue]`, so the class is decided from
    the action dict, exactly as for `rationale`.
    """
    rejected = (
        # (a) decision-level dialogue present, action dialogue absent: hoistable.
        _missing_field_rejection(
            1,
            "Field required [action.SPEAK_TO.dialogue]",
            '{"action": {"type": "SPEAK_TO", "target_agent_id": "a:kael"}, "dialogue": "hello"}',
        ),
        # (b) action dialogue present, no decision-level dialogue: nothing to hoist from.
        _missing_field_rejection(
            2,
            "Field required [action.SPEAK_TO.dialogue]",
            '{"action": {"type": "SPEAK_TO", "target_agent_id": "a:kael", "dialogue": "hello"}}',
        ),
        # (c) no excerpt: undecided, never guessed.
        _missing_field_rejection(1, "Field required [action.SPEAK_TO.dialogue]", None),
    )
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="barris",
                    action_type="SPEAK_TO",
                    attempts=3,
                    rejected_attempts=rejected,
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["hoistable_dialogue_rejections"] == 1
    assert metrics["decision_dialogue_missing_rejections"] == 1
    assert metrics["unclassified_dialogue_rejections"] == 1
    assert metrics["missing_dialogue_rejections"] == 3
    assert (
        metrics["hoistable_dialogue_rejections"]
        + metrics["decision_dialogue_missing_rejections"]
        + metrics["unclassified_dialogue_rejections"]
        == metrics["missing_dialogue_rejections"]
    )
    assert metrics["hoistable_rationale_rejections"] == 0
    assert metrics["decision_rationale_missing_rejections"] == 0


def test_unparseable_excerpt_is_not_guessed():
    """D16-R2: a truncated (unparseable) excerpt is undecidable, not "field absent"."""
    reports = [
        _report(
            (
                AgentTurnReport(
                    agent_id="marta",
                    action_type="WAIT",
                    attempts=2,
                    rejected_attempts=(
                        # The excerpt is cut mid-string, so it is not JSON any more.
                        _missing_field_rejection(
                            1, "Field required [rationale]", '{"action": {"type": "WA'
                        ),
                    ),
                ),
            )
        )
    ]
    metrics = metrics_from_reports(reports)

    assert metrics["unclassified_rationale_rejections"] == 1
    assert metrics["hoistable_rationale_rejections"] == 0
    assert metrics["decision_rationale_missing_rejections"] == 0
    assert metrics["missing_rationale_rejections"] == 1
