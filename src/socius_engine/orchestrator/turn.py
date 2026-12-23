"""Turn pipeline: retrieve → context → infer → validate (+repair) → commit → dispatch (M5-T1).

One ``ACTIVE`` agent turn, in the tick's deterministic order. The LLM output is only a proposal:
it is normalised for identity fields, validated by ``GrammarValidator`` + ``SemanticValidator``,
and committed through ``TransactionGatekeeper``. On exhausted retries the turn degrades to a
deterministic ``WAIT`` with **no graph write**.
"""

from __future__ import annotations

import json
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from typing import Any
from uuid import UUID, uuid4

from ..domain import (
    AgentDecision,
    AgentTurnReport,
    BeginTask,
    CognitiveState,
    CompleteTask,
    ConflictPolicy,
    ErrorCode,
    Improvise,
    IntentAction,
    IntentRule,
    InteractWith,
    MoveTo,
    ObservationEvent,
    PayGold,
    RejectedAttempt,
    SpeakTo,
    TurnRejected,
    ValidationResult,
    WaitAction,
    redact,
    summarise_payload,
)
from ..domain.ontology import (
    RouteEdge,
    find_route,
    player_key_for,
    route_edges_from_graph_edges,
)
from ..graph.retriever import GraphRAGRetriever
from ..graph.snapshot import GraphContext, GraphNode
from ..inference.capabilities import CapabilityError
from ..inference.client import InferenceClient
from ..inference.errors import InferenceClientError, RetryableError
from ..inference.mock import MockInference
from ..simulation import derive_seed, deterministic_uuid
from .context_builder import ContextBuilder
from .executor import ActionExecutor
from .gatekeeper import TransactionGatekeeper
from .intent_rules import default_intent_rules
from .validators import (
    KNOWN_ACTION_TYPES,
    GrammarValidator,
    SemanticValidator,
    _in_transit,
    _location_of,
    resolve_intent_decision,
    strip_task_key,
)

__all__ = [
    "PlayerValidation",
    "TurnRunner",
    "INTERACTIVE_MAX_ATTEMPTS",
    "MAX_ATTEMPTS",
    "DIALOGUE_SIMILARITY_THRESHOLD",
    "SYSTEM_PROMPT",
    "QUESTION_ANSWER_CLAUSE",
    "action_field_names",
    "normalise_action_envelope",
    "normalise_decision_payload",
    "normalise_dialogue",
]

MAX_ATTEMPTS = 3  # 1 attempt + 2 repairs
# D55: interactive profile = 1 initial + 1 repair (non-interactive keeps MAX_ATTEMPTS = 3).
INTERACTIVE_MAX_ATTEMPTS = 2
MAX_DECISION_TOKENS = 1600  # JSON modes can return empty/truncated content without a budget
_TRANSPORT_CAUSE_CHARS = 200  # bounded cause message (redacted before truncation)

# D20-T4 / D50 (D21-a): repeat-dialogue policy. The window and the similarity threshold are
# constants in code, so the policy is deterministic and test-pinned; a near-duplicate of the
# agent's own last utterance inside the window is a loop, not a decision. D50 widened the window
# from 5 to 18 ticks (measured repeat gaps are 12-14 ticks) and lowered the similarity threshold
# from 0.85 to 0.65 (measured band 0.60-0.70): a restated demand with a new tick number stays
# below the threshold and passes, a near-verbatim re-send inside the window is blocked.
_REPEAT_WINDOW_TICKS = 18
DIALOGUE_SIMILARITY_THRESHOLD = 0.65

# D16-T1: the closed envelope of each concrete action model. Keeping only these keys inside
# ``action`` is what removes ``tone`` on WAIT / ``target_id`` on WAIT etc. before validation;
# dropping is not mapping, so no value is ever relocated on a guess.
_ACTION_FIELDS: dict[str, frozenset[str]] = {
    "MOVE_TO": frozenset(MoveTo.model_fields),
    "SPEAK_TO": frozenset(SpeakTo.model_fields),
    "INTERACT_WITH": frozenset(InteractWith.model_fields),
    "BEGIN_TASK": frozenset(BeginTask.model_fields),
    "COMPLETE_TASK": frozenset(CompleteTask.model_fields),
    "WAIT": frozenset(WaitAction.model_fields),
    "PAY_GOLD": frozenset(PayGold.model_fields),
    "IMPROVISE": frozenset(Improvise.model_fields),
    "INTENT": frozenset(IntentAction.model_fields),
}
_DECISION_FIELDS: frozenset[str] = frozenset(AgentDecision.model_fields)

# D41-T1: documented provider spellings inside a typed action. Renaming is mechanical and
# value-preserving: a canonical key that is already present is never overwritten, and conflicting
# aliases are left for the validator instead of being resolved by guessing.
_TARGET_ALIAS_KEYS: tuple[str, ...] = ("target", "target_id")
_DIALOGUE_ALIAS_KEYS: tuple[str, ...] = ("message", "text", "utterance", "content")
_TARGET_FIELD_BY_TYPE: dict[str, str] = {
    "SPEAK_TO": "target_agent_id",
    "INTERACT_WITH": "target_object_id",
    "MOVE_TO": "target_location_id",
    "BEGIN_TASK": "task_id",
    "COMPLETE_TASK": "task_id",
    "PAY_GOLD": "target_agent_id",
}
# D41-T4: the five canonical values of ``SpeakTo.tone``; anything else is presentational noise.
_SPEAK_TONES: frozenset[str] = frozenset({"neutral", "warm", "cold", "hostile", "pleading"})

# Provider/model spellings of the closed action set (mechanical rename only).
_ALIASES: dict[str, str] = {
    "MOVE": "MOVE_TO",
    "MOVE_TO": "MOVE_TO",
    "MOVE_TO_LOCATION": "MOVE_TO",
    "SPEAK": "SPEAK_TO",
    "SPEAK_TO": "SPEAK_TO",
    "TALK": "SPEAK_TO",
    "SAY": "SPEAK_TO",
    "INTERACT": "INTERACT_WITH",
    "INTERACT_WITH": "INTERACT_WITH",
    "BEGIN_TASK": "BEGIN_TASK",
    "START_TASK": "BEGIN_TASK",
    "COMPLETE_TASK": "COMPLETE_TASK",
    "FINISH_TASK": "COMPLETE_TASK",
    "WAIT": "WAIT",
    "IDLE": "WAIT",
    "OBSERVE": "WAIT",
    "PAY_GOLD": "PAY_GOLD",
    "PAY": "PAY_GOLD",
    "TRANSFER_GOLD": "PAY_GOLD",
    "IMPROVISE": "IMPROVISE",
    "INTENT": "INTENT",
}


def _action_field_present(action: Mapping[str, Any], key: str) -> bool:
    """A key counts as present for D41-T2 shape inference unless it is missing or JSON null."""
    return key in action and action[key] is not None


def _infer_action_type(action: Mapping[str, Any]) -> str | None:
    """Infer a missing action ``type`` only when exactly one shape matches (D41-T2).

    Shapes are read from the present fields alone; two matching shapes, or none, return ``None``
    so the payload keeps its ``E_UNKNOWN_ACTION`` rejection instead of a guessed intent.
    """
    shapes: set[str] = set()
    if _action_field_present(action, "verb"):
        shapes.add("INTERACT_WITH")
    if _action_field_present(action, "what"):
        shapes.add("IMPROVISE")
    if _action_field_present(action, "intent"):
        shapes.add("INTENT")
    has_target = any(
        _action_field_present(action, key) for key in ("target_agent_id", *_TARGET_ALIAS_KEYS)
    )
    has_dialogue = any(
        _action_field_present(action, key) for key in ("dialogue", *_DIALOGUE_ALIAS_KEYS)
    )
    if has_target and has_dialogue:
        shapes.add("SPEAK_TO")
    if _action_field_present(action, "task_id") and _action_field_present(action, "outcome"):
        shapes.add("COMPLETE_TASK")
    elif _action_field_present(action, "task_id"):
        shapes.add("BEGIN_TASK")
    if _action_field_present(action, "target_location_id"):
        shapes.add("MOVE_TO")
    if _action_field_present(action, "amount") and _action_field_present(action, "target_agent_id"):
        shapes.add("PAY_GOLD")
    discriminating = {
        "verb",
        "target",
        "target_id",
        "target_agent_id",
        "target_object_id",
        "target_location_id",
        "task_id",
        "outcome",
        "dialogue",
        "amount",
        "what",
        "intent",
        *_DIALOGUE_ALIAS_KEYS,
    }
    # No action fields at all, or ``duration_ticks`` alone, is a WAIT. Unknown stray keys make
    # the shape undetermined instead of silently becoming a WAIT.
    if not any(_action_field_present(action, key) for key in discriminating) and set(action) <= {
        "type",
        "rationale",
        "duration_ticks",
    }:
        shapes.add("WAIT")
    if len(shapes) != 1:
        return None
    return next(iter(shapes))


# D74-D2: the PYTANIA section tells the agent which directed questions are still open; this
# clause asks it to answer them with SPEAK_TO instead of stacking another question. Appended to
# SYSTEM_PROMPT verbatim; the D22 clause above stays untouched.
QUESTION_ANSWER_CLAUSE = (
    " Jeśli w sekcji PYTANIA widzisz pytanie skierowane do ciebie (PYTANIE od ...), "
    "odpowiedz na nie w tej turze akcją SPEAK_TO do pytającego; nie odpowiadaj na nie kolejnym "
    "pytaniem."
)

SYSTEM_PROMPT = (
    "Jesteś agentem w symulowanym świecie. Odpowiedz WYŁĄCZNIE jednym obiektem JSON "
    "zgodnym ze schematem AgentDecision. Nie pisz wyjaśnień poza polem rationale. "
    "Używaj wyłącznie identyfikatorów widocznych w kontekście. "
    "Nazwy w nawiasach obok identyfikatora (np. a:kael (Kael)) to sposób zwracania się do "
    "postaci w polu dialogue, a w polach identyfikatorów, takich jak target_agent_id, "
    "nadal podawaj identyfikator (np. a:kael). "
    "Czas wyrażaj wyłącznie w tickach i polach due_tick / due_in_ticks; "
    "nie wymyślaj dni, tygodni ani godzin. "
    "Dostępne są wyłącznie akcje MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, "
    "PAY_GOLD i WAIT; akcją INTERACT_WITH możesz wziąć (TAKE), użyć (USE) lub upuścić (DROP) "
    "przedmiot, a trzymane przedmioty możesz przekazać współobecnemu agentowi akcją INTERACT_WITH "
    "z verb GIVE; PAY_GOLD przekazuje złoto współobecnemu agentowi. MOVE_TO jest podróżą: trwa "
    "tyle ticków, ile wynosi czas przejścia, i nie można jej przerwać ani zmienić celu w trakcie; "
    "w drodze nie widzisz nikogo i nie masz tury."
    " Pole dialogue ogranicz do jednego krótkiego zdania i nie powtarzaj własnej wcześniejszej wypowiedzi."
    " Akcja IMPROVISE służy do aktu, którego nie obejmuje żadna z powyższych akcji; zapisuje "
    "wyłącznie zdarzenie w świecie i niczego nie zmienia (pole what: 1..200 znaków)."
    " Sekcja DOSTĘPNE wymienia akcje dostępne teraz z danych świata (przedmioty, agenci, zadania); "
    "MOVE_TO korzysta z wyjść wypisanych w MIEJSCE. Akcje typowane pozostają podstawą; INTENT "
    "służy do naturalnego czasownika z tabeli synonimów świata (np. zapłać, daj, idź), "
    "jedna akcja na turę." + QUESTION_ANSWER_CLAUSE
)

_REQUIRED_IDENTITY = (
    "schema_version",
    "decision_id",
    "session_id",
    "tick_id",
    "agent_id",
    "context_id",
)


def normalise_decision_payload(
    raw: dict[str, Any], *, session_id: str, tick_id: int, agent_id: str, context_id: UUID
) -> dict[str, Any]:
    """Fill identity fields the orchestrator owns; the model's action/rationale stay authoritative.

    A model cannot know its own decision id, and echoing the context id is error-prone; these are
    metadata, not decisions, so the pipeline supplies them rather than trusting the model.
    """
    data = dict(raw)
    # Identity is server-owned: the model must not mint UUIDs, ids or tick numbers (X2-T2.1).
    data["schema_version"] = "1.0"
    data["decision_id"] = deterministic_uuid(session_id, str(tick_id), agent_id)
    data["session_id"] = session_id
    data["tick_id"] = tick_id
    data["agent_id"] = agent_id
    data["context_id"] = str(context_id)
    return data


def _non_empty_text(value: object) -> bool:
    """A value that exists and can be hoisted: a non-blank string (never fabricated)."""
    return isinstance(value, str) and bool(value.strip())


def _rename_action_aliases(
    action: Mapping[str, Any], action_type: str, *, aliased: dict[str, int] | None = None
) -> dict[str, Any]:
    """Rename documented aliases onto canonical action keys (D41-T1); never mutates the input.

    A present canonical key is never overwritten, and two aliases for the same canonical key with
    different values are left untouched for the validator (no guessing). ``aliased`` accumulates
    ``"action.<alias>-><canonical>"`` counts when supplied.
    """
    renamed = dict(action)
    pairs: list[tuple[str, tuple[str, ...]]] = []
    target_field = _TARGET_FIELD_BY_TYPE.get(action_type)
    if target_field is not None:
        pairs.append((target_field, _TARGET_ALIAS_KEYS))
    if action_type == "SPEAK_TO":
        pairs.append(("dialogue", _DIALOGUE_ALIAS_KEYS))
    for canonical, alias_keys in pairs:
        if canonical in renamed:
            continue  # never overwrite a present canonical value
        present = [key for key in alias_keys if key in renamed]
        if not present:
            continue
        first_value = renamed[present[0]]
        if any(renamed[key] != first_value for key in present[1:]):
            continue  # conflicting aliases: leave them for the validator
        renamed[canonical] = first_value
        for key in present:
            del renamed[key]
            if aliased is not None:
                name = f"action.{key}->{canonical}"
                aliased[name] = aliased.get(name, 0) + 1
    return renamed


def normalise_action_envelope(
    payload: dict[str, Any],
    *,
    hoisted: dict[str, int] | None = None,
    aliased: dict[str, int] | None = None,
    counters: dict[str, int] | None = None,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Drop unknown envelope keys, rename aliases and hoist a present required string.

    Pure and deterministic: the input is never mutated and a **new** dict is returned. Four rules,
    all value-preserving:

    1. keep only the fields of ``AgentDecision`` at the decision level and only the fields of the
       concrete action model inside ``action`` (a payload whose action type is not one of the six
       known literals is left untouched, so the validators still report ``E_UNKNOWN_ACTION``);
    1b. **alias rename** (D41-T1): inside a typed action, documented aliases are renamed onto the
       canonical field (``target``/``target_id`` → the type's target field; ``message``/``text``/
       ``utterance``/``content`` → ``dialogue`` on ``SPEAK_TO``). A present canonical value is
       never overwritten; conflicting aliases are left to the validator;
    2. **action → decision** (D20-T1): if the decision-level ``rationale`` is absent/empty and
       ``action.<TYPE>.rationale`` is a non-empty string, copy it up; the same for ``dialogue`` on
       ``SPEAK_TO``. This is the class D16 measured as the residual: the model put its reason in
       the action and omitted the required decision-level field;
    3. **decision → action** (D16-T1): if ``action.rationale`` is absent/empty and the decision
       level carries a non-empty ``rationale``, move that value in (same for ``action.dialogue``).

    ``tone`` (D41-T4) is presentational: an unknown value on ``SPEAK_TO`` is coerced to
    ``"neutral"`` and counted in ``counters["tone_unknown"]`` when an accumulator is supplied. A
    stray ``tone`` on a non-``SPEAK_TO`` action is still dropped as an unknown key.

    One pass, idempotent, and never overwriting a present value: a field missing at **both** levels
    stays missing so the validator still rejects it (no content is ever invented).

    ``hoisted`` is an optional accumulator: when passed, each relocation increments the key of the
    field that received the value (``"rationale"`` / ``"dialogue"`` for action → decision,
    ``"action.rationale"`` / ``"action.dialogue"`` for decision → action). ``aliased`` accumulates
    ``"action.<alias>-><canonical>"`` counts for D41-T1 renames. The payload itself is never
    touched through either dict.

    Returns the cleaned payload and a histogram of dropped keys: the bare field name at the
    decision level (``"target"``) and ``"action.<name>"`` inside the action (``"action.tone"``).
    """
    histogram: dict[str, int] = {}
    cleaned: dict[str, Any] = {}
    for key, value in payload.items():
        if key in _DECISION_FIELDS:
            cleaned[key] = value
        else:
            histogram[key] = histogram.get(key, 0) + 1

    action = payload.get("action")
    if isinstance(action, dict):
        raw_type = action.get("type")
        fields = _ACTION_FIELDS.get(raw_type) if isinstance(raw_type, str) else None
        if fields is not None:
            working = _rename_action_aliases(action, str(raw_type), aliased=aliased)
            kept: dict[str, Any] = {}
            for key, value in working.items():
                if not isinstance(key, str):  # JSON object keys are always strings
                    continue
                if key in fields:
                    kept[key] = value
                else:
                    name = f"action.{key}"
                    histogram[name] = histogram.get(name, 0) + 1
            # D41-T4: unknown tone is presentational noise, coerced to neutral and counted rather
            # than failing the turn. Canonical values and the absent default are untouched.
            if (
                kept.get("type") == "SPEAK_TO"
                and "tone" in kept
                and kept["tone"] not in _SPEAK_TONES
            ):
                kept["tone"] = "neutral"
                if counters is not None:
                    counters["tone_unknown"] = counters.get("tone_unknown", 0) + 1
            # D20-T1: action -> decision, before the reverse hoist so a single pass is enough.
            for field in ("rationale", "dialogue"):
                if field == "dialogue" and kept.get("type") != "SPEAK_TO":
                    continue
                if not _non_empty_text(cleaned.get(field)) and _non_empty_text(kept.get(field)):
                    cleaned[field] = kept[field]
                    if hoisted is not None:
                        hoisted[field] = hoisted.get(field, 0) + 1
            # D16-T1: decision -> action, never overwriting a value the action already carries.
            if not _non_empty_text(kept.get("rationale")) and _non_empty_text(
                cleaned.get("rationale")
            ):
                kept["rationale"] = cleaned["rationale"]
                if hoisted is not None:
                    hoisted["action.rationale"] = hoisted.get("action.rationale", 0) + 1
            if (
                kept.get("type") == "SPEAK_TO"
                and not _non_empty_text(kept.get("dialogue"))
                and _non_empty_text(cleaned.get("dialogue"))
            ):
                kept["dialogue"] = cleaned["dialogue"]
                if hoisted is not None:
                    hoisted["action.dialogue"] = hoisted.get("action.dialogue", 0) + 1
            cleaned["action"] = kept
    return cleaned, dict(sorted(histogram.items()))


def action_field_names(action_type: str | None) -> tuple[str, ...]:
    """The requested action type's field list, read from the models that generate the schema.

    Used by the repair message (D20-T3) so the second attempt has a target. Deriving it from
    ``model_fields`` keeps it correct when a model changes; nothing here is hand-written.
    """
    fields = _ACTION_FIELDS.get(action_type or "")
    return tuple(sorted(fields)) if fields is not None else ()


def normalise_dialogue(text: str) -> str:
    """Casefold, strip punctuation and collapse whitespace (D20-T4).

    ``"Barris, dość"`` and ``"barris dość!"`` are one phrase: the repeat policy compares the
    normalised form, so spelling a line differently does not make it new.
    """
    without_punctuation = "".join(
        " " if unicodedata.category(char).startswith("P") else char for char in text.casefold()
    )
    return " ".join(without_punctuation.split())


def _is_repeat(previous: str, current: str) -> bool:
    """A normalised exact repeat or a near-duplicate above the pinned similarity threshold."""
    if not previous or not current:
        return False
    if previous == current:
        return True
    return SequenceMatcher(None, previous, current).ratio() >= DIALOGUE_SIMILARITY_THRESHOLD


def transport_cause_text(exc: BaseException) -> str:
    """``<CauseClass>: <bounded redacted message>`` for the trace (D16-T2.1).

    ``InferenceClientError`` carries the last provider-side failure in ``cause``; without one the
    exception itself is the cause (``CapabilityError``). Timeout vs 429 vs 5xx must be
    distinguishable from the trace alone, so the message is redacted and truncated.
    """
    cause = getattr(exc, "cause", None)
    if not isinstance(cause, BaseException):
        cause = exc
    name = type(cause).__name__
    message = redact(str(cause)).strip()[:_TRANSPORT_CAUSE_CHARS]
    return f"{name}: {message}" if message else name


def _is_empty_response(exc: BaseException) -> bool:
    """True when the provider produced no content at all (D20-T2).

    The client retries an empty stream internally and then raises ``InferenceClientError`` with
    ``cause=RetryableError("empty response")``; that cause is a budget/latency symptom, not a
    network failure, so the turn gives it one larger-budget retry before naming it.
    """
    cause = getattr(exc, "cause", None)
    return isinstance(cause, RetryableError) and "empty response" in str(cause).lower()


def _parse_failure_detail(exc: json.JSONDecodeError, outcome: object) -> str:
    """``<json error> (finish_reason=…, completion_tokens=…)`` for an ``E_JSON_PARSE`` record.

    D20-T2: a cut payload must be attributable from the trace alone. ``length`` means the provider
    stopped at the token budget; ``stop``/absent with broken JSON is a model formatting failure.
    Neither value is invented when the provider did not report it.
    """
    reason = getattr(outcome, "finish_reason", None) or "none"
    tokens = getattr(outcome, "completion_tokens", None)
    tokens_text = str(tokens) if tokens is not None else "unknown"
    return f"{exc} (finish_reason={reason}, completion_tokens={tokens_text})"


def _conflict_detail(exc: TurnRejected) -> str:
    """D70 R-b (D62-D2): the rejection detail carried from the commit ``Conflict``.

    Names the guard that fired, the node key and expected/actual so the rejection record is
    actionable instead of a generic "gatekeeper rejected the turn". Delegates to
    :meth:`TurnRejected.describe` so turn and engine/S2 refusal paths share one format.
    """
    return exc.describe()


def _conflict_repair_note(detail: str) -> str:
    """D70 R-a: the repair note appended to a regenerated turn after a REGENERATE conflict."""
    return (
        f"REPAIR — commit refused ({detail}); the world changed since the snapshot. "
        "Re-read the refreshed context and decide again."
    )


def _repair_instruction(
    attempt: int,
    report: object,
    action_type: str | None,
    max_attempts: int = MAX_ATTEMPTS,
) -> str:
    """The repair message: error code, offending JSON pointer and the action's field list (D20-T3).

    The pointer and the field names are what the second attempt needs to aim at; the field list
    comes from the action model itself (``action_field_names``), never from a hand-written copy.
    ``max_attempts`` defaults to ``MAX_ATTEMPTS`` so the default repair text is byte-identical
    (D55 interactive passes the smaller interactive cap).
    """
    code = getattr(getattr(report, "code", None), "value", "unknown")
    pointer = getattr(report, "json_pointer", "") or "/"
    hint = getattr(report, "repair_hint", "")
    parts = [
        f"REPAIR ATTEMPT {attempt + 1}/{max_attempts} — ",
        f"code: {code} pointer: {pointer} hint: {hint}",
    ]
    fields = action_field_names(action_type)
    if fields:
        parts.append(f"fields of {action_type}: {', '.join(fields)}")
    return " ".join(parts)


_REPEAT_REPAIR_HINT = "you already said this — say something new or act"


@dataclass
class PreparedTurn:
    """Everything needed to ask the model, without having asked it yet (enables batching)."""

    agent_id: str
    tick_id: int
    context_id: UUID
    ctx: GraphContext
    context_tokens: int
    messages: tuple[Mapping[str, str], ...]
    prompt_hash: str = ""
    truncated: bool = False
    events_kept: int = 0
    events_dropped: int = 0
    routes: tuple[RouteEdge, ...] = ()
    # D70 R-a: observations are replayed into a fresh-snapshot regeneration of the same turn.
    observations: tuple[ObservationEvent, ...] = ()
    # D62-D3: graph version the snapshot was read at; passed to SemanticValidator.validate so a
    # stale prepared snapshot (ctx.graph_version differs) is refused with E_CONTEXT_STALE.
    expected_graph_version: int | None = None


@dataclass
class TurnResult:
    report: AgentTurnReport
    decision: AgentDecision | None = None
    graph_version_after: int | None = None
    command: object | None = None  # DispatchCommand


@dataclass(frozen=True)
class PlayerValidation:
    """D59-D2/D3: outcome of validating a human participant submission (no write yet)."""

    decision: AgentDecision | None
    ctx: GraphContext | None
    routes: tuple[RouteEdge, ...] = ()
    code: str | None = None
    detail: str | None = None
    dialogue: str | None = None


class TurnRunner:
    def __init__(
        self,
        *,
        retriever: GraphRAGRetriever,
        inference: InferenceClient | MockInference,
        gatekeeper: TransactionGatekeeper,
        executor: ActionExecutor,
        context_builder: ContextBuilder | None = None,
        context_renderer: Callable[[GraphContext], Any] | None = None,
        grammar: GrammarValidator | None = None,
        semantic: SemanticValidator | None = None,
        session_id: str,
        allowed_visibility: tuple[str, ...] = ("PUBLIC",),
        session_seed: int = 42,
        depth: int = 2,
        capture_rejections: bool = False,
        rejection_excerpt_chars: int = 0,
        intent_synonyms: Sequence[IntentRule] | None = None,
        max_attempts: int = MAX_ATTEMPTS,
    ) -> None:
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts <= 0:
            raise ValueError("max_attempts must be a positive int")
        self.max_attempts = int(max_attempts)
        self.retriever = retriever
        self.inference = inference
        self.gatekeeper = gatekeeper
        self.executor = executor
        self.context_builder = context_builder or ContextBuilder()
        # Benchmarks replace the renderer (vector / full baselines); the product path uses the
        # builder. Keeping it a seam means the baselines really produce the prompt.
        self.context_renderer = context_renderer
        self.grammar = grammar or GrammarValidator()
        self.intent_rules = tuple(intent_synonyms) if intent_synonyms is not None else None
        self.semantic = semantic or SemanticValidator(intent_rules=self.intent_rules)
        self.session_id = session_id
        self.allowed_visibility = allowed_visibility
        self.session_seed = session_seed
        self.depth = depth
        self.capture_rejections = capture_rejections
        self.rejection_excerpt_chars = rejection_excerpt_chars if capture_rejections else 0
        self._rejections: list[RejectedAttempt] = []
        self._schema_hint: str | None = None
        # (agent, dialogue) -> tick of the last utterance; policy gate for repeated speech (P1-5)
        self._last_said: dict[str, tuple[int, str]] = {}

    def reset_for_replay(self) -> None:
        """D55 session rewind: clear live validation history rebuilt from recorded decisions."""
        self._last_said.clear()
        self._rejections.clear()

    async def prepare(
        self,
        agent_id: str,
        tick_id: int,
        *,
        observations: Sequence[ObservationEvent] = (),
    ) -> PreparedTurn:
        """Retrieve + render only; no inference. Lets the engine batch the calls (M6-T2)."""
        ctx = await self.retriever.retrieve(
            agent_id, tick_id, depth=self.depth, allowed_visibility=self.allowed_visibility
        )
        tasks = await self.retriever.repository.open_tasks(agent_id)
        recent = await self.retriever.repository.recent_events(agent_id, tick_id)
        event_rows: list[dict[str, Any]] = list(recent)
        for event in observations:
            # Only observations concerning this agent reach its prompt (D36-T6).
            if event.actor_id != agent_id and agent_id not in event.target_ids:
                continue
            event_rows.append(
                {
                    "key": f"obs:{event.event_id}",
                    "kind": event.kind,
                    "tick": event.tick_id,
                    "actor_key": event.actor_id,
                    "target_key": ",".join(event.target_ids),
                    "summary": str(event.payload.get("summary") or ""),
                }
            )
        hint = await self._structured_hint()
        repository = getattr(self.retriever, "repository", None)
        routes_reader = getattr(repository, "routes", None)
        if callable(routes_reader):
            routes = tuple(await routes_reader())
        else:
            routes = route_edges_from_graph_edges(ctx.edges)
        if self.context_renderer is not None:
            built = self.context_renderer(ctx)
        else:
            built = self.context_builder.build(
                ctx, agent_key=agent_id, tasks=tasks, events=event_rows, routes=routes
            )
        return PreparedTurn(
            agent_id=agent_id,
            tick_id=tick_id,
            context_id=uuid4(),
            ctx=ctx,
            context_tokens=built.tokens,
            prompt_hash=built.prompt_hash,
            truncated=built.truncated,
            events_kept=built.events_kept,
            events_dropped=built.events_dropped,
            routes=routes,
            observations=tuple(observations),
            expected_graph_version=ctx.graph_version,
            messages=(
                {"role": "system", "content": SYSTEM_PROMPT + hint},
                {"role": "user", "content": built.text},
            ),
        )

    async def _player_context(
        self, agent_id: str, tick_id: int
    ) -> tuple[GraphContext, tuple[RouteEdge, ...]]:
        """D59: retrieve the bound agent snapshot + routes for a human turn validation/commit."""
        ctx = await self.retriever.retrieve(
            agent_id, tick_id, depth=self.depth, allowed_visibility=self.allowed_visibility
        )
        repository = getattr(self.retriever, "repository", None)
        routes_reader = getattr(repository, "routes", None)
        if callable(routes_reader):
            routes = tuple(await routes_reader())
        else:
            routes = route_edges_from_graph_edges(ctx.edges)
        return ctx, routes

    def _player_action_payload(
        self,
        action: Any,
        *,
        tick_id: int,
        agent_id: str,
        decision_id: UUID,
        context_id: UUID,
        ctx: GraphContext,
    ) -> dict[str, Any]:
        raw = action.model_dump(mode="json")
        payload: dict[str, Any] = {
            "schema_version": "1.0",
            "decision_id": str(decision_id),
            "session_id": self.session_id,
            "tick_id": tick_id,
            "agent_id": agent_id,
            "context_id": str(context_id),
            "action": raw,
            "rationale": str(getattr(action, "rationale", "") or "player action"),
        }
        action_type = getattr(action, "type", None)
        if action_type in {"BEGIN_TASK", "COMPLETE_TASK"}:
            task_key = strip_task_key(str(raw.get("task_id") or ""))
            node = next((n for n in ctx.nodes if n.key == task_key), None)
            payload["task_ref"] = {
                "task_id": task_key,
                "title": str(node.props.get("title") or "zadanie")
                if node is not None
                else "zadanie",
                "status": str(node.props.get("status") or "open") if node is not None else "open",
            }
        if action_type == "SPEAK_TO":
            payload["dialogue"] = raw.get("dialogue")
        return payload

    async def validate_player_action(
        self,
        *,
        agent_id: str,
        tick_id: int,
        action: Any,
        decision_id: UUID,
        context_id: UUID,
        private: bool = False,
    ) -> PlayerValidation:
        """D59-D3: full Grammar + Semantic validation of a possession action (no inference/write).

        A player action is an ordinary agent action for the bound agent: it goes through the same
        validator chain, references, conditions and affordances as System 1.
        """
        del private  # private only affects a valid SpeakTo mapping at commit time
        ctx, routes = await self._player_context(agent_id, tick_id)
        if _in_transit(ctx, agent_id):
            return PlayerValidation(
                decision=None,
                ctx=ctx,
                routes=routes,
                code=ErrorCode.E_IN_TRANSIT.value,
                detail="agent is in transit and has no turn",
            )
        payload = self._player_action_payload(
            action,
            tick_id=tick_id,
            agent_id=agent_id,
            decision_id=decision_id,
            context_id=context_id,
            ctx=ctx,
        )
        text = json.dumps(payload, ensure_ascii=False)
        grammar = self.grammar.validate(text, context_id=context_id, agent_id=agent_id, attempt=1)
        if not grammar.ok or grammar.decision is None:
            report = grammar.report
            return PlayerValidation(
                decision=None,
                ctx=ctx,
                routes=routes,
                code=report.code.value if report is not None else ErrorCode.E_SCHEMA_TYPE.value,
                detail=report.message if report is not None else None,
            )
        decision = grammar.decision
        if isinstance(decision.action, IntentAction):
            rules = self.intent_rules if self.intent_rules is not None else default_intent_rules()
            resolved_decision, _resolution, failure = resolve_intent_decision(
                decision, ctx, rules=rules, agent_id=agent_id, attempt=1
            )
            if failure is not None:
                report = failure.report
                return PlayerValidation(
                    decision=None,
                    ctx=ctx,
                    routes=routes,
                    code=(
                        report.code.value
                        if report is not None
                        else ErrorCode.E_INTENT_UNSUPPORTED.value
                    ),
                    detail=report.message if report is not None else None,
                )
            assert resolved_decision is not None
            decision = resolved_decision
        semantic = self.semantic.validate(
            decision,
            ctx,
            agent_id=agent_id,
            routes=routes,
            intent_rules=self.intent_rules,
            attempt=1,
            expected_graph_version=ctx.graph_version,
        )
        if not semantic.ok or semantic.decision is None:
            report = semantic.report
            return PlayerValidation(
                decision=None,
                ctx=ctx,
                routes=routes,
                code=report.code.value if report is not None else ErrorCode.E_SCHEMA_TYPE.value,
                detail=report.message if report is not None else None,
            )
        return PlayerValidation(decision=semantic.decision, ctx=ctx, routes=routes)

    async def validate_player_dialogue(
        self,
        *,
        agent_id: str,
        tick_id: int,
        player_id: str,
        target_agent_id: str,
        message: object,
        decision_id: UUID,
        context_id: UUID,
        private: bool = False,
    ) -> PlayerValidation:
        """D59-D2: validate a human dialogue event through Grammar + Semantic validators.

        The human actor is the player identity (never an Agent); the bound agent supplies the
        location/witness anchor. No inference is called and nothing is written here.
        """
        del private  # scope is applied by the write action, not the validator
        ctx, routes = await self._player_context(agent_id, tick_id)
        player_key = player_key_for(player_id)
        target = target_agent_id if isinstance(target_agent_id, str) else ""
        target = target.strip()
        plain = target[2:] if target.startswith("a:") else target
        normalized = f"a:{plain}" if plain else target
        # A human may address any existing Agent even when it is outside the bound agent's
        # retrieval slice; validate existence through the graph read and add it to the
        # validation snapshot only (witness/location still follow the bound agent).
        if plain and not any(node.key == plain and node.label == "Agent" for node in ctx.nodes):
            repository = getattr(self.retriever, "repository", None)
            agent_reader = getattr(repository, "agent_core", None)
            if callable(agent_reader):
                try:
                    core = await agent_reader(plain)
                except Exception:
                    core = None
                props = core.get("agent") if isinstance(core, Mapping) else None
                if isinstance(props, Mapping):
                    extra = GraphNode(key=plain, label="Agent", props=dict(props))
                    ctx = ctx.model_copy(update={"nodes": (*ctx.nodes, extra)})
        payload = {
            "schema_version": "1.0",
            "decision_id": str(decision_id),
            "session_id": self.session_id,
            "tick_id": tick_id,
            "agent_id": player_key,
            "context_id": str(context_id),
            "action": {
                "type": "SPEAK_TO",
                "target_agent_id": normalized,
                "dialogue": message,
                "rationale": "player message",
            },
            "dialogue": message,
            "rationale": "player message",
        }
        text = json.dumps(payload, ensure_ascii=False)
        grammar = self.grammar.validate(text, context_id=context_id, agent_id=player_key, attempt=1)
        if not grammar.ok or grammar.decision is None:
            report = grammar.report
            return PlayerValidation(
                decision=None,
                ctx=ctx,
                routes=routes,
                code=report.code.value if report is not None else ErrorCode.E_SCHEMA_TYPE.value,
                detail=report.message if report is not None else None,
            )
        semantic = self.semantic.validate(
            grammar.decision,
            ctx,
            agent_id=agent_id,
            actor_id=player_key,
            routes=routes,
            intent_rules=self.intent_rules,
            attempt=1,
            expected_graph_version=ctx.graph_version,
        )
        if not semantic.ok or semantic.decision is None:
            report = semantic.report
            return PlayerValidation(
                decision=None,
                ctx=ctx,
                routes=routes,
                code=report.code.value if report is not None else ErrorCode.E_SCHEMA_TYPE.value,
                detail=report.message if report is not None else None,
            )
        action = semantic.decision.action
        dialogue = str(getattr(action, "dialogue", "") or "")[:400]
        return PlayerValidation(
            decision=semantic.decision, ctx=ctx, routes=routes, dialogue=dialogue
        )

    def _record_rejection(
        self,
        attempt: int,
        code: str,
        detail: str,
        payload: str | None,
        *,
        payload_source: str = "raw",
        conflict: TurnRejected | None = None,
    ) -> None:
        """Record one failed attempt with a hash always and an excerpt only when opted in."""
        self._rejections.append(
            RejectedAttempt(
                attempt=attempt,
                error_code=code,
                error_detail=detail[:400],
                payload_source=payload_source,
                # D62-D2: carry the structured conflict tuple alongside the detail string.
                guard=conflict.guard if conflict is not None else None,
                node=conflict.node if conflict is not None else None,
                expected=conflict.expected if conflict is not None else None,
                actual=conflict.actual if conflict is not None else None,
                holder=conflict.holder if conflict is not None else None,
                **summarise_payload(payload, excerpt_chars=self.rejection_excerpt_chars),
            )
        )

    def rejected_attempts(self) -> tuple[RejectedAttempt, ...]:
        return tuple(self._rejections)

    def _repeated_dialogue(self, payload: dict[str, Any], agent_id: str, tick: int) -> str | None:
        """A repeat of the agent's own utterance within the window is a loop, not a decision.

        D20-T4 introduced the gate; D50 (D21-a) recalibrated it to an 18-tick window
        (``_REPEAT_WINDOW_TICKS``) and a 0.65 similarity threshold
        (``DIALOGUE_SIMILARITY_THRESHOLD``). Comparison is on the normalised form (casefold,
        punctuation stripped, whitespace collapsed) so ``"Barris, dość"`` and ``"barris dość!"``
        are the same phrase, and a near-duplicate at or above the threshold counts too. The
        accepted (non-repeated) utterance becomes the reference for the next window; a blocked
        one leaves the reference untouched.
        """
        action = payload.get("action")
        if not isinstance(action, dict) or action.get("type") != "SPEAK_TO":
            return None
        dialogue = str(action.get("dialogue") or "").strip()
        normalised = normalise_dialogue(dialogue)
        previous = self._last_said.get(agent_id)
        if previous is not None:
            last_tick, last_dialogue = previous
            if (
                normalised
                and tick - last_tick <= _REPEAT_WINDOW_TICKS
                and _is_repeat(normalise_dialogue(last_dialogue), normalised)
            ):
                return dialogue[:80]
        self._last_said[agent_id] = (tick, dialogue)
        return None

    @staticmethod
    def _coerce_action_shape(
        payload: dict[str, Any],
        *,
        inferred: dict[str, int] | None = None,
        unwrapped: dict[str, int] | None = None,
    ) -> dict[str, Any]:
        """Map provider-specific key names onto the decision contract (no invented intent).

        Measured with deepseek-flash: the model sometimes emits
        ``{"agent":"a:kael","type":"SPEAK","action":"INTERACT","target":"a:barris",…}`` instead of
        ``{"action":{"type":"SPEAK_TO",…}}``. Renaming is mechanical; missing *values* are still
        rejected by the validators.

        D41-T3 unwraps a single-key action wrapper (``{"SPEAK_TO": {...}}``). D41-T2 infers a
        missing action ``type`` only when exactly one action shape is determined by the present
        fields; ambiguous or empty-of-known-shapes payloads are left for ``E_UNKNOWN_ACTION``.
        """
        action = payload.get("action")
        # D41-T3: bounded wrapper unwrap — exactly one known action key holding an object.
        if isinstance(action, dict) and not action.get("type") and len(action) == 1:
            key, value = next(iter(action.items()))
            if isinstance(key, str) and key in _ACTION_FIELDS and isinstance(value, dict):
                lifted = dict(value)
                lifted["type"] = key
                if unwrapped is not None:
                    unwrapped[key] = unwrapped.get(key, 0) + 1
                payload = dict(payload)
                payload["action"] = lifted
                action = lifted
        if isinstance(action, dict) and action.get("type"):
            return payload
        # D41-T2: unambiguous action-type inference when the action dict has no `type`.
        if isinstance(action, dict):
            inferred_type = _infer_action_type(action)
            if inferred_type is not None:
                coerced_action = dict(action)
                coerced_action["type"] = inferred_type
                if inferred is not None:
                    inferred[inferred_type] = inferred.get(inferred_type, 0) + 1
                payload = dict(payload)
                payload["action"] = coerced_action
                return payload
        raw_type = payload.get("type") if isinstance(payload.get("type"), str) else None
        # ``type`` may be a wrapper ("action"); fall back to the value carried in ``action``.
        probe = _ALIASES.get(str(raw_type).upper()) if raw_type else None
        if probe is None and isinstance(action, str):
            raw_type, probe = action, _ALIASES.get(action.upper())
        if raw_type is None or probe is None:
            return payload

        kind = probe

        target = payload.get("target") or payload.get("target_id")
        coerced: dict[str, Any] = {
            "type": kind,
            "rationale": payload.get("rationale") or payload.get("reason") or "decyzja",
        }
        if kind == "MOVE_TO":
            coerced["target_location_id"] = (
                target or payload.get("location") or payload.get("location_id")
            )
        elif kind == "SPEAK_TO":
            coerced["target_agent_id"] = target or payload.get("target_agent_id")
            # D62-D5: keep one canonical alias path here (dialogue/intent); the action-level
            # ``utterance`` alias is handled by _DIALOGUE_ALIAS_KEYS in normalise_action_envelope.
            coerced["dialogue"] = payload.get("dialogue") or payload.get("intent") or ""
        elif kind == "INTERACT_WITH":
            coerced["target_object_id"] = (
                target or payload.get("object") or payload.get("object_id")
            )
            # D48-E11: never invent a verb. A missing/empty verb stays missing so the grammar
            # validator rejects it as E_SCHEMA_MISSING_FIELD instead of silently performing USE.
            raw_verb = payload.get("verb")
            if raw_verb is not None and not (isinstance(raw_verb, str) and not raw_verb.strip()):
                coerced["verb"] = str(raw_verb).strip().upper()
        elif kind in {"BEGIN_TASK", "COMPLETE_TASK"}:
            coerced["task_id"] = target or payload.get("task_id")
            if kind == "COMPLETE_TASK":
                coerced["outcome"] = str(payload.get("outcome") or "SUCCESS").upper()
        elif kind == "PAY_GOLD":
            coerced["target_agent_id"] = target or payload.get("target_agent_id")
            coerced["amount"] = payload.get("amount")
        elif kind == "IMPROVISE":
            # D51 I1: never invent a ``what`` value; a missing/blank one is rejected downstream.
            coerced["what"] = payload.get("what")
        elif kind == "INTENT":
            # D52 A2: the structured intent block is carried verbatim; the resolver validates it.
            coerced["intent"] = payload.get("intent")
        else:
            coerced["duration_ticks"] = int(payload.get("duration_ticks") or 1)
        payload = dict(payload)
        payload["action"] = {k: v for k, v in coerced.items() if v not in (None, "")}
        return payload

    @staticmethod
    def _fill_task_ref(payload: dict[str, Any], ctx: GraphContext) -> dict[str, Any]:
        """`task_ref` is context metadata (title/status), not a decision: derive it if omitted.

        The model is told only to reference a task id; requiring it to echo the title and status was
        the single largest validation failure with a remote provider (measured).
        """
        action = payload.get("action")
        if not isinstance(action, dict) or payload.get("task_ref"):
            return payload
        if action.get("type") not in {"BEGIN_TASK", "COMPLETE_TASK"}:
            return payload
        task_key = str(action.get("task_id") or "")
        node = next((n for n in ctx.nodes if n.key == task_key), None)
        if node is None:
            return payload
        payload["task_ref"] = {
            "task_id": task_key,
            "title": str(node.props.get("title") or "zadanie"),
            "status": str(node.props.get("status") or "open"),
        }
        return payload

    async def _structured_hint(self) -> str:
        """When the provider cannot enforce a schema, put the contract in the prompt (X1-T3).

        Without this, a ``json_object``-only provider invents its own shape (measured: the model
        returned ``{"agent":…,"type":"action","action":"INTERACT",…}``) and every turn degrades.
        """
        if self._schema_hint is not None:
            return self._schema_hint
        self._schema_hint = ""
        probe = getattr(self.inference, "probe", None)
        if probe is None:
            return ""
        try:
            caps = await probe()
        except Exception:
            return ""
        if not getattr(caps, "supports_json_schema", False):
            # A compact example + the closed set of action shapes beats a 2 kB JSON schema for small
            # models: without it they invent their own keys (measured with deepseek-flash).
            self._schema_hint = (
                "\n\nOdpowiedz JEDNYM obiektem JSON, bez dodatkowych pól. Kontrakt:\n"
                '{"schema_version":"1.0","decision_id":"<uuid>","session_id":"<id>","tick_id":0,'
                '"agent_id":"<twoj klucz>","context_id":"<id>","action":<AKCJA>,"rationale":"<powod>"}\n'
                "Dozwolone AKCJE (dokładnie jeden kształt, bez innych pól):\n"
                'WAIT: {"type":"WAIT","duration_ticks":1}\n'
                'MOVE_TO: {"type":"MOVE_TO","target_location_id":"l:..."}\n'
                'SPEAK_TO: {"type":"SPEAK_TO","target_agent_id":"a:...","dialogue":"...",'
                '"tone":"neutral|warm|cold|hostile|pleading"}\n'
                'INTERACT_WITH: {"type":"INTERACT_WITH","target_object_id":"i:...",'
                '"verb":"TAKE|GIVE|USE|DROP"}\n'
                'BEGIN_TASK: {"type":"BEGIN_TASK","task_id":"t_..."}\n'
                'COMPLETE_TASK: {"type":"COMPLETE_TASK","task_id":"t_...",'
                '"outcome":"SUCCESS|PARTIAL|FAILED"}\n'
                'PAY_GOLD: {"type":"PAY_GOLD","target_agent_id":"a:...","amount":1}\n'
                'IMPROVISE: {"type":"IMPROVISE","what":"..."}\n'
                'INTENT: {"type":"INTENT","intent":{"verb":"...","object":"i:...",'
                '"target":"a:...","quantity":1}}\n'
                '"memory_proposals" (opcjonalne, max 4; predicate tylko "KNOWS_ABOUT"): '
                '[{"kind":"BELIEF|OBSERVATION","predicate":"KNOWS_ABOUT","target_id":"f_...",'
                '"statement":"...","confidence":0.0,"evidence_event_id":"f_...|e_..."}] '
                "— evidence_event_id to klucz grafu (f_.../e_...), a nie UUID.\n"
                "Zasady: używaj wyłącznie identyfikatorów z kontekstu; w polu dialogue używaj nazw "
                "z nawiasów, a w polach identyfikatorów (np. target_agent_id) podawaj identyfikator "
                "(a:...), nigdy nazwę wyświetlaną; nie dodawaj pól spoza kontraktu "
                "(np. tone przy WAIT); BEGIN_TASK tylko dla zadań ze statusem open. "
                "MOVE_TO trwa tyle ticków, ile wynosi czas przejścia, i nie można go przerwać "
                "ani zmienić celu w trakcie podróży. "
                "IMPROVISE zapisuje wyłącznie zdarzenie w świecie i niczego nie zmienia. "
                "DOSTĘPNE wymienia akcje dostępne teraz; akcje typowane są pierwsze, a INTENT "
                "używaj tylko z czasownikiem z tabeli synonimów świata; jedna akcja na turę."
            )
        return self._schema_hint

    async def run(
        self,
        agent_id: str,
        tick_id: int,
        *,
        prefetched: str | None = None,
        observations: Sequence[ObservationEvent] = (),
    ) -> TurnResult:
        prepared = await self.prepare(agent_id, tick_id, observations=observations)
        return await self.run_prepared(prepared, prefetched=prefetched)

    async def run_recorded(
        self,
        agent_id: str,
        tick_id: int,
        *,
        decision: AgentDecision,
        observations: Sequence[ObservationEvent] = (),
    ) -> TurnResult:
        """Replay seam (D52 A5): commit a recorded decision without inference or resolution."""
        prepared = await self.prepare(agent_id, tick_id, observations=observations)
        return await self.run_prepared(prepared, recorded_decision=decision)

    async def _commit_recorded(
        self,
        prepared: PreparedTurn,
        decision: AgentDecision,
        *,
        strict_graph_version: bool = True,
    ) -> TurnResult:
        """Commit a recorded decision through the normal write path only (no resolver/validators)."""
        self._rejections = []
        agent_id = prepared.agent_id
        ctx = prepared.ctx
        try:
            committed = await self.gatekeeper.commit_turn(
                ctx,
                decision,
                strict_graph_version=strict_graph_version,
                routes=prepared.routes,
            )
        except TurnRejected as exc:
            detail = _conflict_detail(exc)
            self._record_rejection(
                1,
                exc.code.value,
                detail,
                None,
                payload_source="gatekeeper",
                conflict=exc,
            )
            return TurnResult(
                report=AgentTurnReport(
                    agent_id=agent_id,
                    decision_id=decision.decision_id,
                    cognitive_state=CognitiveState.ACTIVE,
                    attempts=1,
                    degraded=True,
                    fallback_reason=exc.code.value,
                    errors=(f"{exc.code.value}:{detail}",),
                    context_tokens=prepared.context_tokens,
                    action_type=decision.action.type,
                    attempted_action_type=decision.action.type,
                    raw_intent=None,
                    resolved_action=None,
                    rejected_attempts=self.rejected_attempts(),
                    context_truncated=prepared.truncated,
                    events_kept=prepared.events_kept,
                    events_dropped=prepared.events_dropped,
                    inference_attempts=0,
                    last_error=None,
                    prompt_hash=prepared.prompt_hash,
                )
            )

        dropped_entries: tuple[tuple[int, str], ...] = tuple(
            getattr(committed, "dropped_proposals", ())
        )
        reason_counts: dict[str, int] = {}
        for _index, reason_code in dropped_entries:
            reason_counts[reason_code] = reason_counts.get(reason_code, 0) + 1
        dropped_proposal_reasons = dict(sorted(reason_counts.items()))

        command = None
        if not committed.outcome.replayed:
            if isinstance(decision.action, MoveTo):
                register = getattr(self.executor, "register_move_route", None)
                if callable(register):
                    destination = (
                        decision.action.target_location_id[2:]
                        if decision.action.target_location_id[:2] == "l:"
                        else decision.action.target_location_id
                    )
                    origin = _location_of(ctx, decision.agent_id)
                    route = (
                        find_route(prepared.routes, origin, destination)
                        if origin is not None
                        else None
                    )
                    if route is not None:
                        register(
                            decision.decision_id,
                            travel_ticks=route.travel_ticks,
                            path=route.path,
                        )
            command = self.executor.to_command(
                decision,
                commit_tx_id=committed.outcome.turn_id,
                graph_version=committed.outcome.graph_version_after,
            )

        return TurnResult(
            report=AgentTurnReport(
                agent_id=agent_id,
                decision_id=decision.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=1,
                degraded=False,
                errors=(),
                context_tokens=prepared.context_tokens,
                action_type=decision.action.type,
                attempted_action_type=decision.action.type,
                raw_intent=None,
                resolved_action=None,
                rejected_attempts=self.rejected_attempts(),
                context_truncated=prepared.truncated,
                events_kept=prepared.events_kept,
                events_dropped=prepared.events_dropped,
                inference_attempts=0,
                last_error=None,
                prompt_hash=prepared.prompt_hash,
                dropped_proposals=len(dropped_entries),
                dropped_proposal_reasons=dropped_proposal_reasons,
            ),
            decision=decision,
            graph_version_after=committed.outcome.graph_version_after,
            command=command,
        )

    async def run_prepared(
        self,
        prepared: PreparedTurn,
        *,
        prefetched: str | None = None,
        strict_graph_version: bool = True,
        recorded_decision: AgentDecision | None = None,
        _conflict_retry: int = 0,
        _prior_rejections: tuple[RejectedAttempt, ...] = (),
        _prior_errors: tuple[str, ...] = (),
    ) -> TurnResult:
        if recorded_decision is not None:
            return await self._commit_recorded(
                prepared,
                recorded_decision,
                strict_graph_version=strict_graph_version,
            )
        agent_id = prepared.agent_id
        tick_id = prepared.tick_id
        ctx = prepared.ctx
        context_id = prepared.context_id
        built_tokens = prepared.context_tokens
        prompt_hash = prepared.prompt_hash
        context_truncated = prepared.truncated
        events_kept = prepared.events_kept
        events_dropped = prepared.events_dropped
        built_text = prepared.messages[-1]["content"]
        messages: list[Mapping[str, str]] = list(prepared.messages)

        attempts = 0
        conflict_retry = _conflict_retry
        last_ttft_ms: int | None = None
        last_mode: str | None = None
        last_inference_attempts = 0
        last_finish_reason: str | None = None
        last_transport_cause: str | None = None
        # D51 I3: the action type the model attempted before normalisation/degradation
        # (diagnostics only; digest-excluded) so failed IMPROVISE attempts are countable.
        last_attempted_action_type: str | None = None
        # D52 A5: raw intent + resolved action from the accepted/current attempt only.
        raw_intent_diag: dict[str, Any] | None = None
        resolved_action_diag: dict[str, Any] | None = None
        decision_budget = MAX_DECISION_TOKENS
        self._rejections = list(_prior_rejections)
        last_error: str | None = None
        last_errors: list[str] = list(_prior_errors)
        decision: AgentDecision | None = None
        # D70 R-a: snapshot the repeat-dialogue reference so a regenerated turn is not blocked by
        # the uncommitted first-pass proposal it is replacing.
        prior_last_said = self._last_said.get(agent_id)
        # D16-T1/T3: envelope-normalisation telemetry, accumulated across attempts for the turn.
        dropped_keys = 0
        dropped_histogram: dict[str, int] = {}
        # D20-T1: values the normaliser relocated (action -> decision and decision -> action).
        hoisted_keys = 0
        hoisted_histogram: dict[str, int] = {}
        # D20-T4: repeat-dialogue blocks counted for this turn.
        repetitions_blocked = 0
        # D41: shape-repair telemetry accumulated across attempts (diagnostics, not replay state).
        aliased_histogram: dict[str, int] = {}
        inferred_histogram: dict[str, int] = {}
        unwrapped_histogram: dict[str, int] = {}
        tone_unknown = 0
        # D20-T2: the double-budget empty-response retry is allowed once per turn.
        empty_retry_used = False
        max_attempts = self.max_attempts

        for attempt in range(1, max_attempts + 1):
            attempt_number = attempt
            attempts = attempt
            raw_intent_diag = None
            resolved_action_diag = None
            try:
                if attempt == 1 and prefetched is not None:
                    from ..inference import InferenceOutcome

                    outcome = InferenceOutcome(content=prefetched, attempts=1)
                else:
                    outcome = await self.inference.generate(
                        messages,
                        json_schema=AgentDecision.model_json_schema(mode="validation"),
                        max_tokens=decision_budget,
                        seed=derive_seed(self.session_seed, tick_id, agent_id),
                    )
            except (InferenceClientError, CapabilityError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                reason = transport_cause_text(exc)
                last_transport_cause = reason
                # D20-T2: an empty provider response is retried once at twice the decision budget in
                # the same turn. Reasoning models can spend the whole budget before emitting a
                # token; the first failure is a budget symptom, not a transport verdict.
                if _is_empty_response(exc) and not empty_retry_used and attempt < max_attempts:
                    empty_retry_used = True
                    decision_budget = min(decision_budget * 2, MAX_DECISION_TOKENS * 3)
                    last_errors.append(
                        f"{ErrorCode.E_EMPTY_RESPONSE}: empty response, retrying at "
                        f"{decision_budget} tokens"
                    )
                    continue
                if _is_empty_response(exc):
                    # Still empty after the larger-budget retry: name it instead of reporting a
                    # generic InferenceClientError, and degrade once (D20-T2).
                    code = ErrorCode.E_EMPTY_RESPONSE.value
                    detail = f"empty response (retried at {decision_budget} tokens)"
                    self._record_rejection(attempt_number, code, detail, None)
                    return TurnResult(
                        report=AgentTurnReport(
                            agent_id=agent_id,
                            cognitive_state=CognitiveState.ACTIVE,
                            attempts=attempts,
                            ttft_ms=last_ttft_ms,
                            structured_mode=last_mode,
                            inference_attempts=last_inference_attempts,
                            last_error=last_error,
                            degraded=True,
                            fallback_reason=code,
                            errors=(*last_errors, f"{code}: empty provider response"),
                            context_tokens=built_tokens,
                            action_type="WAIT",
                            attempted_action_type=last_attempted_action_type,
                            raw_intent=raw_intent_diag,
                            resolved_action=resolved_action_diag,
                            rejected_attempts=self.rejected_attempts(),
                            conflict_retry=conflict_retry,
                            dropped_keys=dropped_keys,
                            dropped_key_histogram=dict(sorted(dropped_histogram.items())),
                            hoisted_keys=hoisted_keys,
                            hoisted_key_histogram=dict(sorted(hoisted_histogram.items())),
                            repetitions_blocked=repetitions_blocked,
                            aliased_key_histogram=dict(sorted(aliased_histogram.items())),
                            inferred_type_histogram=dict(sorted(inferred_histogram.items())),
                            unwrapped_action_wrapper=dict(sorted(unwrapped_histogram.items())),
                            tone_unknown=tone_unknown,
                            dropped_proposals=0,
                            dropped_proposal_reasons={},
                            transport_cause=reason,
                        )
                    )
                # The cause class (timeout vs 429 vs 5xx) is diagnostics, not the metric key: the
                # metric split still keys on ``type(exc).__name__`` (D16-T2.1).
                self._record_rejection(attempt_number, type(exc).__name__, reason, None)
                # A provider outage degrades this turn; it must never abort the tick.
                return TurnResult(
                    report=AgentTurnReport(
                        agent_id=agent_id,
                        cognitive_state=CognitiveState.ACTIVE,
                        attempts=attempts,
                        ttft_ms=last_ttft_ms,
                        structured_mode=last_mode,
                        inference_attempts=last_inference_attempts,
                        last_error=last_error,
                        degraded=True,
                        fallback_reason=type(exc).__name__,
                        errors=(*last_errors, f"{type(exc).__name__}: {exc}"),
                        context_tokens=built_tokens,
                        action_type="WAIT",
                        attempted_action_type=last_attempted_action_type,
                        raw_intent=raw_intent_diag,
                        resolved_action=resolved_action_diag,
                        rejected_attempts=self.rejected_attempts(),
                        conflict_retry=conflict_retry,
                        dropped_keys=dropped_keys,
                        dropped_key_histogram=dict(sorted(dropped_histogram.items())),
                        hoisted_keys=hoisted_keys,
                        hoisted_key_histogram=dict(sorted(hoisted_histogram.items())),
                        repetitions_blocked=repetitions_blocked,
                        aliased_key_histogram=dict(sorted(aliased_histogram.items())),
                        inferred_type_histogram=dict(sorted(inferred_histogram.items())),
                        unwrapped_action_wrapper=dict(sorted(unwrapped_histogram.items())),
                        tone_unknown=tone_unknown,
                        dropped_proposals=0,
                        dropped_proposal_reasons={},
                        transport_cause=reason,
                    )
                )
            already_recorded = False
            last_ttft_ms = getattr(outcome, "ttft_ms", None)
            last_mode = getattr(outcome, "mode", None)
            last_inference_attempts = int(getattr(outcome, "attempts", 1) or 1)
            finish_reason = getattr(outcome, "finish_reason", None)
            last_finish_reason = finish_reason
            if finish_reason == "length":
                # The response was cut by the token budget: retry with a larger budget rather than
                # counting it as a schema error (X2-T2d). One record per provider attempt: on the
                # last attempt this is the only rejection for this response.
                self._record_rejection(
                    attempt_number,
                    "E_TRUNCATED",
                    "provider stopped at max_tokens",
                    getattr(outcome, "content", None),
                )
                already_recorded = True
                if attempt < max_attempts:
                    decision_budget = min(
                        MAX_DECISION_TOKENS * (attempt + 1), MAX_DECISION_TOKENS * 3
                    )
                    continue
                last_errors.append("E_TRUNCATED: provider stopped at max_tokens")
                break
            try:
                raw = json.loads(outcome.content)
            except json.JSONDecodeError as exc:
                raw = {}
                # D20-T2: finish_reason/completion_tokens make a cut payload attributable.
                self._record_rejection(
                    attempt_number,
                    "E_JSON_PARSE",
                    _parse_failure_detail(exc, outcome),
                    getattr(outcome, "content", None),
                )
                already_recorded = True  # one rejection per provider attempt (X2-T2d)
            inferred_now: dict[str, int] = {}
            unwrapped_now: dict[str, int] = {}
            raw = self._coerce_action_shape(
                raw if isinstance(raw, dict) else {},
                inferred=inferred_now,
                unwrapped=unwrapped_now,
            )
            for name, count in inferred_now.items():
                inferred_histogram[name] = inferred_histogram.get(name, 0) + count
            for name, count in unwrapped_now.items():
                unwrapped_histogram[name] = unwrapped_histogram.get(name, 0) + count
            payload = normalise_decision_payload(
                raw,
                session_id=self.session_id,
                tick_id=tick_id,
                agent_id=agent_id,
                context_id=context_id,
            )
            # D16-T1/D20-T1/D41: envelope drift is normalised *before* validation, so a valid
            # decision with extra siblings, aliases, or its rationale only inside the action, is
            # accepted on attempt 1 instead of costing a repair attempt. Both hoist directions are
            # recorded. Aliases are renamed before `task_ref` is derived, so an aliased `task_id`
            # still fills the context metadata.
            hoisted_now: dict[str, int] = {}
            aliased_now: dict[str, int] = {}
            counters_now: dict[str, int] = {}
            payload, dropped = normalise_action_envelope(
                payload,
                hoisted=hoisted_now,
                aliased=aliased_now,
                counters=counters_now,
            )
            payload = self._fill_task_ref(payload, ctx)
            dropped_keys += sum(dropped.values())
            for name, count in dropped.items():
                dropped_histogram[name] = dropped_histogram.get(name, 0) + count
            hoisted_keys += sum(hoisted_now.values())
            for name, count in hoisted_now.items():
                hoisted_histogram[name] = hoisted_histogram.get(name, 0) + count
            for name, count in aliased_now.items():
                aliased_histogram[name] = aliased_histogram.get(name, 0) + count
            tone_unknown += counters_now.get("tone_unknown", 0)
            text = json.dumps(payload, ensure_ascii=False)
            action = payload.get("action")
            action_type = action.get("type") if isinstance(action, dict) else None
            if isinstance(action_type, str) and action_type in KNOWN_ACTION_TYPES:
                last_attempted_action_type = action_type

            result = self.grammar.validate(
                text, context_id=context_id, agent_id=agent_id, attempt=attempt_number
            )
            if result.ok and result.decision is not None:
                if isinstance(result.decision.action, IntentAction):
                    raw = result.decision.action.intent.model_dump(mode="json", exclude_none=True)
                    raw_intent_diag = dict(raw)
                    resolved_action_diag = None
                    rules = (
                        self.intent_rules
                        if self.intent_rules is not None
                        else default_intent_rules()
                    )
                    resolved_decision, resolution, failure = resolve_intent_decision(
                        result.decision,
                        ctx,
                        rules=rules,
                        agent_id=agent_id,
                        attempt=attempt_number,
                    )
                    if failure is not None:
                        result = failure
                    else:
                        assert resolved_decision is not None and resolution is not None
                        result = ValidationResult.pass_(resolved_decision)
                        resolved_action_diag = {
                            "type": resolution.action_type,
                            "rule_id": resolution.rule_id,
                            "params": resolution.bound_params,
                        }
                if result.ok and result.decision is not None:
                    semantic = self.semantic.validate(
                        result.decision,
                        ctx,
                        agent_id=agent_id,
                        attempt=attempt_number,
                        routes=prepared.routes,
                        intent_rules=self.intent_rules,
                        expected_graph_version=(
                            prepared.expected_graph_version
                            if prepared.expected_graph_version is not None
                            else ctx.graph_version
                        ),
                    )
                    if semantic.ok:
                        # D20-T4: the repeat-dialogue policy is a pre-commit gate. A degenerate
                        # line must not reach the event log or memory, but it is a repairable
                        # refusal, not a degradation: the model gets the normal repair budget.
                        repeated = self._repeated_dialogue(payload, agent_id, tick_id)
                        if repeated is None:
                            decision = result.decision
                            last_attempted_action_type = decision.action.type
                            break
                        repetitions_blocked += 1
                        self._record_rejection(
                            attempt_number,
                            ErrorCode.E_REPEATED_DIALOGUE.value,
                            f"repeated dialogue within {_REPEAT_WINDOW_TICKS} ticks: {repeated}",
                            text,
                            payload_source="normalised",
                        )
                        last_errors.append(
                            f"{ErrorCode.E_REPEATED_DIALOGUE.value}: {_REPEAT_REPAIR_HINT}"
                        )
                        if attempt < max_attempts:
                            messages = [
                                *messages[:1],
                                {
                                    "role": "user",
                                    "content": (
                                        f"{built_text}\n\nREPAIR ATTEMPT "
                                        f"{attempt + 1}/{max_attempts} — "
                                        f"code: {ErrorCode.E_REPEATED_DIALOGUE.value} "
                                        f"pointer: /action/dialogue hint: {_REPEAT_REPAIR_HINT}"
                                    ),
                                },
                            ]
                        continue
                    result = semantic

            report = result.report
            if report is not None and not already_recorded:
                # ``text`` is the server-normalised payload (identity is rewritten), not the raw
                # provider content; label it so the trace can tell the two apart (X2-T5.4).
                # The JSON pointer names the offending field (e.g. ``rationale``) so the captured
                # ``error_detail`` is actionable without reading the payload (X2-T5.5).
                detail = report.message
                if report.json_pointer:
                    detail = f"{detail} [{report.json_pointer}]"
                self._record_rejection(
                    attempt_number, report.code.value, detail, text, payload_source="normalised"
                )
            last_errors.append(f"{report.code.value}:{report.message}" if report else "unknown")
            if report is not None and not report.retryable:
                break
            if report is not None:
                # D55: keep the default 3-arg call for the non-interactive profile so existing
                # prompt-manifest hashes and monkeypatched 3-arg callers stay byte-identical.
                instruction = (
                    _repair_instruction(attempt, report, action_type)
                    if max_attempts == MAX_ATTEMPTS
                    else _repair_instruction(attempt, report, action_type, max_attempts)
                )
                messages = [
                    *messages[:1],
                    {
                        "role": "user",
                        "content": f"{built_text}\n\n{instruction}",
                    },
                ]

        prompt_facts = {
            "rejected_attempts": self.rejected_attempts(),
            "prompt_hash": prompt_hash,
            "context_truncated": context_truncated,
            "events_kept": events_kept,
            "events_dropped": events_dropped,
            "inference_attempts": last_inference_attempts,
            "last_error": last_error,
        }
        if decision is None:
            return TurnResult(
                report=AgentTurnReport(
                    agent_id=agent_id,
                    cognitive_state=CognitiveState.ACTIVE,
                    attempts=attempts,
                    degraded=True,
                    fallback_reason=last_errors[-1] if last_errors else "invalid_output",
                    errors=tuple(last_errors),
                    context_tokens=built_tokens,
                    ttft_ms=last_ttft_ms,
                    structured_mode=last_mode,
                    action_type="WAIT",
                    attempted_action_type=last_attempted_action_type,
                    raw_intent=raw_intent_diag,
                    resolved_action=resolved_action_diag,
                    conflict_retry=conflict_retry,
                    dropped_keys=dropped_keys,
                    dropped_key_histogram=dict(sorted(dropped_histogram.items())),
                    hoisted_keys=hoisted_keys,
                    hoisted_key_histogram=dict(sorted(hoisted_histogram.items())),
                    repetitions_blocked=repetitions_blocked,
                    aliased_key_histogram=dict(sorted(aliased_histogram.items())),
                    inferred_type_histogram=dict(sorted(inferred_histogram.items())),
                    unwrapped_action_wrapper=dict(sorted(unwrapped_histogram.items())),
                    tone_unknown=tone_unknown,
                    dropped_proposals=0,
                    dropped_proposal_reasons={},
                    finish_reason=last_finish_reason,
                    **prompt_facts,
                )
            )

        try:
            committed = await self.gatekeeper.commit_turn(
                ctx,
                decision,
                strict_graph_version=strict_graph_version,
                routes=prepared.routes,
            )
        except TurnRejected as exc:
            detail = _conflict_detail(exc)
            self._record_rejection(
                attempts,
                exc.code.value,
                detail,
                None,
                payload_source="gatekeeper",
                conflict=exc,
            )
            # D70 R-a: one in-turn regeneration on a REGENERATE-class refusal (stale snapshot).
            # No commit happened (the tx rolled back), so the deterministic turn key is still
            # unused; the retry re-reads a fresh snapshot and is capped at one per turn. A
            # REJECT-policy refusal (e.g. E_TASK_REQUIREMENT_UNMET) is never retried.
            if exc.policy is ConflictPolicy.REGENERATE and conflict_retry == 0:
                if prior_last_said is None:
                    self._last_said.pop(agent_id, None)
                else:
                    self._last_said[agent_id] = prior_last_said
                fresh = await self.prepare(agent_id, tick_id, observations=prepared.observations)
                note = _conflict_repair_note(detail)
                retry_messages = (
                    fresh.messages[0],
                    {"role": "user", "content": f"{fresh.messages[-1]['content']}\n\n{note}"},
                )
                return await self.run_prepared(
                    replace(fresh, messages=retry_messages),
                    strict_graph_version=strict_graph_version,
                    _conflict_retry=1,
                    _prior_rejections=self.rejected_attempts(),
                    _prior_errors=tuple(last_errors),
                )
            last_errors.append(f"{exc.code.value}:{detail}")
            return TurnResult(
                report=AgentTurnReport(
                    agent_id=agent_id,
                    decision_id=decision.decision_id,
                    cognitive_state=CognitiveState.ACTIVE,
                    attempts=attempts,
                    degraded=True,
                    fallback_reason=exc.code.value,
                    errors=tuple(last_errors) or (exc.code.value,),
                    context_tokens=built_tokens,
                    inference_attempts=last_inference_attempts,
                    last_error=last_error,
                    action_type=decision.action.type,
                    attempted_action_type=decision.action.type,
                    raw_intent=raw_intent_diag,
                    resolved_action=resolved_action_diag,
                    rejected_attempts=self.rejected_attempts(),
                    conflict_retry=conflict_retry,
                    events_kept=events_kept,
                    events_dropped=events_dropped,
                    dropped_keys=dropped_keys,
                    dropped_key_histogram=dict(sorted(dropped_histogram.items())),
                    hoisted_keys=hoisted_keys,
                    hoisted_key_histogram=dict(sorted(hoisted_histogram.items())),
                    repetitions_blocked=repetitions_blocked,
                    aliased_key_histogram=dict(sorted(aliased_histogram.items())),
                    inferred_type_histogram=dict(sorted(inferred_histogram.items())),
                    unwrapped_action_wrapper=dict(sorted(unwrapped_histogram.items())),
                    tone_unknown=tone_unknown,
                    dropped_proposals=0,
                    dropped_proposal_reasons={},
                    transport_cause=last_transport_cause,
                    finish_reason=last_finish_reason,
                )
            )

        dropped_entries: tuple[tuple[int, str], ...] = tuple(
            getattr(committed, "dropped_proposals", ())
        )
        dropped_proposals_count = len(dropped_entries)
        reason_counts: dict[str, int] = {}
        for _index, reason_code in dropped_entries:
            reason_counts[reason_code] = reason_counts.get(reason_code, 0) + 1
        dropped_proposal_reasons = dict(sorted(reason_counts.items()))

        command = None
        if committed.outcome.replayed:
            command = None  # a replayed turn is not dispatched twice
        else:
            if isinstance(decision.action, MoveTo):
                register = getattr(self.executor, "register_move_route", None)
                if callable(register):
                    destination = (
                        decision.action.target_location_id[2:]
                        if decision.action.target_location_id[:2] == "l:"
                        else decision.action.target_location_id
                    )
                    origin = _location_of(ctx, decision.agent_id)
                    route = (
                        find_route(prepared.routes, origin, destination)
                        if origin is not None
                        else None
                    )
                    if route is not None:
                        register(
                            decision.decision_id,
                            travel_ticks=route.travel_ticks,
                            path=route.path,
                        )
            command = self.executor.to_command(
                decision,
                commit_tx_id=committed.outcome.turn_id,
                graph_version=committed.outcome.graph_version_after,
            )

        return TurnResult(
            report=AgentTurnReport(
                agent_id=agent_id,
                decision_id=decision.decision_id,
                cognitive_state=CognitiveState.ACTIVE,
                attempts=attempts,
                degraded=False,
                errors=tuple(last_errors),
                context_tokens=built_tokens,
                ttft_ms=last_ttft_ms,
                structured_mode=last_mode,
                action_type=decision.action.type,
                attempted_action_type=decision.action.type,
                raw_intent=raw_intent_diag,
                resolved_action=resolved_action_diag,
                conflict_retry=conflict_retry,
                dropped_keys=dropped_keys,
                dropped_key_histogram=dict(sorted(dropped_histogram.items())),
                hoisted_keys=hoisted_keys,
                hoisted_key_histogram=dict(sorted(hoisted_histogram.items())),
                repetitions_blocked=repetitions_blocked,
                aliased_key_histogram=dict(sorted(aliased_histogram.items())),
                inferred_type_histogram=dict(sorted(inferred_histogram.items())),
                unwrapped_action_wrapper=dict(sorted(unwrapped_histogram.items())),
                tone_unknown=tone_unknown,
                dropped_proposals=dropped_proposals_count,
                dropped_proposal_reasons=dropped_proposal_reasons,
                finish_reason=last_finish_reason,
                **prompt_facts,
            ),
            decision=decision,
            graph_version_after=committed.outcome.graph_version_after,
            command=command,
        )
