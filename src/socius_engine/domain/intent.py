"""Deterministic intent resolution (D52 A2-A4).

An ``INTENT`` action is a structured request (verb + optional object/target/quantity) that the
per-world synonym table resolves deterministically onto an existing typed action. Resolution is
pure: zero file I/O, no fuzzy matching, no stemming, and no silent ignoring of provided slots.
The resolved typed action then goes through the normal validator/gatekeeper/writer path.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from .actions import (
    ActionBase,
    AgentAction,
    BeginTask,
    CompleteTask,
    Improvise,
    Intent,
    InteractWith,
    MoveTo,
    PayGold,
    SpeakTo,
    WaitAction,
)

__all__ = [
    "INTENT_SLOT_TOKENS",
    "IntentRule",
    "IntentUnsupported",
    "ResolvedIntent",
    "resolve_intent",
]

IntentActionType = Literal[
    "MOVE_TO",
    "SPEAK_TO",
    "INTERACT_WITH",
    "BEGIN_TASK",
    "COMPLETE_TASK",
    "WAIT",
    "PAY_GOLD",
    "IMPROVISE",
]

INTENT_SLOT_TOKENS: frozenset[str] = frozenset({"$object", "$target", "$quantity"})

_TARGET_ACTION_MODELS: dict[str, type[ActionBase]] = {
    "MOVE_TO": MoveTo,
    "SPEAK_TO": SpeakTo,
    "INTERACT_WITH": InteractWith,
    "BEGIN_TASK": BeginTask,
    "COMPLETE_TASK": CompleteTask,
    "WAIT": WaitAction,
    "PAY_GOLD": PayGold,
    "IMPROVISE": Improvise,
}

_SLOT_PLACEHOLDERS: dict[str, Any] = {
    "$object": "i_placeholder",
    "$target": "a_placeholder",
    "$quantity": 1,
}

_PREFIX_LABELS: dict[str, str] = {
    "a": "agent",
    "l": "location",
    "i": "item",
    "t": "task",
}

_RESERVED_FIELDS: frozenset[str] = frozenset({"type", "rationale"})


class IntentRule(BaseModel):
    """One fixture-declared mapping from a normalized verb onto a typed action."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    verb: str = Field(min_length=1, max_length=40)
    action: IntentActionType
    bind: dict[str, str] = Field(default_factory=dict)
    fixed: dict[str, str | int] = Field(default_factory=dict)
    require: tuple[str, ...] = ()

    @field_validator("verb")
    @classmethod
    def _verb_normalize(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("intent rule verb must not be blank")
        return normalized

    @model_validator(mode="after")
    def _validate_binding(self) -> IntentRule:
        model = _TARGET_ACTION_MODELS.get(self.action)
        if model is None:
            raise ValueError(f"unknown target action {self.action!r}")
        model_fields = set(model.model_fields)

        for name in self.bind:
            if name in _RESERVED_FIELDS or name not in model_fields:
                raise ValueError(f"bind field {name!r} is not a bindable field of {self.action}")
        for name in self.fixed:
            if name in _RESERVED_FIELDS or name not in model_fields:
                raise ValueError(f"fixed field {name!r} is not a settable field of {self.action}")
        overlap = sorted(set(self.bind) & set(self.fixed))
        if overlap:
            raise ValueError(f"bind and fixed fields overlap: {overlap!r}")

        for field_name, slot in self.bind.items():
            if slot not in INTENT_SLOT_TOKENS:
                raise ValueError(f"bind field {field_name!r} uses unknown slot {slot!r}")
        for slot in self.require:
            if slot not in INTENT_SLOT_TOKENS:
                raise ValueError(f"require uses unknown slot {slot!r}")

        payload: dict[str, Any] = {
            "type": self.action,
            "rationale": "intent rule validation placeholder",
        }
        payload.update(self.fixed)
        for field_name, slot in self.bind.items():
            payload[field_name] = _SLOT_PLACEHOLDERS[slot]
        try:
            model.model_validate(payload)
        except ValidationError as exc:
            raise ValueError(
                f"rule for {self.verb!r} cannot construct {self.action}: {exc}"
            ) from exc
        return self


class IntentUnsupported(ValueError):
    """Repairable refusal: the intent cannot be deterministically resolved."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class ResolvedIntent:
    action: AgentAction
    action_type: str
    rule_id: str
    bound_params: dict[str, Any]
    raw_intent: dict[str, Any]


def _visible_map(visible_nodes: Sequence[Any]) -> dict[str, str | None]:
    visible: dict[str, str | None] = {}
    for node in visible_nodes:
        key = getattr(node, "key", None)
        if not isinstance(key, str) or not key:
            continue
        label = getattr(node, "label", None)
        visible[key] = label if isinstance(label, str) else None
    return visible


def _resolve_reference(slot: str, raw: str, visible: dict[str, str | None]) -> str:
    trimmed = raw.strip()
    if not trimmed:
        raise IntentUnsupported(f"unknown reference for {slot}: blank reference")
    key = trimmed
    expected_label: str | None = None
    if len(trimmed) > 2 and trimmed[1] == ":" and trimmed[0] in _PREFIX_LABELS:
        expected_label = _PREFIX_LABELS[trimmed[0]]
        key = trimmed[2:]
    if key not in visible:
        raise IntentUnsupported(f"unknown reference for {slot}: {trimmed!r}")
    if expected_label is not None:
        label = visible[key]
        if label is None or label.strip().lower() != expected_label:
            raise IntentUnsupported(f"unknown reference for {slot}: {trimmed!r} label mismatch")
    return trimmed


def resolve_intent(
    intent: Intent,
    *,
    rationale: str,
    rules: Sequence[IntentRule],
    visible_nodes: Sequence[Any] = (),
) -> ResolvedIntent:
    """Resolve ``intent`` onto exactly one typed action using the per-world synonym table."""
    normalized_verb = intent.verb.strip().lower()
    matches = [rule for rule in rules if rule.verb == normalized_verb]
    if not matches:
        raise IntentUnsupported(f"unmapped verb {normalized_verb!r}")
    if len(matches) > 1:
        raise IntentUnsupported(f"duplicate rules for verb {normalized_verb!r}: {len(matches)}")
    rule = matches[0]

    visible = _visible_map(visible_nodes)
    slot_values: dict[str, Any] = {}
    if intent.object is not None:
        slot_values["object"] = _resolve_reference("object", intent.object, visible)
    if intent.target is not None:
        slot_values["target"] = _resolve_reference("target", intent.target, visible)
    if intent.quantity is not None:
        quantity = intent.quantity
        if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= 1000:
            raise IntentUnsupported(f"invalid quantity {quantity!r}")
        slot_values["quantity"] = quantity

    required: set[str] = set()
    for slot in rule.bind.values():
        if slot not in INTENT_SLOT_TOKENS:
            raise IntentUnsupported(f"rule uses unknown slot {slot!r}")
        required.add(slot[1:])
    for slot in rule.require:
        if slot not in INTENT_SLOT_TOKENS:
            raise IntentUnsupported(f"rule uses unknown slot {slot!r}")
        required.add(slot[1:])

    missing = sorted(required - set(slot_values))
    if missing:
        tokens = ", ".join(f"${name}" for name in missing)
        raise IntentUnsupported(f"missing required slot(s): {tokens}")
    extra = sorted(set(slot_values) - required)
    if extra:
        tokens = ", ".join(f"${name}" for name in extra)
        raise IntentUnsupported(f"rule does not bind slot(s): {tokens}")

    payload: dict[str, Any] = {"type": rule.action, "rationale": rationale}
    for field_name, slot in rule.bind.items():
        payload[field_name] = slot_values[slot[1:]]
    payload.update(rule.fixed)

    model = _TARGET_ACTION_MODELS.get(rule.action)
    if model is None:
        raise IntentUnsupported(f"unknown target action {rule.action!r}")
    try:
        action = cast(AgentAction, model.model_validate(payload))
    except ValidationError as exc:
        raise IntentUnsupported(f"cannot bind fields for {normalized_verb!r}: {exc}") from exc

    return ResolvedIntent(
        action=action,
        action_type=rule.action,
        rule_id=rule.verb,
        bound_params=action.model_dump(mode="json", exclude={"type", "rationale"}),
        raw_intent=intent.model_dump(mode="json", exclude_none=True),
    )
