"""Metric extraction for the external A/B arms.

One definition shared by the runner (`--arm B`/`B+S2`) and the assembler (`--assemble`), so the
tracked summary can be recomputed from a recorded trace without re-sampling the provider.

Turn-level failures are not all rejection attempts: `E_STALE_SNAPSHOT` (and an inference outage) is
recorded in `AgentTurnReport.fallback_reason`/`errors`, not in `rejected_attempts`. The metric block
therefore carries both histograms (X2-T5 / Round-35 finding).

D16-T3/R2 splits "repair" into two explicitly labelled quantities. They are **not** the same
number and must never be conflated:

* `schema_repairs` / `schema_repair_rate` are the **T3 contract definition**: a turn with
  `attempts > 1` **and** at least one rejected attempt whose `error_code` is not a transport
  failure, and which did not itself end in a transport failure. `schema_repair_rate` divides by
  the turns **without** a transport failure — this is the number the normalisation gate reports.
  `schema_repair_rate_all_turns` is the same numerator over every turn.
* `multi_attempt_turns` / `multi_attempt_rate` count **every** turn with `attempts > 1`, whatever
  the reason (a schema repair, a provider outage, a parked contention failure). This is the
  historical X2 quantity, kept for the comparison with the X2 arms.

`repairs`/`repair_rate` keep their X2 key names and mean `multi_attempt_turns`/
`multi_attempt_rate` (the historical X2 meaning). **They are NOT the T3 schema-repair count**;
`schema_repairs`/`schema_repair_rate` are. `repair_rate_all_turns` is likewise the X2 alias of
`multi_attempt_rate_all_turns`.

`unclassified_multi_attempt_turns` are the multi-attempt turns with **no** `rejected_attempts`
record at all: their class cannot be decided from the trace (the arm-A `4386cac` trace predates
rejection diagnostics, so its 17 land here). They are reported, never counted as schema repairs.

D16-R2 adds a second, mechanical split inside `E_SCHEMA_MISSING_FIELD`: the trailing JSON pointer
names the missing field, and the recorded `payload_excerpt` decides *why* it was missing.
`hoistable_<field>_rejections` is the class D16-T1 removes (the decision level carried a value, the
action did not), `decision_<field>_missing_rejections` is the residual with nothing to hoist from,
and `unclassified_<field>_rejections` is an attempt whose excerpt is absent/unparseable — the class
is then not decided, never guessed. `missing_<field>_rejections` stays the umbrella total (every
rejection whose pointer names the field), so the three classes can be checked against it.

D20-T5 adds the repair telemetry (hoisted keys, blocked repetitions, `E_EMPTY_RESPONSE`,
`truncated`, `repair_outcomes`) and a read-only **degeneracy** block computed from the committed
`SPEAK_TO` dialogue. A turn that recovered from a provider token cut (`E_TRUNCATED`) or an empty
response (`E_EMPTY_RESPONSE`) is *not* a schema repair: those codes are non-schema.

Everything in the degeneracy block is a **diagnostic**, not a quality claim: it counts verbatim
repeats, opener diversity, 6-gram reuse, engine-vocabulary leakage and MATTR-50. No wall clock is
read anywhere in this module, so two runs over the same reports produce byte-identical output.
"""

from __future__ import annotations

import json
import re
import statistics
import unicodedata
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only, keeps the module import-light
    from socius_engine.domain import TickReport

__all__ = [
    "ENGINE_VOCABULARY",
    "NON_SCHEMA_REJECTION_CODES",
    "TRANSPORT_FAILURES",
    "degeneracy_from_reports",
    "metrics_from_reports",
]

# D16-T3: the two codes the turn path records in ``fallback_reason`` when the provider never
# produced a usable response. They are not schema repairs: no payload was there to repair.
TRANSPORT_FAILURES = frozenset({"InferenceClientError", "CapabilityError"})

# D20-T2/D20-T5: a provider cut (``E_TRUNCATED``) or an empty completion (``E_EMPTY_RESPONSE``) is
# a *retry*, not a schema repair: no payload was wrong. The strict schema-repair predicate therefore
# tests every rejected attempt against this wider set, while ``transport_failures``/
# ``transport_failure_rate`` stay keyed on ``TRANSPORT_FAILURES`` alone (a named contract code the
# turn path degraded on, versus another failed provider call).
NON_SCHEMA_REJECTION_CODES = TRANSPORT_FAILURES | frozenset({"E_TRUNCATED", "E_EMPTY_RESPONSE"})

# D20-T5 degeneracy diagnostics: engine/prompt vocabulary that must not leak into spoken dialogue.
ENGINE_VOCABULARY = frozenset(
    {
        "action",
        "agent_id",
        "begin_task",
        "complete_task",
        "context_id",
        "decision_id",
        "dialogue",
        "duration_ticks",
        "interact_with",
        "json",
        "move_to",
        "rationale",
        "schema_version",
        "session_id",
        "speak_to",
        "target_agent_id",
        "task_ref",
        "tick",
        "ticks",
        "tone",
        "wait",
    }
)

# The pinned window sizes for the degeneracy block (constant, so the number is reproducible).
NGRAM_SIZE = 6
MATTR_WINDOW = 50

# The turn path appends the JSON pointer in brackets (``Field required [action.SPEAK_TO.dialogue]``);
# only a *trailing* bracket is the pointer, an excerpt may contain anything.
_POINTER_RE = re.compile(r"\[(?P<name>[^\[\]]+)\]\s*$")

_EXTRA_KEY_MARKERS = ("extra inputs", "extra_forbidden")


def _excerpt_object(excerpt: str | None) -> dict[str, Any] | None:
    """The recorded payload excerpt as a JSON object, or ``None`` when it cannot be read.

    Capture is opt-in (``DEFAULT_EXCERPT_CHARS = 0``), so an old trace legitimately has no excerpt.
    ``None`` means "cannot decide", never "field absent".
    """
    if not excerpt:
        return None
    try:
        loaded = json.loads(excerpt)
    except (TypeError, ValueError):
        return None
    return loaded if isinstance(loaded, dict) else None


def _non_empty(value: Any) -> bool:
    """A required string field counts as present only when it carries non-whitespace text."""
    return isinstance(value, str) and bool(value.strip())


def _field_rejection_classes(rejected: Sequence[Any], field: str) -> dict[str, int]:
    """Classify one required field's ``E_SCHEMA_MISSING_FIELD`` rejections (D16-R2).

    ``missing`` is the umbrella (the pointer names the field, excerpt or not); ``hoistable`` means
    D16-T1 had a decision-level value to hoist; ``decision_missing`` means the value sits in the
    action and there is nothing to hoist from; ``unclassified`` means no readable excerpt, so the
    class stays undecided. A readable excerpt that matches neither shape increments only the
    umbrella key: the value is present at both levels, which is not envelope drift.
    """
    counts = {"missing": 0, "hoistable": 0, "decision_missing": 0, "unclassified": 0}
    for attempt in rejected:
        if _code(attempt.error_code) != "E_SCHEMA_MISSING_FIELD":
            continue
        # Same filter as X2: the trailing pointer names the field; a detail without a pointer is
        # matched on its text so a pre-X2 record keeps its meaning.
        named = (_pointer(attempt.error_detail) or attempt.error_detail or "").lower()
        if field not in named:
            continue
        counts["missing"] += 1
        payload = _excerpt_object(attempt.payload_excerpt)
        if payload is None:
            counts["unclassified"] += 1
            continue
        action = payload.get("action")
        in_action = action.get(field) if isinstance(action, dict) else None
        at_decision = payload.get(field)
        if _non_empty(at_decision) and not _non_empty(in_action):
            counts["hoistable"] += 1
        elif _non_empty(in_action) and not _non_empty(at_decision):
            counts["decision_missing"] += 1
    return counts


def _percentile(values: list[int], fraction: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(fraction * (len(ordered) - 1))))
    return int(ordered[index])


def _histogram(values: Sequence[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return dict(sorted(out.items()))


def _merge_histogram(target: dict[str, int], source: dict[str, int]) -> None:
    for key, count in source.items():
        target[key] = target.get(key, 0) + count


def _code(value: str | None) -> str:
    """`E_CYPHER_LEAK:E_CYPHER_LEAK` / `E_UNKNOWN_ACTION:unknown action type` → the code only."""
    return (value or "UNKNOWN").split(":", 1)[0].strip() or "UNKNOWN"


def _pointer(detail: str) -> str | None:
    """The trailing ``[...]`` JSON pointer recorded in ``error_detail``, if any."""
    match = _POINTER_RE.search(detail or "")
    return match.group("name") if match else None


def _turn_error_codes(turn: Any) -> set[str]:
    """Every error code a turn carries, from ``errors`` and from its rejection records."""
    codes = {_code(error) for error in turn.errors}
    codes |= {_code(attempt.error_code) for attempt in turn.rejected_attempts}
    return codes


def _normalise_utterance(text: str) -> str:
    """Casefold, strip punctuation, collapse whitespace — exactly as ``turn.normalise_dialogue``.

    Kept as a local copy so the metric module stays import-light and cannot drift the replay path.
    """
    without_punctuation = "".join(
        " " if unicodedata.category(char).startswith("P") else char for char in text.casefold()
    )
    return " ".join(without_punctuation.split())


def _mattr(tokens: list[list[str]]) -> float:
    """MATTR-50: mean moving-average type-token ratio, a lexical-variety diagnostic (D20-T5).

    A full 50-token window contributes ``unique/50``; an utterance shorter than the window
    contributes its own type-token ratio so it is not silently dropped. This is a diagnostic, not a
    quality claim: a high value does not make the prose good, and a low one does not make it wrong.
    """
    ratios: list[float] = []
    for utterance in tokens:
        if not utterance:
            continue
        if len(utterance) < MATTR_WINDOW:
            ratios.append(len(set(utterance)) / len(utterance))
            continue
        for start in range(len(utterance) - MATTR_WINDOW + 1):
            window = utterance[start : start + MATTR_WINDOW]
            ratios.append(len(set(window)) / MATTR_WINDOW)
    return round(statistics.fmean(ratios), 4) if ratios else 0.0


def degeneracy_from_reports(reports: Sequence[TickReport]) -> dict[str, Any]:
    """Read-only degeneracy block from the committed ``SPEAK_TO`` dialogue (D20-T5).

    Computed only from ``reports[].commands[]`` whose ``action.type`` is ``SPEAK_TO`` and whose
    ``dialogue`` is a non-empty string. Every command is read defensively (``getattr``) so an older
    trace without dispatch commands yields an empty, zero-valued block instead of failing.

    ``verbatim_duplicates`` compares the exact stripped strings; everything else compares the same
    normalisation the repeat gate uses (casefold, punctuation to space, whitespace collapsed), so
    ``"Barris, dość"`` and ``"barris dość!"`` are one phrase. Diagnostics only: none of these
    numbers is a quality claim.
    """
    verbatim: list[str] = []
    for report in reports:
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            if getattr(action, "type", None) != "SPEAK_TO":
                continue
            dialogue = getattr(action, "dialogue", None)
            if isinstance(dialogue, str) and dialogue.strip():
                verbatim.append(dialogue.strip())
    tokens = [_normalise_utterance(line).split() for line in verbatim]
    utterances = len(verbatim)

    opener_counts: dict[str, int] = {}
    for utterance in tokens:
        opener = utterance[0] if utterance else ""
        opener_counts[opener] = opener_counts.get(opener, 0) + 1

    # 6-gram document frequency: one document per utterance, positions counted per utterance.
    document_frequency: dict[str, int] = {}
    positions = 0
    for utterance in tokens:
        positions += max(0, len(utterance) - NGRAM_SIZE + 1)
        seen = {
            " ".join(utterance[start : start + NGRAM_SIZE])
            for start in range(max(0, len(utterance) - NGRAM_SIZE + 1))
        }
        for gram in seen:
            document_frequency[gram] = document_frequency.get(gram, 0) + 1
    reused_positions = 0
    for utterance in tokens:
        for start in range(max(0, len(utterance) - NGRAM_SIZE + 1)):
            gram = " ".join(utterance[start : start + NGRAM_SIZE])
            if document_frequency[gram] > 1:
                reused_positions += 1
    top_gram: str | None = None
    if document_frequency:
        top_gram = min(document_frequency, key=lambda gram: (-document_frequency[gram], gram))

    matched: dict[str, int] = {}
    with_vocabulary = 0
    for utterance in tokens:
        hits = [token for token in utterance if token in ENGINE_VOCABULARY]
        if hits:
            with_vocabulary += 1
        for token in hits:
            matched[token] = matched.get(token, 0) + 1

    return {
        "utterances": utterances,
        "distinct_utterances": len(set(verbatim)),
        "verbatim_duplicates": utterances - len(set(verbatim)),
        "distinct_opener_ratio": round(len(opener_counts) / utterances, 4) if utterances else 0.0,
        "six_gram_reuse": {
            "positions": positions,
            "reused_positions": reused_positions,
            "reused_ratio": round(reused_positions / positions, 4) if positions else 0.0,
            "max_document_frequency": max(document_frequency.values(), default=0),
            "top": top_gram,
        },
        "engine_vocabulary": {
            "utterances_with_engine_vocabulary": with_vocabulary,
            "leakage_ratio": round(with_vocabulary / utterances, 4) if utterances else 0.0,
            "matched": dict(sorted(matched.items())),
        },
        "mattr_50": _mattr(tokens),
    }


def _repair_outcomes(turns: Sequence[Any]) -> dict[str, dict[str, int]]:
    """Recovery vs degradation per non-transport rejection class (D20-T5).

    One rejection code is counted **once per turn** (a turn that was rejected twice for the same
    reason is one turn of evidence, not two). Transport codes are excluded: they are reported by
    ``transport_failures``/``transport_causes``, and they are not repair classes. Every other code
    that actually occurs is included so each class is visible — including ``E_TRUNCATED`` and
    ``E_EMPTY_RESPONSE``, which are retries rather than schema repairs elsewhere in this block.
    """
    outcomes: dict[str, dict[str, int]] = {}
    for turn in turns:
        codes = sorted(
            {
                _code(attempt.error_code)
                for attempt in turn.rejected_attempts
                if _code(attempt.error_code) not in TRANSPORT_FAILURES
            }
        )
        recovered = not turn.degraded
        for code in codes:
            entry = outcomes.setdefault(
                code, {"recovered": 0, "recovered_on_attempt_2": 0, "degraded": 0}
            )
            if recovered:
                entry["recovered"] += 1
                if turn.attempts == 2:
                    entry["recovered_on_attempt_2"] += 1
            else:
                entry["degraded"] += 1
    return dict(sorted(outcomes.items()))


def metrics_from_reports(reports: Sequence[TickReport]) -> dict[str, Any]:
    """Compute the per-arm metric block from the tick reports, including degraded-turn reasons."""
    turns = [a for r in reports for a in r.agents if a.action_type != "ROUTINE"]
    attempts = [a.attempts for a in turns]
    rejected = [attempt for a in turns for attempt in a.rejected_attempts]
    degraded = [a for a in turns if a.degraded]
    ttft = [a.ttft_ms for a in turns if a.ttft_ms is not None]
    durations = [r.tick_duration_ms for r in reports]
    # D16-T3/R2: the two meanings of "repair" get their own predicate, numerator and denominator.
    transport_turns = [a for a in turns if _code(a.fallback_reason) in TRANSPORT_FAILURES]
    # The historical X2 quantity: every turn that needed more than one attempt, whatever the reason.
    multi_attempt_turns = [a for a in turns if a.attempts > 1]
    # The T3 contract definition. A turn that ended in a transport failure is counted once, as a
    # transport failure: a repair attempt that was later lost to a 429/timeout is not evidence that
    # the schema needed repair. And a turn with attempts>1 but no rejection record is *not* a schema
    # repair either — its class cannot be decided from the trace (the arm-A `4386cac` trace predates
    # `rejected_attempts`), so it is reported as unclassified instead of being called a repair.
    schema_repair_turns = [
        a
        for a in multi_attempt_turns
        if _code(a.fallback_reason) not in TRANSPORT_FAILURES
        and any(_code(r.error_code) not in NON_SCHEMA_REJECTION_CODES for r in a.rejected_attempts)
    ]
    # Multi-attempt turns the trace cannot classify at all: no rejection diagnostics were recorded.
    unclassified_multi_attempt_turns = [a for a in multi_attempt_turns if not a.rejected_attempts]
    multi_attempts = len(multi_attempt_turns)
    schema_repairs = len(schema_repair_turns)
    transport_failures = len(transport_turns)
    turns_without_transport = len(turns) - transport_failures
    dropped_histogram: dict[str, int] = {}
    hoisted_histogram: dict[str, int] = {}
    for turn in turns:
        _merge_histogram(dropped_histogram, turn.dropped_key_histogram)
        _merge_histogram(hoisted_histogram, turn.hoisted_key_histogram)
    pointers = [pointer for pointer in (_pointer(a.error_detail) for a in rejected) if pointer]
    rationale_classes = _field_rejection_classes(rejected, "rationale")
    dialogue_classes = _field_rejection_classes(rejected, "dialogue")
    return {
        "turns": len(turns),
        "turn_count": len(turns),
        "degraded": len(degraded),
        "attempts": sum(attempts),
        # X2 key names kept (D16-T3/R2) but they mean the *historical* X2 quantity: every turn with
        # attempts>1, not the T3 schema repair (that is `schema_repairs` below).
        "repairs": multi_attempts,
        "repair_rate": round(multi_attempts / max(1, turns_without_transport), 4),
        "repair_rate_all_turns": round(multi_attempts / max(1, len(turns)), 4),
        "multi_attempt_turns": multi_attempts,
        "multi_attempt_rate": round(multi_attempts / max(1, turns_without_transport), 4),
        "multi_attempt_rate_all_turns": round(multi_attempts / max(1, len(turns)), 4),
        "unclassified_multi_attempt_turns": len(unclassified_multi_attempt_turns),
        # The T3 contract definition: attempts>1 *and* a non-transport rejection record.
        "schema_repairs": schema_repairs,
        "schema_repair_rate": round(schema_repairs / max(1, turns_without_transport), 4),
        "schema_repair_rate_all_turns": round(schema_repairs / max(1, len(turns)), 4),
        "turns_without_transport": turns_without_transport,
        "transport_failures": transport_failures,
        "transport_failure_rate": round(transport_failures / max(1, len(turns)), 4),
        "transport_causes": _histogram(
            [a.transport_cause for a in turns if a.transport_cause is not None]
        ),
        # D16-T1/T3: envelope normalisation telemetry, aggregated per arm.
        "dropped_keys": sum(a.dropped_keys for a in turns),
        "dropped_key_histogram": dict(sorted(dropped_histogram.items())),
        # D20-T1: values the normaliser relocated (either direction), counted apart from drops.
        "hoisted_keys": sum(a.hoisted_keys for a in turns),
        "hoisted_key_histogram": dict(sorted(hoisted_histogram.items())),
        # D20-T4: proposals the repeat-dialogue gate blocked (a rejection, not a drop).
        "repetitions_blocked": sum(a.repetitions_blocked for a in turns),
        # D20-T5: TURNS carrying the code (not rejection attempts) -- a turn is the unit of repair.
        # `E_EMPTY_RESPONSE` is the D20-T2 code the turn path records when the provider returns
        # empty content twice and the turn degrades once.
        "E_EMPTY_RESPONSE": sum(1 for a in turns if "E_EMPTY_RESPONSE" in _turn_error_codes(a)),
        # Distinct from `truncated_turns` below, which is *context* truncation: `truncated` counts
        # turns whose provider output was cut at the token budget (`E_TRUNCATED`).
        "truncated": sum(1 for a in turns if "E_TRUNCATED" in _turn_error_codes(a)),
        "repair_outcomes": _repair_outcomes(turns),
        "finish_reason": _histogram([a.finish_reason or "none" for a in turns]),
        "errors": _histogram([a.error_code for a in rejected]),
        "error_details": _histogram([a.error_detail for a in rejected]),
        # A8: make the residual classes machine-checkable instead of hand-counted.
        "missing_fields": _histogram(pointers),
        "extra_key_rejections": sum(
            1
            for a in rejected
            if any(marker in (a.error_detail or "").lower() for marker in _EXTRA_KEY_MARKERS)
        ),
        # A8/D16-R2: the residual classes are machine-checkable instead of hand-counted. The
        # umbrella `missing_<field>` keys keep their X2 name and meaning; the excerpt decides
        # whether the value was hoistable, only present in the action, or undecidable.
        "missing_rationale_rejections": rationale_classes["missing"],
        "hoistable_rationale_rejections": rationale_classes["hoistable"],
        "decision_rationale_missing_rejections": rationale_classes["decision_missing"],
        "unclassified_rationale_rejections": rationale_classes["unclassified"],
        "missing_dialogue_rejections": dialogue_classes["missing"],
        "hoistable_dialogue_rejections": dialogue_classes["hoistable"],
        "decision_dialogue_missing_rejections": dialogue_classes["decision_missing"],
        "unclassified_dialogue_rejections": dialogue_classes["unclassified"],
        # Turn-level failures: E_STALE_SNAPSHOT is not a rejected attempt, it is a degraded turn.
        "degraded_reasons": _histogram([_code(a.fallback_reason) for a in degraded]),
        "turn_errors": _histogram([_code(e) for a in turns for e in a.errors]),
        "stale_snapshot": sum(
            1
            for a in degraded
            if _code(a.fallback_reason) == "E_STALE_SNAPSHOT"
            or any(_code(e) == "E_STALE_SNAPSHOT" for e in a.errors)
        ),
        "actions": _histogram([a.action_type or "UNKNOWN" for a in turns]),
        "completed_tasks": sum(1 for a in turns if a.action_type == "COMPLETE_TASK"),
        "events_kept": sum(a.events_kept for a in turns),
        "events_dropped": sum(a.events_dropped for a in turns),
        "context_tokens_mean": round(statistics.fmean([a.context_tokens for a in turns]), 1)
        if turns
        else 0.0,
        "context_tokens_max": max((a.context_tokens for a in turns), default=0),
        "truncated_turns": sum(1 for a in turns if a.context_truncated),
        "ttft_p50_ms": _percentile(ttft, 0.50),
        "ttft_p95_ms": _percentile(ttft, 0.95),
        "tick_duration_ms_mean": round(statistics.fmean(durations), 1) if durations else 0,
        "tick_duration_ms_max": max(durations, default=0),
        # D20-T5: read-only degeneracy diagnostics from the committed SPEAK_TO dialogue.
        "degeneracy": degeneracy_from_reports(reports),
    }
