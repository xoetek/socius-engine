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
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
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
from ..domain.day_clock import (
    NARRATOR_CREATED_BY,
    NARRATOR_MAX_OPEN,
    TICKS_PER_DAY,
    is_open_narrator_task,
    validate_ticks_per_day,
)
from ..domain.prompts_pl import S2_SYSTEM_PROMPT, bound_s2_summary
from ..domain.prompts_pl import (
    render_s2_contract_hint as _render_s2_contract_hint,
)
from ..graph.repository import GraphRepository
from ..graph.snapshot import GraphContext
from ..inference import InferenceClient, MockInference
from .context_builder import ContextBuilder
from .gatekeeper import S2_LEASE_OWNER, S2_TURN_NAMESPACE, TransactionGatekeeper

__all__ = ["MemorySynthesizer", "S2_SYSTEM_PROMPT", "validate_system2_proposal"]

S2_CONTRACT_HINT = _render_s2_contract_hint(TICKS_PER_DAY)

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


def _kind_label(value: Any) -> str:
    """D79-T2: return a non-empty stripped kind label, else ``"UNKNOWN"``."""
    if isinstance(value, str):
        label = value.strip()
        if label:
            return label
    return "UNKNOWN"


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


@dataclass(frozen=True)
class _StagedS2:
    """D47-T2: validated S2 work waiting for the next tick barrier commit."""

    proposal: System2Proposal
    actions: tuple[ValidatedAction, ...]
    decision: AgentDecision
    agent_key: str
    ctx: GraphContext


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
        ticks_per_day: int = TICKS_PER_DAY,
    ) -> None:
        # D57: validate the configurable day clock fail-closed before any state is built.
        self.ticks_per_day = validate_ticks_per_day(ticks_per_day)
        self.repository = repository
        self.gatekeeper = gatekeeper
        self.inference = inference
        self.session_id = session_id
        self.every_n_ticks = every_n_ticks
        self.facts_threshold = facts_threshold
        self._last_tick = -1
        self._facts_seen = 0
        # D91-D2: deterministic rotation over sorted located agents across cadence spawns;
        # the last selected agent key is the cursor (a fresh cursor starts at the sorted head).
        self._last_s2_agent: str | None = None
        self._running = False
        self.builder = context_builder or ContextBuilder(
            ticks_per_day=self.ticks_per_day
        )  # S2 budget chosen by mode
        self.committed: list[System2Proposal] = []
        self.rejected: list[str] = []
        self.errors: list[str] = []
        self.calls = 0  # real generate() calls
        self.skipped = 0  # cadence skips / busy skips (not calls, not rejections)
        # D47-T2: barrier skips (no staged S2 action at the tick barrier) are counted apart from
        # cadence/busy skips; TickEngine folds both into report.system2_skipped.
        self.barrier_skipped = 0
        self._staged: _StagedS2 | None = None
        self.rejection_reasons: dict[str, int] = {}
        # D79-T2: per-kind counts of every rejected S2 attempt (UNKNOWN when no kind is known).
        self.rejected_by_kind: dict[str, int] = {}
        # D62-D2: guard-keyed counts of S2 commit conflicts; TickEngine folds the per-tick delta
        # into TickReport.conflicts.
        self.conflict_counts: dict[str, int] = {}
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
        self._task: asyncio.Task[None] | None = None
        self.capture_rejections = capture_rejections
        self.rejection_excerpt_chars = rejection_excerpt_chars if capture_rejections else 0

    def should_run(self, tick: int, *, new_facts: int = 0) -> bool:
        if tick <= self._last_tick:
            return False
        self._facts_seen += new_facts
        return tick % self.every_n_ticks == 0 or self._facts_seen >= self.facts_threshold

    def reset_for_replay(self) -> None:
        """D55 session rewind: cancel/clear tracked S2 work and reset all counters/state.

        Normal S2 behaviour is untouched unless this is explicitly called by a session rewind.
        """
        task = self._task
        self._task = None
        if task is not None and not task.done():
            task.cancel()
        self._running = False
        self._staged = None
        self._last_tick = -1
        self._facts_seen = 0
        self._last_s2_agent = None
        self.calls = 0
        self.skipped = 0
        self.barrier_skipped = 0
        self.committed.clear()
        self.rejected.clear()
        self.errors.clear()
        self.replayed = 0
        self.commit_outcomes.clear()
        self.rejection_reasons.clear()
        self.rejected_by_kind.clear()
        self.conflict_counts.clear()
        self.last_rejection = None
        self.last_committed = None
        self.last_error = None
        self.last_outcome = None

    @property
    def has_staged(self) -> bool:
        """True when a validated S2 action is waiting for the next tick barrier (D47-T2)."""
        return self._staged is not None

    def maybe_spawn(
        self,
        tick: int,
        *,
        agents: Sequence[str] = (),
        located: Sequence[str] | None = None,
        agent_key: str | None = None,
    ) -> asyncio.Task[None] | None:
        """Schedule reflection without blocking the caller (the tick loop never awaits this).

        D91-D2: rotates deterministically over the sorted located agent pool (falling back to the
        sorted full agent list when none is located). The legacy ``agent_key``-only call keeps a
        single-agent pool, so its rotation is a no-op.
        """
        if self._running or self._staged is not None:
            self.skipped += 1
            return None
        if not self.should_run(tick):
            self.skipped += 1
            return None
        pool = sorted(located) if located else sorted(agents)
        if not pool and agent_key:
            pool = [agent_key]
        if not pool:
            self.skipped += 1
            return None
        if self._last_s2_agent is None:
            key = pool[0]
        else:
            # Advance strictly past the last selected key in sorted cyclic order, so a
            # changing located set cannot repeat an agent before the cycle wraps.
            following = [agent for agent in pool if agent > self._last_s2_agent]
            key = following[0] if following else pool[0]
        self._last_s2_agent = key
        self._running = True  # set before scheduling; the coroutine starts on the next loop turn
        task = asyncio.create_task(self._run_silently(tick, agent_key=key))
        self._task = task
        task.add_done_callback(self._retrieve_exception)
        return task

    def _retrieve_exception(self, task: asyncio.Task[None]) -> None:
        """Never leave an unretrieved task exception behind."""
        if self._task is task:
            self._task = None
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
        """Infer + validate an S2 proposal and stage it for the next tick barrier (D47-T2).

        The async part ends here: no graph write happens in this coroutine. ``commit_staged`` is
        called by :meth:`TickEngine.run_tick` at the next tick's barrier, before the planner and
        the turn loop, so an S2 commit can never interleave with an S1 prepare→commit window.
        """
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

        # D93 follow-up: world-wide key -> true-name directory for observer-scoped redaction;
        # optional so repository fakes without ``agent_names`` keep working.
        directory_reader = getattr(self.repository, "agent_names", None)
        agent_directory = await directory_reader() if callable(directory_reader) else None
        built = self.builder.build(
            ctx, agent_key=agent_key, mode="S2", agent_directory=agent_directory
        )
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
            self._reject(1, type(exc).__name__, str(exc), None, kind=None)
            return None
        try:
            raw = json.loads(outcome.content)
        except json.JSONDecodeError:
            self._reject(
                1, "E_JSON_PARSE", "proposal is not valid JSON", outcome.content, kind=None
            )
            return None
        raw_kind = raw.get("kind") or raw.get("type")

        # Evidence policy: if the model names evidence it must resolve in the snapshot; a model
        # that names none is not backfilled from the snapshot (D36-T4) -> empty evidence, which
        # keeps ``validate_system2_proposal``'s contract.
        claimed = tuple(str(k) for k in (raw.get("evidence_keys") or ()))
        if claimed and not self._evidence_resolves(claimed, ctx):
            self._reject(
                1,
                "E_EVIDENCE_UNRESOLVED",
                "evidence keys are not in the snapshot",
                outcome.content,
                kind=raw_kind,
            )
            return None
        proposal, error = validate_system2_proposal(raw, evidence_keys=claimed)
        if proposal is None:
            self._reject(
                1,
                error or "E_UNKNOWN",
                "proposal failed schema/policy",
                outcome.content,
                kind=raw_kind,
            )
            return None

        # D47-T1: the narrator cap must be counted from the assignee's stored open tasks, so the
        # validator receives the rows read here (a read failure is a typed refusal, never a
        # silent cap bypass).
        open_tasks: tuple[Mapping[str, Any], ...] = ()
        if proposal.kind == "TASK_CREATION":
            loaded = await self._open_tasks_for_task_creation(proposal)
            if loaded is None:
                return None
            open_tasks = loaded

        # D38-T1/T2/T3 + D47-T1: dispatch by proposal kind with the snapshot and reflecting agent.
        # A refusal is typed and must happen before any turn is constructed or staged.
        try:
            actions = validated_actions_for(
                proposal,
                ctx=ctx,
                agent_key=agent_key,
                open_tasks=open_tasks,
                ticks_per_day=self.ticks_per_day,
            )
        except TurnRejected as exc:
            self._reject(
                1, exc.code.value, f"proposal refused: {proposal.kind}", None, kind=proposal.kind
            )
            return None

        # D47-T2: stage the decision identity + validated actions; the commit happens at the
        # next tick's barrier (MemorySynthesizer.commit_staged). D91-D3: one bounded reflection
        # summary is carried consistently by the action, decision rationale and observability.
        summary_text = (
            bound_s2_summary(proposal.summary)
            if proposal.kind == "REFLECTION"
            else proposal.summary
        )
        decision = AgentDecision(
            decision_id=uuid4(),
            session_id=self.session_id,
            tick_id=tick,
            agent_id=agent_key,
            context_id=uuid4(),
            action=_reflection_action(summary_text),
            rationale=summary_text[:200] or "reflection",
        )
        staged_proposal = proposal.model_copy(update={"status": "VALIDATED"})
        self._staged = _StagedS2(
            proposal=staged_proposal,
            actions=actions,
            decision=decision,
            agent_key=agent_key,
            ctx=ctx,
        )
        return staged_proposal

    async def _open_tasks_for_task_creation(
        self, proposal: System2Proposal
    ) -> tuple[Mapping[str, Any], ...] | None:
        """Read the proposed assignee's open tasks for the narrator cap (D47-T1)."""
        raw_assignee = proposal.payload.get("assignee")
        if not isinstance(raw_assignee, str) or not raw_assignee:
            # Let the typed payload validator decide missing vs type; no read is needed.
            return ()
        assignee = _strip_agent_handle(raw_assignee)
        reader = getattr(self.repository, "open_tasks", None)
        if not callable(reader):
            self._reject(1, "E_COMMIT_REJECTED", "open_tasks unavailable", None, kind=proposal.kind)
            return None
        try:
            rows = await reader(assignee, statuses=("open", "in_progress", "blocked"), limit=200)
        except TypeError:
            try:
                rows = await reader(assignee)
            except Exception as exc:
                self._reject(
                    1, "E_COMMIT_REJECTED", f"open_tasks: {exc!r}", None, kind=proposal.kind
                )
                return None
        except Exception as exc:
            self._reject(1, "E_COMMIT_REJECTED", f"open_tasks: {exc!r}", None, kind=proposal.kind)
            return None
        if rows is None:
            return ()
        return tuple(row for row in rows if isinstance(row, Mapping))

    async def commit_staged(self) -> System2Proposal | None:
        """Commit the staged S2 action at the tick barrier (D47-T2, D15 option 1).

        Called by ``TickEngine.run_tick`` first, before the day planner and the turn loop, with
        ``strict_graph_version=False`` (a later commit in the tick shares the snapshot version)
        and the unchanged ``s2`` namespace / ``s2-worker`` lease owner. An absent stage is a
        counted barrier skip. A refusal/failure is recorded and never aborts the tick.
        """
        staged = self._staged
        if staged is None:
            self.barrier_skipped += 1
            return None
        self._staged = None

        # Refresh the snapshot at the barrier so per-node optimistic guards use the current
        # versions; the validation snapshot stays authoritative for the already-validated action.
        ctx = staged.ctx
        try:
            fresh = await self.repository.ego_subgraph(
                staged.agent_key,
                staged.decision.tick_id,
                depth=2,
                allowed_visibility=("PUBLIC",),
                group_keys=(),
            )
            ctx = fresh
        except Exception:
            ctx = staged.ctx

        proposal = staged.proposal
        try:
            # D34-T3 policy: per-node ``expected_versions`` guards remain untouched; the
            # graph-version guard is non-strict because this is the tick's first commit and may
            # follow the snapshot tick. System 2 uses its own turn namespace and lease owner.
            result = await self.gatekeeper.commit_turn(
                ctx,
                staged.decision,
                actions=staged.actions,
                strict_graph_version=False,
                turn_namespace=S2_TURN_NAMESPACE,
                lease_owner=S2_LEASE_OWNER,
            )
        except TurnRejected as exc:
            if exc.guard:
                self.conflict_counts[exc.guard] = self.conflict_counts.get(exc.guard, 0) + 1
            detail = exc.describe() if exc.guard else f"gatekeeper: {exc.code.value}"
            self._reject(1, exc.code.value, detail, None, conflict=exc, kind=proposal.kind)
            return None
        except Exception as exc:
            self._reject(
                1,
                "E_COMMIT_REJECTED",
                f"gatekeeper: {type(exc).__name__}",
                None,
                kind=proposal.kind,
            )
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

        self.committed.append(proposal)
        # Observability for the accepted proposal (X2-T5.1): identifier + kind + a redacted,
        # bounded summary. D91-D3: the same 400-char bound as the stored Event, no 512 slice.
        self.last_committed = (
            f"{proposal.proposal_id} kind={proposal.kind} "
            f"summary={redact(bound_s2_summary(proposal.summary))}"
        )
        return proposal

    def _reject(
        self,
        attempt: int,
        code: str,
        detail: str,
        payload: str | None,
        *,
        conflict: TurnRejected | None = None,
        kind: str | None = None,
    ) -> None:
        """Record why an S2 proposal was refused (X2-T2b), with a redacted excerpt when enabled."""
        # histogram keys must be short codes, not whole validation messages
        symbolic = code.split(":", 1)[0].strip()
        self.rejected.append(symbolic)
        self.rejection_reasons[symbolic] = self.rejection_reasons.get(symbolic, 0) + 1
        # D79-T2: every rejection is also counted under its kind label (UNKNOWN when unknown).
        label = _kind_label(kind)
        self.rejected_by_kind[label] = self.rejected_by_kind.get(label, 0) + 1
        self.last_error = f"{code}: {detail}"
        self.last_rejection = RejectedAttempt(
            attempt=attempt,
            error_code=code,
            error_detail=detail[:400],
            # D62-D2: structured conflict tuple for the S2 commit refusal path.
            guard=conflict.guard if conflict is not None else None,
            node=conflict.node if conflict is not None else None,
            expected=conflict.expected if conflict is not None else None,
            actual=conflict.actual if conflict is not None else None,
            holder=conflict.holder if conflict is not None else None,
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
                # D57: the module symbol stays the default-20 hint (monkeypatchable); a
                # non-default clock renders its own bound.
                self._hint_cache = (
                    S2_CONTRACT_HINT
                    if self.ticks_per_day == TICKS_PER_DAY
                    else _render_s2_contract_hint(self.ticks_per_day)
                )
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
    replayed = bool(getattr(candidate, "replayed", False))
    return outcome, replayed


def _reflection_action(summary: str) -> Any:
    from ..domain import WaitAction

    bounded = bound_s2_summary(summary)
    return WaitAction(type="WAIT", duration_ticks=1, rationale=(bounded or "reflection")[:600])


def _strip_agent_handle(raw: str) -> str:
    """Accept the context's ``a:<key>`` handle or the bare ``<key>`` and return the node key."""
    return raw[2:] if raw.startswith("a:") and len(raw) > 2 else raw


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


def _task_creation_params(
    proposal: System2Proposal,
    *,
    ctx: GraphContext | None,
    open_tasks: Sequence[Mapping[str, Any]],
    ticks_per_day: int = TICKS_PER_DAY,
) -> dict[str, Any]:
    """Validate a ``TASK_CREATION`` payload (D47-T1, N1) and build the create_task params.

    Contract: ``{"title": str <= 80, "assignee": agent_key, "priority": int 0..10,
    "due_tick": int}`` with ``tick < due_tick <= tick + ticks_per_day`` (default
    ``TICKS_PER_DAY`` = 20); the assignee must be an Agent in the S2 snapshot and the assignee
    may have at most ``NARRATOR_MAX_OPEN`` open narrator-authored tasks. ``created_by`` is
    always ``"narrator"`` and the key is ``narrator:<tick>:<assignee>``.
    """
    tpd = validate_ticks_per_day(ticks_per_day)
    payload: dict[str, Any] = proposal.payload
    for field in ("title", "assignee", "priority", "due_tick"):
        if field not in payload or payload[field] is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)

    title = payload["title"]
    if not isinstance(title, str) or not title.strip() or len(title) > 80:
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

    raw_assignee = payload["assignee"]
    if not isinstance(raw_assignee, str) or not raw_assignee:
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
    assignee = _strip_agent_handle(raw_assignee)

    priority = payload["priority"]
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
    if priority < 0 or priority > 10:
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

    due_tick = payload["due_tick"]
    if isinstance(due_tick, bool) or not isinstance(due_tick, int):
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
    tick = ctx.tick if ctx is not None else proposal.produced_at_tick
    if due_tick <= tick or due_tick > tick + tpd:
        raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

    if ctx is None or assignee not in {node.key for node in ctx.nodes if node.label == "Agent"}:
        raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)

    open_narrator = sum(1 for row in open_tasks if is_open_narrator_task(row))
    if open_narrator >= NARRATOR_MAX_OPEN:
        raise TurnRejected(ErrorCode.E_TASK_CAP_EXCEEDED)

    return {
        "task_key": f"narrator:{tick}:{assignee}",
        "assignee": assignee,
        "title": title,
        "priority": priority,
        "due_tick": due_tick,
        "created_by": NARRATOR_CREATED_BY,
        "source": "system",
    }


def validated_actions_for(
    proposal: System2Proposal,
    *,
    ctx: GraphContext | None,
    agent_key: str,
    open_tasks: Sequence[Mapping[str, Any]] = (),
    ticks_per_day: int = TICKS_PER_DAY,
) -> tuple[ValidatedAction, ...]:
    """Dispatch an S2 proposal by kind with no silent collapse (D38-T1/T2/T3, D47-T1).

    ``ticks_per_day`` bounds ``TASK_CREATION.due_tick`` (default ``TICKS_PER_DAY`` = 20).
    """
    if proposal.scope != "AGENT":
        # No world snapshot exists: a WORLD proposal is refused typed, never treated as AGENT.
        raise TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)
    if proposal.agent_id is not None and proposal.agent_id != agent_key:
        raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)

    if proposal.kind == "REFLECTION":
        return (
            ValidatedAction(kind="reflect", params={"summary": bound_s2_summary(proposal.summary)}),
        )
    if proposal.kind == "TRUTH_FACT":
        raise TurnRejected(ErrorCode.E_TRUTH_FACT_FORBIDDEN)
    if proposal.kind == "GLOBAL_EVENT":
        # D47 N6: GLOBAL_EVENT stays refused typed; the contract hint no longer advertises it.
        raise TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)
    if proposal.kind == "TASK_CREATION":
        return (
            ValidatedAction(
                kind="create_task",
                params=_task_creation_params(
                    proposal,
                    ctx=ctx,
                    open_tasks=open_tasks,
                    ticks_per_day=ticks_per_day,
                ),
            ),
        )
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
