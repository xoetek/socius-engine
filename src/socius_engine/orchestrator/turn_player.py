"""Human-participant validation surface for the turn runner.

Validates a bound agent's player-authored dialogue/possession action through the same Grammar +
Semantic validator chain as System 1, without inference or writes.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

from ..domain import (
    ErrorCode,
    IntentAction,
    IntentRule,
)
from ..domain.ontology import (
    RouteEdge,
    is_player_key,
    player_key_for,
    route_edges_from_graph_edges,
)
from ..graph.retriever import GraphRAGRetriever
from ..graph.snapshot import GraphContext, GraphNode
from .intent_rules import default_intent_rules
from .turn_models import PlayerValidation
from .validators import (
    GrammarValidator,
    SemanticValidator,
    _in_transit,
    resolve_intent_decision,
    strip_task_key,
)

__all__ = ["TurnPlayerMixin"]


class TurnPlayerMixin:
    """Player validation methods mixed into ``TurnRunner`` (surface unchanged)."""

    retriever: GraphRAGRetriever
    grammar: GrammarValidator
    semantic: SemanticValidator
    intent_rules: tuple[IntentRule, ...] | None
    session_id: str
    depth: int
    allowed_visibility: tuple[str, ...]

    @staticmethod
    def _player_keys_in_row(row: Mapping[str, Any]) -> set[str]:
        """D94-D3: collect ``player:*`` keys referenced by a recent-event/observation row."""
        keys: set[str] = set()

        def _add(raw: Any) -> None:
            text = str(raw or "").strip()
            if text.startswith("a:"):
                text = text[2:]
            if is_player_key(text):
                keys.add(text)

        for field in ("actor_key", "actor"):
            value = row.get(field)
            if value is not None:
                _add(value)
        for field in ("target_key", "target"):
            value = row.get(field)
            if isinstance(value, str):
                for token in value.split(","):
                    _add(token)
            elif value is not None:
                _add(value)
        targets = row.get("targets")
        if isinstance(targets, (list, tuple, set, frozenset)):
            for item in targets:
                _add(item)
        return keys

    async def _with_player_nodes(
        self, ctx: GraphContext, event_rows: Sequence[Mapping[str, Any]]
    ) -> GraphContext:
        """D94-D3: add observed Player nodes to the validation/prompt snapshot (read-only).

        Collects ``player:*`` keys referenced by the event rows, skips keys already in ``ctx``,
        reads the rest through the optional ``repository.player_nodes`` read and returns a copy
        with the sorted node tuple. Any missing/failing read leaves ``ctx`` unchanged.
        """
        present = {node.key for node in ctx.nodes}
        wanted: set[str] = set()
        for row in event_rows:
            if isinstance(row, Mapping):
                wanted.update(self._player_keys_in_row(row))
        wanted -= present
        if not wanted:
            return ctx
        repository = getattr(self.retriever, "repository", None)
        reader = getattr(repository, "player_nodes", None)
        if not callable(reader):
            return ctx
        requested = sorted(wanted)
        try:
            rows = await reader(requested)
        except Exception:
            return ctx
        if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes, bytearray)):
            return ctx
        nodes = list(ctx.nodes)
        seen = set(present)
        for index, props in enumerate(rows):
            if not isinstance(props, Mapping):
                continue
            raw_key = props.get("key")
            if not isinstance(raw_key, str) or not raw_key:
                raw_key = requested[index] if index < len(requested) else ""
            if not raw_key or raw_key in seen or not is_player_key(raw_key):
                continue
            nodes.append(GraphNode(key=raw_key, label="Player", props=dict(props)))
            seen.add(raw_key)
        if len(nodes) == len(ctx.nodes):
            return ctx
        return ctx.model_copy(update={"nodes": tuple(sorted(nodes, key=lambda n: n.key))})

    async def _player_context(
        self, agent_id: str, tick_id: int
    ) -> tuple[GraphContext, tuple[RouteEdge, ...]]:
        """D59: retrieve the bound agent snapshot + routes for a human turn validation/commit."""
        ctx = await self.retriever.retrieve(
            agent_id, tick_id, depth=self.depth, allowed_visibility=self.allowed_visibility
        )
        repository = getattr(self.retriever, "repository", None)
        events_reader = getattr(repository, "recent_events", None)
        if callable(events_reader):
            try:
                raw_rows = await events_reader(agent_id, tick_id)
                event_rows: tuple[Mapping[str, Any], ...] = tuple(raw_rows) if raw_rows else ()
            except Exception:
                event_rows = ()
            ctx = await self._with_player_nodes(ctx, event_rows)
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
        introduces_as: str | None = None,
    ) -> PlayerValidation:
        """D59-D2/D94-D2: validate a human dialogue event through Grammar + Semantic validators.

        The human actor is the player identity (never an Agent); the bound agent supplies the
        location/witness anchor. ``introduces_as`` (optional) is carried in the ``SPEAK_TO``
        action so the normal Grammar/Semantic validators check its type, length, blankness and
        Cypher-token leakage before it can become a per-observer name claim. No inference is
        called and nothing is written here.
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
        action_payload: dict[str, Any] = {
            "type": "SPEAK_TO",
            "target_agent_id": normalized,
            "dialogue": message,
            "rationale": "player message",
        }
        if introduces_as is not None:
            action_payload["introduces_as"] = introduces_as
        payload = {
            "schema_version": "1.0",
            "decision_id": str(decision_id),
            "session_id": self.session_id,
            "tick_id": tick_id,
            "agent_id": player_key,
            "context_id": str(context_id),
            "action": action_payload,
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
