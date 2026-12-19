"""System 2 narrator: reflection/task proposals on a snapshot, off the tick's critical path.

Cadence: every ``every_n_ticks`` ticks or after ``facts_threshold`` new facts. The tick loop never
awaits this — :meth:`MemorySynthesizer.maybe_spawn` returns a task immediately. Every proposal is
validated (world-truth writes are refused) and committed through the gatekeeper like any other
turn; there is no direct write path.
"""

from __future__ import annotations

import asyncio
import json
import math
from typing import Any
from uuid import uuid4

from ..domain import (
    AgentDecision,
    ErrorCode,
    RejectedAttempt,
    System2Proposal,
    TurnRejected,
    ValidatedAction,
    WriteOutcome,
    redact,
    summarise_payload,
)
from ..graph.repository import GraphRepository
from ..graph.snapshot import GraphContext
from ..inference import InferenceClient, MockInference
from .context_builder import ContextBuilder
from .gatekeeper import S2_LEASE_OWNER, S2_TURN_NAMESPACE, TransactionGatekeeper

__all__ = ["MemorySynthesizer", "S2_SYSTEM_PROMPT", "validate_system2_proposal"]

S2_SYSTEM_PROMPT = (
    "Jesteś narratorem świata. Zwróć WYŁĄCZNIE jeden obiekt JSON System2Proposal. "
    "kind=TRUTH_FACT jest zabronione: światową prawdę ustanawia wyłącznie reguła systemowa. "
    "Nie sterujesz agentami — nie proponuj akcji, ruchów ani wypowiedzi."
)

S2_CONTRACT_HINT = (
    "\n\nKontrakt (dokładnie te pola, bez dodatkowych):\n"
    '{"schema_version":"1.0","proposal_id":"<uuid>","session_id":"<id>","produced_at_tick":0,'
    '"model_id":"narrator","kind":"REFLECTION|GLOBAL_EVENT|TASK_CREATION|RELATIONSHIP_DELTA",'
    '"scope":"AGENT|WORLD","agent_id":"<a:key lub null>","confidence":0.0,'
    '"summary":"<jedno zdanie>","evidence_keys":["f_..."],"status":"PROPOSED"}\n'
    "Zasady: kind=TRUTH_FACT jest zabronione; nie dodawaj pól takich jak type, action, target, "
    "expected_effects; evidence_keys opcjonalne, ale jeśli podane muszą istnieć w kontekście."
)

# kinds an agent-action proposal would use — refused explicitly, never mapped to REFLECTION
_FORBIDDEN_KINDS = {
    "ACTION",
    "ACTION_PROPOSAL",
    "SPEAK",
    "SPEAK_TO",
    "MOVE",
    "MOVE_TO",
    "WAIT",
    "TASK",
}


def _normalise_aliases(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalise only unambiguous field aliases; never invent a kind or an action (X2-T2c)."""
    data = dict(raw)
    if "type" in data and "kind" not in data:
        data["kind"] = data.pop("type")
    if "agent" in data and "agent_id" not in data:
        data["agent_id"] = data.pop("agent")
    if "t" in data and "produced_at_tick" not in data:
        data["produced_at_tick"] = data.pop("t")
    return data


def validate_system2_proposal(
    raw: dict[str, Any], *, evidence_keys: tuple[str, ...] = ()
) -> tuple[System2Proposal | None, str | None]:
    """Parse + policy-check an S2 proposal. Returns ``(proposal, error)``."""
    data = _normalise_aliases(raw)
    kind = str(data.get("kind") or "")
    if kind == "TRUTH_FACT":
        return None, "E_TRUTH_FACT_FORBIDDEN"
    if kind.upper() in _FORBIDDEN_KINDS:
        # The narrator tried to steer an agent; that is not a reflection and is never remapped.
        return None, "E_S2_ACTION_FORBIDDEN"

    payload = dict(data)
    payload.setdefault("schema_version", "1.0")
    payload.setdefault("proposal_id", str(uuid4()))
    payload.setdefault("session_id", "unknown")
    payload.setdefault("produced_at_tick", 0)
    payload.setdefault("model_id", "system2")
    payload.setdefault("scope", "AGENT")
    payload.setdefault("confidence", 0.5)
    payload.setdefault("summary", "")
    payload.setdefault("kind", "REFLECTION")
    payload.setdefault("evidence_keys", list(evidence_keys))
    try:
        return System2Proposal.model_validate(payload), None
    except Exception as exc:  # pydantic ValidationError
        return None, f"E_SCHEMA_TYPE: {exc}"


class MemorySynthesizer:
    def __init__(
        self,
        *,
        repository: GraphRepository,
        gatekeeper: TransactionGatekeeper,
        inference: InferenceClient | MockInference,
        session_id: str,
        every_n_ticks: int = 10,
        facts_threshold: int = 20,
        context_builder: ContextBuilder | None = None,
        capture_rejections: bool = False,
        rejection_excerpt_chars: int = 0,
    ) -> None:
        self.repository = repository
        self.gatekeeper = gatekeeper
        self.inference = inference
        self.session_id = session_id
        self.every_n_ticks = every_n_ticks
        self.facts_threshold = facts_threshold
        self._last_tick = -1
        self._facts_seen = 0
        self._running = False
        self.builder = context_builder or ContextBuilder()  # S2 budget chosen by mode
        self.committed: list[System2Proposal] = []
        self.rejected: list[str] = []
        self.errors: list[str] = []
        self.calls = 0  # real generate() calls
        self.skipped = 0  # cadence skips / busy skips (not calls, not rejections)
        self.rejection_reasons: dict[str, int] = {}
        self.last_rejection: RejectedAttempt | None = None
        self.last_committed: str | None = None  # id/kind/redacted summary of the accepted proposal
        self.last_error: str | None = None
        # D34-T2: honest commit accounting. ``replayed`` counts S2 proposals whose commit hit the
        # idempotency ledger (no write); ``commit_outcomes``/``last_outcome`` keep the real
        # WriteOutcomes as audit evidence.
        self.replayed = 0
        self.last_outcome: WriteOutcome | None = None
        self.commit_outcomes: list[WriteOutcome] = []
        self._hint_cache: str | None = None
        self.capture_rejections = capture_rejections
        self.rejection_excerpt_chars = rejection_excerpt_chars if capture_rejections else 0

    def should_run(self, tick: int, *, new_facts: int = 0) -> bool:
        if tick <= self._last_tick:
            return False
        self._facts_seen += new_facts
        return tick % self.every_n_ticks == 0 or self._facts_seen >= self.facts_threshold

    def maybe_spawn(self, tick: int, *, agent_key: str) -> asyncio.Task[None] | None:
        """Schedule reflection without blocking the caller (the tick loop never awaits this)."""
        if self._running:
            self.skipped += 1
            return None
        if not self.should_run(tick):
            self.skipped += 1
            return None
        self._running = True  # set before scheduling; the coroutine starts on the next loop turn
        task = asyncio.create_task(self._run_silently(tick, agent_key=agent_key))
        task.add_done_callback(self._retrieve_exception)
        return task

    def _retrieve_exception(self, task: asyncio.Task[None]) -> None:
        """Never leave an unretrieved task exception behind."""
        self._running = False
        if task.cancelled():
            return
        exc = task.exception()
        if exc is not None:
            self.errors.append(repr(exc))

    async def _run_silently(self, tick: int, *, agent_key: str) -> None:
        self._running = True
        try:
            await self.run(tick, agent_key=agent_key)
        finally:
            self._running = False

    async def run(self, tick: int, *, agent_key: str) -> System2Proposal | None:
        self._last_tick = tick
        self.calls += 1

        # D36-T4: S2 sees never more than the reflecting agent: same ACL as S1 TurnRunner.
        # LOCATION nodes are admitted only through the D36-T3 location branch in the Cypher filter.
        ctx = await self.repository.ego_subgraph(
            agent_key,
            tick,
            depth=2,
            allowed_visibility=("PUBLIC",),
            group_keys=(),
        )

        built = self.builder.build(ctx, agent_key=agent_key, mode="S2")
        try:
            outcome = await self.inference.generate(
                [
                    {"role": "system", "content": S2_SYSTEM_PROMPT + await self._contract_hint()},
                    {"role": "user", "content": built.text},
                ],
                json_schema=System2Proposal.model_json_schema(mode="validation"),
                seed=tick,
            )
        except Exception as exc:
            self._reject(1, type(exc).__name__, str(exc), None)
            return None
        try:
            raw = json.loads(outcome.content)
        except json.JSONDecodeError:
            self._reject(1, "E_JSON_PARSE", "proposal is not valid JSON", outcome.content)
            return None

        # Evidence policy: if the model names evidence it must resolve in the snapshot; a model
        # that names none is not backfilled from the snapshot (D36-T4) -> empty evidence, which
        # keeps ``validate_system2_proposal``'s contract.
        claimed = tuple(str(k) for k in (raw.get("evidence_keys") or ()))
        if claimed and not self._evidence_resolves(claimed, ctx):
            self._reject(
                1, "E_EVIDENCE_UNRESOLVED", "evidence keys are not in the snapshot", outcome.content
            )
            return None
        proposal, error = validate_system2_proposal(raw, evidence_keys=claimed)
        if proposal is None:
            self._reject(1, error or "E_UNKNOWN", "proposal failed schema/policy", outcome.content)
            return None

        # D38-T1/T2/T3: dispatch by proposal kind with the snapshot and reflecting agent. A
        # refusal is typed and must happen before any turn is constructed or committed.
        try:
            actions = validated_actions_for(proposal, ctx=ctx, agent_key=agent_key)
        except TurnRejected as exc:
            self._reject(1, exc.code.value, f"proposal refused: {proposal.kind}", None)
            return None

        # Commit through the gatekeeper using the S2 reflection action — never a direct write.
        decision = AgentDecision(
            decision_id=uuid4(),
            session_id=self.session_id,
            tick_id=tick,
            agent_id=agent_key,
            context_id=uuid4(),
            action=_reflection_action(proposal.summary),
            rationale=proposal.summary[:200] or "reflection",
        )
        try:
            # D34-T3 policy: the S2 task takes its own fresh snapshot above and commits with
            # ``strict_graph_version=False`` so a legitimate S2 write still lands after the tick
            # sealed and the graph advanced; per-node optimistic ``expected_versions`` guards are
            # untouched. System 2 uses its own turn namespace and lease owner (D34-T1).
            result = await self.gatekeeper.commit_turn(
                ctx,
                decision,
                actions=actions,
                strict_graph_version=False,
                turn_namespace=S2_TURN_NAMESPACE,
                lease_owner=S2_LEASE_OWNER,
            )
        except TurnRejected as exc:
            self._reject(1, exc.code.value, f"gatekeeper: {exc.code.value}", None)
            return None
        except Exception as exc:
            self._reject(1, "E_COMMIT_REJECTED", f"gatekeeper: {type(exc).__name__}", None)
            return None

        write_outcome, replayed = _commit_outcome(result)
        if replayed:
            self.replayed += 1
            if write_outcome is not None:
                self.last_outcome = write_outcome
            return None
        if write_outcome is not None:
            self.commit_outcomes.append(write_outcome)
            self.last_outcome = write_outcome

        proposal = proposal.model_copy(update={"status": "VALIDATED"})
        self.committed.append(proposal)
        # Observability for the accepted proposal (X2-T5.1): identifier + kind + a redacted,
        # bounded summary. Never the raw payload, prompt, headers or keys.
        self.last_committed = (
            f"{proposal.proposal_id} kind={proposal.kind} summary={redact(proposal.summary)[:512]}"
        )
        return proposal

    def _reject(self, attempt: int, code: str, detail: str, payload: str | None) -> None:
        """Record why an S2 proposal was refused (X2-T2b), with a redacted excerpt when enabled."""
        # histogram keys must be short codes, not whole validation messages
        symbolic = code.split(":", 1)[0].strip()
        self.rejected.append(symbolic)
        self.rejection_reasons[symbolic] = self.rejection_reasons.get(symbolic, 0) + 1
        self.last_error = f"{code}: {detail}"
        self.last_rejection = RejectedAttempt(
            attempt=attempt,
            error_code=code,
            error_detail=detail[:400],
            **summarise_payload(payload, excerpt_chars=self.rejection_excerpt_chars),
        )

    async def _contract_hint(self) -> str:
        """Send the S2 contract when the provider cannot enforce a schema (X2-T2c)."""
        if self._hint_cache is not None:
            return self._hint_cache
        self._hint_cache = ""
        probe = getattr(self.inference, "probe", None)
        if probe is not None:
            try:
                caps = await probe()
            except Exception:
                caps = None
            if caps is not None and not getattr(caps, "supports_json_schema", False):
                self._hint_cache = S2_CONTRACT_HINT
        return self._hint_cache

    @staticmethod
    def _evidence_resolves(keys: tuple[str, ...], ctx: GraphContext) -> bool:
        """An S2 proposal is only admissible if every key it cites exists in the snapshot."""
        known = {n.key for n in ctx.nodes}
        return bool(keys) and all(k in known for k in keys)


def _commit_outcome(result: Any) -> tuple[WriteOutcome | None, bool]:
    """Extract ``(WriteOutcome | None, replayed)`` from a gatekeeper result.

    The real gatekeeper returns a ``TurnResult`` wrapping a ``WriteOutcome``; older test stubs may
    return ``None`` (a successful non-replay commit) or a bare outcome-like object.
    """
    if result is None:
        return None, False
    candidate = getattr(result, "outcome", None)
    if candidate is None:
        candidate = result
    outcome: WriteOutcome | None = candidate if isinstance(candidate, WriteOutcome) else None
    if outcome is None and isinstance(result, WriteOutcome):
        outcome = result
    replayed = bool(getattr(candidate, "replayed", False))
    return outcome, replayed


def _reflection_action(summary: str) -> Any:
    from ..domain import WaitAction

    return WaitAction(type="WAIT", duration_ticks=1, rationale=(summary or "reflection")[:600])


def _delta_from_payload(payload: dict[str, Any], field: str) -> float:
    """Validate one relationship delta: finite number in ``[-1, 1]``, never a bool."""
    raw = payload.get(field)
    if raw is None:
        raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
    value = float(raw)
    if not math.isfinite(value) or value < -1.0 or value > 1.0:
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
    return value


def _target_from_payload(
    payload: dict[str, Any], *, ctx: GraphContext | None, agent_key: str
) -> str:
    """Target must be a different Agent node present in the S2 snapshot (C03, R3)."""
    raw = payload.get("target_key")
    if raw is None:
        raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
    if not isinstance(raw, str) or not raw:
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
    if raw == agent_key:
        raise TurnRejected(ErrorCode.E_SELF_TARGET)
    if ctx is None:
        raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)
    if raw not in {node.key for node in ctx.nodes if node.label == "Agent"}:
        raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)
    return raw


def _reason_from_payload(payload: dict[str, Any]) -> str:
    raw = payload.get("reason")
    if raw is None:
        raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
    if not isinstance(raw, str) or len(raw) > 400:
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
    return raw


def validated_actions_for(
    proposal: System2Proposal, *, ctx: GraphContext | None, agent_key: str
) -> tuple[ValidatedAction, ...]:
    """Dispatch an S2 proposal by kind with no silent collapse (D38-T1/T2/T3)."""
    if proposal.scope != "AGENT":
        # No world snapshot exists: a WORLD proposal is refused typed, never treated as AGENT.
        raise TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)
    if proposal.agent_id is not None and proposal.agent_id != agent_key:
        raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)

    if proposal.kind == "REFLECTION":
        return (ValidatedAction(kind="reflect", params={"summary": proposal.summary[:400]}),)
    if proposal.kind == "TRUTH_FACT":
        raise TurnRejected(ErrorCode.E_TRUTH_FACT_FORBIDDEN)
    if proposal.kind in {"TASK_CREATION", "GLOBAL_EVENT"}:
        raise TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)
    if proposal.kind == "RELATIONSHIP_DELTA":
        payload: dict[str, Any] = proposal.payload
        target_key = _target_from_payload(payload, ctx=ctx, agent_key=agent_key)
        trust_delta = _delta_from_payload(payload, "trust_delta")
        affinity_delta = _delta_from_payload(payload, "affinity_delta")
        reason = _reason_from_payload(payload)
        return (
            ValidatedAction(
                kind="change_relation",
                params={
                    "target_key": target_key,
                    "trust_delta": trust_delta,
                    "affinity_delta": affinity_delta,
                    "reason": reason,
                },
            ),
        )
    raise TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)
