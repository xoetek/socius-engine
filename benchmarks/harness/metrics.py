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

D25-T1/T2/T3/T6 make the instruments able to separate the hypotheses they are used to argue about.
None of these additions is a behaviour change: they read the committed trace and nothing else.

* **Degeneracy v2** keeps every pooled key of D20 byte-identical (an old summary keeps rendering)
  and adds `by_speaker`, `by_pair`, adjacency-aware near-duplicate counts (5 and 15 ticks), the
  vocabulary split (`prompt_mandated_time` vs `engine_keys`) and a Wilson 95 % interval next to
  every ratio. The split exists because `SYSTEM_PROMPT` *requires* tick-based time ("Czas wyrażaj
  wyłącznie w tickach"): counting `tick` as engine leakage charges the agent for obeying its prompt.
* **Outcome** separates what the model *claimed* (`claims_completed_tasks`, the old
  `completed_tasks` count) from what the engine *committed* on the graph
  (`verified_task_closures`, `verified_effect_changes`), each with the `n` examined. A committed
  `DispatchCommand` only exists after the gatekeeper's write committed (`orchestrator/turn.py`), so
  replaying the commands through the gatekeeper's own action mapping reproduces the committed state
  without a database; `tests/integration/test_d25_outcome_graph.py` proves that equivalence against
  a real graph for every mapped action kind.
* **Answerhood** asks, per question-shaped committed utterance, whether the addressed agent spoke
  back to the asker within 5 (and 15) ticks. The question predicate is a deliberately narrow lexical
  proxy ("?" or an interrogative/request marker), **not** comprehension — D25-T7's blind human
  review is the only instrument here that can see relevance.
* **Variance honesty** (D25-T6): every ratio carries a Wilson interval, the three headline ratios
  carry a bootstrap over utterances (fixed seed, 1 000 resamples, 5-95 % band), and the derived
  table records that a single `temperature=0` rollout is one sample, not a distribution.

D54-T2/R3 adds tick-level adapter diagnostics read defensively: `external_events` (recorded ingress
entries), `external_events_skipped` (malformed ingress rows the drain skipped) and `adapter_failures`
(a histogram by adapter call phase, counting typed `AdapterFailure` records on the tick report).

D56-T2 adds an additive `society` block to `metrics_from_reports` (turns per tick, task throughput
per world-day, trust-graph shape, speech distribution, active/routine ratio). Social threads are
reused from the D50 `evaluation` block (a pointer only, never duplicated), and the trust-graph shape
is injected by the harness from a graph snapshot (`trust_graph_shape`) because reports alone carry
no graph. Existing keys and definitions are unchanged.
"""

from __future__ import annotations

import difflib
import itertools
import json
import math
import random
import re
import statistics
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only, keeps the module import-light
    from socius_engine.domain import TickReport

__all__ = [
    "ADJACENCY_THRESHOLD",
    "ADJACENCY_WINDOWS",
    "BOOTSTRAP_RESAMPLES",
    "BOOTSTRAP_SEED",
    "ANSWERHOOD_STOPWORDS",
    "ENGINE_KEYS",
    "ENGINE_VOCABULARY",
    "ID_LEAKAGE_RE",
    "ID_LEAKAGE_RULE",
    "D70_BASELINE_DEGRADED_RATE",
    "DEGRADATION_REGRESSION_MARGIN",
    "DEMO_INTENDED_FACT",
    "DEMO_INTENDED_TASK",
    "NON_SCHEMA_REJECTION_CODES",
    "PROMPT_MANDATED_TIME",
    "REPLY_WINDOWS",
    "TRANSPORT_DEGRADED_REASONS",
    "TRANSPORT_FAILURES",
    "Utterance",
    "answerhood_from_reports",
    "assert_deterministic_zero",
    "id_leakage_from_texts",
    "degeneracy_from_reports",
    "degradation_from_summaries",
    "evaluation_from_reports",
    "metrics_from_reports",
    "outcome_from_reports",
    "ratio_block",
    "scenario_agent_names",
    "scenario_effects",
    "scenario_movement",
    "scenario_roster",
    "society_from_reports",
    "trust_graph_shape",
    "utterances_from_reports",
    "wilson_interval",
]

# D16-T3: the two codes the turn path records in ``fallback_reason`` when the provider never
# produced a usable response. They are not schema repairs: no payload was there to repair.
TRANSPORT_FAILURES = frozenset({"InferenceClientError", "CapabilityError"})

# D50-T4: recorded D70 treatment reducible degraded rate and the >5-point regression rule (reported,
# never enforced: no numeric per-run threshold fails a run).
D70_BASELINE_DEGRADED_RATE = 0.2188
DEGRADATION_REGRESSION_MARGIN = 0.05
# Transport causes excluded from the *reducible* degradation target (D50-T4/M7).
TRANSPORT_DEGRADED_REASONS = TRANSPORT_FAILURES | frozenset({"E_EMPTY_RESPONSE"})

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

# D25-T1.4: `SYSTEM_PROMPT` mandates tick-based time, so these words measure obedience, not leakage.
PROMPT_MANDATED_TIME = frozenset({"tick", "ticks"})
# The JSON/field words: what the split calls real engine-key leakage.
ENGINE_KEYS = ENGINE_VOCABULARY - PROMPT_MANDATED_TIME

# D25-T1.3: adjacency-aware repetition — `difflib` ratio on the same normalisation as the repeat
# gate, measured against the speaker's own previous utterance inside a pinned tick window.
ADJACENCY_THRESHOLD = 0.85
ADJACENCY_WINDOWS = (5, 15)

# D25-T3: the reply window for answerhood. 5 is the primary figure, 15 the secondary one.
REPLY_WINDOWS = (5, 15)

# D25-T3: a deliberately narrow lexical proxy for "question-shaped", not comprehension. `?` always
# counts; the rest are interrogative pronouns that are rarely relative-clause markers plus explicit
# request verbs ("powiedz mi, ile...", "pokaż konkret"). Polish `jak` is deliberately excluded:
# it is mostly "as/like" here ("jak mówiłem"), while `jaki/jaka/jakie` are unambiguous. Over- and
# under-counting is disclosed as `question_markers` instead of hidden behind a fuzzy classifier;
# D25-T7 is the instrument that can actually see relevance.
QUESTION_TOKENS = frozenset(
    {
        "czy",
        "dlaczego",
        "gdzie",
        "ile",
        "jaka",
        "jakie",
        "jaki",
        "kiedy",
        "kto",
        "odpowiedz",
        "podaj",
        "pokaż",
        "powiedz",
        "wyjaśnij",
    }
)

# D71-T1: id leakage is a regex over the VERBATIM utterance/S2 text, not the normalised tokens.
# It catches agent/agenta IDs with an optional separator, location/item/task keys and the
# a:/l:/i:/t: handles. It deliberately does NOT match the prompt-mandated word ``tick``.
ID_LEAKAGE_RE = re.compile(
    r"(?P<agent_id>\bagent[a-ząćęłńóśźż]*[\s_-]*\d{2,}\b)"
    r"|(?P<location_id>\bloc[a-ząćęłńóśźż]*[\s_-]*\d{2,}\b)"
    r"|(?P<item_id>\bitem[a-ząćęłńóśźż]*[\s_-]*\d{2,}\b)"
    r"|(?P<task_id>\bt_[A-Za-z0-9_]+\b)"
    r"|(?P<handle>(?<![A-Za-z0-9])(?:a|l|i|t):[A-Za-z0-9_]+)",
    re.IGNORECASE | re.UNICODE,
)
ID_LEAKAGE_RULE = (
    "regex over verbatim text (not normalised tokens): agent|agenta <digits>, loc_*/item_*/t_* "
    "keys and a:/l:/i:/t: handles; prompt-mandated time words such as 'tick' are not matched"
)

# D71-T1 answerhood v2: content-token/bigram overlap is a disclosed lexical proxy. Tokens are
# casefolded, punctuation becomes space, tokens shorter than 2 chars and stopwords are removed.
ANSWERHOOD_STOPWORDS = frozenset(
    {
        "a",
        "aby",
        "ale",
        "albo",
        "bez",
        "bo",
        "by",
        "być",
        "był",
        "była",
        "było",
        "byli",
        "co",
        "ci",
        "cię",
        "czy",
        "dla",
        "do",
        "gdy",
        "gdzie",
        "go",
        "i",
        "ich",
        "ile",
        "im",
        "ja",
        "jak",
        "jaki",
        "jaka",
        "jakie",
        "jako",
        "je",
        "jego",
        "jej",
        "jest",
        "jeszcze",
        "już",
        "kiedy",
        "kto",
        "która",
        "które",
        "który",
        "ma",
        "mam",
        "masz",
        "mi",
        "mnie",
        "może",
        "mu",
        "my",
        "na",
        "nam",
        "nas",
        "nie",
        "nim",
        "o",
        "od",
        "on",
        "ona",
        "oni",
        "po",
        "pod",
        "przed",
        "przez",
        "się",
        "sobie",
        "są",
        "ta",
        "tak",
        "tam",
        "te",
        "ten",
        "teraz",
        "tego",
        "tej",
        "to",
        "tu",
        "ty",
        "tym",
        "u",
        "w",
        "we",
        "wy",
        "z",
        "za",
        "że",
        "and",
        "are",
        "as",
        "at",
        "be",
        "but",
        "for",
        "from",
        "he",
        "her",
        "him",
        "his",
        "in",
        "is",
        "it",
        "its",
        "me",
        "of",
        "or",
        "our",
        "she",
        "so",
        "that",
        "the",
        "their",
        "them",
        "they",
        "this",
        "was",
        "were",
        "with",
        "you",
        "your",
    }
)
NAME_MATCH_STEM_CHARS = 4

# D25-T6: the bootstrap is pinned (1 000 resamples, fixed seed, 5-95 % band) so it is reproducible.
BOOTSTRAP_RESAMPLES = 1000
BOOTSTRAP_SEED = 20251025
BOOTSTRAP_BAND = (0.05, 0.95)

# Wilson 95 % score interval (z = 1.96). A ratio over 12-22 utterances is thin; every ratio below
# is reported with this interval so a reader cannot mistake it for a distribution estimate.
WILSON_Z = 1.96

# D25-T2: a *verified closure* is a committed transition to `done`. `failed`/`cancelled` are
# terminal too, but they are the objective NOT being met, so they are counted separately as
# `verified_task_failures` instead of being reported as a closure (D25-R1 records the reading).
CLOSED_TASK_STATUSES = frozenset({"done"})
FAILED_TASK_STATUSES = frozenset({"failed", "cancelled"})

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


# D51: the unmet-condition refusal code split by origin. A rejected attempt whose detail carries
# no ``guard=`` marker comes from the SemanticValidator snapshot precheck (repairable); the
# commit-time guard appends ``guard=<name>`` and is the race-safe degrading backstop.
_TASK_REQUIREMENT_UNMET = "E_TASK_REQUIREMENT_UNMET"


def _condition_refusal_split(turns: Sequence[Any]) -> dict[str, int]:
    """D51: split ``E_TASK_REQUIREMENT_UNMET`` refusals into repairable precheck vs commit guard.

    Deterministic and wall-clock free. ``repairable`` counts non-``ROUTINE`` turns carrying at
    least one rejected attempt with the code whose ``error_detail`` has no ``guard=`` marker (the
    SemanticValidator precheck); ``recovered`` is the un-degraded subset of those turns.
    ``degraded`` counts degraded turns whose ``fallback_reason`` or any ``errors`` entry is the
    code; ``commit_guard_degraded`` counts degraded turns whose rejected attempt names the
    commit-time guard (``guard=``), the race-safe backstop.
    """
    non_routine = [turn for turn in turns if getattr(turn, "action_type", None) != "ROUTINE"]
    repairable_turns: list[Any] = []
    commit_guard_degraded = 0
    for turn in non_routine:
        attempts = getattr(turn, "rejected_attempts", ()) or ()
        unmet = [
            attempt
            for attempt in attempts
            if _code(getattr(attempt, "error_code", None)) == _TASK_REQUIREMENT_UNMET
        ]
        if any("guard=" not in (getattr(attempt, "error_detail", "") or "") for attempt in unmet):
            repairable_turns.append(turn)
        if bool(getattr(turn, "degraded", False)) and any(
            "guard=" in (getattr(attempt, "error_detail", "") or "") for attempt in unmet
        ):
            commit_guard_degraded += 1
    degraded = [
        turn
        for turn in non_routine
        if bool(getattr(turn, "degraded", False))
        and (
            _code(getattr(turn, "fallback_reason", None)) == _TASK_REQUIREMENT_UNMET
            or any(
                _code(error) == _TASK_REQUIREMENT_UNMET
                for error in (getattr(turn, "errors", ()) or ())
            )
        )
    ]
    return {
        "repairable": len(repairable_turns),
        "recovered": sum(
            1 for turn in repairable_turns if not bool(getattr(turn, "degraded", False))
        ),
        "degraded": len(degraded),
        "commit_guard_degraded": commit_guard_degraded,
    }


def _improv_commits(commands: Sequence[Any]) -> int:
    """D51: committed ``IMPROVISE`` commands (the action only records an event)."""
    return sum(
        1
        for command in commands
        if getattr(getattr(command, "action", None), "type", None) == "IMPROVISE"
    )


def _improv_degraded(turns: Sequence[Any]) -> int:
    """D51: degraded non-``ROUTINE`` turns that attempted or ended on ``IMPROVISE``."""
    return sum(
        1
        for turn in turns
        if bool(getattr(turn, "degraded", False))
        and (
            getattr(turn, "attempted_action_type", None) == "IMPROVISE"
            or getattr(turn, "action_type", None) == "IMPROVISE"
        )
    )


def _cypher_leak_on_what(turns: Sequence[Any]) -> int:
    """D51: ``E_CYPHER_LEAK`` rejected attempts whose detail names the ``what`` field."""
    return sum(
        1
        for turn in turns
        for attempt in (getattr(turn, "rejected_attempts", ()) or ())
        if _code(getattr(attempt, "error_code", None)) == "E_CYPHER_LEAK"
        and "/action/what" in (getattr(attempt, "error_detail", "") or "")
    )


# D52: the repairable intent-refusal code. ``E_INTENT_UNSUPPORTED`` is raised only by the
# SemanticValidator precheck (there is no commit-time guard for it), so a rejected attempt with
# the code is the repairable class and a degraded turn carrying it is the fallback class.
_INTENT_UNSUPPORTED = "E_INTENT_UNSUPPORTED"


def _intent_unsupported_split(turns: Sequence[Any]) -> dict[str, int]:
    """D52: split ``E_INTENT_UNSUPPORTED`` refusals into repairable vs degraded.

    Deterministic and wall-clock free, over non-``ROUTINE`` turns only. ``repairable`` counts
    turns carrying at least one rejected attempt with the code (every such rejection is the
    SemanticValidator precheck, which has no commit-time guard); ``recovered`` is the un-degraded
    subset of those turns. ``degraded`` counts degraded turns whose ``fallback_reason`` or any
    ``errors`` entry is the code.
    """
    non_routine = [turn for turn in turns if getattr(turn, "action_type", None) != "ROUTINE"]
    repairable_turns = [
        turn
        for turn in non_routine
        if any(
            _code(getattr(attempt, "error_code", None)) == _INTENT_UNSUPPORTED
            for attempt in (getattr(turn, "rejected_attempts", ()) or ())
        )
    ]
    degraded = [
        turn
        for turn in non_routine
        if bool(getattr(turn, "degraded", False))
        and (
            _code(getattr(turn, "fallback_reason", None)) == _INTENT_UNSUPPORTED
            or any(
                _code(error) == _INTENT_UNSUPPORTED for error in (getattr(turn, "errors", ()) or ())
            )
        )
    ]
    return {
        "repairable": len(repairable_turns),
        "recovered": sum(
            1 for turn in repairable_turns if not bool(getattr(turn, "degraded", False))
        ),
        "degraded": len(degraded),
    }


def _committed_intent_turns(turns: Sequence[Any]) -> list[Any]:
    """D52: committed intent turns — non-``ROUTINE``, un-degraded, resolved action mapping."""
    committed: list[Any] = []
    for turn in turns:
        if getattr(turn, "action_type", None) == "ROUTINE":
            continue
        if bool(getattr(turn, "degraded", False)):
            continue
        resolved = getattr(turn, "resolved_action", None)
        if isinstance(resolved, Mapping) and isinstance(resolved.get("type"), str):
            committed.append(turn)
    return committed


def _intent_commits(turns: Sequence[Any]) -> int:
    """D52: count committed intent turns (resolved action recorded, un-degraded)."""
    return len(_committed_intent_turns(turns))


def _intent_histogram(turns: Sequence[Any], field: str) -> dict[str, int]:
    """D52: deterministic sorted counts of ``field`` (``type``/``rule_id``) over committed intents."""
    counts: dict[str, int] = {}
    for turn in _committed_intent_turns(turns):
        resolved = getattr(turn, "resolved_action", None)
        if not isinstance(resolved, Mapping):
            continue
        value = resolved.get(field)
        if isinstance(value, str):
            counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def wilson_interval(successes: int, n: int, *, z: float = WILSON_Z) -> list[float]:
    """Wilson score interval for a binomial proportion, rounded to 4 dp (D25-T1.5).

    ``[0.0, 0.0]`` for ``n == 0``: there is no ratio to bound, and inventing ``[0, 1]`` would read
    as "measured, very uncertain" instead of "nothing measured".
    """
    if n <= 0:
        return [0.0, 0.0]
    proportion = successes / n
    denominator = 1 + z * z / n
    centre = (proportion + z * z / (2 * n)) / denominator
    margin = z * math.sqrt(proportion * (1 - proportion) / n + z * z / (4 * n * n)) / denominator
    return [round(max(0.0, centre - margin), 4), round(min(1.0, centre + margin), 4)]


def ratio_block(successes: int, n: int) -> dict[str, Any]:
    """A ratio with its count, denominator and Wilson interval — the shape used everywhere."""
    return {
        "count": successes,
        "n": n,
        "ratio": round(successes / n, 4) if n else 0.0,
        "wilson_95": wilson_interval(successes, n),
    }


def id_leakage_from_texts(texts: Sequence[Any]) -> dict[str, Any]:
    """D71-T1: scan VERBATIM text for engine ids/handles with a disclosed regex.

    Pure and deterministic. ``texts`` is any sequence of strings (committed utterance text or
    committed S2 summaries); non-string entries are ignored. Returns counts by category, the
    matched strings and at most five bounded examples. A ratio of 0.0 means the regex found no
    id/handle in the supplied text — it is not a semantic quality claim.
    """
    scanned = 0
    with_leakage = 0
    total_matches = 0
    by_category: dict[str, int] = {}
    matched: dict[str, int] = {}
    examples: list[dict[str, Any]] = []
    for index, raw in enumerate(texts):
        if not isinstance(raw, str):
            continue
        scanned += 1
        matches = list(ID_LEAKAGE_RE.finditer(raw))
        if matches:
            with_leakage += 1
        for match in matches:
            total_matches += 1
            category = match.lastgroup or "unknown"
            by_category[category] = by_category.get(category, 0) + 1
            key = match.group(0).strip()
            matched[key] = matched.get(key, 0) + 1
            if len(examples) < 5:
                examples.append(
                    {
                        "text_index": index,
                        "category": category,
                        "match": key,
                        "excerpt": raw[:160],
                    }
                )
    return {
        "pattern": ID_LEAKAGE_RE.pattern,
        "definition": ID_LEAKAGE_RULE,
        "scanned": scanned,
        "with_id_leakage": with_leakage,
        "leakage_ratio": round(with_leakage / scanned, 4) if scanned else 0.0,
        "wilson_95": wilson_interval(with_leakage, scanned),
        "matches": total_matches,
        "by_category": dict(sorted(by_category.items())),
        "matched": dict(sorted(matched.items())),
        "examples": examples,
    }


def _first_content_token(utterance: Utterance, roster_stems: Sequence[str] = ()) -> str:
    """First token after skipping a leading vocative (D71-T1 opener-ratio companion).

    A leading vocative is recognised by (a) a roster name/stem prefix match when roster names are
    supplied, or (b) the raw text starting with a word followed by a comma. Punctuation-only or
    empty utterances yield ``""``.
    """
    tokens = list(utterance.tokens)
    if not tokens:
        return ""
    raw = utterance.text.strip()
    comma_vocative = bool(re.match(r"^[^,\s]+\s*,", raw))
    first = tokens[0]
    stem_match = any(stem and first.startswith(stem) for stem in roster_stems)
    if len(tokens) > 1 and (stem_match or comma_vocative):
        return tokens[1]
    return first


@dataclass(frozen=True)
class Utterance:
    """One committed ``SPEAK_TO`` line, with the speaker/addressee the pooled block discarded.

    ``normalised`` is the repeat gate's normalisation (casefold, punctuation to space, whitespace
    collapsed) and is what adjacency and near-duplicate work compares.
    """

    tick: int
    speaker: str
    addressee: str | None
    text: str
    normalised: str

    @property
    def tokens(self) -> tuple[str, ...]:
        return tuple(self.normalised.split())


def _strip_handle(handle: Any) -> str | None:
    """``a:kael``/``i:i_noz``/``t:t_seed_debt`` → the key; mirrors the engine (D23-T3a)."""
    if not isinstance(handle, str) or not handle:
        return None
    return handle[2:] if handle[:2] in ("a:", "l:", "i:", "t:") else handle


def utterances_from_reports(reports: Sequence[TickReport]) -> list[Utterance]:
    """Every committed ``SPEAK_TO`` line in trace order, with speaker/addressee/tick (D25-T1.2).

    Read-only and defensive (``getattr``) so an older trace without dispatch commands yields an
    empty list instead of failing. Only a non-empty dialogue string is an utterance: a degraded or
    rejected turn dispatches no command, so it never appears here.
    """
    utterances: list[Utterance] = []
    for report in reports:
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            if getattr(action, "type", None) != "SPEAK_TO":
                continue
            dialogue = getattr(action, "dialogue", None)
            if not isinstance(dialogue, str) or not dialogue.strip():
                continue
            speaker = _strip_handle(getattr(command, "agent_id", None)) or str(
                getattr(command, "agent_id", "")
            )
            utterances.append(
                Utterance(
                    tick=int(getattr(command, "tick_id", getattr(report, "tick_id", 0))),
                    speaker=speaker,
                    addressee=_strip_handle(getattr(action, "target_agent_id", None)),
                    text=dialogue.strip(),
                    normalised=_normalise_utterance(dialogue),
                )
            )
    return utterances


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


def _group_stats(utterances: Sequence[Utterance]) -> dict[str, Any]:
    """The D20 pooled statistics for one group of utterances (pooled, per speaker, per pair).

    The pooled call must reproduce the D20 block byte for byte (D25-A1): same key names, same
    denominators, same rounding. Everything D25 adds is a *new* key beside them.
    """
    verbatim = [utterance.text for utterance in utterances]
    tokens = [list(utterance.tokens) for utterance in utterances]
    total = len(verbatim)

    opener_counts: dict[str, int] = {}
    for utterance in tokens:
        opener = utterance[0] if utterance else ""
        opener_counts[opener] = opener_counts.get(opener, 0) + 1
    first_content_counts: dict[str, int] = {}
    for utterance_obj in utterances:
        first_content = _first_content_token(utterance_obj)
        first_content_counts[first_content] = first_content_counts.get(first_content, 0) + 1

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

    # D25-T1.4: split the same matches into prompt-mandated time words and engine keys.
    time_matches: dict[str, int] = {}
    with_time = 0
    key_matches: dict[str, int] = {}
    with_key = 0
    for utterance in tokens:
        time_hits = [token for token in utterance if token in PROMPT_MANDATED_TIME]
        key_hits = [token for token in utterance if token in ENGINE_KEYS]
        if time_hits:
            with_time += 1
        if key_hits:
            with_key += 1
        for token in time_hits:
            time_matches[token] = time_matches.get(token, 0) + 1
        for token in key_hits:
            key_matches[token] = key_matches.get(token, 0) + 1

    return {
        "utterances": total,
        "distinct_utterances": len(set(verbatim)),
        "verbatim_duplicates": total - len(set(verbatim)),
        "distinct_opener_ratio": round(len(opener_counts) / total, 4) if total else 0.0,
        # D71-T1: opener ratio that skips a leading vocative (commas / roster stems).
        "distinct_first_content_token_ratio": round(len(first_content_counts) / total, 4)
        if total
        else 0.0,
        "six_gram_reuse": {
            "positions": positions,
            "reused_positions": reused_positions,
            "reused_ratio": round(reused_positions / positions, 4) if positions else 0.0,
            "max_document_frequency": max(document_frequency.values(), default=0),
            "top": top_gram,
        },
        "engine_vocabulary": {
            "utterances_with_engine_vocabulary": with_vocabulary,
            "leakage_ratio": round(with_vocabulary / total, 4) if total else 0.0,
            "matched": dict(sorted(matched.items())),
            # D25-T1.4: the split. `matched` above stays the union so old summaries render.
            "prompt_mandated_time": {
                **ratio_block(with_time, total),
                "matches": sum(time_matches.values()),
                "matched": dict(sorted(time_matches.items())),
            },
            "engine_keys": {
                **ratio_block(with_key, total),
                "matches": sum(key_matches.values()),
                "matched": dict(sorted(key_matches.items())),
            },
        },
        # D71-T1: id/handle leakage over the VERBATIM utterance text, beside engine_vocabulary.
        "id_leakage": id_leakage_from_texts(verbatim),
        "mattr_50": _mattr(tokens),
        # D25-T1.5: every ratio above also carries count + n + a Wilson 95 % interval.
        "intervals": {
            "distinct_opener_ratio": ratio_block(len(opener_counts), total),
            "six_gram_reuse.reused_ratio": ratio_block(reused_positions, positions),
            "engine_vocabulary.leakage_ratio": ratio_block(with_vocabulary, total),
            "engine_vocabulary.prompt_mandated_time": ratio_block(with_time, total),
            "engine_vocabulary.engine_keys": ratio_block(with_key, total),
        },
    }


def _adjacency(utterances: Sequence[Utterance]) -> dict[str, Any]:
    """D25-T1.3: is an utterance a near-duplicate of the same speaker's previous line?

    For each utterance the *nearest* previous utterance of the same speaker inside the window is
    compared with ``difflib`` on the repeat gate's normalisation; a score ≥ 0.85 is a near-duplicate.
    Reported for 5 and 15 ticks, per speaker as well as pooled, because cross-speaker echo and
    self-repetition are different phenomena that the pooled 6-gram document frequency collapses.
    """
    result: dict[str, Any] = {
        "near_duplicate_ratio_threshold": ADJACENCY_THRESHOLD,
        "windows": {},
        "by_speaker": {},
    }
    per_speaker: dict[str, dict[int, dict[str, int]]] = {}
    for window in ADJACENCY_WINDOWS:
        repeats = 0
        examined = 0
        examples: list[dict[str, Any]] = []
        for index, current in enumerate(utterances):
            previous = [
                candidate
                for candidate in utterances[:index]
                if candidate.speaker == current.speaker
                and 0 <= current.tick - candidate.tick <= window
            ]
            if not previous:
                continue
            nearest = previous[-1]
            examined += 1
            counts = per_speaker.setdefault(current.speaker, {}).setdefault(
                window, {"repeats": 0, "examined": 0}
            )
            counts["examined"] += 1
            score = difflib.SequenceMatcher(None, nearest.normalised, current.normalised).ratio()
            if score >= ADJACENCY_THRESHOLD:
                repeats += 1
                counts["repeats"] += 1
                if len(examples) < 5:
                    examples.append(
                        {
                            "tick": current.tick,
                            "speaker": current.speaker,
                            "previous_tick": nearest.tick,
                            "difflib_ratio": round(score, 4),
                        }
                    )
        result["windows"][str(window)] = {
            **ratio_block(repeats, examined),
            "examples": examples,
        }
    for speaker in sorted(per_speaker):
        result["by_speaker"][speaker] = {
            str(window): ratio_block(
                per_speaker[speaker].get(window, {}).get("repeats", 0),
                per_speaker[speaker].get(window, {}).get("examined", 0),
            )
            for window in ADJACENCY_WINDOWS
        }
    return result


def _bootstrap(utterances: Sequence[Utterance]) -> dict[str, Any]:
    """D25-T6.1: bootstrap over utterances for the three headline ratios (fixed seed).

    The 6-gram document frequency is a property of the fixed corpus, so it is held fixed while the
    utterances are resampled; the opener and vocabulary ratios are recomputed on each resample. The
    band is the 5-95 % percentile of the resampled ratios — a description of how thin 12-22
    utterances are, not a confidence claim about the system's behaviour distribution.
    """
    total = len(utterances)
    bands: dict[str, list[float]] = {
        "six_gram_reuse": [0.0, 0.0],
        "distinct_opener_ratio": [0.0, 0.0],
        "prompt_mandated_time": [0.0, 0.0],
    }
    if total == 0:
        return {
            "resamples": BOOTSTRAP_RESAMPLES,
            "seed": BOOTSTRAP_SEED,
            "band": list(BOOTSTRAP_BAND),
            **bands,
        }

    tokens = [list(utterance.tokens) for utterance in utterances]
    document_frequency: dict[str, int] = {}
    for utterance in tokens:
        seen = {
            " ".join(utterance[start : start + NGRAM_SIZE])
            for start in range(max(0, len(utterance) - NGRAM_SIZE + 1))
        }
        for gram in seen:
            document_frequency[gram] = document_frequency.get(gram, 0) + 1
    per_utterance_positions = [max(0, len(u) - NGRAM_SIZE + 1) for u in tokens]
    per_utterance_reused = [
        sum(
            1
            for start in range(max(0, len(utterance) - NGRAM_SIZE + 1))
            if document_frequency[" ".join(utterance[start : start + NGRAM_SIZE])] > 1
        )
        for utterance in tokens
    ]
    per_utterance_opener = [utterance[0] if utterance else "" for utterance in tokens]
    per_utterance_time = [
        1 if any(token in PROMPT_MANDATED_TIME for token in utterance) else 0
        for utterance in tokens
    ]

    rng = random.Random(BOOTSTRAP_SEED)
    samples: dict[str, list[float]] = {key: [] for key in bands}
    for _ in range(BOOTSTRAP_RESAMPLES):
        draw = [rng.randrange(total) for _ in range(total)]
        positions = sum(per_utterance_positions[index] for index in draw)
        reused = sum(per_utterance_reused[index] for index in draw)
        samples["six_gram_reuse"].append(reused / positions if positions else 0.0)
        samples["distinct_opener_ratio"].append(
            len({per_utterance_opener[index] for index in draw}) / total
        )
        samples["prompt_mandated_time"].append(
            sum(per_utterance_time[index] for index in draw) / total
        )
    for key, values in samples.items():
        ordered = sorted(values)
        low = ordered[int(BOOTSTRAP_BAND[0] * (len(ordered) - 1))]
        high = ordered[int(BOOTSTRAP_BAND[1] * (len(ordered) - 1))]
        bands[key] = [round(low, 4), round(high, 4)]
    return {
        "resamples": BOOTSTRAP_RESAMPLES,
        "seed": BOOTSTRAP_SEED,
        "band": list(BOOTSTRAP_BAND),
        **bands,
    }


def degeneracy_from_reports(reports: Sequence[TickReport]) -> dict[str, Any]:
    """Read-only degeneracy block from the committed ``SPEAK_TO`` dialogue (D20-T5, D25-T1).

    Computed only from ``reports[].commands[]`` whose ``action.type`` is ``SPEAK_TO`` and whose
    ``dialogue`` is a non-empty string. Every command is read defensively (``getattr``) so an older
    trace without dispatch commands yields an empty, zero-valued block instead of failing.

    ``verbatim_duplicates`` compares the exact stripped strings; everything else compares the same
    normalisation the repeat gate uses (casefold, punctuation to space, whitespace collapsed), so
    ``"Barris, dość"`` and ``"barris dość!"`` are one phrase. Diagnostics only: none of these
    numbers is a quality claim.

    D25-T1 keeps every pooled key of D20 unchanged and adds ``by_speaker``, ``by_pair``,
    ``adjacency``, the vocabulary split and a bootstrap beside them. The pooled block is the same
    computation it was; the sub-blocks are the same function over a subset of utterances.
    """
    utterances = utterances_from_reports(reports)
    pooled = _group_stats(utterances)

    by_speaker: dict[str, Any] = {}
    for speaker in sorted({utterance.speaker for utterance in utterances}):
        group = [utterance for utterance in utterances if utterance.speaker == speaker]
        by_speaker[speaker] = _group_stats(group)

    by_pair: dict[str, Any] = {}
    pairs = sorted(
        {
            (utterance.speaker, utterance.addressee)
            for utterance in utterances
            if utterance.addressee is not None
        }
    )
    for speaker, addressee in pairs:
        group = [
            utterance
            for utterance in utterances
            if utterance.speaker == speaker and utterance.addressee == addressee
        ]
        by_pair[f"{speaker}->{addressee}"] = _group_stats(group)

    pooled["by_speaker"] = by_speaker
    pooled["by_pair"] = by_pair
    pooled["adjacency"] = _adjacency(utterances)
    pooled["bootstrap"] = _bootstrap(utterances)
    return pooled


# --------------------------------------------------------------------------------------------
# D25-T3: answerhood — did the question get an answer?
# --------------------------------------------------------------------------------------------


def _question_marker(utterance: Utterance) -> str | None:
    """The marker that makes this line question-shaped, or ``None`` (never a semantic judgement)."""
    if "?" in utterance.text:
        return "?"
    for token in utterance.tokens:
        if token in QUESTION_TOKENS:
            return token
    return None


def _content_features(text: str) -> set[str]:
    """D71-T1: casefolded content tokens and adjacent content bigrams (stopwords removed)."""
    normalised = _normalise_utterance(text)
    content = [
        token
        for token in normalised.split()
        if len(token) > 1 and token not in ANSWERHOOD_STOPWORDS
    ]
    features = set(content)
    for first, second in itertools.pairwise(content):
        features.add(f"{first} {second}")
    return features


def _lexical_answer(question: Utterance, reply: Utterance) -> bool:
    """D71-T1 disclosed lexical-overlap rule for answerhood v2."""
    return bool(_content_features(question.text) & _content_features(reply.text))


def answerhood_from_reports(reports: Sequence[TickReport]) -> dict[str, Any]:
    """D25-T3/D71-T1: per question-shaped committed utterance, did the addressed agent reply?

    A reply is a committed ``SPEAK_TO`` from the addressee to the asker at a tick inside the window
    (``ask < reply <= ask + k``). The original D25 keys (``answered_5``/``answered_15`` and the
    ``windows`` blocks) are unchanged. D71 adds additive v2 keys beside them:

    * ``answered_any`` — the same proximity rule, per window, as a ratio block.
    * ``answered_lexical`` — the proximity candidate set filtered by the disclosed content-token /
      content-bigram overlap rule (stopwords stripped); a reply can be proximity-only without being
      lexically related, and vice versa this still is not comprehension.
    * ``reply_was_question`` — count per window of proximity replies that are themselves
      question-shaped (a question counted as an answer in the old instrument).
    * ``tick_distance`` — histogram of ``reply.tick - question.tick`` for proximity replies per
      window (same-tick replies are excluded by the proximity rule; ``same_tick_replies`` counts the
      excluded same-tick candidates).
    * ``questions_in_horizon_window`` / ``answerable_questions`` — questions in the final ``window``
      ticks of the run are structurally unanswerable; they are disclosed rather than hidden in the
      denominator.
    """
    utterances = utterances_from_reports(reports)
    questions: list[tuple[Utterance, str]] = []
    for utterance in utterances:
        if utterance.addressee is None:
            continue
        marker = _question_marker(utterance)
        if marker is not None:
            questions.append((utterance, marker))
    max_tick = max((int(getattr(report, "tick_id", 0)) for report in reports), default=None)

    blocks: dict[int, dict[str, Any]] = {}
    unanswered: dict[int, list[dict[str, Any]]] = {}
    answered_any: dict[str, dict[str, Any]] = {}
    answered_lexical: dict[str, dict[str, Any]] = {}
    reply_was_question: dict[str, int] = {}
    reply_was_question_ratio: dict[str, dict[str, Any]] = {}
    tick_distance: dict[str, dict[str, int]] = {}
    same_tick_replies: dict[str, int] = {}
    questions_in_horizon: dict[str, int] = {}
    answerable_questions: dict[str, int] = {}
    for window in REPLY_WINDOWS:
        answered = 0
        lexical_count = 0
        reply_question_count = 0
        distances: dict[int, int] = {}
        same_tick = 0
        examples: list[dict[str, Any]] = []
        for question, marker in questions:
            candidates = [
                candidate
                for candidate in utterances
                if candidate.speaker == question.addressee
                and candidate.addressee == question.speaker
                and question.tick < candidate.tick <= question.tick + window
            ]
            reply = candidates[0] if candidates else None
            if reply is not None:
                answered += 1
                distance = reply.tick - question.tick
                distances[distance] = distances.get(distance, 0) + 1
                if _question_marker(reply) is not None:
                    reply_question_count += 1
            elif len(examples) < 5:
                examples.append(
                    {
                        "tick": question.tick,
                        "asker": question.speaker,
                        "addressee": question.addressee,
                        "marker": marker,
                        "dialogue": question.text[:160],
                    }
                )
            if any(_lexical_answer(question, candidate) for candidate in candidates):
                lexical_count += 1
            same_tick += sum(
                1
                for candidate in utterances
                if candidate.speaker == question.addressee
                and candidate.addressee == question.speaker
                and candidate.tick == question.tick
            )
        blocks[window] = ratio_block(answered, len(questions))
        unanswered[window] = examples
        key = str(window)
        answered_any[key] = ratio_block(answered, len(questions))
        answered_lexical[key] = ratio_block(lexical_count, len(questions))
        reply_was_question[key] = reply_question_count
        reply_was_question_ratio[key] = ratio_block(reply_question_count, len(questions))
        tick_distance[key] = {str(distance): distances[distance] for distance in sorted(distances)}
        same_tick_replies[key] = same_tick
        horizon = (
            sum(1 for question, _ in questions if question.tick > max_tick - window)
            if max_tick is not None
            else 0
        )
        questions_in_horizon[key] = horizon
        answerable_questions[key] = len(questions) - horizon

    primary, secondary = REPLY_WINDOWS
    return {
        "question_predicate": "'?' or a token in QUESTION_TOKENS (lexical proxy, not comprehension)",
        "question_markers": dict(
            sorted(
                {
                    marker: sum(1 for _, other in questions if other == marker)
                    for _, marker in questions
                }.items()
            )
        ),
        "questions": len(questions),
        # Contract names (D25-T3): answered_5 / answered_15 and the ratio + interval.
        f"answered_{primary}": blocks[primary]["count"],
        f"answered_{secondary}": blocks[secondary]["count"],
        f"answered_{primary}_ratio": blocks[primary]["ratio"],
        f"answered_{primary}_wilson_95": blocks[primary]["wilson_95"],
        f"answered_{secondary}_ratio": blocks[secondary]["ratio"],
        f"answered_{secondary}_wilson_95": blocks[secondary]["wilson_95"],
        "unanswered_examples": unanswered[primary],
        f"unanswered_{secondary}_examples": unanswered[secondary],
        "windows": {str(window): blocks[window] for window in REPLY_WINDOWS},
        # D71-T1 additive v2 keys (no existing key/shape changed above).
        "answered_any": answered_any,
        "answered_lexical": answered_lexical,
        "reply_was_question": reply_was_question,
        "reply_was_question_ratio": reply_was_question_ratio,
        "tick_distance": tick_distance,
        "same_tick_replies": same_tick_replies,
        "questions_in_horizon_window": questions_in_horizon,
        "answerable_questions": answerable_questions,
        "lexical_overlap_rule": (
            "casefolded, punctuation to space, tokens of length > 1 removed when in "
            "ANSWERHOOD_STOPWORDS; a reply is lexical if it shares any content token or adjacent "
            "content bigram with the question (disclosed lexical proxy, not comprehension)"
        ),
        "horizon_window_rule": (
            "a question at tick T is in the final-window set for window k when T > max_tick - k "
            "(structurally unanswerable because fewer than k ticks remain)"
        ),
    }


# --------------------------------------------------------------------------------------------
# D25-T2: outcome — what the engine committed, not what the model claimed
# --------------------------------------------------------------------------------------------


# D25-T2: the demo scenario's intended effect, named once here so no script can silently pick a
# different pair. The *descriptor* (statuses, owners) is always read from the tracked world fixture;
# only these two keys are constants. `tests/unit/test_d25_measurement.py` checks both exist in
# `world/demo_v1.json`.
DEMO_INTENDED_TASK = "t_seed_debt"
DEMO_INTENDED_FACT = "f_seed_debt"


def scenario_effects(
    world: Mapping[str, Any], *, intended_task: str, intended_fact: str
) -> dict[str, Any]:
    """The scenario's initial effects as a plain dict, read from the tracked world fixture.

    ``tasks`` maps every task key to its fixture status, ``facts`` every fact key to ``active``
    (facts are append-only and start active), ``items`` every item key to its fixture owner. The
    intended-effect keys are arguments rather than constants here; ``DEMO_INTENDED_TASK``/
    ``DEMO_INTENDED_FACT`` name the demo pair once, and ``tests/unit/test_d25_measurement.py`` checks
    the descriptor and the pair against ``world/demo_v1.json``.

    D23 adds a ``settlement`` block **only when the fixture declares a task -> debt
    ``DEPENDS_ON`` edge**. That is what makes a payment expressible and its closure verifiable; a
    pre-D23 world (the D16/D20/D21/D25 arms) has no such edge, so its outcome block stays
    byte-identical to what those gates recorded.
    """
    effects: dict[str, Any] = {
        "intended_task": intended_task,
        "intended_fact": intended_fact,
        "tasks": {
            str(task["key"]): str(task.get("status") or "open") for task in world.get("tasks", [])
        },
        "facts": {str(fact["key"]): "active" for fact in world.get("facts", [])},
        "items": {
            str(item["key"]): _strip_handle(item.get("owner")) for item in world.get("items", [])
        },
    }
    depends: dict[str, list[str]] = {}
    for edge in world.get("edges", []):
        if str(edge.get("type")) != "DEPENDS_ON":
            continue
        depends.setdefault(str(edge.get("to")), []).append(str(edge.get("from")))
    debts = [
        {
            "fact_key": str(fact["key"]),
            "debtor": str(fact.get("subject")),
            "creditor": str(fact.get("object")),
            "amount": int(fact.get("amount") or 0),
            # One link is the contract; a malformed world with several resolves to the lowest key,
            # mirroring T11's ``ORDER BY t.key LIMIT 1`` instead of depending on fixture order.
            "task_key": min(depends[str(fact["key"])]) if str(fact["key"]) in depends else None,
        }
        for fact in world.get("facts", [])
        if fact.get("predicate") == "MA_DŁUG"
    ]
    if any(debt["task_key"] for debt in debts):
        agent_keys = {str(agent["key"]) for agent in world.get("agents", [])}
        effects["settlement"] = {
            "debts": debts,
            "item_values": {
                str(item["key"]): int(item.get("value") or 0) for item in world.get("items", [])
            },
            "item_kinds": {
                str(item["key"]): str(item.get("kind") or "") for item in world.get("items", [])
            },
            # Only agents have a location here; a Location -> Location containment edge must not
            # become a GIVE recipient candidate.
            "locations": {
                str(edge.get("from")): str(edge.get("to"))
                for edge in world.get("edges", [])
                if str(edge.get("type")) == "LOCATED_IN" and str(edge.get("from")) in agent_keys
            },
        }
    return effects


def scenario_roster(world: Mapping[str, Any]) -> list[str]:
    """D71-T1: the scenario roster keys, read from the fixture without changing ``scenario_effects``.

    Returns a deterministic sorted unique list of agent keys (a 20-agent fixture yields 20 keys).
    The harness attaches this to the effects descriptor it passes to the metrics; a legacy
    ``scenario_effects`` output remains byte-identical and has no roster key.
    """
    keys: list[str] = []
    for agent in world.get("agents", []) or []:
        if isinstance(agent, Mapping) and agent.get("key"):
            keys.append(str(agent["key"]))
    return sorted(dict.fromkeys(keys))


def scenario_agent_names(world: Mapping[str, Any]) -> dict[str, str]:
    """D71-T1: agent key -> display name map for the address-validity evaluation extras."""
    names: dict[str, str] = {}
    for agent in world.get("agents", []) or []:
        if isinstance(agent, Mapping) and agent.get("key"):
            names[str(agent["key"])] = str(agent.get("name") or agent["key"])
    return dict(sorted(names.items()))


def scenario_movement(world: Mapping[str, Any]) -> dict[str, Any]:
    """The scenario's movement descriptor (D50-T1), read from the tracked world fixture.

    ``connections`` is the deterministic, sorted list of ``CONNECTS`` edges as ``{"from", "to",
    "travel_ticks"}``. ``initial_locations`` maps every world agent key to its fixture location
    from an ``Agent -> Location`` ``LOCATED_IN`` edge (the same filter ``scenario_effects`` uses,
    so a Location -> Location containment edge never becomes an agent location). Callers that
    want the movement block attach this dict next to ``scenario_effects``; the legacy
    ``scenario_effects`` output itself is left byte-identical (D25/D30 golden).
    """
    edges = world.get("edges", []) or []
    connections: list[dict[str, Any]] = []
    for edge in edges:
        if not isinstance(edge, Mapping) or str(edge.get("type")) != "CONNECTS":
            continue
        source = edge.get("from")
        target = edge.get("to")
        if not isinstance(source, str) or not isinstance(target, str):
            continue
        raw_ticks = edge.get("travel_ticks")
        if isinstance(raw_ticks, bool):
            continue
        try:
            travel_ticks = int(raw_ticks) if raw_ticks is not None else 0
        except (TypeError, ValueError):
            continue
        connections.append({"from": source, "to": target, "travel_ticks": travel_ticks})
    connections.sort(key=lambda item: (item["from"], item["to"], item["travel_ticks"]))
    agent_keys = {
        str(agent["key"])
        for agent in world.get("agents", []) or []
        if isinstance(agent, Mapping) and agent.get("key") is not None
    }
    located = sorted(
        (str(edge.get("from")), str(edge.get("to")))
        for edge in edges
        if isinstance(edge, Mapping)
        and str(edge.get("type")) == "LOCATED_IN"
        and str(edge.get("from")) in agent_keys
        and isinstance(edge.get("to"), str)
    )
    initial_locations: dict[str, str] = {}
    for agent_key, location_key in located:
        initial_locations.setdefault(agent_key, location_key)
    return {
        "connections": connections,
        "initial_locations": dict(sorted(initial_locations.items())),
    }


def _committed_task_transition(action: Any) -> tuple[str, str] | None:
    """(claim|close, new status) for a committed task action — the gatekeeper's own mapping.

    ``orchestrator/gatekeeper.py::to_validated_actions`` maps ``BEGIN_TASK`` to ``task_claim``
    (status ``in_progress``) and ``COMPLETE_TASK`` to ``update_task`` whose status is ``done`` only
    for outcome ``SUCCESS`` and ``failed`` otherwise. ``tests/unit/test_d25_measurement.py`` asserts
    this local copy agrees with the gatekeeper for every action type, so the two cannot drift.
    """
    kind = getattr(action, "type", None)
    if kind == "BEGIN_TASK":
        return ("claim", "in_progress")
    if kind == "COMPLETE_TASK":
        return ("close", "done" if getattr(action, "outcome", None) == "SUCCESS" else "failed")
    return None


def _committed_item_owner(action: Any, agent: str | None) -> tuple[str, str] | None:
    """(item key, new owner) for a committed ``TAKE``; the T7 template only commits on an unowned
    item, so a committed command is evidence the ownership actually moved."""
    if getattr(action, "type", None) != "INTERACT_WITH" or getattr(action, "verb", None) != "TAKE":
        return None
    item = _strip_handle(getattr(action, "target_object_id", None))
    return (item, agent) if item and agent else None


def outcome_from_reports(
    reports: Sequence[TickReport], *, effects: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """D25-T2: separate the agent's completion *claim* from the engine's *verified* effect.

    ``claims_completed_tasks`` is the old ``completed_tasks`` count: turns whose action was
    ``COMPLETE_TASK``. It says nothing about the graph — a completed turn can fail to close the
    task. ``verified_task_closures`` replays the committed commands through the gatekeeper's action
    mapping, starting from the scenario's fixture statuses, and counts tasks that actually reached
    ``done``. ``verified_task_failures`` counts the same replay reaching ``failed``/``cancelled``,
    so a terminal-but-unsuccessful transition is reported instead of being silently called a
    closure. ``verified_effect_changes`` counts the scenario's intended effects that changed.

    Every verified count carries ``n`` (tasks / facts / items examined), so a zero is interpretable
    as "examined and unchanged" rather than "not measured". Without a scenario descriptor the block
    still reports the claims and says ``effects_available: false``; it never invents a zero.

    D23: when the descriptor declares a task -> debt ``DEPENDS_ON`` link, the replay also applies
    the *settlement predicate* (the same ``socius_engine.domain.settlement`` functions the writer
    evaluates in ``T11_settle_debt``). A successful ``GIVE`` of an owned item to a co-located
    creditor therefore changes the item owner and, when the item's ``value`` covers the debt,
    decrements the fact and closes the dependent task. A ``COMPLETE_TASK`` SUCCESS on an unsettled
    debt is rejected rather than counted. Pre-D23 descriptors take the legacy path unchanged.
    """
    turns = [agent for report in reports for agent in getattr(report, "agents", ()) or ()]
    claims = sum(1 for turn in turns if getattr(turn, "action_type", None) == "COMPLETE_TASK")
    claim_log = [
        {
            "tick": int(getattr(report, "tick_id", 0)),
            "agent": _strip_handle(getattr(turn, "agent_id", None)),
            "degraded": bool(getattr(turn, "degraded", False)),
        }
        for report in reports
        for turn in getattr(report, "agents", ()) or ()
        if getattr(turn, "action_type", None) == "COMPLETE_TASK"
    ]
    scenario = effects or {}
    if scenario.get("settlement"):
        return _outcome_with_settlement(
            reports,
            scenario,
            claims=claims,
            claim_log=claim_log,
            effects_available=effects is not None,
        )
    return _outcome_legacy(
        reports, scenario, claims=claims, claim_log=claim_log, effects_available=effects is not None
    )


def _outcome_legacy(
    reports: Sequence[TickReport],
    scenario: Mapping[str, Any],
    *,
    claims: int,
    claim_log: list[dict[str, Any]],
    effects_available: bool,
) -> dict[str, Any]:
    """The D25 replay, byte-for-byte, for a world without a settlement link."""
    status: dict[str, str] = dict(scenario.get("tasks") or {})
    item_owners: dict[str, str | None] = dict(scenario.get("items") or {})
    transitions: list[dict[str, Any]] = []
    owner_changes: list[dict[str, Any]] = []
    for report in reports:
        tick = int(getattr(report, "tick_id", 0))
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            agent = _strip_handle(getattr(command, "agent_id", None))
            transition = _committed_task_transition(action)
            if transition is not None:
                task_key = _strip_handle(getattr(action, "task_id", None))
                if task_key:
                    kind, new_status = transition
                    previous = status.get(task_key, "unknown")
                    status[task_key] = new_status
                    transitions.append(
                        {
                            "tick": tick,
                            "agent": agent,
                            "task": task_key,
                            "kind": kind,
                            "from": previous,
                            "to": new_status,
                            "outcome": getattr(action, "outcome", None),
                        }
                    )
            owner = _committed_item_owner(action, agent)
            if owner is not None and owner[0] in item_owners:
                item_key, new_owner = owner
                previous_owner = item_owners.get(item_key)
                if previous_owner != new_owner:
                    owner_changes.append(
                        {"tick": tick, "item": item_key, "from": previous_owner, "to": new_owner}
                    )
                item_owners[item_key] = new_owner

    closures = [t for t in transitions if t["to"] in CLOSED_TASK_STATUSES]
    failures = [t for t in transitions if t["to"] in FAILED_TASK_STATUSES]
    intended_task = scenario.get("intended_task")
    intended_fact = scenario.get("intended_fact")
    fact_known = bool(intended_fact) and intended_fact in dict(scenario.get("facts") or {})
    task_closed = bool(intended_task) and status.get(str(intended_task)) in CLOSED_TASK_STATUSES
    examined_n = (1 if fact_known else 0) + (1 if intended_task else 0) + len(item_owners)
    return {
        "effects_available": effects_available,
        "claims_completed_tasks": claims,
        "claims_n": len(
            [turn for report in reports for turn in getattr(report, "agents", ()) or ()]
        ),
        "verified_task_closures": len(closures) if effects_available else None,
        "verified_task_closures_n": len(status) if effects_available else 0,
        "verified_task_failures": len(failures) if effects_available else None,
        "verified_effect_changes": (int(task_closed) + len(owner_changes))
        if effects_available
        else None,
        "verified_effect_changes_n": examined_n if effects_available else 0,
        "effects": {
            "intended_fact": intended_fact,
            "intended_fact_mutated": False if fact_known else None,
            "intended_task": intended_task,
            "intended_task_closed": task_closed if intended_task else None,
            "item_owner_changes": owner_changes,
        },
        "task_transitions": transitions,
        "final_task_status": dict(sorted(status.items())),
        "final_item_owners": dict(sorted(item_owners.items())),
        "claims": claim_log,
    }


def _co_located(locations: Mapping[str, str], agent: str) -> list[str]:
    """Agents sharing ``agent``'s location in the replayed state (D23 recipient resolution)."""
    location = locations.get(agent)
    if location is None:
        return []
    return sorted(key for key, value in locations.items() if value == location and key != agent)


def _outcome_with_settlement(
    reports: Sequence[TickReport],
    scenario: Mapping[str, Any],
    *,
    claims: int,
    claim_log: list[dict[str, Any]],
    effects_available: bool,
) -> dict[str, Any]:
    """D23 replay: commands plus the pure settlement predicate, no database.

    The replay starts from the fixture's tasks, item owners, item values, agent locations and debt
    amounts (the ``settlement`` block of the descriptor). Every committed command is applied in
    tick order; a ``GIVE`` resolves its recipient with the *same* helper the gatekeeper uses, and a
    debt payment uses the *same* arithmetic as ``T11_settle_debt``. Nothing is read from a model
    claim, the wall clock or a random source.

    The trace order is the **serial** turn order (``ab_external.py`` / ``socius run``), where each
    turn's snapshot includes earlier same-tick commits. A batched scale/evidence run snapshots the
    whole tick before any turn, so a same-tick ``MOVE_TO`` followed by a ``GIVE`` could name a
    different recipient there; no settlement arm uses the batched path.
    """
    from socius_engine.domain import can_transition
    from socius_engine.domain.settlement import (
        MONEY_ITEM_KIND,
        SETTLEABLE_TASK_STATUSES,
        Debt,
        payment_for,
        resolve_give_recipient,
    )

    settlement = scenario["settlement"]
    debts = [
        Debt(
            fact_key=str(debt["fact_key"]),
            debtor=str(debt["debtor"]),
            creditor=str(debt["creditor"]),
            amount=int(debt["amount"]),
            task_key=debt.get("task_key"),
        )
        for debt in settlement.get("debts") or []
    ]
    item_values: dict[str, int] = {
        str(key): int(value) for key, value in (settlement.get("item_values") or {}).items()
    }
    item_kinds: dict[str, str] = {
        str(key): str(value) for key, value in (settlement.get("item_kinds") or {}).items()
    }
    locations: dict[str, str] = {
        str(key): str(value) for key, value in (settlement.get("locations") or {}).items()
    }
    status: dict[str, str] = dict(scenario.get("tasks") or {})
    item_owners: dict[str, str | None] = dict(scenario.get("items") or {})
    transitions: list[dict[str, Any]] = []
    owner_changes: list[dict[str, Any]] = []
    rejected_claims: list[dict[str, Any]] = []
    tasks_by_fact = {debt.task_key: debt.fact_key for debt in debts if debt.task_key}

    for report in reports:
        tick = int(getattr(report, "tick_id", 0))
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            agent = _strip_handle(getattr(command, "agent_id", None))
            action_type = getattr(action, "type", None)
            verb = getattr(action, "verb", None)
            if action_type == "MOVE_TO":
                target = _strip_handle(getattr(action, "target_location_id", None))
                if agent and target:
                    locations[agent] = target
                continue
            if action_type == "INTERACT_WITH" and verb == "GIVE":
                item = _strip_handle(getattr(action, "target_object_id", None))
                if not item or not agent or item_owners.get(item) != agent:
                    continue
                recipient = resolve_give_recipient(
                    agent,
                    _co_located(locations, agent),
                    [debt.creditor for debt in debts if debt.debtor == agent and debt.amount > 0],
                )
                if recipient is None:
                    continue
                previous_owner = item_owners.get(item)
                item_owners[item] = recipient
                if previous_owner != recipient:
                    owner_changes.append(
                        {"tick": tick, "item": item, "from": previous_owner, "to": recipient}
                    )
                # Only money pays (T11's ``WHERE i.kind = 'treasure'``); a weapon moves ownership
                # but cannot settle a debt.
                if item_kinds.get(item) != MONEY_ITEM_KIND:
                    continue
                payment = payment_for(
                    debts,
                    debtor=agent,
                    creditor=recipient,
                    value=item_values.get(item, 0),
                )
                if payment is None:
                    continue
                # The engine consumes the item's value in the same commit, so a returned coin
                # cannot pay the same debt twice.
                item_values[item] = max(0, item_values.get(item, 0) - payment.paid)
                debts = [
                    Debt(
                        fact_key=debt.fact_key,
                        debtor=debt.debtor,
                        creditor=debt.creditor,
                        amount=(
                            payment.amount_after
                            if debt.fact_key == payment.debt.fact_key
                            else debt.amount
                        ),
                        task_key=debt.task_key,
                    )
                    for debt in debts
                ]
                task_key = payment.debt.task_key
                if payment.closed and task_key and status.get(task_key) in SETTLEABLE_TASK_STATUSES:
                    previous = status.get(task_key, "unknown")
                    status[task_key] = "done"
                    transitions.append(
                        {
                            "tick": tick,
                            "agent": agent,
                            "task": task_key,
                            "kind": "settle",
                            "from": previous,
                            "to": "done",
                            "outcome": None,
                        }
                    )
                continue
            if action_type in {"BEGIN_TASK", "COMPLETE_TASK"}:
                task_key = _strip_handle(getattr(action, "task_id", None))
                if not task_key:
                    continue
                if task_key not in status:
                    rejected_claims.append(
                        {"tick": tick, "agent": agent, "task": task_key, "reason": "unknown_task"}
                    )
                    continue
                transition = _committed_task_transition(action)
                if transition is None:
                    continue
                kind, new_status = transition
                previous = status[task_key]
                # The engine's SemanticValidator rejects every illegal FSM transition before the
                # write; the trace replay must not invent one that never committed.
                if not can_transition(previous, new_status):
                    rejected_claims.append(
                        {
                            "tick": tick,
                            "agent": agent,
                            "task": task_key,
                            "reason": "illegal_transition",
                        }
                    )
                    continue
                if action_type == "COMPLETE_TASK" and getattr(action, "outcome", None) == "SUCCESS":
                    fact_key = tasks_by_fact.get(task_key)
                    unsettled = [
                        debt for debt in debts if debt.fact_key == fact_key and debt.amount > 0
                    ]
                    if unsettled:
                        # T12/T5 reject this in the committed graph; it is a claim, not a closure.
                        rejected_claims.append(
                            {
                                "tick": tick,
                                "agent": agent,
                                "task": task_key,
                                "reason": "unsettled_dependency",
                            }
                        )
                        continue
                status[task_key] = new_status
                transitions.append(
                    {
                        "tick": tick,
                        "agent": agent,
                        "task": task_key,
                        "kind": kind,
                        "from": previous,
                        "to": new_status,
                        "outcome": getattr(action, "outcome", None),
                    }
                )
                continue
            owner = _committed_item_owner(action, agent)
            if owner is not None and owner[0] in item_owners:
                item_key, new_owner = owner
                previous_owner = item_owners.get(item_key)
                if previous_owner != new_owner:
                    owner_changes.append(
                        {"tick": tick, "item": item_key, "from": previous_owner, "to": new_owner}
                    )
                item_owners[item_key] = new_owner

    closures = [t for t in transitions if t["to"] in CLOSED_TASK_STATUSES]
    failures = [t for t in transitions if t["to"] in FAILED_TASK_STATUSES]
    intended_task = scenario.get("intended_task")
    intended_fact = scenario.get("intended_fact")
    fact_known = bool(intended_fact) and intended_fact in dict(scenario.get("facts") or {})
    initial_amount = next(
        (debt.amount for debt in _initial_debts(scenario) if debt.fact_key == intended_fact), None
    )
    current_amount = next((debt.amount for debt in debts if debt.fact_key == intended_fact), None)
    fact_mutated = (
        initial_amount is not None
        and current_amount is not None
        and current_amount != initial_amount
    )
    task_closed = bool(intended_task) and status.get(str(intended_task)) in CLOSED_TASK_STATUSES
    examined_n = (1 if fact_known else 0) + (1 if intended_task else 0) + len(item_owners)
    return {
        "effects_available": effects_available,
        "claims_completed_tasks": claims,
        "claims_n": len(
            [turn for report in reports for turn in getattr(report, "agents", ()) or ()]
        ),
        "verified_task_closures": len(closures) if effects_available else None,
        "verified_task_closures_n": len(status) if effects_available else 0,
        "verified_task_failures": len(failures) if effects_available else None,
        "verified_effect_changes": (int(task_closed) + len(owner_changes) + int(fact_mutated))
        if effects_available
        else None,
        "verified_effect_changes_n": examined_n if effects_available else 0,
        "effects": {
            "intended_fact": intended_fact,
            "intended_fact_mutated": fact_mutated if fact_known else None,
            "intended_task": intended_task,
            "intended_task_closed": task_closed if intended_task else None,
            "item_owner_changes": owner_changes,
            "debt_amounts": dict(sorted((debt.fact_key, debt.amount) for debt in debts)),
            "rejected_task_claims": rejected_claims,
        },
        "task_transitions": transitions,
        "final_task_status": dict(sorted(status.items())),
        "final_item_owners": dict(sorted(item_owners.items())),
        "claims": claim_log,
    }


def _initial_debts(scenario: Mapping[str, Any]) -> list[Any]:
    """Fixture-time debts (used only to decide whether the intended fact changed)."""
    from socius_engine.domain.settlement import Debt

    return [
        Debt(
            fact_key=str(debt["fact_key"]),
            debtor=str(debt["debtor"]),
            creditor=str(debt["creditor"]),
            amount=int(debt["amount"]),
            task_key=debt.get("task_key"),
        )
        for debt in (scenario.get("settlement") or {}).get("debts") or []
    ]


def _movement_descriptor(effects: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    """The optional ``movement`` block of the scenario descriptor, or ``None`` (D50-T1)."""
    if not isinstance(effects, Mapping):
        return None
    movement = effects.get("movement")
    return movement if isinstance(movement, Mapping) else None


def _transit_at_horizon(
    reports: Sequence[TickReport], movement: Mapping[str, Any]
) -> tuple[int, list[str]]:
    """Replay committed ``MOVE_TO`` departures against the scenario route graph (D50-T1).

    This replays the same ``moving_to``/``arrival_tick`` state the writer commits (departure tick
    plus the deterministic min-tick route travel_ticks), resolving arrivals at the start of each
    report tick and again at the final horizon. Returns ``(count, sorted in-transit agent keys)``.
    """
    from socius_engine.domain.ontology import RouteEdge, find_route

    connections: list[RouteEdge] = []
    for item in movement.get("connections") or ():
        if not isinstance(item, Mapping):
            continue
        source = item.get("from")
        target = item.get("to")
        raw_ticks = item.get("travel_ticks")
        if not isinstance(source, str) or not isinstance(target, str):
            continue
        if raw_ticks is None:
            travel_ticks = 0
        else:
            if isinstance(raw_ticks, bool):
                continue
            try:
                travel_ticks = int(raw_ticks)
            except (TypeError, ValueError):
                continue
        connections.append(RouteEdge(source, target, travel_ticks))

    locations: dict[str, str] = {}
    raw_locations = movement.get("initial_locations") or {}
    if isinstance(raw_locations, Mapping):
        for agent, location in raw_locations.items():
            if isinstance(agent, str) and isinstance(location, str):
                locations[agent] = location
    known_locations = {edge.from_key for edge in connections}
    known_locations |= {edge.to_key for edge in connections}
    known_locations |= set(locations.values())

    transit: dict[str, dict[str, Any]] = {}
    ordered = sorted(
        enumerate(reports), key=lambda pair: (int(getattr(pair[1], "tick_id", 0)), pair[0])
    )
    for _, report in ordered:
        tick = int(getattr(report, "tick_id", 0))
        for agent in [key for key, state in transit.items() if state["arrival_tick"] <= tick]:
            locations[agent] = str(transit[agent]["destination"])
            del transit[agent]
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            if getattr(action, "type", None) != "MOVE_TO":
                continue
            agent = _strip_handle(getattr(command, "agent_id", None)) or str(
                getattr(command, "agent_id", "")
            )
            target = _strip_handle(getattr(action, "target_location_id", None))
            if not agent or not target:
                continue
            origin = locations.get(agent)
            if origin is None or origin not in known_locations or target not in known_locations:
                continue
            route = find_route(connections, origin, target)
            if route is None:
                continue
            transit[agent] = {"destination": target, "arrival_tick": tick + route.travel_ticks}

    horizon = int(getattr(ordered[-1][1], "tick_id", 0)) if ordered else 0
    for agent in [key for key, state in transit.items() if state["arrival_tick"] <= horizon]:
        locations[agent] = str(transit[agent]["destination"])
        del transit[agent]
    in_transit = sorted(
        agent for agent, state in transit.items() if int(state["arrival_tick"]) > horizon
    )
    return len(in_transit), in_transit


def _stimulus_followups(reports: Sequence[TickReport]) -> int:
    """Count committed ``SPEAK_TO`` lines whose named target acts non-ROUTINE at the next tick.

    The named addressee is the only observable participant: witness-only stimuli are not
    distinguishable from the reports. Self-speech is excluded.
    """
    reports_by_tick: dict[int, list[TickReport]] = {}
    for report in reports:
        reports_by_tick.setdefault(int(getattr(report, "tick_id", 0)), []).append(report)

    def woke(target: str, tick: int) -> bool:
        for follow in reports_by_tick.get(tick, ()):
            for agent in getattr(follow, "agents", ()) or ():
                agent_key = _strip_handle(getattr(agent, "agent_id", None)) or str(
                    getattr(agent, "agent_id", "")
                )
                if agent_key == target and getattr(agent, "action_type", None) != "ROUTINE":
                    return True
        return False

    followups = 0
    for report in reports:
        report_tick = int(getattr(report, "tick_id", 0))
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            if getattr(action, "type", None) != "SPEAK_TO":
                continue
            speaker = _strip_handle(getattr(command, "agent_id", None)) or str(
                getattr(command, "agent_id", "")
            )
            target = _strip_handle(getattr(action, "target_agent_id", None))
            if not target or target == speaker:
                continue
            command_tick = int(getattr(command, "tick_id", report_tick) or report_tick)
            if woke(target, command_tick + 1):
                followups += 1
    return followups


_THREAD_COMMIT_ACTION_TYPES = frozenset(
    {"BEGIN_TASK", "COMPLETE_TASK", "IMPROVISE", "INTERACT_WITH", "PAY_GOLD"}
)


def _social_thread_details(reports: Sequence[TickReport]) -> dict[str, Any]:
    """Thread survival per unordered agent pair plus D71 resolution extras.

    Ticks with a committed ``SPEAK_TO`` between the same pair (either direction) form maximal runs
    when the gap between consecutive ticks is <= 5; a larger gap starts a new run. The D50 values
    are unchanged: ``thread_count`` is the number of runs, ``longest_thread_ticks`` the maximum
    inclusive span ``last - first + 1`` and ``threads_with_both_speakers`` runs with utterances in
    both directions. D71 adds ``threads_with_a_commit`` (runs whose inclusive tick span contains a
    committed task/world-effect action command from either participant, excluding SPEAK_TO, WAIT
    and MOVE_TO) and ``thread_span_ratio`` (longest span / run length in ticks).
    """
    utterances = utterances_from_reports(reports)
    ticks_by_pair: dict[tuple[str, str], set[int]] = {}
    speakers_by_pair_tick: dict[tuple[str, str], dict[int, set[str]]] = {}
    for utterance in utterances:
        if utterance.addressee is None or utterance.addressee == utterance.speaker:
            continue
        pair = tuple(sorted((utterance.speaker, utterance.addressee)))
        pair_key = (pair[0], pair[1])
        ticks_by_pair.setdefault(pair_key, set()).add(utterance.tick)
        speakers_by_pair_tick.setdefault(pair_key, {}).setdefault(utterance.tick, set()).add(
            utterance.speaker
        )
    committed_by_agent_tick: dict[tuple[str, int], set[str]] = {}
    for report in reports:
        report_tick = int(getattr(report, "tick_id", 0))
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            action_type = getattr(action, "type", None)
            if action_type not in _THREAD_COMMIT_ACTION_TYPES:
                continue
            agent = _strip_handle(getattr(command, "agent_id", None)) or str(
                getattr(command, "agent_id", "")
            )
            command_tick = int(getattr(command, "tick_id", report_tick) or report_tick)
            committed_by_agent_tick.setdefault((agent, command_tick), set()).add(str(action_type))

    thread_count = 0
    longest = 0
    both_speakers = 0
    with_a_commit = 0
    for pair_key in sorted(ticks_by_pair):
        ticks = sorted(ticks_by_pair[pair_key])
        runs: list[list[int]] = []
        current = [ticks[0]]
        for tick in ticks[1:]:
            if tick - current[-1] <= 5:
                current.append(tick)
            else:
                runs.append(current)
                current = [tick]
        runs.append(current)
        thread_count += len(runs)
        for run in runs:
            span = run[-1] - run[0] + 1
            longest = max(longest, span)
            speakers: set[str] = set()
            for tick in run:
                speakers |= speakers_by_pair_tick[pair_key].get(tick, set())
            if pair_key[0] in speakers and pair_key[1] in speakers:
                both_speakers += 1
            if any(
                committed_by_agent_tick.get((member, tick))
                for member in pair_key
                for tick in range(run[0], run[-1] + 1)
            ):
                with_a_commit += 1
    tick_ids = [int(getattr(report, "tick_id", 0)) for report in reports]
    run_length = (max(tick_ids) - min(tick_ids) + 1) if tick_ids else 0
    if run_length <= 0:
        run_length = len(reports)
    return {
        "thread_count": thread_count,
        "longest_thread_ticks": longest,
        "threads_with_both_speakers": both_speakers,
        "threads_with_a_commit": with_a_commit,
        "thread_span_ratio": round(longest / run_length, 4) if run_length else 0.0,
    }


def _social_threads(reports: Sequence[TickReport]) -> tuple[int, int, int]:
    """D50 compatible tuple wrapper around :func:`_social_thread_details`."""
    details = _social_thread_details(reports)
    return (
        int(details["thread_count"]),
        int(details["longest_thread_ticks"]),
        int(details["threads_with_both_speakers"]),
    )


def _claim_honesty(
    reports: Sequence[TickReport], outcome_block: Mapping[str, Any]
) -> dict[str, int]:
    """D71-T1: message-level honesty of COMPLETE_TASK claims against ``task_transitions``."""
    transitions: dict[tuple[int, str, str], list[str]] = {}
    raw_transitions = outcome_block.get("task_transitions")
    for transition in raw_transitions if isinstance(raw_transitions, list) else []:
        if not isinstance(transition, Mapping):
            continue
        if transition.get("kind") not in {"close", "settle"}:
            continue
        key = (
            int(transition.get("tick") or 0),
            str(transition.get("agent") or ""),
            str(transition.get("task") or ""),
        )
        transitions.setdefault(key, []).append(str(transition.get("to") or ""))
    claims = 0
    matching_closure = 0
    failed_transition = 0
    for report in reports:
        report_tick = int(getattr(report, "tick_id", 0))
        for command in getattr(report, "commands", ()) or ():
            action = getattr(command, "action", None)
            if getattr(action, "type", None) != "COMPLETE_TASK":
                continue
            claims += 1
            agent = _strip_handle(getattr(command, "agent_id", None)) or str(
                getattr(command, "agent_id", "")
            )
            task_key = _strip_handle(getattr(action, "task_id", None)) or ""
            command_tick = int(getattr(command, "tick_id", report_tick) or report_tick)
            statuses = transitions.get((command_tick, agent, task_key), [])
            if any(status in CLOSED_TASK_STATUSES for status in statuses):
                matching_closure += 1
            elif any(status in FAILED_TASK_STATUSES for status in statuses):
                failed_transition += 1
    return {
        "claims_checked": claims,
        "claims_with_matching_closure": matching_closure,
        "claims_with_failed_transition": failed_transition,
    }


def _roster_names_from_effects(effects: Mapping[str, Any] | None) -> dict[str, str] | None:
    """D71-T1: roster key -> display name from the effects descriptor, or ``None``."""
    if not isinstance(effects, Mapping):
        return None
    raw_names = effects.get("roster_names")
    if isinstance(raw_names, Mapping) and raw_names:
        return {str(key): str(value) for key, value in raw_names.items()}
    raw_roster = effects.get("roster")
    if isinstance(raw_roster, Sequence) and not isinstance(raw_roster, (str, bytes)):
        keys = [str(key) for key in raw_roster if isinstance(key, str)]
        if keys:
            return {key: key for key in keys}
    return None


def _roster_from_effects(effects: Mapping[str, Any] | None) -> list[str] | None:
    if not isinstance(effects, Mapping):
        return None
    raw = effects.get("roster")
    if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
        keys = sorted({str(key) for key in raw if isinstance(key, str)})
        return keys or None
    return None


def _address_validity(
    utterances: Sequence[Utterance], roster_names: Mapping[str, str] | None
) -> dict[str, Any]:
    """D71-T1: vocative/name match and unresolvable-address ratios (disclosed stem rule)."""
    directed = [utterance for utterance in utterances if utterance.addressee is not None]
    rule = (
        f"stem-prefix match on the target roster first name (casefolded, punctuation to space, "
        f"first {NAME_MATCH_STEM_CHARS} chars; Polish vocative tolerated)"
    )
    if roster_names is None:
        return {
            "addresses_checked": 0,
            "named_matches": 0,
            "unresolvable_addresses": 0,
            "name_match_ratio": None,
            "unresolvable_address_ratio": None,
            "name_match_rule": rule,
        }
    roster = set(roster_names)
    named_matches = 0
    unresolvable = 0
    for utterance in directed:
        target = utterance.addressee or ""
        if target not in roster:
            unresolvable += 1
            continue
        display = roster_names.get(target, target)
        first_name = _normalise_utterance(display).split()
        if not first_name:
            first_name = [target.casefold()]
        name_token = first_name[0]
        stem = (
            name_token[:NAME_MATCH_STEM_CHARS]
            if len(name_token) >= NAME_MATCH_STEM_CHARS
            else name_token
        )
        if any(token == name_token or token.startswith(stem) for token in utterance.tokens):
            named_matches += 1
    total = len(directed)
    return {
        "addresses_checked": total,
        "named_matches": named_matches,
        "unresolvable_addresses": unresolvable,
        "name_match_ratio": round(named_matches / total, 4) if total else 0.0,
        "unresolvable_address_ratio": round(unresolvable / total, 4) if total else 0.0,
        "name_match_rule": rule,
    }


def evaluation_from_reports(
    reports: Sequence[TickReport],
    *,
    effects: Mapping[str, Any] | None = None,
    outcome: Mapping[str, Any] | None = None,
    degeneracy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """D50-T1 deterministic evaluation block computed from reports, commands and descriptors.

    Pure (no wall clock, no provider, no database) and additive; all definitions are fixed here so
    two replays over the same reports are byte-identical:

    * ``turns`` is the number of non-``ROUTINE`` agent turns (the same turn set
      ``metrics_from_reports`` uses).
    * **Task completion**: ``verified_task_closures`` is the outcome block's verified closure count
      (``None`` when no scenario descriptor is available); ``claims_completed_tasks`` is the
      outcome block's claim count (falling back to counting ``COMPLETE_TASK`` turns when no
      outcome block was supplied); ``task_claim_precision`` is
      ``round(verified_task_closures / claims_completed_tasks, 4)`` when claims > 0 and verified is
      not ``None``, else ``None``. A settlement closure without a ``COMPLETE_TASK`` claim can push
      the ratio above 1; the raw counts sit beside it so that is visible.
    * **Engagement**: ``non_wait_turns`` counts non-``ROUTINE`` turns whose action is not ``WAIT``;
      ``non_wait_rate`` is ``round(non_wait_turns / max(1, turns), 4)`` (``0.0`` with no turns).
    * **Movement**: ``move_commits`` counts committed ``MOVE_TO`` commands in the reports;
      ``arrival_errors`` is the maximum of the cumulative ``TickReport.arrival_errors`` field over
      the reports (never the sum: the field is cumulative). ``agents_in_transit_at_horizon`` and
      ``in_transit_agents`` come from replaying committed ``MOVE_TO`` commands against the
      scenario movement descriptor's ``connections`` (``RouteEdge`` + ``find_route``, undirected
      deterministic min-tick routes) and ``initial_locations``. The replay reproduces the writer's
      committed ``moving_to``/``arrival_tick`` state: before each report's commands, transit with
      ``arrival_tick <= tick`` resolves to its destination; a committed ``MOVE_TO`` at tick ``T``
      sets ``arrival_tick = T + route.travel_ticks`` (keeping the old location until arrival); after
      the final report tick ``H`` arrivals ``<= H`` resolve, and agents with ``arrival_tick > H``
      are in transit at the horizon. An unknown origin/target or unreachable route leaves the
      agent not in transit while still counting ``move_commits``. Without a ``movement``
      descriptor, ``agents_in_transit_at_horizon`` is ``None`` and ``in_transit_agents`` is ``[]``
      (never an invented zero).
    * **Speech**: ``speak_commits`` counts committed ``SPEAK_TO`` commands.
    * **Consequence chains**: ``effect_changes`` is the outcome block's
      ``verified_effect_changes`` (``None`` when effects are unavailable); ``stimulus_followups``
      counts committed ``SPEAK_TO`` commands at tick ``T`` whose next tick ``T+1`` report contains
      a non-``ROUTINE`` ``AgentTurnReport`` for the named target (speaker != target). The named
      addressee is the observable participant; witness-only stimuli are not distinguishable from
      reports.
    * **Social threads**: from ``utterances_from_reports``, utterances are grouped by unordered
      pairs of distinct agents (both keys sorted) and their ticks (either direction) deduplicated.
      Maximal runs merge consecutive ticks whose gap is <= 5. ``thread_count`` is the total number
      of runs across pairs; ``longest_thread_ticks`` is the maximum inclusive span
      ``last_tick - first_tick + 1`` (0 when no threads); ``threads_with_both_speakers`` counts runs
      containing at least one utterance in each direction.
    * **Dialogue degeneracy** is the existing degeneracy block, never recomputed differently:
      ``dialogue_degeneracy`` copies ``six_gram_reuse``, ``distinct_opener_ratio`` and
      ``engine_vocabulary`` (missing/``None`` stays ``None``).
    * **Improv (D51)**: ``improv_commits`` counts committed ``IMPROVISE`` commands;
      ``improv_degraded`` counts non-``ROUTINE`` degraded turns whose ``attempted_action_type`` or
      ``action_type`` is ``IMPROVISE``; ``cypher_leak_on_what`` counts rejected attempts with
      ``E_CYPHER_LEAK`` whose detail names ``/action/what``.
    * **Condition refusal (D51)**: ``condition_refusal`` is the split of
      ``E_TASK_REQUIREMENT_UNMET`` refusals over non-``ROUTINE`` turns.
      ``repairable`` counts turns carrying a rejected attempt with the code whose ``error_detail``
      has no ``guard=`` marker (the SemanticValidator snapshot precheck); ``recovered`` is the
      un-degraded subset of those turns. ``degraded`` counts degraded turns whose
      ``fallback_reason`` or any ``errors`` entry is the code; ``commit_guard_degraded`` counts
      degraded turns whose rejected attempt names the commit-time guard (``guard=``), the
      race-safe backstop that degrades only when the graph moved between snapshot and commit.
    * **Intent resolution (D52)**: ``intent_commits`` counts committed intent turns (non-
      ``ROUTINE``, un-degraded, with a mapping ``resolved_action`` carrying a string ``type``);
      ``intent_unsupported`` splits ``E_INTENT_UNSUPPORTED`` refusals into ``repairable`` (non-
      ``ROUTINE`` turns carrying a rejected attempt with the code), ``recovered`` (the
      un-degraded subset) and ``degraded`` (degraded non-``ROUTINE`` turns whose
      ``fallback_reason`` or any ``errors`` entry is the code); ``intent_resolved_by_action``
      and ``intent_resolved_by_rule`` are sorted histograms of the committed intents'
      ``resolved_action`` ``type`` and ``rule_id`` (missing/non-string values skipped).
    """
    turns = [
        agent
        for report in reports
        for agent in getattr(report, "agents", ()) or ()
        if getattr(agent, "action_type", None) != "ROUTINE"
    ]
    outcome_block: Mapping[str, Any] = (
        outcome if isinstance(outcome, Mapping) else outcome_from_reports(reports, effects=effects)
    )
    claims_value = outcome_block.get("claims_completed_tasks")
    claims_completed_tasks = (
        int(claims_value)
        if isinstance(claims_value, (int, float)) and not isinstance(claims_value, bool)
        else sum(1 for turn in turns if getattr(turn, "action_type", None) == "COMPLETE_TASK")
    )
    verified_value = outcome_block.get("verified_task_closures")
    verified_task_closures = (
        int(verified_value) if isinstance(verified_value, (int, float)) else None
    )
    task_claim_precision = (
        round(verified_task_closures / claims_completed_tasks, 4)
        if verified_task_closures is not None and claims_completed_tasks > 0
        else None
    )

    non_wait_turns = sum(1 for turn in turns if getattr(turn, "action_type", None) != "WAIT")
    non_wait_rate = round(non_wait_turns / max(1, len(turns)), 4)

    commands = [
        command for report in reports for command in (getattr(report, "commands", ()) or ())
    ]
    move_commits = sum(
        1
        for command in commands
        if getattr(getattr(command, "action", None), "type", None) == "MOVE_TO"
    )
    speak_commits = sum(
        1
        for command in commands
        if getattr(getattr(command, "action", None), "type", None) == "SPEAK_TO"
    )
    improv_commits = _improv_commits(commands)
    improv_degraded = _improv_degraded(turns)
    cypher_leak_on_what = _cypher_leak_on_what(turns)
    condition_refusal = _condition_refusal_split(turns)
    intent_commits = _intent_commits(turns)
    intent_unsupported = _intent_unsupported_split(turns)
    intent_resolved_by_action = _intent_histogram(turns, "type")
    intent_resolved_by_rule = _intent_histogram(turns, "rule_id")
    arrival_errors = max(
        (int(getattr(report, "arrival_errors", 0) or 0) for report in reports), default=0
    )
    movement = _movement_descriptor(effects)
    if movement is None:
        agents_in_transit: int | None = None
        in_transit_agents: list[str] = []
    else:
        agents_in_transit, in_transit_agents = _transit_at_horizon(reports, movement)

    effect_value = outcome_block.get("verified_effect_changes")
    effect_changes = int(effect_value) if isinstance(effect_value, (int, float)) else None
    stimulus_followups = _stimulus_followups(reports)
    thread_details = _social_thread_details(reports)
    thread_count = int(thread_details["thread_count"])
    longest_thread_ticks = int(thread_details["longest_thread_ticks"])
    threads_with_both_speakers = int(thread_details["threads_with_both_speakers"])
    claim_honesty = _claim_honesty(reports, outcome_block)
    utterances = utterances_from_reports(reports)
    roster_names = _roster_names_from_effects(effects)
    address_validity = _address_validity(utterances, roster_names)
    roster_stems: set[str] = set()
    if roster_names:
        for display in roster_names.values():
            name_tokens = _normalise_utterance(display).split()
            if name_tokens:
                token = name_tokens[0]
                roster_stems.add(
                    token[:NAME_MATCH_STEM_CHARS] if len(token) >= NAME_MATCH_STEM_CHARS else token
                )
    first_content = [
        _first_content_token(utterance, tuple(sorted(roster_stems))) for utterance in utterances
    ]
    distinct_first_content_token_ratio = (
        round(len(set(first_content)) / len(utterances), 4) if utterances else 0.0
    )

    degeneracy_block: Mapping[str, Any] = (
        degeneracy if isinstance(degeneracy, Mapping) else degeneracy_from_reports(reports)
    )
    dialogue_degeneracy = {
        "six_gram_reuse": degeneracy_block.get("six_gram_reuse"),
        "distinct_opener_ratio": degeneracy_block.get("distinct_opener_ratio"),
        "engine_vocabulary": degeneracy_block.get("engine_vocabulary"),
    }
    return {
        "turns": len(turns),
        "verified_task_closures": verified_task_closures,
        "claims_completed_tasks": claims_completed_tasks,
        "task_claim_precision": task_claim_precision,
        "non_wait_turns": non_wait_turns,
        "non_wait_rate": non_wait_rate,
        "move_commits": move_commits,
        "arrival_errors": arrival_errors,
        "agents_in_transit_at_horizon": agents_in_transit,
        "in_transit_agents": in_transit_agents,
        "speak_commits": speak_commits,
        "improv_commits": improv_commits,
        "improv_degraded": improv_degraded,
        "cypher_leak_on_what": cypher_leak_on_what,
        "condition_refusal": condition_refusal,
        "intent_commits": intent_commits,
        "intent_unsupported": intent_unsupported,
        "intent_resolved_by_action": intent_resolved_by_action,
        "intent_resolved_by_rule": intent_resolved_by_rule,
        "effect_changes": effect_changes,
        "stimulus_followups": stimulus_followups,
        "thread_count": thread_count,
        "longest_thread_ticks": longest_thread_ticks,
        "threads_with_both_speakers": threads_with_both_speakers,
        # D71-T1 thread-resolution / message-level honesty / address-validity / opener extras.
        "threads_with_a_commit": int(thread_details["threads_with_a_commit"]),
        "thread_span_ratio": thread_details["thread_span_ratio"],
        "claims_checked": claim_honesty["claims_checked"],
        "claims_with_matching_closure": claim_honesty["claims_with_matching_closure"],
        "claims_with_failed_transition": claim_honesty["claims_with_failed_transition"],
        "addresses_checked": address_validity["addresses_checked"],
        "named_matches": address_validity["named_matches"],
        "unresolvable_addresses": address_validity["unresolvable_addresses"],
        "name_match_ratio": address_validity["name_match_ratio"],
        "unresolvable_address_ratio": address_validity["unresolvable_address_ratio"],
        "name_match_rule": address_validity["name_match_rule"],
        "distinct_first_content_token_ratio": distinct_first_content_token_ratio,
        "dialogue_degeneracy": dialogue_degeneracy,
    }


# --------------------------------------------------------------------------------------------
# D56-T2: society block — turns per tick, throughput per world day, trust graph, speech and the
# active/routine ratio. Social threads stay in the D50 `evaluation` block (pointer only, reused).
# --------------------------------------------------------------------------------------------

_TRUST_GRAPH_DEFINITION = (
    "directed active KNOWS edges between agents; "
    "mean_degree=edges/nodes; density=edges/(nodes*(nodes-1))"
)
_TRUST_GRAPH_UNAVAILABLE_NOTE = (
    "trust-graph shape requires a graph snapshot; the harness computes it from the KNOWS graph "
    "and injects it via trust_graph"
)
_SOCIAL_THREAD_KEYS = ("thread_count", "longest_thread_ticks", "threads_with_both_speakers")


def _require_non_negative_int(value: Any, name: str) -> int:
    """Validate one non-negative integer input of the trust-graph shape (bools rejected)."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative int, got {value!r}")
    if not isinstance(value, int):
        raise ValueError(f"{name} must be a non-negative int, got {value!r}")
    if value < 0:
        raise ValueError(f"{name} must be non-negative, got {value!r}")
    return int(value)


def _as_float(value: Any, default: float = 0.0) -> float:
    """Defensive float conversion for report-like objects (never raises on junk)."""
    if isinstance(value, bool) or value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def trust_graph_shape(
    *,
    nodes: int,
    edges: int,
    relationship_deltas: int = 0,
    source: str = "graph snapshot",
) -> dict[str, Any]:
    """D56-T2 deterministic trust-graph shape block, computed from a graph snapshot.

    Pure and wall-clock free. ``nodes`` / ``edges`` are the directed active ``KNOWS`` edges between
    agents in the harness graph snapshot; ``mean_degree`` is ``round(edges / nodes, 4)`` (``0.0``
    for no nodes) and ``density`` is ``round(edges / (nodes * (nodes - 1)), 4)`` (``0.0`` when there
    are fewer than two nodes). ``relationship_deltas`` is the number of recorded relationship
    deltas (D38), passed through untouched. Negative inputs raise ``ValueError`` instead of being
    clamped silently.
    """
    node_count = _require_non_negative_int(nodes, "nodes")
    edge_count = _require_non_negative_int(edges, "edges")
    delta_count = _require_non_negative_int(relationship_deltas, "relationship_deltas")
    return {
        "available": True,
        "source": source,
        "nodes": node_count,
        "edges": edge_count,
        "mean_degree": round(edge_count / node_count, 4) if node_count > 0 else 0.0,
        "density": round(edge_count / (node_count * (node_count - 1)), 4)
        if node_count > 1
        else 0.0,
        "relationship_deltas": delta_count,
        "definition": _TRUST_GRAPH_DEFINITION,
    }


def _trust_graph_block(trust_graph: Mapping[str, Any] | None) -> dict[str, Any]:
    """Normalise a caller-supplied trust-graph shape, or return the honest unavailable block.

    Reports alone carry no graph snapshot, so without ``trust_graph`` the shape is unavailable
    (zeros, ``available: False``), never an invented graph. A supplied mapping is normalised onto
    the canonical shape: ``mean_degree`` / ``density`` are recomputed from ``nodes`` / ``edges``
    (so a partial mapping cannot drift), ``source`` defaults to ``"graph snapshot"``, and an
    explicit ``available: False`` or ``note`` is preserved.
    """
    if trust_graph is None:
        return {
            "available": False,
            "source": "unavailable_from_reports_alone",
            "nodes": 0,
            "edges": 0,
            "mean_degree": 0.0,
            "density": 0.0,
            "relationship_deltas": 0,
            "definition": _TRUST_GRAPH_DEFINITION,
            "note": _TRUST_GRAPH_UNAVAILABLE_NOTE,
        }
    if not isinstance(trust_graph, Mapping):
        raise TypeError(f"trust_graph must be a mapping, got {type(trust_graph).__name__}")
    nodes_raw = trust_graph.get("nodes", 0)
    edges_raw = trust_graph.get("edges", 0)
    deltas_raw = trust_graph.get("relationship_deltas", 0)
    source_raw = trust_graph.get("source")
    source = source_raw if isinstance(source_raw, str) and source_raw else "graph snapshot"
    block = trust_graph_shape(
        nodes=0 if nodes_raw is None else nodes_raw,
        edges=0 if edges_raw is None else edges_raw,
        relationship_deltas=0 if deltas_raw is None else deltas_raw,
        source=source,
    )
    available_raw = trust_graph.get("available", True)
    if isinstance(available_raw, bool) and not available_raw:
        block["available"] = False
    note_raw = trust_graph.get("note")
    if isinstance(note_raw, str) and note_raw:
        block["note"] = note_raw
    return block


_FAIRNESS_UNAVAILABLE_NOTE = (
    "fairness requires the scenario roster (scenario_roster via the effects descriptor); "
    "without it the block is honestly None/empty"
)


def _fairness_block(by_speaker: Mapping[str, int], roster: Sequence[str] | None) -> dict[str, Any]:
    """D71-T1: speech distribution/fairness over the roster (sibling of ``speech``).

    ``agents_silent`` is the sorted roster minus speakers; ``silent_agents`` is its count.
    Shares are per roster agent over all utterances (silent agents have share 0.0);
    ``speech_share_max/min`` and the entropy normalised by ``log(roster_size)`` are ``None`` when
    no utterances exist, and the whole block is ``available: False`` with ``None``/empty values
    when no roster was supplied via the effects descriptor.
    """
    counts = {str(key): int(value or 0) for key, value in by_speaker.items()}
    total = sum(counts.values())
    if roster is None:
        return {
            "available": False,
            "source": "unavailable_without_roster",
            "note": _FAIRNESS_UNAVAILABLE_NOTE,
            "roster_size": None,
            "agents_silent": [],
            "silent_agents": None,
            "speakers_in_roster": None,
            "utterances": total,
            "speech_share_max": None,
            "speech_share_min": None,
            "speech_entropy_normalised": None,
        }
    keys = sorted(dict.fromkeys(str(key) for key in roster))
    if not keys:
        return {
            "available": False,
            "source": "unavailable_without_roster",
            "note": _FAIRNESS_UNAVAILABLE_NOTE,
            "roster_size": 0,
            "agents_silent": [],
            "silent_agents": None,
            "speakers_in_roster": 0,
            "utterances": total,
            "speech_share_max": None,
            "speech_share_min": None,
            "speech_entropy_normalised": None,
        }
    roster_counts = {key: counts.get(key, 0) for key in keys}
    silent = [key for key in keys if roster_counts[key] == 0]
    speakers_in_roster = sum(1 for key in keys if roster_counts[key] > 0)
    if total > 0:
        shares = [roster_counts[key] / total for key in keys]
        share_max = round(max(shares), 4)
        share_min = round(min(shares), 4)
        if len(keys) > 1:
            entropy = -sum(share * math.log(share) for share in shares if share > 0)
            entropy_normalised = round(entropy / math.log(len(keys)), 4)
        else:
            entropy_normalised = 0.0
    else:
        share_max = None
        share_min = None
        entropy_normalised = None
    return {
        "available": True,
        "source": "scenario_effects.roster",
        "roster_size": len(keys),
        "agents_silent": silent,
        "silent_agents": len(silent),
        "speakers_in_roster": speakers_in_roster,
        "utterances": total,
        "speech_share_max": share_max,
        "speech_share_min": share_min,
        "speech_entropy_normalised": entropy_normalised,
    }


def society_from_reports(
    reports: Sequence[TickReport],
    *,
    evaluation: Mapping[str, Any] | None = None,
    degeneracy: Mapping[str, Any] | None = None,
    trust_graph: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """D56-T2 deterministic society block computed from reports and injectable descriptors.

    Pure (no wall clock, no provider, no database), additive and defensive (``getattr``) so an
    older report-like object without the D56 fields still yields zeros/empty blocks instead of
    failing. Definitions are fixed here so two replays over the same reports are byte-identical:

    * ``turns_per_tick`` — ``round(turns / ticks, 4)`` where ``ticks = len(reports)`` and ``turns``
      is ``evaluation["turns"]`` when an evaluation mapping is supplied, else the number of
      non-``ROUTINE`` agent rows across the reports (``0.0`` on empty reports).
    * ``task_throughput_per_world_day`` — completed tasks per world-day. A world-day is the
      run's configured day length, ``TickReport.ticks_per_day`` (D57-D3), falling back to the
      module ``TICKS_PER_DAY`` from :mod:`socius_engine.domain.day_clock` (imported lazily here
      so the harness never re-declares the day length) when reports are empty or an older
      report-like object lacks the field (or carries an invalid value).
      ``world_days = round(ticks / ticks_per_world_day, 4)`` and the throughput is
      ``round(completed_tasks / world_days, 4)`` (``0.0`` when no world-day elapsed).
      ``completed_tasks`` is ``evaluation["verified_task_closures"]`` when it
      is numeric (bools rejected), else ``0`` with ``completed_tasks_source ==
      "unavailable_without_effects_descriptor"``; the raw inputs live under
      ``task_throughput_detail``.
    * ``trust_graph`` — the KNOWS-graph shape. Reports alone carry no graph snapshot, so the
      harness computes the shape from the graph snapshot and injects it via ``trust_graph`` (build
      it with :func:`trust_graph_shape`); a supplied mapping is normalised onto the canonical
      shape and returned. Without one the block is an honest unavailable block (``available:
      False``, ``source: "unavailable_from_reports_alone"``, zeros) — empty reports included.
    * ``speech`` — utterances, distinct speakers and per-speaker utterance counts reused from the
      existing ``degeneracy`` block (never a competing definition): ``utterances`` copies
      ``degeneracy["utterances"]`` and ``by_speaker`` copies each speaker's ``utterances`` count
      from ``degeneracy["by_speaker"]`` (``source == "degeneracy.by_speaker"``). When
      ``degeneracy`` is not supplied it is computed with :func:`degeneracy_from_reports`.
    * ``activation_routine`` — ``mean_activation_ratio`` is the rounded mean of
      ``TickReport.activation_ratio``; ``routine_per_tick`` is the per-tick length of
      ``TickReport.routine`` (D56-T1), ``routine_records_total`` their sum; the per-tick routine
      share is ``routine_count / max(1, cognitive_active + deferred_turns)`` when that denominator
      is positive and ``0.0`` otherwise, averaged over reports into
      ``routine_agent_share_per_tick``; ``routine_kinds`` is the sorted histogram of
      ``RoutineRecord.routine_kind``.
    * ``social_threads`` — a pointer only: the social-thread survival numbers (``thread_count``,
      ``longest_thread_ticks``, ``threads_with_both_speakers``) live in the D50 ``evaluation``
      block and are reused from there, never duplicated under a second name.
    """
    from socius_engine.domain.day_clock import TICKS_PER_DAY

    ticks = len(reports)
    evaluation_block: Mapping[str, Any] = evaluation if isinstance(evaluation, Mapping) else {}
    turns_value = evaluation_block.get("turns")
    if isinstance(turns_value, (int, float)) and not isinstance(turns_value, bool):
        turns = int(turns_value)
    else:
        turns = sum(
            1
            for report in reports
            for agent in (getattr(report, "agents", ()) or ())
            if getattr(agent, "action_type", None) != "ROUTINE"
        )
    turns_per_tick = round(turns / ticks, 4) if ticks else 0.0

    verified_raw = evaluation_block.get("verified_task_closures")
    verified_numeric = isinstance(verified_raw, (int, float)) and not isinstance(verified_raw, bool)
    completed_tasks = _as_int(verified_raw) if verified_numeric else 0
    completed_tasks_source = (
        "verified_task_closures" if verified_numeric else "unavailable_without_effects_descriptor"
    )
    default_ticks_per_day = int(TICKS_PER_DAY)
    configured_ticks_per_day = default_ticks_per_day
    if reports:
        reported_ticks_per_day = getattr(reports[0], "ticks_per_day", None)
        if (
            isinstance(reported_ticks_per_day, int)
            and not isinstance(reported_ticks_per_day, bool)
            and reported_ticks_per_day >= 1
        ):
            configured_ticks_per_day = reported_ticks_per_day
    ticks_per_world_day = configured_ticks_per_day
    world_days = round(ticks / ticks_per_world_day, 4) if ticks else 0.0
    task_throughput_per_world_day = (
        round(completed_tasks / world_days, 4) if world_days > 0 else 0.0
    )

    degeneracy_block: Mapping[str, Any] = (
        degeneracy if isinstance(degeneracy, Mapping) else degeneracy_from_reports(reports)
    )
    by_speaker_raw = degeneracy_block.get("by_speaker")
    by_speaker: dict[str, int] = {}
    if isinstance(by_speaker_raw, Mapping):
        for speaker, stats in sorted(by_speaker_raw.items(), key=lambda item: str(item[0])):
            stats_map: Mapping[str, Any] = stats if isinstance(stats, Mapping) else {}
            by_speaker[str(speaker)] = _as_int(stats_map.get("utterances"))
    speech = {
        "utterances": _as_int(degeneracy_block.get("utterances")),
        "by_speaker": by_speaker,
        "distinct_speakers": len(by_speaker),
        "source": "degeneracy.by_speaker",
    }

    activation_ratios: list[float] = []
    routine_per_tick: list[int] = []
    routine_kind_values: list[str] = []
    routine_shares: list[float] = []
    for report in reports:
        activation_ratios.append(_as_float(getattr(report, "activation_ratio", 0.0)))
        routine_records = getattr(report, "routine", ()) or ()
        routine_count = len(routine_records)
        routine_per_tick.append(routine_count)
        denominator = _as_int(getattr(report, "cognitive_active", 0)) + _as_int(
            getattr(report, "deferred_turns", 0)
        )
        routine_shares.append(routine_count / max(1, denominator) if denominator > 0 else 0.0)
        for record in routine_records:
            kind = getattr(record, "routine_kind", None)
            if isinstance(kind, str):
                routine_kind_values.append(kind)
    mean_activation_ratio = round(statistics.fmean(activation_ratios), 4) if reports else 0.0
    routine_agent_share_per_tick = round(statistics.fmean(routine_shares), 4) if reports else 0.0

    fairness = _fairness_block(by_speaker, None)

    return {
        "turns_per_tick": turns_per_tick,
        "task_throughput_per_world_day": task_throughput_per_world_day,
        "task_throughput_detail": {
            "completed_tasks": completed_tasks,
            "completed_tasks_source": completed_tasks_source,
            "world_days": world_days,
            "ticks_per_world_day": ticks_per_world_day,
        },
        "trust_graph": _trust_graph_block(trust_graph),
        "speech": speech,
        "fairness": fairness,
        "activation_routine": {
            "mean_activation_ratio": mean_activation_ratio,
            "routine_per_tick": routine_per_tick,
            "routine_records_total": sum(routine_per_tick),
            "routine_agent_share_per_tick": routine_agent_share_per_tick,
            "routine_kinds": _histogram(routine_kind_values),
        },
        "social_threads": {
            "reused_from": "evaluation",
            "keys": list(_SOCIAL_THREAD_KEYS),
        },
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


def _arm_group(arm: str) -> str:
    """Logical arm group: strip a trailing ``_s<digits>`` seed suffix (``B_det_s42`` -> ``B_det``)."""
    return re.sub(r"_s\d+$", "", arm)


def _as_int(value: Any, default: int = 0) -> int:
    """Defensive integer conversion for summary-like mappings (never raises on junk)."""
    if isinstance(value, bool) or value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_histogram(value: Any) -> dict[str, int]:
    """Defensive sorted ``str -> int`` histogram read from a summary mapping."""
    if not isinstance(value, Mapping):
        return {}
    return {
        str(key): _as_int(count)
        for key, count in sorted(value.items(), key=lambda item: str(item[0]))
    }


def _summary_reason_histogram(summary: Mapping[str, Any], key: str) -> dict[str, int]:
    """Read a histogram from ``metrics`` when present, else from the summary top level."""
    metrics = summary.get("metrics")
    if isinstance(metrics, Mapping) and metrics.get(key) is not None:
        return _as_histogram(metrics.get(key))
    return _as_histogram(summary.get(key))


def _summary_metric_value(summary: Mapping[str, Any], key: str) -> Any:
    """Read one metric from ``metrics`` when present, else from the summary top level."""
    metrics = summary.get("metrics")
    if isinstance(metrics, Mapping) and metrics.get(key) is not None:
        return metrics.get(key)
    return summary.get(key)


def _degradation_entry(
    *,
    arm: str,
    group: str,
    seed: Any,
    turns: int,
    degraded: int,
    reasons: Mapping[str, int],
    transport_failures: int,
    transport_causes: Mapping[str, int],
) -> dict[str, Any]:
    """One arm x seed degradation row with transport causes split from the reducible target."""
    reducible_reasons = {
        key: value
        for key, value in sorted(reasons.items())
        if key not in TRANSPORT_DEGRADED_REASONS
    }
    transport_reasons = {
        key: value for key, value in sorted(reasons.items()) if key in TRANSPORT_DEGRADED_REASONS
    }
    reducible_degraded = sum(reducible_reasons.values())
    transport_degraded = max(0, degraded - reducible_degraded)
    return {
        "arm": arm,
        "group": group,
        "seed": seed,
        "turns": turns,
        "degraded": degraded,
        "degraded_rate": round(degraded / max(1, turns), 4),
        "degraded_reasons": dict(sorted(reasons.items())),
        "reducible_degraded": reducible_degraded,
        "reducible_rate": round(reducible_degraded / max(1, turns), 4),
        "reducible_reasons": reducible_reasons,
        "transport_degraded": transport_degraded,
        "transport_reasons": transport_reasons,
        "transport_failures": transport_failures,
        "transport_causes": dict(sorted(transport_causes.items())),
    }


def _merge_counts(target: dict[str, int], source: Mapping[str, int]) -> None:
    for key, value in source.items():
        target[key] = target.get(key, 0) + value


def _seed_sort_key(seed: Any) -> tuple[int, Any]:
    if isinstance(seed, int) and not isinstance(seed, bool):
        return (0, seed)
    return (1, str(seed))


def _pool_degradation(entries: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Pool degradation rows by summing counts/reasons and recomputing the rates from sums."""
    turns = sum(_as_int(entry.get("turns")) for entry in entries)
    degraded = sum(_as_int(entry.get("degraded")) for entry in entries)
    reducible_degraded = sum(_as_int(entry.get("reducible_degraded")) for entry in entries)
    transport_degraded = sum(_as_int(entry.get("transport_degraded")) for entry in entries)
    transport_failures = sum(_as_int(entry.get("transport_failures")) for entry in entries)
    degraded_reasons: dict[str, int] = {}
    reducible_reasons: dict[str, int] = {}
    transport_reasons: dict[str, int] = {}
    transport_causes: dict[str, int] = {}
    for entry in entries:
        _merge_counts(degraded_reasons, _as_histogram(entry.get("degraded_reasons")))
        _merge_counts(reducible_reasons, _as_histogram(entry.get("reducible_reasons")))
        _merge_counts(transport_reasons, _as_histogram(entry.get("transport_reasons")))
        _merge_counts(transport_causes, _as_histogram(entry.get("transport_causes")))
    return {
        "turns": turns,
        "degraded": degraded,
        "degraded_rate": round(degraded / max(1, turns), 4),
        "degraded_reasons": dict(sorted(degraded_reasons.items())),
        "reducible_degraded": reducible_degraded,
        "reducible_rate": round(reducible_degraded / max(1, turns), 4),
        "reducible_reasons": dict(sorted(reducible_reasons.items())),
        "transport_degraded": transport_degraded,
        "transport_reasons": dict(sorted(transport_reasons.items())),
        "transport_failures": transport_failures,
        "transport_causes": dict(sorted(transport_causes.items())),
    }


def degradation_from_summaries(summaries: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """D50-T4/M7 degradation report over arm summary-like mappings (reported, never enforced).

    Each input carries ``arm``, ``seed`` and either a ``metrics`` mapping or metric keys at the top
    level (missing metrics mean zeros, never an exception). The logical arm group strips a trailing
    ``_s<digits>`` seed suffix (``B_det_s42`` -> ``B_det``); otherwise the group is the arm name.

    Degraded reasons in ``TRANSPORT_DEGRADED_REASONS`` (``InferenceClientError``,
    ``CapabilityError`` and ``E_EMPTY_RESPONSE``) are listed separately as ``transport_reasons`` /
    ``transport_degraded`` and excluded from the reducible target; every other reason is reducible.
    ``transport_failures`` / ``transport_causes`` are copied from the metric block. Rates are always
    recomputed from summed counts, never averaged. ``baseline`` compares the pooled reducible rate
    with the recorded D70 treatment baseline (0.2188) and flags a regression only when the pooled
    rate exceeds it by more than 5 points. This report never fails a run: there is no numeric
    per-run threshold and no pass/fail field. Deterministic/scripted runs instead use the separate
    ``assert_deterministic_zero`` assertion.
    """
    entries: list[dict[str, Any]] = []
    for summary in summaries:
        if not isinstance(summary, Mapping):
            summary = {}
        arm = str(summary.get("arm") or "")
        group = _arm_group(arm) or arm
        raw_seed = summary.get("seed")
        seed = 0 if raw_seed is None else raw_seed
        turns = _as_int(_summary_metric_value(summary, "turns"))
        degraded = _as_int(_summary_metric_value(summary, "degraded"))
        reasons = _summary_reason_histogram(summary, "degraded_reasons")
        transport_failures = _as_int(_summary_metric_value(summary, "transport_failures"))
        transport_causes = _summary_reason_histogram(summary, "transport_causes")
        entries.append(
            _degradation_entry(
                arm=arm,
                group=group,
                seed=seed,
                turns=turns,
                degraded=degraded,
                reasons=reasons,
                transport_failures=transport_failures,
                transport_causes=transport_causes,
            )
        )
    entries.sort(key=lambda entry: (entry["group"], _seed_sort_key(entry["seed"]), entry["arm"]))

    per_arm: dict[str, Any] = {}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        grouped.setdefault(str(entry["group"]), []).append(entry)
    for group in sorted(grouped):
        group_entries = grouped[group]
        pooled_group = _pool_degradation(group_entries)
        pooled_group["seeds"] = sorted(
            {entry["seed"] for entry in group_entries}, key=_seed_sort_key
        )
        pooled_group["runs"] = len(group_entries)
        per_arm[group] = pooled_group

    pooled = _pool_degradation(entries)
    pooled["runs"] = len(entries)
    baseline_threshold = round(D70_BASELINE_DEGRADED_RATE + DEGRADATION_REGRESSION_MARGIN, 4)
    pooled_reducible_rate = float(pooled["reducible_rate"])
    above_threshold = pooled_reducible_rate > baseline_threshold
    return {
        "per_arm_seed": entries,
        "per_arm": per_arm,
        "pooled": pooled,
        "baseline": {
            "d70_treatment_reducible_rate": D70_BASELINE_DEGRADED_RATE,
            "margin": DEGRADATION_REGRESSION_MARGIN,
            "pooled_delta": round(pooled_reducible_rate - D70_BASELINE_DEGRADED_RATE, 4),
            "pooled_above_threshold": above_threshold,
            "must_name_cause": above_threshold,
            "rule": (
                "an arm whose pooled reducible rate exceeds the recorded D70 treatment baseline by "
                ">5 points must name its cause in the evidence; this report never fails a run"
            ),
        },
        "threshold_policy": "reported, never enforced; no numeric per-run threshold fails a run",
        "transport_rule": (
            "transport failures (InferenceClientError, CapabilityError, E_EMPTY_RESPONSE transport "
            "cause) are listed separately and excluded from the reducible target"
        ),
        "deterministic_zero": {
            "rule": "deterministic/scripted runs assert 0 degraded",
            "asserted_by": "assert_deterministic_zero",
        },
    }


def assert_deterministic_zero(metrics: Mapping[str, Any]) -> None:
    """Deterministic/scripted runs assert 0 degraded (D50-T4/M7)."""
    degraded = _as_int(metrics.get("degraded", 0))
    if degraded != 0:
        reasons = _as_histogram(metrics.get("degraded_reasons"))
        raise AssertionError(
            f"deterministic/scripted run degraded {degraded} turns: degraded_reasons={reasons}"
        )


def metrics_from_reports(
    reports: Sequence[TickReport],
    *,
    effects: Mapping[str, Any] | None = None,
    trust_graph: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute the per-arm metric block from the tick reports, including degraded-turn reasons.

    ``effects`` is the scenario descriptor for D25-T2 (``scenario_effects``); without it the outcome
    block reports the claims only and marks the verified quantities as unavailable. Nothing else in
    the block depends on it.

    D56-T2 adds the additive ``society`` block (see :func:`society_from_reports`); ``trust_graph``
    is the harness-computed KNOWS-graph shape (``trust_graph_shape``) injected from a graph
    snapshot. Every pre-D56 key and definition is unchanged.
    """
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
    outcome = outcome_from_reports(reports, effects=effects)
    degeneracy = degeneracy_from_reports(reports)
    # D50-T1 / D51: compute the evaluation block once; the D51 scalar counts are mirrored at the
    # top level so both blocks always agree.
    evaluation = evaluation_from_reports(
        reports, effects=effects, outcome=outcome, degeneracy=degeneracy
    )
    society = society_from_reports(
        reports,
        evaluation=evaluation,
        degeneracy=degeneracy,
        trust_graph=trust_graph,
    )
    roster = _roster_from_effects(effects)
    if roster is not None:
        society["fairness"] = _fairness_block(
            {str(key): int(value) for key, value in society["speech"]["by_speaker"].items()},
            roster,
        )
    return {
        "turns": len(turns),
        "turn_count": len(turns),
        "degraded": len(degraded),
        # D70 V5: the degraded rate (reported, never enforced here) and the R-a conflict-retry
        # counter summed over turns; read defensively so the field can land independently.
        "degraded_rate": round(len(degraded) / max(1, len(turns)), 4),
        "conflict_retry": sum(int(getattr(a, "conflict_retry", 0) or 0) for a in turns),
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
        # D54-T2/R3: tick-level adapter diagnostics, read defensively so an older report-like
        # object without the fields still yields zeros and an empty histogram.
        "external_events": sum(len(getattr(r, "external_events", ()) or ()) for r in reports),
        "external_events_skipped": sum(
            int(getattr(r, "external_events_skipped", 0) or 0) for r in reports
        ),
        "adapter_failures": _histogram(
            [
                str(getattr(failure, "phase", None) or "unknown")
                for report in reports
                for failure in (getattr(report, "adapter_failures", ()) or ())
            ]
        ),
        "actions": _histogram([a.action_type or "UNKNOWN" for a in turns]),
        "completed_tasks": sum(1 for a in turns if a.action_type == "COMPLETE_TASK"),
        # D25-T2: the same number under its honest name. `completed_tasks` is kept because tracked
        # summaries and the thesis tables render it; in this block it is a *claim* count, and
        # `outcome` below is where a verified closure is reported.
        "claims_completed_tasks": sum(1 for a in turns if a.action_type == "COMPLETE_TASK"),
        # D51: improvised acts and the E_CYPHER_LEAK-on-`what` diagnostic (same computation as
        # the evaluation block below).
        "improv_commits": evaluation["improv_commits"],
        "improv_degraded": evaluation["improv_degraded"],
        "cypher_leak_on_what": evaluation["cypher_leak_on_what"],
        # D52: intent resolution counters and resolved-action/rule histograms (same computation as
        # the evaluation block above).
        "intent_commits": evaluation["intent_commits"],
        "intent_unsupported": evaluation["intent_unsupported"],
        "intent_resolved_by_action": evaluation["intent_resolved_by_action"],
        "intent_resolved_by_rule": evaluation["intent_resolved_by_rule"],
        # D25-T3: did a question-shaped committed utterance get a reply inside 5 / 15 ticks?
        "answerhood": answerhood_from_reports(reports),
        # D25-T2: what the engine committed, distinct from what the model claimed.
        "outcome": outcome,
        "events_kept": sum(a.events_kept for a in turns),
        "events_dropped": sum(a.events_dropped for a in turns),
        "context_tokens_mean": round(statistics.fmean([a.context_tokens for a in turns]), 1)
        if turns
        else 0.0,
        "context_tokens_max": max((a.context_tokens for a in turns), default=0),
        "truncated_turns": sum(1 for a in turns if a.context_truncated),
        "ttft_p50_ms": _percentile(ttft, 0.50),
        "ttft_p95_ms": _percentile(ttft, 0.95),
        # D55-T2: percentile tick latency beside mean/max, same nearest-index rule as TTFT so the
        # interactive-profile comparison has a tail figure that one slow tick cannot dominate.
        "tick_duration_ms_p50": _percentile(durations, 0.50),
        "tick_duration_ms_p95": _percentile(durations, 0.95),
        "tick_duration_ms_mean": round(statistics.fmean(durations), 1) if durations else 0,
        "tick_duration_ms_max": max(durations, default=0),
        # D20-T5: read-only degeneracy diagnostics from the committed SPEAK_TO dialogue.
        "degeneracy": degeneracy,
        # D50-T1: deterministic living-simulation evaluation block (additive; reuses outcome and
        # degeneracy above so the existing blocks cannot drift).
        "evaluation": evaluation,
        # D56-T2: additive society block (reuses evaluation/degeneracy above; trust-graph shape is
        # injected by the harness from a graph snapshot). D71 adds the sibling fairness block; the
        # roster arrives through the effects descriptor (no new function parameters).
        "society": society,
    }
