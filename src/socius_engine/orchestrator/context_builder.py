"""Deterministic context assembly under a hard token budget (M5-T2, WN_04).

Renders the retrieved ego subgraph into fixed sections with provenance, in a deterministic order,
and truncates by a fixed priority (agent core + tasks first, then hop-1, facts, events, hop-2).
Two runs over the same snapshot produce byte-identical text.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..domain import (
    condition_from_props,
    evaluate_condition,
    format_condition,
    normalise_question_tokens,
    question_marker,
)
from ..domain.day_clock import (
    DAYS_PER_YEAR,
    NIGHT_END_HOUR,
    NIGHT_START_HOUR,
    TICKS_PER_DAY,
    age_days,
    day_for,
    hour_of_day,
    is_night,
    life_stage_for,
    phase_for,
    validate_days_per_year,
    validate_night_window,
    validate_ticks_per_day,
)
from ..domain.ontology import RouteEdge, is_player_key, route_edges_from_graph_edges
from ..domain.prompts_pl import (
    AFFORDANCE_LEGEND,
    CONTEXT_SECTION_ORDER,
    DAY_HEADER_TEMPLATE,
    LEGEND_PRAWDA,
    LEGEND_PRZEKONANIA,
    LOCATION_LINE_TEMPLATE,
    LOCATION_MISSING_LINE,
    PLACEHOLDER_UNKNOWN_AGENT,
    QUESTION_LINE_TEMPLATE,
    S2_CONTEXT_EVIDENCE_RULE,
    S2_CONTEXT_HEADER,
    S2_CONTEXT_KEY_GROUPS,
    S2_CONTEXT_KEYS_GROUP_TEMPLATE,
    S2_CONTEXT_KEYS_HEADER_TEMPLATE,
    S2_CONTEXT_KEYS_OMITTED_TEMPLATE,
    S2_CONTEXT_KINDS_RULE,
    S2_CONTEXT_REFLECTION_RULE,
    S2_CONTEXT_RELATIONSHIP_TEMPLATE,
    S2_CONTEXT_SCOPE_TEMPLATE,
    S2_CONTEXT_TASK_TEMPLATE,
    SECTION_DOSTEPNE,
    TASK_CONDITION_LABEL_MET,
    TASK_CONDITION_LABEL_UNKNOWN,
    TASK_CONDITION_LABEL_UNMET,
    TASK_CONDITION_TEMPLATE,
    TASK_RULE_LINE,
    WORLD_EVENT_LINE_TEMPLATE,
)
from ..domain.trust import (
    COURTSHIP_WINDOW_TICKS,
    PARTNER_MIN_AFFINITY,
    PARTNER_MIN_TRUST,
    open_courtship_proposal,
)
from ..graph.budget import bfs_hops
from ..graph.serializer import estimate_tokens
from ..graph.snapshot import GraphContext, GraphEdge, GraphNode
from .validators import courtship_refusal

__all__ = [
    "AFFORDANCE_LEGEND",
    "BuiltContext",
    "COURTSHIP_WINDOW_TICKS",
    "ContextBuilder",
    "PARTNER_MIN_AFFINITY",
    "PARTNER_MIN_TRUST",
    "QUESTION_MAX_ITEMS",
    "QUESTION_MAX_TEXT_CHARS",
    "QUESTION_WINDOW_TICKS",
    "S1_BUDGET",
    "S2_BUDGET",
    "S2_CONTRACT_KEY_CAP",
    "SECTION_ORDER",
]

S1_BUDGET = 1200
S2_BUDGET = 3200

# D76-D1: cap on evidence-eligible node keys listed in the S2 contract block (deterministic
# truncation with a "+N wiecej" note; the keys stay visible on their own lines).
S2_CONTRACT_KEY_CAP = 80

# D74-D2: unanswered directed questions surface in their own PYTANIA section. The window bounds
# how stale a question may be and still count as open (ticks); the cap bounds the block to the
# newest few; the text cap keeps one summary from crowding the budget. Disclosed, deterministic.
QUESTION_WINDOW_TICKS = 20
QUESTION_MAX_ITEMS = 3
QUESTION_MAX_TEXT_CHARS = 200
# D99-D3: COURTSHIP_WINDOW_TICKS (pending proposal window, ticks) and the pinned partnership
# thresholds live beside the D74 question window; the DOSTĘPNE marker uses the same gate.

SECTION_ORDER = CONTEXT_SECTION_ORDER

_LABEL_RANK = {"Agent": 0, "Location": 1, "Item": 2, "Fact": 3, "Task": 4, "Event": 5}

# D93 follow-up: distinguishes an agent key absent from the observer's name map (renders the
# neutral placeholder) from a known self agent with no true name (keeps the bare key).
_MISSING_AGENT_NAME = object()

# D76-D1: label groups in the order the S2 contract block lists evidence-eligible keys.
_S2_KEY_GROUPS: tuple[tuple[str, str], ...] = S2_CONTEXT_KEY_GROUPS


def _int_or(value: Any, default: int) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _edge_valid_at(edge: GraphEdge, tick: int) -> bool:
    """Tick-valid LOCATED_IN edge: ``valid_from_tick <= tick`` and still open at ``tick``."""
    if _int_or(edge.props.get("valid_from_tick"), 0) > tick:
        return False
    valid_to = edge.props.get("valid_to_tick")
    return valid_to is None or _int_or(valid_to, 0) > tick


def _format_relation_value(value: Any) -> str:
    """Deterministic, trimmed numeric rendering for relationship props (D38-T5)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    number = float(value)
    if number == 0:
        number = 0.0  # map -0.0 to 0
    return f"{number:.6f}".rstrip("0").rstrip(".")


@dataclass(frozen=True)
class _Admission:
    """Why a node is in the authorised set (D36-T1/T2)."""

    kind: str  # self | public | owner | group | belief | location
    belief_type: str | None = None
    learned_tick: int | None = None


@dataclass(frozen=True)
class BuiltContext:
    text: str
    tokens: int
    truncated: bool
    sections: dict[str, tuple[str, ...]] = field(default_factory=dict)
    prompt_hash: str = ""
    events_kept: int = 0
    events_dropped: int = 0

    def with_hash(self) -> BuiltContext:
        digest = hashlib.sha256(self.text.encode("utf-8")).hexdigest()
        return BuiltContext(
            self.text,
            self.tokens,
            self.truncated,
            self.sections,
            digest,
            self.events_kept,
            self.events_dropped,
        )


class ContextBuilder:
    """Render an ego subgraph into the S1/S2 prompt body."""

    def __init__(
        self,
        *,
        budget_tokens: int | None = None,
        ticks_per_day: int = TICKS_PER_DAY,
        days_per_year: int = DAYS_PER_YEAR,
        night_start_hour: int = NIGHT_START_HOUR,
        night_end_hour: int = NIGHT_END_HOUR,
    ) -> None:
        self._explicit_budget = budget_tokens
        self._ticks_per_day = validate_ticks_per_day(ticks_per_day)
        self._days_per_year = validate_days_per_year(days_per_year)
        (
            self._night_start_hour,
            self._night_end_hour,
        ) = validate_night_window(night_start_hour, night_end_hour)
        self._tick: int | None = None

    @property
    def ticks_per_day(self) -> int:
        """Configured day-clock length used for the day/phase header (D57)."""
        return self._ticks_per_day

    @property
    def days_per_year(self) -> int:
        """Configured calendar year length used for age rendering (D97)."""
        return self._days_per_year

    @property
    def night_start_hour(self) -> int:
        """Configured night window start hour (D97)."""
        return self._night_start_hour

    @property
    def night_end_hour(self) -> int:
        """Configured night window end hour (D97)."""
        return self._night_end_hour

    def budget_for(self, mode: str) -> int:
        if self._explicit_budget is not None:
            return self._explicit_budget
        return S2_BUDGET if mode.upper() == "S2" else S1_BUDGET

    def build(
        self,
        ctx: GraphContext,
        *,
        agent_key: str,
        tasks: Sequence[dict[str, Any]] = (),
        events: Sequence[dict[str, Any]] = (),
        mode: str = "S1",
        routes: Sequence[RouteEdge] | None = None,
        agent_directory: Mapping[str, str] | None = None,
    ) -> BuiltContext:
        s2_mode = mode.upper() == "S2"
        budget = self.budget_for(mode)
        self._tick = ctx.tick
        admitted = self._admission_map(ctx, agent_key)
        nodes = [n for n in ctx.nodes if n.key in admitted]
        authorised_keys = set(admitted)
        # Fail closed on edges too: only edges whose two endpoints are authorised are rendered,
        # used for hop depth, or used for the location line.
        edges = [
            e for e in ctx.edges if e.source in authorised_keys and e.target in authorised_keys
        ]
        node_labels = {node.key: node.label for node in nodes}
        # D93-D4.3: observer-scoped display names: own true name for self, the observer's CALLS
        # claim for others, or the neutral placeholder (keys stay resolvable).
        agent_names: dict[str, Any] = self._observer_name_map(
            agent_key, nodes, edges, ctx.tick, agent_directory
        )
        redact = self._redactor(nodes, agent_names, agent_key, agent_directory)
        # D80/D93: authorised key->display-name map for Location/Item nodes (Agent refs go through
        # the observer-scoped map so a true agent name never enters the prompt).
        display_names: dict[str, str] = {}
        for node in nodes:
            if node.label not in {"Location", "Item"}:
                continue
            name = node.props.get("name")
            if isinstance(name, str) and name.strip():
                display_names[node.key] = name.strip()
        hop = bfs_hops(agent_key, list(edges), max_depth=3)
        agent = next((n for n in nodes if n.key == agent_key), None)
        sections: dict[str, list[str]] = {name: [] for name in SECTION_ORDER}

        # --- priority buckets (reservation order, A §1.7) ------------------------
        # D44-T1: the day/phase header is a mandatory core line (never budget-truncated) and
        # always renders right after the SIM header, even when the root agent is absent.
        core: list[str] = [
            DAY_HEADER_TEMPLATE
            % {
                "day": day_for(ctx.tick, ticks_per_day=self._ticks_per_day),
                "phase": phase_for(ctx.tick, ticks_per_day=self._ticks_per_day),
                "hour": hour_of_day(ctx.tick, ticks_per_day=self._ticks_per_day),
                "night": "tak"
                if is_night(
                    ctx.tick,
                    ticks_per_day=self._ticks_per_day,
                    night_start_hour=self._night_start_hour,
                    night_end_hour=self._night_end_hour,
                )
                else "nie",
            }
        ]
        if agent is not None:
            core.append(self._agent_line(agent))
            # Current location + co-located agents: a compact, deterministic line in AGENT so the
            # model never has to infer its position from the generic slice (X2-T5.2/T2.4).
            core.append(self._location_line(agent_key, nodes, edges, ctx.tick, agent_names))
        if s2_mode:
            # D76-D1: the contract hint is empty for json_schema providers, so the S2 payload,
            # scope and evidence rules travel in the mandatory (never truncated) core.
            core.extend(self._s2_contract_lines(ctx, agent_key, nodes))
        task_rows = tuple(tasks)
        task_lines = self._task_lines(task_rows, ctx, agent_names=agent_names, redact=redact)
        # D49-K6: the current location's CONNECTS exits with travel ticks, from the committed
        # route read (never the fixture list; unit callers may pass CONNECTS edges in the slice).
        route_edges = (
            tuple(routes) if routes is not None else route_edges_from_graph_edges(ctx.edges)
        )
        exits = self._exits_by_location(route_edges)
        current_location = self._current_location(agent_key, edges, ctx.tick)

        ring1: list[str] = []
        ring2: list[str] = []
        facts: list[str] = []
        for node in sorted(nodes, key=lambda n: (_LABEL_RANK.get(n.label, 9), n.key)):
            if node.key == agent_key:
                continue
            depth = hop.get(node.key, 3)
            admission = admitted[node.key]
            location_exits = exits.get(node.key) if node.key == current_location else None
            line = self._node_line(
                node,
                depth,
                admission,
                exits=location_exits,
                display_names=display_names,
                agent_names=agent_names,
                node_labels=node_labels,
                redact=redact,
            )
            if node.label == "Fact":
                section = "PRZEKONANIA" if admission.kind == "belief" else "PRAWDA"
                sections[section].append(line)
                facts.append(line)
            elif node.label == "Task":
                continue  # tasks come from the typed read, not the slice
            elif node.label == "Event":
                sections["ZDARZENIA"].append(line)
            elif node.label in {"Agent", "Location", "Item", "Player"}:
                sections["RELACJE"].append(line)
                (ring1 if depth <= 1 else ring2).append(line)

        sections["AGENT"] = core
        sections["ZADANIA"] = task_lines
        # Newest events first. Merge the Event nodes from the retrieved slice with the events handed
        # in by the caller (dialogue log), deduplicated by key: replacing them made every
        # conversation stateless (audit round 29). Built before DOSTĘPNE so the D99 courtship
        # affordance derives a pending proposal from the same committed Events.
        merged: dict[str, dict[str, Any]] = {}
        for node in nodes:
            if node.label == "Event":
                row: dict[str, Any] = {
                    "key": node.key,
                    "kind": node.props.get("kind"),
                    "tick": node.props.get("tick"),
                    "summary": node.props.get("summary"),
                }
                for field in (
                    "actor_key",
                    "target_key",
                    "location_key",
                    "visibility",
                    "owner_id",
                ):
                    if node.props.get(field) is not None:
                        row[field] = node.props[field]
                if str(row.get("visibility") or "").upper() == "PRIVATE":
                    row["private"] = True
                merged[node.key] = row
        for event in events:
            key = str(event.get("key") or "")
            if key:
                # D74-D2: merge rather than replace so a caller row (recent_events/observation)
                # overriding a summary never drops the Event node's visibility/owner metadata.
                row = dict(merged.get(key, {}))
                row.update(dict(event))
                merged[key] = row
        # D52 A1: affordances come from the same authorised snapshot (nodes/edges already filtered
        # by ``admitted``), never from the fixture list; deterministic order, empty renders nothing.
        sections[SECTION_DOSTEPNE] = self._affordance_lines(
            agent_key,
            nodes,
            edges,
            task_rows,
            ctx.tick,
            agent,
            agent_names,
            redact,
            ctx=ctx,
            events=list(merged.values()),
        )
        # D74-D2: directed open questions go in their own section before the generic event log.
        sections["PYTANIA"] = self._question_lines(
            list(merged.values()), agent_key, agent_names, ctx.tick, redact=redact
        )
        if s2_mode:
            # D76-D1: S2 must show the event node key it is allowed to cite; S1 stays byte-identical.
            event_lines = self._event_lines(
                list(merged.values()), agent_names, include_key=True, redact=redact
            )
        else:
            event_lines = self._event_lines(list(merged.values()), agent_names, redact=redact)
        sections["ZDARZENIA"] = event_lines

        # --- budgeted assembly ---------------------------------------------------
        # D46-T3: an ambient world beat is rendered only in ZDARZENIA, never as a raw KRAW edge.
        ambient_keys = {
            node.key
            for node in nodes
            if node.label == "Event" and str(node.props.get("kind") or "") == "ambient"
        }
        # D93-D4.2: CALLS claims are display metadata only, never a raw KRAW edge.
        edge_lines = [
            self._edge_line(e, agent_key, node_labels, agent_names)
            for e in self._sorted_edges(edges)
            if e.type != "CALLS" and e.source not in ambient_keys and e.target not in ambient_keys
        ]
        header = f"SIM t={ctx.tick} d={ctx.depth} mode={mode}"

        text, truncated = self._assemble(header, sections, ring2, edge_lines, budget)
        kept_events = sum(1 for line in text.splitlines() if line.startswith("ZDARZ "))
        built = BuiltContext(
            text=text,
            tokens=int(estimate_tokens(text)),
            truncated=truncated,
            sections={k: tuple(v) for k, v in sections.items()},
            events_kept=kept_events,
            events_dropped=max(0, len(event_lines) - kept_events),
        )
        return built.with_hash()

    @staticmethod
    def _admission_map(ctx: GraphContext, agent_key: str) -> dict[str, _Admission]:
        """Authorised nodes plus why each was admitted (for section split + provenance)."""
        if not any(n.key == agent_key for n in ctx.nodes):
            return {}

        on_location: set[str] = set()
        for edge in ctx.edges:
            if (
                edge.type == "LOCATED_IN"
                and edge.source == agent_key
                and _edge_valid_at(edge, ctx.tick)
            ):
                on_location.add(edge.target)

        # One deterministic belief edge per target: lowest (learned_tick, type).
        beliefs: dict[str, tuple[int, str]] = {}
        for edge in ctx.edges:
            if edge.source != agent_key or edge.type not in {"KNOWS_ABOUT", "PERCEIVED"}:
                continue
            # Missing-``learned_tick`` -> 0 fallback is intentional and pinned by tests, while the
            # product retrieval Cypher path excludes NULL ``learned_tick`` via
            # ``b.learned_tick <= $tick``; manually supplied slices can therefore differ.
            learned = _int_or(edge.props.get("learned_tick"), 0)
            if learned > ctx.tick:
                continue
            candidate = (learned, edge.type)
            current = beliefs.get(edge.target)
            if current is None or candidate < current:
                beliefs[edge.target] = candidate

        admitted: dict[str, _Admission] = {}
        for node in ctx.nodes:
            vis = node.props.get("visibility", "PUBLIC")
            if node.key == agent_key:
                admitted[node.key] = _Admission("self")
                continue
            if vis == "LOCATION":
                if node.props.get("location_key") in on_location:
                    admitted[node.key] = _Admission("location")
                continue
            if vis == "PUBLIC":
                admitted[node.key] = _Admission("public")
                continue
            if vis in {"OWNER", "GROUP", "PRIVATE"} and node.props.get("owner_id") == agent_key:
                admitted[node.key] = _Admission(vis.lower())
                continue
            belief = beliefs.get(node.key)
            if belief is not None:
                learned, etype = belief
                admitted[node.key] = _Admission("belief", etype, learned)
        return admitted

    # -- assembly --------------------------------------------------------------

    def _assemble(
        self,
        header: str,
        sections: dict[str, list[str]],
        ring2: list[str],
        edge_lines: list[str],
        budget: int,
    ) -> tuple[str, bool]:
        """Add sections in priority order while staying under the budget."""
        kept: dict[str, list[str]] = {name: [] for name in SECTION_ORDER}
        lines: list[str] = [header]
        truncated = False

        # 1. mandatory core (AGENT) is always kept, even if it alone overflows.
        for line in sections["AGENT"]:
            kept["AGENT"].append(line)
            lines.append(line)

        # 2. remaining sections in fixed order; RELACJE ring-1 before PRAWDA/facts.
        legends = {
            SECTION_DOSTEPNE: AFFORDANCE_LEGEND,
            "PRAWDA": LEGEND_PRAWDA,
            "PRZEKONANIA": LEGEND_PRZEKONANIA,
        }
        for name in (
            "PYTANIA",
            "ZADANIA",
            SECTION_DOSTEPNE,
            "RELACJE",
            "PRAWDA",
            "PRZEKONANIA",
            "ZDARZENIA",
        ):
            if kept[name]:
                continue
            block = sections.get(name, [])
            if not block:
                continue
            candidate_header = name
            legend = legends.get(name)
            head = [candidate_header, legend] if legend else [candidate_header]
            accepted: list[str] = []
            for line in block:
                if estimate_tokens("\n".join([*lines, *head, *accepted, line])) > budget:
                    truncated = True
                    break
                accepted.append(line)
            if accepted:
                kept[name] = accepted
                lines.extend(head)
                lines.extend(accepted)
            else:
                truncated = True

        # 3. hop-2 nodes and edges are the first things to drop.
        if ring2:
            accepted = []
            for line in ring2:
                if estimate_tokens("\n".join([*lines, "DALSZE", *accepted, line])) > budget:
                    truncated = True
                    break
                accepted.append(line)
            if accepted:
                lines.append("DALSZE")
                lines.extend(accepted)

        if edge_lines:
            accepted = []
            for line in edge_lines:
                if estimate_tokens("\n".join([*lines, "KRAWEDZIE", *accepted, line])) > budget:
                    truncated = True
                    break
                accepted.append(line)
            if accepted:
                lines.append("KRAWEDZIE")
                lines.extend(accepted)

        return "\n".join(lines), truncated

    # -- rendering -------------------------------------------------------------

    @staticmethod
    def _via_label(admission: _Admission) -> str:
        if admission.kind == "location":
            return "PUBLIC"
        if admission.kind == "owner":
            return "OWNER"
        if admission.kind == "group":
            return "GROUP"
        if admission.kind == "private":
            return "PRIVATE"
        if admission.kind == "self":
            return "self"
        return "PUBLIC"

    @classmethod
    def _prov(cls, props: dict[str, Any], admission: _Admission) -> str:
        parts = []
        if props.get("visibility"):
            parts.append(f"vis={props['visibility']}")
        if props.get("source"):
            parts.append(f"src={props['source']}")
        if props.get("observed_tick") is not None:
            parts.append(f"t={props['observed_tick']}")
        if admission.kind == "belief" and admission.learned_tick is not None:
            parts.append(f"learn={admission.learned_tick}")
            parts.append(f"via={admission.belief_type or 'KNOWS_ABOUT'}")
        else:
            parts.append(f"via={cls._via_label(admission)}")
        return "|".join(parts)

    @staticmethod
    def _normalise_agent_key(key: Any) -> str:
        """Agent keys are bare node keys; tolerate a stray ``a:`` handle and whitespace."""
        raw = str(key).strip()
        if raw.startswith("a:") and len(raw) > 2:
            raw = raw[2:]
        return raw

    @classmethod
    def _directory_names(cls, agent_directory: Mapping[str, str] | None) -> dict[str, str]:
        """Normalise the optional key -> true-name directory (keys have no ``a:`` prefix)."""
        names: dict[str, str] = {}
        if agent_directory is None:
            return names
        for raw_key in sorted(agent_directory, key=str):
            key = cls._normalise_agent_key(raw_key)
            if not key:
                continue
            raw_name = agent_directory[raw_key]
            if isinstance(raw_name, str) and raw_name.strip():
                names[key] = raw_name.strip()
            else:
                names.setdefault(key, "")
        return names

    @classmethod
    def _observer_name_map(
        cls,
        agent_key: str,
        nodes: Sequence[GraphNode],
        edges: Sequence[GraphEdge],
        tick: int,
        agent_directory: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """D93-D4.3: self true name + observer's active CALLS claims, else the placeholder."""
        claims: dict[str, tuple[int, str]] = {}
        for edge in edges:
            if edge.type != "CALLS" or edge.source != agent_key:
                continue
            learned = _int_or(edge.props.get("learned_tick"), 0)
            if learned > tick:
                continue
            name = edge.props.get("name")
            if not isinstance(name, str) or not name.strip():
                continue
            key = cls._normalise_agent_key(edge.target)
            if not key:
                continue
            current = claims.get(key)
            if current is None or learned >= current[0]:
                claims[key] = (learned, name.strip())
        directory = cls._directory_names(agent_directory)
        self_key = cls._normalise_agent_key(agent_key)
        # D94-D2: Player nodes join the observer name map too; their true name is never read
        # from props, only the observer's CALLS claim (or the neutral placeholder) is used.
        agent_keys = (
            {cls._normalise_agent_key(n.key) for n in nodes if n.label in {"Agent", "Player"}}
            | set(claims)
            | set(directory)
        )
        result: dict[str, Any] = {}
        for key in agent_keys:
            if key == self_key:
                self_node = next(
                    (n for n in nodes if cls._normalise_agent_key(n.key) == self_key), None
                )
                raw = self_node.props.get("name") if self_node is not None else None
                if isinstance(raw, str) and raw.strip():
                    result[key] = raw.strip()
                else:
                    result[key] = directory.get(self_key) or None
            else:
                claim = claims.get(key)
                result[key] = claim[1] if claim is not None else PLACEHOLDER_UNKNOWN_AGENT
        result.setdefault(self_key, directory.get(self_key) or None)
        return result

    @classmethod
    def resolve_display_target(
        cls,
        candidate: str,
        *,
        agent_key: str,
        ctx: GraphContext,
        agent_directory: Mapping[str, str] | None = None,
    ) -> str | None:
        """D95-D3.3: resolve a display name/claim used as a target to its unique visible key.

        Uses the D93 observer-scoped name map over the prompt-admitted Agent/Player nodes. The
        neutral placeholder, self, unknown candidates and ambiguous matches (two visible nodes
        sharing a display) all return ``None`` so the caller keeps the typed refusal. An Agent
        resolves to ``a:<key>`` and a Player to its verbatim ``player:<id>`` key.
        """
        raw = str(candidate or "").strip()
        if not raw:
            return None
        admitted = cls._admission_map(ctx, agent_key)
        nodes = [node for node in ctx.nodes if not admitted or node.key in admitted]
        visible_keys = {node.key for node in nodes}
        edges = [
            edge
            for edge in ctx.edges
            if edge.source in visible_keys and edge.target in visible_keys
        ]
        names = cls._observer_name_map(agent_key, nodes, edges, ctx.tick, agent_directory)
        self_key = cls._normalise_agent_key(agent_key)
        needle = raw.casefold()
        stripped = raw[2:] if raw[:2] in {"a:", "l:", "i:", "t:"} else raw
        needle_stripped = stripped.casefold()
        matches: set[str] = set()
        for node in nodes:
            if node.label not in {"Agent", "Player"}:
                continue
            norm = cls._normalise_agent_key(node.key)
            if norm == self_key:
                continue
            display = names.get(norm)
            if display is None:
                display = names.get(f"a:{norm}")
            if not isinstance(display, str) or not display.strip():
                continue
            shown = display.strip()
            if shown == PLACEHOLDER_UNKNOWN_AGENT or shown.casefold() == norm.casefold():
                continue
            if needle == shown.casefold() or needle_stripped == shown.casefold():
                matches.add(str(node.key) if is_player_key(node.key) else f"a:{node.key}")
        return next(iter(matches)) if len(matches) == 1 else None

    @classmethod
    def _redactor(
        cls,
        nodes: Sequence[GraphNode],
        observer_names: Mapping[str, Any],
        agent_key: str,
        agent_directory: Mapping[str, str] | None = None,
    ) -> Callable[[Any], str]:
        """D93-D4.4: replace other agents' true names in free text with the observer's label."""
        mapping: dict[str, str] = {}
        self_key = cls._normalise_agent_key(agent_key)

        def _add(key: Any, raw_name: Any) -> None:
            normalised = cls._normalise_agent_key(key)
            if not normalised or normalised == self_key:
                return
            if not isinstance(raw_name, str) or not raw_name.strip():
                return
            true_name = raw_name.strip()
            display_raw = observer_names.get(normalised)
            if display_raw is None:
                display_raw = observer_names.get(f"a:{normalised}")
            display = str(display_raw or PLACEHOLDER_UNKNOWN_AGENT)
            if display == true_name:
                return
            bases = [true_name]
            first = true_name.split()[0] if " " in true_name else ""
            if first and len(first) >= 3 and first != true_name:
                bases.append(first)
            variants: list[str] = []
            for base in bases:
                variants.append(base)
                # Polish feminine inflections change the final vowel (Marta -> Marty).
                if len(base) > 3 and base.endswith(("a", "A")):
                    variants.append(base[:-1])
            for variant in variants:
                if len(variant) >= 3:
                    mapping.setdefault(variant, display)

        for node in sorted(nodes, key=lambda item: item.key):
            if node.label in {"Agent", "Player"}:
                _add(node.key, node.props.get("name"))
        for key, name in sorted(cls._directory_names(agent_directory).items()):
            _add(key, name)
        if not mapping:
            return lambda text: str(text or "")
        ordered = sorted(mapping, key=len, reverse=True)
        suffix = r"[^\W\d_]*"
        pattern = re.compile("|".join(re.escape(v) + suffix for v in ordered))

        def _replace(text: Any) -> str:
            raw_text = str(text or "")
            if not raw_text:
                return raw_text

            def _sub(match: re.Match[str]) -> str:
                matched = match.group(0)
                for variant in ordered:
                    if matched.startswith(variant):
                        return mapping[variant]
                return matched

            return pattern.sub(_sub, raw_text)

        return _replace

    @staticmethod
    def _agent_ref(key: str, name: Any = None) -> str:
        """D73-D1/D94-D2: render an Agent as ``a:<key> (<display>)`` and a Player as
        ``player:<id> (<claim|nieznajomy>)`` (never with an ``a:`` prefix)."""
        raw = str(key).strip()
        if raw.startswith("a:"):
            raw = raw[2:]
        if is_player_key(raw):
            if name is _MISSING_AGENT_NAME:
                display = ""
            else:
                display = name.strip() if isinstance(name, str) else ""
            if not display:
                display = PLACEHOLDER_UNKNOWN_AGENT
            return f"{raw} ({display})"
        if name is _MISSING_AGENT_NAME:
            display = PLACEHOLDER_UNKNOWN_AGENT
        else:
            display = name.strip() if isinstance(name, str) else ""
        if display and display != raw:
            return f"a:{raw} ({display})"
        return f"a:{raw}"

    @staticmethod
    def _lookup_agent_name(key: str, agent_names: Mapping[str, Any] | None) -> Any:
        if not agent_names:
            return _MISSING_AGENT_NAME
        raw = str(key).strip()
        stripped = raw[2:] if raw.startswith("a:") else raw
        for candidate in (raw, stripped, f"a:{stripped}"):
            if candidate in agent_names:
                return agent_names[candidate]
        return _MISSING_AGENT_NAME

    @staticmethod
    def _lookup_label(key: str, node_labels: Mapping[str, str] | None) -> str | None:
        if not node_labels:
            return None
        raw = str(key).strip()
        stripped = raw[2:] if raw.startswith("a:") else raw
        for candidate in (raw, stripped, f"a:{stripped}"):
            label = node_labels.get(candidate)
            if label is not None:
                return label
        return None

    @classmethod
    def _event_ref(cls, value: str, agent_names: Mapping[str, Any] | None = None) -> str:
        raw = str(value).strip()
        if not raw or raw == "?":
            return str(value)
        parts: list[str] = []
        for token in raw.split(","):
            item = token.strip()
            if not item:
                continue
            if item == "?":
                parts.append("?")
                continue
            parts.append(cls._agent_ref(item, cls._lookup_agent_name(item, agent_names)))
        return ",".join(parts)

    @classmethod
    def _edge_endpoint(
        cls,
        key: str,
        node_labels: Mapping[str, str] | None,
        agent_names: Mapping[str, Any] | None,
    ) -> str:
        if cls._lookup_label(key, node_labels) not in {"Agent", "Player"} and not is_player_key(
            key
        ):
            return key
        return cls._agent_ref(key, cls._lookup_agent_name(key, agent_names))

    def _agent_line(self, node: GraphNode) -> str:
        p = node.props
        bits = [f"AGENT {self._agent_ref(node.key, p.get('name'))}", str(p.get("role") or "")]
        for key in ("mood", "energy", "gold"):
            if p.get(key) is not None:
                bits.append(
                    f"{key}={float(p[key]):.2f}" if isinstance(p[key], float) else f"{key}={p[key]}"
                )
        # D39-T1: traits render in seed order only when the node carries a non-empty sequence;
        # an agent without traits keeps its AGENT line byte-identical to the pre-D39 form.
        traits = p.get("traits")
        if isinstance(traits, (list, tuple)) and traits:
            bits.append("traits=" + ",".join(str(t) for t in traits))
        # D45-T3: needs render in fixed order after traits only when present; an agent without
        # them keeps its AGENT line byte-identical to the pre-D45 form.
        for key in ("social", "purpose"):
            if p.get(key) is not None:
                bits.append(f"{key}={float(p[key]):.2f}")
        # D97: identity/age render after the existing fragments only when present; a node without
        # either prop keeps its AGENT line byte-identical to the pre-D97 form.
        if p.get("gender") is not None:
            bits.append(f"plec={p['gender']}")
        if p.get("birth_tick") is not None:
            tick_now = self._tick if self._tick is not None else 0
            try:
                age_days_value = age_days(
                    p["birth_tick"], tick_now, ticks_per_day=self._ticks_per_day
                )
                stage = life_stage_for(age_days_value, days_per_year=self._days_per_year)
            except ValueError:
                # D97: a violating graph (malformed/future birth_tick) must render safely, never
                # crash the prompt builder; clamp the age to 0 days for this render.
                age_days_value = 0
                stage = life_stage_for(0, days_per_year=self._days_per_year)
            years = age_days_value // self._days_per_year
            bits.append(f"wiek={years}l")
            bits.append(f"etap={stage}")
        return "|".join(b for b in bits if b)

    @staticmethod
    def _current_location(agent_key: str, edges: Sequence[GraphEdge], tick: int) -> str | None:
        for edge in edges:
            if (
                edge.type == "LOCATED_IN"
                and edge.source == agent_key
                and _edge_valid_at(edge, tick)
            ):
                return edge.target
        return None

    @staticmethod
    def _exits_by_location(
        routes: Sequence[RouteEdge],
    ) -> dict[str, tuple[tuple[str, int], ...]]:
        neighbours: dict[str, dict[str, int]] = {}
        for edge in routes:
            if edge.from_key == edge.to_key or edge.travel_ticks <= 0:
                continue
            for source, target in (
                (edge.from_key, edge.to_key),
                (edge.to_key, edge.from_key),
            ):
                bucket = neighbours.setdefault(source, {})
                previous = bucket.get(target)
                if previous is None or edge.travel_ticks < previous:
                    bucket[target] = int(edge.travel_ticks)
        return {
            key: tuple(sorted(value.items(), key=lambda item: item[0]))
            for key, value in sorted(neighbours.items())
        }

    def _location_line(
        self,
        agent_key: str,
        nodes: Sequence[GraphNode],
        edges: Sequence[GraphEdge],
        tick: int,
        agent_names: Mapping[str, Any] | None = None,
    ) -> str:
        """One deterministic line: where the agent is and who is there with it.

        LOCATED_IN is closed by setting ``valid_to_tick``; only open edges count. Targets and
        co-located agents are sorted so two runs render byte-identical text.
        """

        def open_edge(edge: GraphEdge) -> bool:
            return edge.type == "LOCATED_IN" and _edge_valid_at(edge, tick)

        at = sorted(e.target for e in edges if e.source == agent_key and open_edge(e))
        if not at:
            return LOCATION_MISSING_LINE
        location = at[0]
        agent_keys = {n.key for n in nodes if n.label == "Agent"}
        co_located = sorted(
            {
                e.source
                for e in edges
                if e.target == location
                and e.source != agent_key
                and e.source in agent_keys
                and open_edge(e)
            }
        )
        companions = (
            ",".join(
                self._agent_ref(key, self._lookup_agent_name(key, agent_names))
                for key in co_located
            )
            or "-"
        )
        return LOCATION_LINE_TEMPLATE % {
            "location": location,
            "companions": companions,
        }

    @classmethod
    def _display_ref(
        cls,
        value: Any,
        display_names: Mapping[str, str] | None,
        *,
        agent_names: Mapping[str, Any] | None = None,
        node_labels: Mapping[str, str] | None = None,
        redact: Callable[[Any], str] | None = None,
    ) -> str:
        """D80/D93: render a node reference by observer-scoped display, else the raw key.

        An authorised Agent renders as ``a:<key> (<claim|nieznajomy>)`` (self keeps its own name);
        Location/Item render by name; an absent/unauthorised node keeps the raw key unchanged.
        """
        raw = str(value)
        key = raw.strip()
        if len(key) > 2 and key[:2] in {"a:", "l:", "i:"}:
            key = key[2:]
        label = cls._lookup_label(key, node_labels)
        if label in {"Agent", "Player"} or is_player_key(key):
            return cls._agent_ref(key, cls._lookup_agent_name(key, agent_names))
        if display_names:
            name = display_names.get(key)
            if isinstance(name, str) and name:
                return name
        return redact(raw) if redact is not None else raw

    def _node_line(
        self,
        node: GraphNode,
        depth: int,
        admission: _Admission,
        *,
        exits: tuple[tuple[str, int], ...] | None = None,
        display_names: Mapping[str, str] | None = None,
        agent_names: Mapping[str, Any] | None = None,
        node_labels: Mapping[str, str] | None = None,
        redact: Callable[[Any], str] | None = None,
    ) -> str:
        p = node.props
        prov = self._prov(p, admission)
        if node.label == "Fact":
            obj = p.get("object_key") or p.get("object_literal")
            bits = [
                f"FAKT {node.key}",
                f"s={self._display_ref(p.get('subject_key'), display_names, agent_names=agent_names, node_labels=node_labels, redact=redact)}",
                f"p={p.get('predicate')}",
                f"o={self._display_ref(obj, display_names, agent_names=agent_names, node_labels=node_labels, redact=redact)}",
            ]
            if p.get("confidence") is not None:
                bits.append(f"conf={float(p['confidence']):.2f}")
            bits.append(f"d={depth}")
            if prov:
                bits.append(prov)
            return "|".join(bits)
        if node.label == "Event":
            summary = redact(p.get("summary")) if redact is not None else p.get("summary")
            return f"ZDARZ {node.key}|{p.get('kind')}|{summary}|d={depth}" + (
                f"|{prov}" if prov else ""
            )
        if node.label == "Item":
            name = redact(p.get("name")) if redact is not None else p.get("name")
            return f"ITEM i:{node.key}|{name}|{p.get('kind')}|d={depth}" + (
                f"|{prov}" if prov else ""
            )
        if node.label == "Location":
            name = redact(p.get("name")) if redact is not None else p.get("name")
            line = f"MIEJSCE l:{node.key}|{name}|{p.get('kind')}|d={depth}"
            if exits is not None:
                rendered = ",".join(f"{key}({ticks})" for key, ticks in exits) or "-"
                line += f"|wyjscia={rendered}"
            return line + (f"|{prov}" if prov else "")
        if node.label == "Player":
            # D94-D2: a Player has its own GRACZ form; never an AGENT line and never its true
            # ``name`` prop (only the observer's claim or the neutral placeholder).
            return (
                f"GRACZ {self._agent_ref(node.key, self._lookup_agent_name(node.key, agent_names))}"
                f"|d={depth}" + (f"|{prov}" if prov else "")
            )
        return (
            f"AGENT {self._agent_ref(node.key, self._lookup_agent_name(node.key, agent_names))}|d={depth}"
            + (f"|{prov}" if prov else "")
        )

    def _affordance_lines(
        self,
        agent_key: str,
        nodes: Sequence[GraphNode],
        edges: Sequence[GraphEdge],
        tasks: Iterable[dict[str, Any]],
        tick: int,
        agent_node: GraphNode | None,
        agent_names: Mapping[str, Any] | None = None,
        redact: Callable[[Any], str] | None = None,
        *,
        ctx: GraphContext | None = None,
        events: Sequence[Mapping[str, Any]] = (),
    ) -> list[str]:
        """Render deterministic ``DOSTĘPNE`` lines from the authorised snapshot (D52 A1)."""
        lines: list[str] = []

        location_targets = sorted(
            edge.target
            for edge in edges
            if edge.type == "LOCATED_IN" and edge.source == agent_key and _edge_valid_at(edge, tick)
        )
        location = location_targets[0] if location_targets else None

        agent_nodes = sorted(
            (node for node in nodes if node.label == "Agent" and node.key != agent_key),
            key=lambda node: node.key,
        )
        co_located: list[GraphNode] = []
        if location is not None:
            for node in agent_nodes:
                if any(
                    edge.type == "LOCATED_IN"
                    and edge.source == node.key
                    and edge.target == location
                    and _edge_valid_at(edge, tick)
                    for edge in edges
                ):
                    co_located.append(node)

        gold: int | float = 0
        if agent_node is not None:
            raw_gold = agent_node.props.get("gold", 0)
            if isinstance(raw_gold, (int, float)) and not isinstance(raw_gold, bool):
                gold = raw_gold
        has_gold = gold >= 1

        for item in sorted((n for n in nodes if n.label == "Item"), key=lambda n: n.key):
            owners = {
                edge.source
                for edge in edges
                if edge.type == "OWNS" and edge.target == item.key and _edge_valid_at(edge, tick)
            }
            item_locations = {
                edge.target
                for edge in edges
                if edge.type == "LOCATED_IN"
                and edge.source == item.key
                and _edge_valid_at(edge, tick)
            }
            raw_name = str(item.props.get("name") or item.key)
            name = redact(raw_name) if redact is not None else raw_name
            if agent_key in owners:
                if location is None:
                    continue
                item_verbs = ["DROP", "USE"]
                if co_located:
                    item_verbs.append("GIVE")
                lines.append(f"PRZEDMIOT i:{item.key}|{name}|{','.join(item_verbs)}")
            elif not owners and location is not None and location in item_locations:
                lines.append(f"PRZEDMIOT i:{item.key}|{name}|TAKE")

        for node in co_located:
            agent_verbs = ["SPEAK_TO"]
            if has_gold:
                agent_verbs.append("PAY_GOLD")
            markers = ""
            if ctx is not None:
                # D99-D4: courtship verbs are advisory and use the same gate as the validators;
                # the base verbs above stay byte-identical for contexts without a courtship state.
                pending = (
                    open_courtship_proposal(
                        events, actor_key=agent_key, target_key=node.key, tick=tick
                    )
                    is not None
                )
                if courtship_refusal(ctx, agent_key, node.key, "PROPOSE_PARTNERSHIP") is None:
                    agent_verbs.append("PROPOSE_PARTNERSHIP")
                if pending:
                    if courtship_refusal(ctx, agent_key, node.key, "ACCEPT_PARTNERSHIP") is None:
                        agent_verbs.append("ACCEPT_PARTNERSHIP")
                    if courtship_refusal(ctx, agent_key, node.key, "DECLINE_PARTNERSHIP") is None:
                        agent_verbs.append("DECLINE_PARTNERSHIP")
                if any(
                    edge.type == "PARTNER"
                    and _edge_valid_at(edge, tick)
                    and (
                        (edge.source == agent_key and edge.target == node.key)
                        or (edge.source == node.key and edge.target == agent_key)
                    )
                    for edge in edges
                ):
                    markers += "|partner"
                if pending:
                    markers += "|propozycja"
            lines.append(
                f"AGENT {self._agent_ref(node.key, self._lookup_agent_name(node.key, agent_names))}"
                f"|{','.join(agent_verbs)}{markers}"
            )

        for task in sorted(tasks, key=lambda row: str(row.get("key") or "")):
            key = str(task.get("key") or "")
            if not key:
                continue
            status = str(task.get("status", ""))
            task_verbs: list[str] = []
            if status == "open":
                task_verbs.append("BEGIN_TASK")
            elif status == "in_progress":
                condition = condition_from_props(task)
                if (
                    condition is None
                    or evaluate_condition(condition, nodes=nodes, edges=edges, tick=tick) is True
                ):
                    task_verbs.append("COMPLETE_TASK")
            if task_verbs:
                lines.append(f"ZADANIE {key}|{','.join(task_verbs)}")

        return lines

    def _task_lines(
        self,
        tasks: Iterable[dict[str, Any]],
        ctx: GraphContext | None = None,
        *,
        agent_names: Mapping[str, Any] | None = None,
        redact: Callable[[Any], str] | None = None,
    ) -> list[str]:
        out = [TASK_RULE_LINE]
        for task in tasks:
            raw_title = str(task.get("title", ""))
            bits = [
                f"ZADANIE {task.get('key')}",
                redact(raw_title) if redact is not None else raw_title,
                str(task.get("status", "")),
            ]
            out[-1] += ""  # keep ordering
            for key in ("priority", "progress", "due_tick"):
                if task.get(key) is not None:
                    bits.append(f"{key}={task[key]}")
            # D48-T3/E5: delivery requirement renders only when the task carries it, so legacy
            # task lines without location/deliver_item stay byte-identical.
            for key in ("location_key", "deliver_item"):
                if task.get(key) is not None:
                    bits.append(f"{key}={task[key]}")
            due = task.get("due_tick")
            if due is not None and self._tick is not None:
                bits.append(f"due_in_ticks={int(due) - int(self._tick)}")
            status = str(task.get("status", ""))
            bits.append(f"startable={'yes' if status == 'open' else 'no'}")
            # D51 I6: render the task's declarative condition and its snapshot status only when
            # the task has an effective condition (rows carry condition_*; legacy deliver_item +
            # location_key compiles to item_at via condition_from_props). Tasks without one keep
            # the pre-D51 line byte-identical.
            condition = condition_from_props(task)
            if condition is not None:
                status_value = (
                    evaluate_condition(condition, nodes=ctx.nodes, edges=ctx.edges, tick=ctx.tick)
                    if ctx is not None
                    else None
                )
                label = (
                    TASK_CONDITION_LABEL_UNMET
                    if status_value is False
                    else TASK_CONDITION_LABEL_MET
                    if status_value is True
                    else TASK_CONDITION_LABEL_UNKNOWN
                )
                agent_label = None
                if condition.kind in {"at", "item_owned"} and condition.agent is not None:
                    agent_label = self._agent_ref(
                        condition.agent,
                        self._lookup_agent_name(condition.agent, agent_names),
                    )
                bits.append(
                    TASK_CONDITION_TEMPLATE
                    % {
                        "condition": format_condition(condition, agent_label=agent_label),
                        "label": label,
                    }
                )
            out.append("|".join(bits))
        return out

    @staticmethod
    def _strip_agent_handle(value: Any) -> str:
        raw = str(value or "").strip()
        return raw[2:] if raw.startswith("a:") else raw

    @classmethod
    def _row_targets(cls, row: Mapping[str, Any]) -> tuple[str, ...]:
        """Addressee targets from ``target_key``/``target`` (comma string) and/or ``targets``."""
        raw_items: list[Any] = []
        raw_text = row.get("target_key")
        if raw_text is None:
            raw_text = row.get("target")
        if isinstance(raw_text, str):
            raw_items.extend(raw_text.split(","))
        elif raw_text is not None:
            raw_items.append(raw_text)
        sequence = row.get("targets")
        if isinstance(sequence, (list, tuple, set, frozenset)):
            raw_items.extend(sequence)
        targets: list[str] = []
        for item in raw_items:
            key = cls._strip_agent_handle(item)
            if key and key != "?" and key not in targets:
                targets.append(key)
        return tuple(targets)

    @classmethod
    def _speech_row(cls, row: Mapping[str, Any]) -> tuple[str, tuple[str, ...], str] | None:
        """Parse a speech row into ``(actor_key, targets, summary)`` or ``None``."""
        kind = str(row.get("kind") or "").casefold()
        if kind not in {"agent_speech", "dialogue"}:
            return None
        summary = str(row.get("summary") or "")
        if not summary.strip():
            return None
        actor_raw = row.get("actor_key")
        if actor_raw is None:
            actor_raw = row.get("actor")
        actor = cls._strip_agent_handle(actor_raw)
        if not actor:
            return None
        return actor, cls._row_targets(row), summary

    def _question_lines(
        self,
        events: Sequence[dict[str, Any]],
        agent_key: str,
        agent_names: Mapping[str, Any] | None,
        tick: int,
        *,
        redact: Callable[[Any], str] | None = None,
    ) -> list[str]:
        """D74-D2: open questions addressed to this agent, newest first, bounded.

        A row is a *candidate* question when it is a speech row (``agent_speech``/``dialogue``)
        with non-empty summary, addressed to this agent (agent in targets, actor is not the
        agent), question-shaped under the shared lexical predicate (``question_marker``), inside
        the ``QUESTION_WINDOW_TICKS`` window, and visible (visibility PUBLIC or LOCATION, never
        ``private`` — a PRIVATE line never surfaces here, D59).

        **Open predicate (disclosed):** a question is open iff there is NO speech row in the
        visible ``events`` list whose actor is this agent, whose targets include the asker, and
        whose tick is strictly greater than the question tick. Reply rows are not visibility
        filtered (only candidates are); a reply row without target info does not count. The
        engine never forces a reply — this only tells the agent what is still unanswered.
        """
        me = self._strip_agent_handle(agent_key)
        speech: list[tuple[int, str, str, tuple[str, ...], str, dict[str, Any]]] = []
        for row in events:
            parsed = self._speech_row(row)
            if parsed is None:
                continue
            actor, targets, summary = parsed
            row_tick = _int_or(row.get("tick"), 0)
            speech.append((row_tick, str(row.get("key") or ""), actor, targets, summary, row))

        candidates: list[tuple[int, str, str, tuple[str, ...], str]] = []
        for row_tick, key, actor, targets, summary, row in speech:
            if actor == me or me not in targets:
                continue
            visibility = str(row.get("visibility") or "PUBLIC").upper()
            if visibility not in {"PUBLIC", "LOCATION"}:
                continue
            if row.get("private"):
                continue
            if question_marker(summary) is None:
                continue
            if row_tick < tick - QUESTION_WINDOW_TICKS:
                continue
            candidates.append((row_tick, key, actor, targets, summary))

        candidates.sort(key=lambda item: (-item[0], item[1], item[2], item[4]))
        seen: set[tuple[str, str]] = set()
        unique: list[tuple[int, str, str, tuple[str, ...], str]] = []
        for candidate in candidates:
            row_tick, _key, actor, _targets, summary = candidate
            token = (actor, " ".join(normalise_question_tokens(summary)))
            if token in seen:
                continue
            seen.add(token)
            unique.append(candidate)

        lines: list[str] = []
        for row_tick, _key, actor, _targets, summary in unique:
            answered = any(
                reply_actor == me and actor in reply_targets and reply_tick > row_tick
                for reply_tick, _rkey, reply_actor, reply_targets, _rsummary, _row in speech
            )
            if answered:
                continue
            asker_ref = self._agent_ref(actor, self._lookup_agent_name(actor, agent_names))
            visible_summary = redact(summary) if redact is not None else summary
            text = visible_summary.replace("|", " ")[:QUESTION_MAX_TEXT_CHARS]
            lines.append(QUESTION_LINE_TEMPLATE % {"asker_ref": asker_ref, "text": text})
            if len(lines) >= QUESTION_MAX_ITEMS:
                break
        return lines

    def _event_lines(
        self,
        events: Iterable[dict[str, Any]],
        agent_names: Mapping[str, Any] | None = None,
        *,
        include_key: bool = False,
        redact: Callable[[Any], str] | None = None,
    ) -> list[str]:
        """Events as prompt lines, newest first (deterministic tie-break on key).

        ``include_key`` is S2-only (D76-D1): the event node key is rendered beside the tick so a
        proposal can cite it in ``evidence_keys``. With the default ``False`` the S1 line format
        stays byte-identical to the pre-D76 output.
        """
        ordered = sorted(
            events,
            key=lambda e: (-int(e.get("tick") or 0), str(e.get("key") or "")),
        )
        lines: list[str] = []
        for event in ordered:
            raw_summary = str(event.get("summary") or "")
            summary = (redact(raw_summary) if redact is not None else raw_summary).replace("|", " ")
            key = str(event.get("key") or "")
            key_bit = f"key={key} " if include_key and key else ""
            # D46-T3: an ambient world beat has no agent actor and renders in the world voice.
            if str(event.get("kind") or "") == "ambient":
                lines.append(
                    WORLD_EVENT_LINE_TEMPLATE
                    % {
                        "tick": event.get("tick"),
                        "key_bit": key_bit,
                        "summary": summary,
                    }
                )
                continue
            actor_raw = str(event.get("actor_key") or event.get("actor") or "?")
            actor = self._event_ref(actor_raw, agent_names)
            targets = self._row_targets(event)
            if targets:
                target = self._event_ref(",".join(targets), agent_names)
                arrow = f"{actor} -> {target}"
            else:
                # D93-D2: distinct no-addressee form so a witness can tell a third-party line.
                arrow = f"{actor} (do wszystkich)"
            lines.append(f'ZDARZ t={event.get("tick")} {key_bit}{arrow}: "{summary}"')
        return lines

    def _s2_contract_lines(
        self, ctx: GraphContext, agent_key: str, nodes: Sequence[GraphNode]
    ) -> list[str]:
        """D76-D1: compact mandatory S2 payload/scope/evidence contract for the context.

        The non-schema ``_contract_hint()`` is empty when the provider supports ``json_schema``,
        so these lines make the contract provider-visible in the context itself. The payload
        fields, scope and key rules mirror ``synthesizer.validated_actions_for`` and
        ``_evidence_resolves`` exactly (no ``a:`` stripping for ``agent_id``/``target_key``).
        """
        tick = ctx.tick
        ticks_per_day = self._ticks_per_day
        due_low = tick + 1
        due_high = tick + ticks_per_day
        lines = [
            S2_CONTEXT_HEADER,
            S2_CONTEXT_KINDS_RULE,
            S2_CONTEXT_SCOPE_TEMPLATE % {"agent_key": agent_key},
            S2_CONTEXT_RELATIONSHIP_TEMPLATE,
            S2_CONTEXT_TASK_TEMPLATE
            % {
                "due_low": due_low,
                "due_high": due_high,
                "tick": tick,
                "ticks_per_day": ticks_per_day,
            },
            S2_CONTEXT_REFLECTION_RULE,
            S2_CONTEXT_EVIDENCE_RULE,
            S2_CONTEXT_KEYS_HEADER_TEMPLATE % {"agent_key": agent_key},
        ]
        remaining = S2_CONTRACT_KEY_CAP
        listed = 0
        visible = 0
        for label, group in _S2_KEY_GROUPS:
            keys = sorted(node.key for node in nodes if node.label == label)
            visible += len(keys)
            if remaining <= 0:
                continue
            take = keys[:remaining]
            remaining -= len(take)
            listed += len(take)
            if take:
                lines.append(
                    S2_CONTEXT_KEYS_GROUP_TEMPLATE % {"group": group, "keys": ", ".join(take)}
                )
        omitted = visible - listed
        if omitted > 0:
            lines.append(S2_CONTEXT_KEYS_OMITTED_TEMPLATE % {"omitted": omitted})
        return lines

    @staticmethod
    def _sorted_edges(edges: Iterable[GraphEdge]) -> list[GraphEdge]:
        return sorted(edges, key=lambda e: (e.type, e.source, e.target))

    def _edge_line(
        self,
        edge: GraphEdge,
        agent_key: str | None = None,
        node_labels: dict[str, str] | None = None,
        agent_names: Mapping[str, str] | None = None,
    ) -> str:
        # D73-D1: agent endpoints render with the display name beside the handle; non-agent
        # endpoints keep their raw keys.
        source = self._edge_endpoint(edge.source, node_labels, agent_names)
        target = self._edge_endpoint(edge.target, node_labels, agent_names)
        bare = f"KRAW {source}|{edge.type}|{target}"
        if edge.type != "KNOWS" or agent_key is None or edge.source != agent_key:
            return bare
        trust = edge.props.get("trust")
        affinity = edge.props.get("affinity")
        if trust is None and affinity is None:
            return bare
        line = f"KRAW {source}|{edge.type}|{target}"
        if trust is not None:
            line += f"|trust={_format_relation_value(trust)}"
        if affinity is not None:
            line += f"|aff={_format_relation_value(affinity)}"
        return line
