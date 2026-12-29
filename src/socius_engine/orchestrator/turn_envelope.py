"""Decision-envelope normalisation for System 1 turns.

Pure, deterministic rewriting of provider spellings onto the closed AgentDecision contract:
identity fill-in, alias rename, key dropping/hoisting, no guessed intent. No I/O and no state.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from difflib import SequenceMatcher
from typing import Any
from uuid import UUID

from ..domain import (
    AcceptPartnership,
    AgentDecision,
    BeginTask,
    CompleteTask,
    DeclinePartnership,
    Improvise,
    IntentAction,
    InteractWith,
    MoveTo,
    PayGold,
    ProposePartnership,
    SpeakTo,
    WaitAction,
)
from ..simulation import deterministic_uuid
from .turn_constants import DIALOGUE_SIMILARITY_THRESHOLD, REPEAT_WINDOW_TICKS

__all__ = [
    "REPEAT_WINDOW_TICKS",
    "action_field_names",
    "coerce_action_shape",
    "normalise_action_envelope",
    "normalise_decision_payload",
    "normalise_dialogue",
    "repair_residual_shapes",
]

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
    "PROPOSE_PARTNERSHIP": frozenset(ProposePartnership.model_fields),
    "ACCEPT_PARTNERSHIP": frozenset(AcceptPartnership.model_fields),
    "DECLINE_PARTNERSHIP": frozenset(DeclinePartnership.model_fields),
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
    "PROPOSE_PARTNERSHIP": "target_agent_id",
    "ACCEPT_PARTNERSHIP": "target_agent_id",
    "DECLINE_PARTNERSHIP": "target_agent_id",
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
    "PROPOSE_PARTNERSHIP": "PROPOSE_PARTNERSHIP",
    "PROPOSE": "PROPOSE_PARTNERSHIP",
    "ACCEPT_PARTNERSHIP": "ACCEPT_PARTNERSHIP",
    "ACCEPT": "ACCEPT_PARTNERSHIP",
    "DECLINE_PARTNERSHIP": "DECLINE_PARTNERSHIP",
    "DECLINE": "DECLINE_PARTNERSHIP",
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
       ``SPEAK_TO``. D95-D2: the same hoist keeps the words of an action-level ``dialogue`` on a
       **non-``SPEAK_TO``** action (no action model gains a ``dialogue`` field); when the decision
       already carries a non-empty ``dialogue``, the action-level copy is dropped and counted;
    3. **decision → action** (D16-T1): if ``action.rationale`` is absent/empty and the decision
       level carries a non-empty ``rationale``, move that value in (same for ``action.dialogue`` on
       ``SPEAK_TO``). D95-D2.1: a differing non-empty decision-level ``dialogue`` on ``SPEAK_TO``
       is normalised to the canonical ``action.dialogue`` (``action`` wins, counted in
       ``counters["dialogue_overridden"]``).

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
                elif key == "dialogue" and raw_type != "SPEAK_TO":
                    # D95-D2: no action model gains a dialogue field; the words ride the
                    # decision-level optional dialogue (hoisted when free, else dropped).
                    if not _non_empty_text(cleaned.get("dialogue")) and _non_empty_text(value):
                        cleaned["dialogue"] = value
                        if hoisted is not None:
                            hoisted["dialogue"] = hoisted.get("dialogue", 0) + 1
                    else:
                        name = "action.dialogue"
                        histogram[name] = histogram.get(name, 0) + 1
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
            # D95-D2.1: SPEAK_TO keeps its required action.dialogue as canonical speech; a
            # differing non-empty decision-level dialogue is normalised to the action value.
            if (
                kept.get("type") == "SPEAK_TO"
                and _non_empty_text(kept.get("dialogue"))
                and cleaned.get("dialogue") != kept.get("dialogue")
            ):
                if _non_empty_text(cleaned.get("dialogue")) and counters is not None:
                    counters["dialogue_overridden"] = counters.get("dialogue_overridden", 0) + 1
                cleaned["dialogue"] = kept["dialogue"]
            cleaned["action"] = kept
    return cleaned, dict(sorted(histogram.items()))


def repair_residual_shapes(
    payload: dict[str, Any], *, repairs: dict[str, int] | None = None
) -> dict[str, Any]:
    """D95-D3.1: deterministic repair table for the residual schema shapes (pure, value-safe).

    Two shapes remain genuinely malformed after the D2 schema relaxation and are repaired here
    instead of burning the retry budget and degrading to ``WAIT``:

    R3 ``empty_speak_to``: a ``SPEAK_TO`` whose present ``action.dialogue`` is blank (after the
    D20 hoists found nothing non-blank at either level) has no words to speak; it is repaired to
    ``WAIT`` (``duration_ticks=1``, the same deterministic fallback the degraded turn would have
    produced) and the target is dropped. A *missing* ``action.dialogue`` stays
    ``E_SCHEMA_MISSING_FIELD`` (the repair prompt names the missing field).
    R5 ``blank_dialogue_dropped``: a blank/whitespace decision-level ``dialogue`` on a
    non-``SPEAK_TO`` action carries no speech and is dropped (the action itself is untouched).

    The SPEAK_TO-only field drop (``tone``/``private``/``introduces_as`` on a non-``SPEAK_TO``
    action) is applied by :func:`normalise_action_envelope` and recorded in the dropped-key
    histogram (R1). Every repair is counted in ``repairs`` when an accumulator is supplied.
    """
    action = payload.get("action")
    out = payload
    if isinstance(action, dict) and action.get("type") == "SPEAK_TO":
        raw_dialogue = action.get("dialogue")
        if isinstance(raw_dialogue, str) and "dialogue" in action and not raw_dialogue.strip():
            rationale = action.get("rationale") or payload.get("rationale") or "decyzja"
            out = dict(out)
            out["action"] = {"type": "WAIT", "duration_ticks": 1, "rationale": rationale}
            out.pop("dialogue", None)
            if repairs is not None:
                repairs["empty_speak_to"] = repairs.get("empty_speak_to", 0) + 1
            return out
    if isinstance(action, dict) and action.get("type") != "SPEAK_TO":
        raw_dialogue = out.get("dialogue")
        if isinstance(raw_dialogue, str) and not raw_dialogue.strip():
            out = dict(out)
            out.pop("dialogue", None)
            if repairs is not None:
                repairs["blank_dialogue_dropped"] = repairs.get("blank_dialogue_dropped", 0) + 1
    return out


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


def coerce_action_shape(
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
        coerced["target_object_id"] = target or payload.get("object") or payload.get("object_id")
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
    elif kind in {"PROPOSE_PARTNERSHIP", "ACCEPT_PARTNERSHIP", "DECLINE_PARTNERSHIP"}:
        # D99: never invent a target; a missing one stays absent for the schema validator.
        coerced["target_agent_id"] = target or payload.get("target_agent_id")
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
