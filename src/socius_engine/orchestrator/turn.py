"""Turn pipeline: retrieve → context → infer → validate (+repair) → commit → dispatch.

One ``ACTIVE`` agent turn, in the tick's deterministic order. The LLM output is only a proposal:
it is normalised for identity fields, validated by ``GrammarValidator`` + ``SemanticValidator``,
and committed through ``TransactionGatekeeper``. On exhausted retries the turn degrades to a
deterministic ``WAIT`` with **no graph write**.

The public import surface stays here; cohesive helpers live in ``turn_envelope`` (envelope
normalisation), ``prompt_assembly`` (message/repair text assembly), ``turn_repair`` (failure
diagnostics), ``turn_player`` (human participant validation) and ``turn_models`` (containers).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any
from uuid import uuid4

from ..domain import (
    AgentDecision,
    AgentTurnReport,
    CognitiveState,
    ConflictPolicy,
    ErrorCode,
    IntentAction,
    IntentRule,
    MoveTo,
    ObservationEvent,
    RejectedAttempt,
    TurnRejected,
    ValidationResult,
    summarise_payload,
)
from ..domain.ontology import find_route, route_edges_from_graph_edges
from ..graph.retriever import GraphRAGRetriever
from ..graph.snapshot import GraphContext
from ..inference.capabilities import CapabilityError
from ..inference.client import InferenceClient
from ..inference.errors import InferenceClientError
from ..inference.mock import MockInference
from ..simulation import derive_seed
from .context_builder import ContextBuilder
from .executor import ActionExecutor
from .gatekeeper import TransactionGatekeeper
from .intent_rules import default_intent_rules
from .prompt_assembly import (
    QUESTION_ANSWER_CLAUSE,
    REPEAT_REPAIR_HINT,
    STRUCTURED_HINT_TEXT,
    SYSTEM_PROMPT,
    build_turn_messages,
    conflict_retry_messages,
    repeat_repair_prompt,
)
from .turn_constants import (
    DIALOGUE_SIMILARITY_THRESHOLD,
    INTERACTIVE_MAX_ATTEMPTS,
    MAX_ATTEMPTS,
    MAX_DECISION_TOKENS,
    REPEAT_WINDOW_TICKS,
    TRANSPORT_CAUSE_CHARS,
)
from .turn_envelope import (
    _is_repeat,
    action_field_names,
    coerce_action_shape,
    normalise_action_envelope,
    normalise_decision_payload,
    normalise_dialogue,
    repair_residual_shapes,
)
from .turn_models import PlayerValidation, PreparedTurn, TurnResult
from .turn_player import TurnPlayerMixin
from .turn_repair import (
    EMPTY_RESPONSE_DETAIL_TEMPLATE,
    EMPTY_RESPONSE_RETRY_TEMPLATE,
    _conflict_detail,
    _conflict_repair_note,
    _is_empty_response,
    _parse_failure_detail,
    _repair_instruction,
    transport_cause_text,
)
from .validators import (
    KNOWN_ACTION_TYPES,
    GrammarValidator,
    SemanticValidator,
    _location_of,
    resolve_handle,
    resolve_intent_decision,
)

__all__ = [
    "PlayerValidation",
    "_REPEAT_REPAIR_HINT",
    "_REPEAT_WINDOW_TICKS",
    "_repair_instruction",
    "PreparedTurn",
    "TurnResult",
    "TurnRunner",
    "INTERACTIVE_MAX_ATTEMPTS",
    "MAX_ATTEMPTS",
    "MAX_DECISION_TOKENS",
    "DIALOGUE_SIMILARITY_THRESHOLD",
    "SYSTEM_PROMPT",
    "QUESTION_ANSWER_CLAUSE",
    "action_field_names",
    "normalise_action_envelope",
    "normalise_decision_payload",
    "normalise_dialogue",
]

# Compatibility names re-exported on the facade; tests and session manifest callers patch these
# module globals, so the turn loop reads the module-level names (not the helper module globals).
_REPEAT_WINDOW_TICKS = REPEAT_WINDOW_TICKS
_REPEAT_REPAIR_HINT = REPEAT_REPAIR_HINT
_TRANSPORT_CAUSE_CHARS = TRANSPORT_CAUSE_CHARS


class TurnRunner(TurnPlayerMixin):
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
        # D94-D3: a Player referenced by the recent events/observations is added to the snapshot
        # (read-only) so validation can target it and its line renders as GRACZ, not a raw key.
        ctx = await self._with_player_nodes(ctx, event_rows)
        hint = await self._structured_hint()
        repository = getattr(self.retriever, "repository", None)
        routes_reader = getattr(repository, "routes", None)
        if callable(routes_reader):
            routes = tuple(await routes_reader())
        else:
            routes = route_edges_from_graph_edges(ctx.edges)
        # D93 follow-up: world-wide key -> true-name directory feeds observer-scoped redaction,
        # so a stranger's true name cannot leak via model-authored summaries. Optional on fakes.
        directory_reader = getattr(repository, "agent_names", None)
        agent_directory = await directory_reader() if callable(directory_reader) else None
        if self.context_renderer is not None:
            built = self.context_renderer(ctx)
        else:
            built = self.context_builder.build(
                ctx,
                agent_key=agent_id,
                tasks=tasks,
                events=event_rows,
                routes=routes,
                agent_directory=agent_directory,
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
            agent_directory=agent_directory,
            messages=build_turn_messages(SYSTEM_PROMPT, hint, built.text),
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
        one leaves the reference untouched. D95-D2: a decision-level ``dialogue`` carried on a
        non-``SPEAK_TO`` action is gated by the same window (the words are still spoken).
        """
        action = payload.get("action")
        if not isinstance(action, dict):
            return None
        if action.get("type") == "SPEAK_TO":
            dialogue = str(action.get("dialogue") or "").strip()
        else:
            raw_dialogue = payload.get("dialogue")
            if not isinstance(raw_dialogue, str) or not raw_dialogue.strip():
                return None
            dialogue = raw_dialogue.strip()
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
        """Delegate envelope shape coercion to the cohesive envelope module."""
        return coerce_action_shape(payload, inferred=inferred, unwrapped=unwrapped)

    @staticmethod
    def _repair_target_display_name(
        payload: dict[str, Any],
        *,
        ctx: GraphContext,
        agent_id: str,
        directory: Mapping[str, str] | None,
    ) -> tuple[dict[str, Any], int]:
        """D95-D3.3: resolve a display name/claim used as ``target_agent_id`` to its unique key.

        Only a target that does not already resolve to a node in the snapshot is considered, and
        only when exactly one prompt-visible Agent/Player carries that observer-scoped display
        name (D93 map). Ambiguous or unknown values stay untouched so the semantic validator's
        typed refusal (with candidate keys in the hint) fires unchanged.
        """
        action = payload.get("action")
        if not isinstance(action, dict) or action.get("type") not in {
            "SPEAK_TO",
            "PAY_GOLD",
            "PROPOSE_PARTNERSHIP",
            "ACCEPT_PARTNERSHIP",
            "DECLINE_PARTNERSHIP",
        }:
            return payload, 0
        raw_target = action.get("target_agent_id")
        if not isinstance(raw_target, str) or not raw_target.strip():
            return payload, 0
        if resolve_handle(raw_target, ctx) is not None:
            return payload, 0
        resolved = ContextBuilder.resolve_display_target(
            raw_target, agent_key=agent_id, ctx=ctx, agent_directory=directory
        )
        if resolved is None:
            return payload, 0
        repaired_action = dict(action)
        repaired_action["target_agent_id"] = resolved
        repaired_payload = dict(payload)
        repaired_payload["action"] = repaired_action
        return repaired_payload, 1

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
            # A compact example with the closed action shapes beats a 2 kB schema for small models.
            self._schema_hint = STRUCTURED_HINT_TEXT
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
                appended_speech={
                    key: str(decision.dialogue or "")[:400]
                    for key in getattr(committed, "appended_speech", ())
                },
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
        # D95-D3: deterministic residual-shape repair applications + display-name target repairs.
        repair_histogram: dict[str, int] = {}
        target_name_repairs = 0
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
                        f"{ErrorCode.E_EMPTY_RESPONSE}: "
                        f"{EMPTY_RESPONSE_RETRY_TEMPLATE % {'decision_budget': decision_budget}}"
                    )
                    continue
                if _is_empty_response(exc):
                    # Still empty after the larger-budget retry: name it instead of reporting a
                    # generic InferenceClientError, and degrade once (D20-T2).
                    code = ErrorCode.E_EMPTY_RESPONSE.value
                    detail = EMPTY_RESPONSE_DETAIL_TEMPLATE % {"decision_budget": decision_budget}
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
                            repair_applications=dict(sorted(repair_histogram.items())),
                            target_name_repairs=target_name_repairs,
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
                        repair_applications=dict(sorted(repair_histogram.items())),
                        target_name_repairs=target_name_repairs,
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
            overridden = counters_now.get("dialogue_overridden", 0)
            if overridden:
                repair_histogram["dialogue_overridden"] = (
                    repair_histogram.get("dialogue_overridden", 0) + overridden
                )
            repairs_now: dict[str, int] = {}
            payload = repair_residual_shapes(payload, repairs=repairs_now)
            for name, count in repairs_now.items():
                repair_histogram[name] = repair_histogram.get(name, 0) + count
            payload, repaired_target = self._repair_target_display_name(
                payload, ctx=ctx, agent_id=agent_id, directory=prepared.agent_directory
            )
            target_name_repairs += repaired_target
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
                                        f"{built_text}\n\n"
                                        f"{repeat_repair_prompt(attempt, max_attempts, _REPEAT_REPAIR_HINT)}"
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
                    repair_applications=dict(sorted(repair_histogram.items())),
                    target_name_repairs=target_name_repairs,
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
                retry_messages = conflict_retry_messages(fresh.messages, note)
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
                    repair_applications=dict(sorted(repair_histogram.items())),
                    target_name_repairs=target_name_repairs,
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
                repair_applications=dict(sorted(repair_histogram.items())),
                target_name_repairs=target_name_repairs,
                appended_speech={
                    key: str(decision.dialogue or "")[:400]
                    for key in getattr(committed, "appended_speech", ())
                },
                dropped_proposals=dropped_proposals_count,
                dropped_proposal_reasons=dropped_proposal_reasons,
                finish_reason=last_finish_reason,
                **prompt_facts,
            ),
            decision=decision,
            graph_version_after=committed.outcome.graph_version_after,
            command=command,
        )
