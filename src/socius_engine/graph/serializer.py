"""Line-oriented LLM renderer (A §1.7).

Fewer tokens than pretty JSON, no escaping, a deterministic grammar. Sections are fixed —
``SIM`` header, then ``TRUTH`` / ``BELIEF`` / ``UNCERTAIN`` (each internally ordered
agents, locations, facts, items, tasks, events) and a shared ``EDGE`` block. Omission is silent:
a dropped secret node leaves no count, no placeholder, no hint.
"""

from __future__ import annotations

from typing import Any

from ..domain.prompts_pl import MA_DLUG
from .snapshot import GraphContext, GraphEdge, GraphNode

__all__ = ["LABEL_RANK", "TYPE_RANK", "GraphSerializer", "estimate_tokens"]

LABEL_RANK: dict[str, int] = {
    "Agent": 0,
    "Location": 1,
    "Fact": 2,
    "Item": 3,
    "Task": 4,
    "Event": 5,
}

TYPE_RANK: dict[str, int] = {
    "LOCATED_IN": 0,
    "KNOWS": 1,
    "PARTNER": 1,
    MA_DLUG: 2,
    "REQUIRES": 3,
    "ASSIGNED_TO": 4,
    "KNOWS_ABOUT": 5,
    "PERCEIVED": 6,
    "OCCURRED_AT": 7,
    "OWNS": 8,
    "SUPERSEDES": 9,
    "PRODUCED": 10,
    "PARTICIPATED_IN": 11,
    "UPDATES": 12,
    "DERIVED_FROM": 13,
    "DEPENDS_ON": 14,
}

_TRUTH_CLASSES = ("objective",)


def estimate_tokens(text: str) -> float:
    """~3.6 chars/token, calibrated in CI against the actual GGUF tokenizer (A §1.7)."""
    return len(text) / 3.6


def _clean(value: Any) -> str:
    if value is None:
        return ""
    s = str(value)
    return "".join(ch for ch in s if ch not in "|\n\r" and ord(ch) >= 32)


def _fmt(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.2f}"
    return _clean(value)


def _handle(key: str, known_labels: dict[str, str]) -> str:
    label = known_labels.get(key)
    if label == "Agent":
        return f"a:{key}"
    if label == "Location":
        return f"l:{key}"
    return key  # facts/tasks/events/items carry their own prefix (f_/t_/e_/i_)


class GraphSerializer:
    """Renders a :class:`GraphContext` into the fixed line grammar."""

    def render(self, ctx: GraphContext) -> str:
        known_labels = {n.key: n.label for n in ctx.nodes}
        belief_meta: dict[str, dict[str, Any]] = {}
        for e in ctx.edges:
            if e.type in {"KNOWS_ABOUT", "PERCEIVED"} and e.source == ctx.root_key:
                belief_meta[e.target] = {
                    "via": e.type,
                    "learn": e.props.get("learned_tick", e.props.get("tick")),
                    "conf": e.props.get("confidence"),
                }

        truths: list[GraphNode] = []
        beliefs: list[GraphNode] = []
        uncertain: list[GraphNode] = []
        for n in ctx.nodes:
            section = self._classify(n, belief_meta)
            if section == "BELIEF":
                beliefs.append(n)
            elif section == "UNCERTAIN":
                uncertain.append(n)
            else:
                truths.append(n)

        lines: list[str] = []
        lines.append(
            f"SIM t={ctx.tick} n={len(ctx.nodes)} e={len(ctx.edges)} "
            f"trunc={1 if ctx.truncated else 0} vis=1"
        )
        for section, nodes in (("TRUTH", truths), ("BELIEF", beliefs), ("UNCERTAIN", uncertain)):
            if not nodes:
                continue
            lines.append(section)
            for n in sorted(nodes, key=lambda n: (LABEL_RANK.get(n.label, 99), n.key)):
                lines.append(self._node_line(n, section, known_labels, belief_meta))

        edges = sorted(ctx.edges, key=lambda e: (TYPE_RANK.get(e.type, 99), e.source, e.target))
        if edges:
            lines.append("EDGE")
            for i, e in enumerate(edges, start=1):
                lines.append(self._edge_line(i, e, known_labels))

        return "\n".join(lines)

    @staticmethod
    def _classify(node: GraphNode, belief_meta: dict[str, dict[str, Any]]) -> str:
        conflict = bool(node.props.get("conflict"))
        if node.label == "Fact":
            truth = node.props.get("truth", "objective")
            conf = float(node.props.get("confidence", 1.0))
            if truth in _TRUTH_CLASSES and conf >= 0.7 and not conflict:
                return "TRUTH"
            if conf < 0.7 or conflict:
                return "UNCERTAIN"
            return "BELIEF"
        return "UNCERTAIN" if conflict else "TRUTH"

    def _node_line(
        self,
        node: GraphNode,
        section: str,
        known_labels: dict[str, str],
        belief_meta: dict[str, dict[str, Any]],
    ) -> str:
        p = node.props
        handle = _handle(node.key, known_labels)
        parts: list[str] = []

        if node.label == "Agent":
            parts = [f"AGENT {handle}", _fmt(p.get("name")), _fmt(p.get("role"))]
            for k in ("mood", "energy", "gold", "v"):
                if p.get(k) is not None:
                    parts.append(f"{k}={_fmt(p[k])}")
        elif node.label == "Location":
            parts = [f"LOC {handle}", _fmt(p.get("name")), _fmt(p.get("kind"))]
            if p.get("vis") is not None:
                parts.append(f"vis={_fmt(p.get('vis'))}")
        elif node.label == "Fact":
            parts = [f"FACT {node.key}"]
            parts.append(f"s={_handle(str(p['subject_key']), known_labels)}")
            parts.append(f"p={_fmt(p.get('predicate'))}")
            obj_key = p.get("object_key")
            obj_lit = p.get("object_literal")
            if obj_key is not None:
                parts.append(f"o={_handle(str(obj_key), known_labels)}")
            elif obj_lit is not None:
                parts.append(f"o={_clean(obj_lit)}")
            if p.get("amount") is not None:
                parts.append(f"amt={_fmt(p.get('amount'))}")
            for k in ("conf", "t", "st", "vis", "org"):
                if p.get(k) is not None:
                    parts.append(f"{k}={_fmt(p.get(k))}")
        elif node.label == "Item":
            parts = [f"ITEM {node.key}", _fmt(p.get("name")), _fmt(p.get("kind"))]
            if p.get("vis") is not None:
                parts.append(f"vis={_fmt(p.get('vis'))}")
        elif node.label == "Task":
            parts = [f"TASK {node.key}", _fmt(p.get("title")), _fmt(p.get("status"))]
            for k in ("pri", "prog", "due", "by", "vis"):
                if p.get(k) is not None:
                    parts.append(f"{k}={_fmt(p.get(k))}")
        elif node.label == "Event":
            parts = [
                f"EVENT {node.key}",
                _fmt(p.get("kind")),
                _fmt(p.get("tick")),
                _clean(p.get("summary")),
            ]
            for k in ("actor", "loc", "vis"):
                if p.get(k) is not None:
                    parts.append(f"{k}={_fmt(p.get(k))}")
        else:
            parts = [f"{node.label.upper()} {node.key}"]

        if section == "BELIEF" and node.key in belief_meta:
            meta = belief_meta[node.key]
            if meta.get("via") is not None:
                parts.append(f"via={_fmt(meta['via'])}")
            if meta.get("learn") is not None:
                parts.append(f"learn={_fmt(meta['learn'])}")
            if meta.get("conf") is not None:
                parts.append(f"conf={_fmt(meta['conf'])}")

        return "|".join(p for p in parts if p != "")

    def _edge_line(self, index: int, edge: GraphEdge, known_labels: dict[str, str]) -> str:
        parts = [
            f"e{index}",
            _handle(edge.source, known_labels),
            edge.type,
            _handle(edge.target, known_labels),
        ]
        p = edge.props
        for k in (
            "trust",
            "aff",
            "last",
            "amt",
            "fact",
            "qty",
            "since",
            "learn",
            "via",
            "chan",
            "vis",
        ):
            if p.get(k) is not None:
                parts.append(f"{k}={_fmt(p.get(k))}")
        return "|".join(parts)
