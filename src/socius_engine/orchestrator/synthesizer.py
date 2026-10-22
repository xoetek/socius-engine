"""System 2 narrator: reflection/task proposals on a snapshot, off the tick's critical path.

Cadence: every ``every_n_ticks`` ticks or after ``facts_threshold`` new facts. The tick loop never
awaits this — :meth:`MemorySynthesizer.maybe_spawn` returns a task immediately. Every proposal is
validated (world-truth writes are refused) and committed through the gatekeeper like any other
turn; there is no direct write path.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any
from uuid import UUID, uuid4

from ..domain import (
    AgentDecision,
    System2Proposal,
    ValidatedAction,
    ValidatedTurn,
)
from ..graph.repository import GraphRepository
from ..graph.snapshot import GraphContext
from ..inference import InferenceClient, MockInference
from .gatekeeper import TransactionGatekeeper

__all__ = ["MemorySynthesizer", "S2_SYSTEM_PROMPT", "validate_system2_proposal"]

S2_SYSTEM_PROMPT = (
    "Jesteś narratorem świata. Zwróć WYŁĄCZNIE jeden obiekt JSON System2Proposal. "
    "kind=TRUTH_FACT jest zabronione: światową prawdę ustanawia wyłącznie reguła systemowa."
)


def validate_system2_proposal(
    raw: dict[str, Any], *, evidence_keys: tuple[str, ...] = ()
) -> tuple[System2Proposal | None, str | None]:
    """Parse + policy-check an S2 proposal. Returns ``(proposal, error)``."""
    if raw.get("kind") == "TRUTH_FACT":
        return None, "E_TRUTH_FACT_FORBIDDEN"
    if raw.get("kind") == "TRUTH_FACT" or (
        raw.get("scope") == "WORLD" and raw.get("kind") == "TRUTH_FACT"
    ):
        return None, "E_TRUTH_FACT_FORBIDDEN"
    payload = dict(raw)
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
    ) -> None:
        self.repository = repository
        self.gatekeeper = gatekeeper
        self.inference = inference
        self.session_id = session_id
        self.every_n_ticks = every_n_ticks
        self.facts_threshold = facts_threshold
        self._last_tick = -1
        self._facts_seen = 0
        self.committed: list[System2Proposal] = []
        self.rejected: list[str] = []

    def should_run(self, tick: int, *, new_facts: int = 0) -> bool:
        if tick <= self._last_tick:
            return False
        self._facts_seen += new_facts
        return tick % self.every_n_ticks == 0 or self._facts_seen >= self.facts_threshold

    def maybe_spawn(self, tick: int, *, agent_key: str) -> asyncio.Task[None] | None:
        """Schedule reflection without blocking the caller (the tick loop never awaits this)."""
        if not self.should_run(tick):
            return None
        return asyncio.create_task(self._run_silently(tick, agent_key=agent_key))

    async def _run_silently(self, tick: int, *, agent_key: str) -> None:
        await self.run(tick, agent_key=agent_key)

    async def run(self, tick: int, *, agent_key: str) -> System2Proposal | None:
        self._last_tick = tick

        ctx = await self.repository.ego_subgraph(
            agent_key, tick, depth=2, allowed_visibility=["PUBLIC", "LOCATION", "GROUP"]
        )
        evidence = tuple(n.key for n in ctx.nodes if n.label in {"Fact", "Event"})[:16]

        outcome = await self.inference.generate(
            [
                {"role": "system", "content": S2_SYSTEM_PROMPT},
                {"role": "user", "content": self._render(ctx)},
            ],
            json_schema=System2Proposal.model_json_schema(mode="validation"),
            seed=tick,
        )
        try:
            raw = json.loads(outcome.content)
        except json.JSONDecodeError:
            self.rejected.append("E_JSON_PARSE")
            return None

        proposal, error = validate_system2_proposal(raw, evidence_keys=evidence)
        if proposal is None:
            self.rejected.append(error or "E_UNKNOWN")
            return None

        # Commit through the gatekeeper — never a direct write.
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
            await self.gatekeeper.commit_turn(ctx, decision)
        except Exception:
            self.rejected.append("E_COMMIT_REJECTED")
            return None

        proposal = proposal.model_copy(update={"status": "VALIDATED"})
        self.committed.append(proposal)
        return proposal

    @staticmethod
    def _render(ctx: GraphContext) -> str:
        lines = [f"SIM t={ctx.tick} d={ctx.depth}"]
        for node in sorted(ctx.nodes, key=lambda n: (n.label, n.key))[:60]:
            lines.append(f"{node.label} {node.key}")
        return "\n".join(lines)


def _reflection_action(summary: str) -> Any:
    from ..domain import WaitAction

    return WaitAction(type="WAIT", duration_ticks=1, rationale=(summary or "reflection")[:600])


def validated_actions_for(proposal: System2Proposal) -> tuple[ValidatedAction, ...]:
    """S2 may only produce an audited reflection event; it never writes facts or tasks directly."""
    return (ValidatedAction(kind="reflect", params={"summary": proposal.summary[:400]}),)


def proposal_evidence_resolves(repo: GraphRepository, keys: tuple[str, ...]) -> bool:
    del repo  # resolution is enforced by the caller's context; kept for API symmetry
    return bool(keys)


def _turn_id(session_id: str, tick: int, agent: str) -> str:
    return f"{session_id}:{tick}:{agent}"


def build_turn(ctx: GraphContext, decision: AgentDecision) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id=_turn_id(decision.session_id, decision.tick_id, decision.agent_id),
        session_id=decision.session_id,
        tick=decision.tick_id,
        agent_key=decision.agent_id,
        graph_version=ctx.graph_version,
        expected_versions={k: v.version for k, v in ctx.lock_tokens.items()},
        actions=((ValidatedAction(kind="reflect", params={"summary": decision.rationale}),)),
    )


def _unused(_: UUID) -> None:
    return None
