"""Validation chain: GrammarValidator (parse + schema) and SemanticValidator (refs + policy).

Pure Python — no driver, no LLM. The same gates run for batched and serial turns, so a batched
and a serial turn produce identical ``ValidationErrorReport`` instances (B §6).
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from ..domain import (
    AgentDecision,
    BeginTask,
    CompleteTask,
    ErrorCode,
    InteractWith,
    ValidationResult,
    ValidationStage,
    can_transition,
)
from ..graph.snapshot import GraphContext, GraphNode

__all__ = [
    "CYPHER_TOKENS",
    "KNOWN_ACTION_TYPES",
    "SUPPORTED_INTERACT_VERBS",
    "GrammarValidator",
    "SemanticValidator",
    "resolve_handle",
    "strip_task_key",
    "validate_decision_json",
]


def strip_task_key(handle: str) -> str:
    """Accept ``t_x``, ``t:t_x`` or a ``Task:t_x`` handle (D23-T3a)."""
    if handle.startswith("Task:"):
        return handle.split(":", 1)[1]
    return handle[2:] if handle.startswith("t:") else handle


def validate_decision_json(text: str) -> ValidationError | None:
    """Return the schema ``ValidationError`` for raw model output, or ``None`` if conformant.

    Reusable by ``InferenceClient.warmup(validator=...)`` so warm-up proves schema
    conformance, not merely JSON validity (next-gate T3).
    """
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return ValidationError.from_exception_data(
            "AgentDecision",
            [{"type": "value_error", "loc": ("json",), "input": text, "ctx": {"error": str(exc)}}],
        )
    try:
        AgentDecision.model_validate(data)
    except ValidationError as exc:
        return exc
    return None


KNOWN_ACTION_TYPES = frozenset(
    {"MOVE_TO", "SPEAK_TO", "INTERACT_WITH", "BEGIN_TASK", "COMPLETE_TASK", "WAIT"}
)

# D41-T7: only these INTERACT_WITH verbs have a write mapping (TAKE -> item_claim,
# GIVE -> transfer_item + settle_debt). The schema/prompt keep the wider literal; anything else
# is a repairable validation rejection, never a run-aborting NotImplementedError.
SUPPORTED_INTERACT_VERBS = frozenset({"TAKE", "GIVE"})

CYPHER_TOKENS = (
    "MATCH",
    "MERGE",
    "SET",
    "CALL",
    "CREATE",
    "DELETE",
    "DETACH",
    "RETURN",
    "WITH",
    "UNWIND",
    "FOREACH",
    "LOAD CSV",
    "CYPHER",
)


# D23-T3a: the renderer emits ``a:``/``l:`` for agents/places and the prefixed key for items and
# tasks (``ITEM i:i_mieszec``, ``TASK t:t_seed_debt``). The normalisation is value-preserving: it
# strips exactly those four prefixes, never invents a key, and an unknown key is still rejected.
_HANDLE_PREFIXES = ("a:", "l:", "i:", "t:")
_HANDLE_LABELS = {"a:": "Agent", "l:": "Location"}


def resolve_handle(handle: str, ctx: GraphContext) -> GraphNode | None:
    """Resolve a rendered handle (``a:kael``, ``l:karczma``, ``i:i_noz``, ``t:t_seed_debt``)."""
    label = _HANDLE_LABELS.get(handle[:2])
    key = handle[2:] if handle[:2] in _HANDLE_PREFIXES else handle
    for node in ctx.nodes:
        if node.key == key and (label is None or node.label == label):
            return node
    return None


def _decision_text(decision: AgentDecision) -> str:
    parts = [decision.rationale, decision.dialogue or "", getattr(decision.action, "rationale", "")]
    parts += [p.statement for p in decision.memory_proposals]
    return "\n".join(parts)


class GrammarValidator:
    """Gate (a): UTF-8 body → exactly one JSON value → ``AgentDecision`` → context match."""

    def validate(
        self,
        text: str,
        *,
        context_id: UUID,
        agent_id: str,
        attempt: int = 1,
    ) -> ValidationResult:
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return ValidationResult.fail(
                stage=ValidationStage.JSON_PARSE,
                code=ErrorCode.E_JSON_PARSE,
                message="output is not valid JSON",
                repair_hint="emit exactly one JSON object matching the AgentDecision schema",
                attempt=attempt,
                agent_id=agent_id,
            )

        if not isinstance(data, dict):
            return ValidationResult.fail(
                stage=ValidationStage.SCHEMA,
                code=ErrorCode.E_SCHEMA_TYPE,
                message="top-level JSON value must be an object",
                repair_hint="emit a single JSON object",
                attempt=attempt,
                agent_id=agent_id,
            )

        action = data.get("action")
        action_type = action.get("type") if isinstance(action, dict) else None
        if action_type not in KNOWN_ACTION_TYPES:
            return ValidationResult.fail(
                stage=ValidationStage.SCHEMA,
                code=ErrorCode.E_UNKNOWN_ACTION,
                message=f"unknown action type {action_type!r}",
                json_pointer="/action/type",
                offending_value=action_type,
                repair_hint="use one of MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, WAIT",
                attempt=attempt,
                agent_id=agent_id,
            )

        try:
            decision = AgentDecision.model_validate(data)
        except ValidationError as exc:
            code = ErrorCode.E_SCHEMA_TYPE
            first: Any = exc.errors()[0] if exc.errors() else {}
            if first.get("type") == "missing":
                code = ErrorCode.E_SCHEMA_MISSING_FIELD
            elif first.get("type") in {"enum", "literal_error"}:
                code = ErrorCode.E_SCHEMA_ENUM
            return ValidationResult.fail(
                stage=ValidationStage.SCHEMA,
                code=code,
                message=str(first.get("msg", "schema validation failed")),
                json_pointer=".".join(str(p) for p in first.get("loc", ())),
                offending_value=first.get("input"),
                repair_hint="fix the reported field; all ids must exist in the EGO-SUBGRAPH",
                attempt=attempt,
                agent_id=agent_id,
            )

        if decision.context_id != context_id:
            return ValidationResult.fail(
                stage=ValidationStage.POLICY,
                code=ErrorCode.E_CONTEXT_STALE,
                message="context_id does not match the supplied AgentContext",
                json_pointer="/context_id",
                offending_value=str(decision.context_id),
                repair_hint="echo the context_id you were given",
                attempt=attempt,
                agent_id=agent_id,
            )

        return ValidationResult.pass_(decision)


class SemanticValidator:
    """Gates (b)+(c): references, self-target, Cypher leak, write-set confinement."""

    def validate(
        self,
        decision: AgentDecision,
        ctx: GraphContext,
        *,
        agent_id: str,
        attempt: int = 1,
        expected_graph_version: int | None = None,
    ) -> ValidationResult:
        for field in self._self_target_fields(decision):
            if getattr(decision.action, field, None) == f"a:{agent_id}":
                return self._fail(
                    ErrorCode.E_SELF_TARGET,
                    f"/action/{field}",
                    f"a:{agent_id}",
                    "an agent cannot target itself",
                    attempt=attempt,
                    agent_id=agent_id,
                )

        for field, node_label in self._reference_fields(decision):
            handle = getattr(decision.action, field, None)
            if handle is None:
                continue
            node = resolve_handle(handle, ctx)
            if node is None:
                return self._fail(
                    ErrorCode.E_REF_UNKNOWN_NODE,
                    f"/action/{field}",
                    handle,
                    "every id must exist in the EGO-SUBGRAPH; never invent ids",
                    attempt=attempt,
                    agent_id=agent_id,
                )
            if node_label and node.label != node_label:
                return self._fail(
                    ErrorCode.E_REF_UNKNOWN_NODE,
                    f"/action/{field}",
                    handle,
                    f"expected a {node_label} node",
                    attempt=attempt,
                    agent_id=agent_id,
                )

        # D41-T7: the schema/prompt still allow OPEN|READ|USE|DESTROY, but only TAKE/GIVE have
        # a write mapping. Reject the rest as a normal repairable validation failure.
        action = decision.action
        if isinstance(action, InteractWith) and action.verb not in SUPPORTED_INTERACT_VERBS:
            return self._fail(
                ErrorCode.E_VERB_UNSUPPORTED,
                "/action/verb",
                action.verb,
                "INTERACT_WITH supports only the verbs TAKE and GIVE",
                attempt=attempt,
                agent_id=agent_id,
            )

        # Task lifecycle: the model may only request a legal FSM transition (M5-T4).
        task_result = self._check_task_transition(decision, ctx, agent_id=agent_id, attempt=attempt)
        if task_result is not None:
            return task_result

        if any(token in _decision_text(decision).upper() for token in CYPHER_TOKENS):
            return self._fail(
                ErrorCode.E_CYPHER_LEAK,
                "/rationale",
                None,
                "no query-language tokens in any field",
                retryable=False,
                attempt=attempt,
                agent_id=agent_id,
            )

        if expected_graph_version is not None and ctx.graph_version != expected_graph_version:
            return self._fail(
                ErrorCode.E_CONTEXT_STALE,
                "/",
                ctx.graph_version,
                "graph changed since the snapshot; re-read before deciding",
                attempt=attempt,
                agent_id=agent_id,
            )

        return ValidationResult.pass_(decision)

    @staticmethod
    def _self_target_fields(decision: AgentDecision) -> tuple[str, ...]:
        action_type = decision.action.type
        if action_type == "SPEAK_TO":
            return ("target_agent_id",)
        return ()

    @staticmethod
    def _reference_fields(decision: AgentDecision) -> tuple[tuple[str, str | None], ...]:
        action_type = decision.action.type
        if action_type == "MOVE_TO":
            return (("target_location_id", "Location"),)
        if action_type == "SPEAK_TO":
            return (("target_agent_id", "Agent"),)
        if action_type == "INTERACT_WITH":
            return (("target_object_id", "Item"),)
        if action_type in {"BEGIN_TASK", "COMPLETE_TASK"}:
            return (("task_id", "Task"),)
        return ()

    @staticmethod
    def _check_task_transition(
        decision: AgentDecision,
        ctx: GraphContext,
        *,
        agent_id: str,
        attempt: int,
    ) -> ValidationResult | None:
        """Reject illegal task transitions before any write (open -> in_progress -> done|failed)."""
        action = decision.action
        if isinstance(action, BeginTask):
            task = next((n for n in ctx.nodes if n.key == strip_task_key(action.task_id)), None)
            if task is None:
                return None  # reference check reports E_REF_UNKNOWN_NODE
            if not can_transition(task.props.get("status", "open"), "in_progress"):
                return SemanticValidator._fail(
                    ErrorCode.E_TASK_ILLEGAL_TRANSITION,
                    "/action/task_id",
                    action.task_id,
                    "a task can only be started from status 'open'",
                    attempt=attempt,
                    agent_id=agent_id,
                )
        if isinstance(action, CompleteTask):
            task = next((n for n in ctx.nodes if n.key == strip_task_key(action.task_id)), None)
            if task is None:
                return None
            target = "done" if action.outcome == "SUCCESS" else "failed"
            if not can_transition(task.props.get("status", "open"), target):
                return SemanticValidator._fail(
                    ErrorCode.E_TASK_ILLEGAL_TRANSITION,
                    "/action/task_id",
                    action.task_id,
                    f"illegal task transition to {target}",
                    attempt=attempt,
                    agent_id=agent_id,
                )
        return None

    @staticmethod
    def _fail(
        code: ErrorCode,
        pointer: str,
        value: Any,
        hint: str,
        *,
        attempt: int,
        agent_id: str,
        retryable: bool = True,
    ) -> ValidationResult:
        return ValidationResult.fail(
            stage=ValidationStage.SEMANTIC,
            code=code,
            message=code.value,
            json_pointer=pointer,
            offending_value=value,
            repair_hint=hint,
            retryable=retryable,
            attempt=attempt,
            agent_id=agent_id,
        )
