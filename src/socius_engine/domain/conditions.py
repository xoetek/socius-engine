"""Declarative task conditions (D51 I5).

Closed condition DSL with four predicates — ``at(agent, loc)``, ``item_at(item, loc)``,
``item_owned(item, agent)`` and ``debt_amount(fact, 0)``. Pure domain logic: zero I/O, no graph
imports. The snapshot evaluator mirrors the static read guards (T22..T25) over a GraphContext-like
view of nodes/edges.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

__all__ = [
    "TaskCondition",
    "condition_from_props",
    "evaluate_condition",
    "format_condition",
]

_REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "at": ("agent", "location"),
    "item_at": ("item", "location"),
    "item_owned": ("item", "agent"),
    "debt_amount": ("fact", "amount"),
}

_TEXT_FIELDS: tuple[str, ...] = ("agent", "item", "location", "fact")


class TaskCondition(BaseModel):
    """A closed, declarative task requirement validated at fixture load."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["at", "item_at", "item_owned", "debt_amount"]
    agent: str | None = None
    item: str | None = None
    location: str | None = None
    fact: str | None = None
    amount: int | None = Field(None, ge=0)

    @field_validator(*_TEXT_FIELDS, mode="before")
    @classmethod
    def _text_type(cls, value: object) -> object:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("condition parameter must be a string or null")
        return value

    @field_validator("amount", mode="before")
    @classmethod
    def _amount_type(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("condition amount must be a non-negative integer")
        return value

    @model_validator(mode="after")
    def _shape(self) -> TaskCondition:
        from .ontology import validate_key

        required = _REQUIRED_FIELDS[self.kind]
        values = {
            "agent": self.agent,
            "item": self.item,
            "location": self.location,
            "fact": self.fact,
            "amount": self.amount,
        }
        for name in required:
            if values[name] is None:
                raise ValueError(f"condition {self.kind!r} requires {name!r}")
        for name, value in values.items():
            if name not in required and value is not None:
                raise ValueError(f"condition {self.kind!r} does not accept {name!r}")
        for name in required:
            if name in _TEXT_FIELDS:
                text = values[name]
                assert isinstance(text, str)
                validate_key(text)
        return self


def format_condition(cond: TaskCondition, *, agent_label: str | None = None) -> str:
    """Render a condition in the compact DSL notation used in task lines.

    D93-D4.3: the prompt renderer passes the observer-scoped ``agent_label`` for the agent slot;
    callers that omit it keep the raw key (validation messages, pure-domain tests).
    """
    agent = agent_label if agent_label is not None else cond.agent
    if cond.kind == "at":
        return f"at({agent}, {cond.location})"
    if cond.kind == "item_at":
        return f"item_at({cond.item}, {cond.location})"
    if cond.kind == "item_owned":
        return f"item_owned({cond.item}, {agent})"
    return f"debt_amount({cond.fact}, {cond.amount})"


def condition_from_props(props: Mapping[str, Any]) -> TaskCondition | None:
    """Read a Task node's condition props; compile legacy ``deliver_item`` to ``item_at``.

    Malformed stored conditions return ``None`` so rendering/validation never crashes on a bad
    snapshot.
    """
    kind = props.get("condition_kind")
    if kind is None:
        deliver_item = props.get("deliver_item")
        location_key = props.get("location_key")
        if isinstance(deliver_item, str) and isinstance(location_key, str):
            try:
                return TaskCondition(kind="item_at", item=deliver_item, location=location_key)
            except ValueError:
                return None
        return None
    try:
        return TaskCondition(
            kind=kind,
            agent=props.get("condition_agent"),
            item=props.get("condition_item"),
            location=props.get("condition_location"),
            fact=props.get("condition_fact"),
            amount=props.get("condition_amount"),
        )
    except ValueError:
        return None


def _active(props: Mapping[str, Any], tick: int) -> bool:
    valid_from = props.get("valid_from_tick")
    valid_to = props.get("valid_to_tick")
    try:
        if valid_from is not None and int(valid_from) > tick:
            return False
        if valid_to is None:
            return True
        return int(valid_to) > tick
    except (TypeError, ValueError):
        return False


def _has_active_edge(
    edges: Sequence[Any], edge_type: str, source: str, target: str, tick: int
) -> bool:
    for edge in edges:
        if getattr(edge, "type", None) != edge_type:
            continue
        if str(getattr(edge, "source", "")) != source:
            continue
        if str(getattr(edge, "target", "")) != target:
            continue
        props = getattr(edge, "props", None) or {}
        if _active(props, tick):
            return True
    return False


def _node_index(nodes: Sequence[Any]) -> dict[str, Any]:
    index: dict[str, Any] = {}
    for node in nodes:
        key = getattr(node, "key", None)
        if isinstance(key, str):
            index.setdefault(key, node)
    return index


def evaluate_condition(
    cond: TaskCondition,
    *,
    nodes: Sequence[Any],
    edges: Sequence[Any],
    tick: int,
) -> bool | None:
    """Evaluate a condition over a snapshot; ``None`` when a relevant node is absent."""
    index = _node_index(nodes)
    if cond.kind == "at":
        assert cond.agent is not None and cond.location is not None
        if cond.agent not in index or cond.location not in index:
            return None
        return _has_active_edge(edges, "LOCATED_IN", cond.agent, cond.location, tick)
    if cond.kind == "item_at":
        assert cond.item is not None and cond.location is not None
        if cond.item not in index or cond.location not in index:
            return None
        return _has_active_edge(edges, "LOCATED_IN", cond.item, cond.location, tick)
    if cond.kind == "item_owned":
        assert cond.item is not None and cond.agent is not None
        if cond.item not in index or cond.agent not in index:
            return None
        return _has_active_edge(edges, "OWNS", cond.agent, cond.item, tick)
    if cond.kind == "debt_amount":
        assert cond.fact is not None and cond.amount is not None
        node = index.get(cond.fact)
        if node is None:
            return None
        props = getattr(node, "props", None) or {}
        try:
            actual = int(props.get("amount") or 0)
        except (TypeError, ValueError):
            return None
        return actual == cond.amount
    return None
