"""Writer — the **only** mutation path to the LPG (INV-07, WF_01).

One turn = one Neo4j transaction: ``graph_version`` guard (C4) → replay check (idempotency) →
per-agent lease guard → static write templates (optimistic ``version = $expected_version`` guards)
→ lease release → append-only ``_TurnAudit`` → ``graph_version`` bump. The tick cursor advances
separately via :meth:`Writer.seal_tick` at the tick barrier.
"""

from __future__ import annotations

import math
from typing import Any

from neo4j import AsyncDriver, AsyncSession

from ..domain import (
    Conflict,
    ConflictPolicy,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WriteOutcome,
    uuid7,
)
from ..domain.day_clock import (
    ADULT_AGE_YEARS,
    DAYS_PER_YEAR,
    ELDER_AGE_YEARS,
    PLANNER_CREATED_BY,
    TICKS_PER_DAY,
)
from ..domain.ontology import validate_key
from ..domain.prompts_pl import EVENT_SUMMARY_TEMPLATES
from ..domain.trust import (
    COURTSHIP_WINDOW_TICKS,
    PARTNER_MIN_AFFINITY,
    PARTNER_MIN_TRUST,
)
from ..simulation import monotonic_ms
from .queries import read_query, write_query

__all__ = ["CONDITION_TEMPLATE_BY_KIND", "TEMPLATE_BY_KIND", "Writer"]

# write-action kind -> static template file (graph/cypher/write/*.cypher).
TEMPLATE_BY_KIND: dict[str, str] = {
    "move": "T18_move",
    "arrive": "T19_arrive",
    "speak": "T2_speak",
    "player_speak": "T23_player_speak",
    "introduce": "T25_introduce",
    "player_introduce": "T27_player_introduce",
    "improv": "T17_improv_event",
    "knows_about": "T13_knows_about",
    "update_task": "T5_update_task",
    "idle": "T9_idle",
    "reflect": "T9_idle",
    "task_claim": "T6_task_claim",
    "item_claim": "T7_item_claim",
    "drop_item": "T18_drop_item",
    "use_item": "T19_use_item",
    "transfer_gold": "T20_transfer_gold",
    "transfer_item": "T10_transfer_item",
    "settle_debt": "T11_settle_debt",
    "change_relation": "T8_change_relation",
    "relation_note": "T24_relation_note",
    "character_tick": "T14_character_tick",
    "create_task": "T15_create_task",
    "ambient_beat": "T16_ambient_beat",
    # D98-D2: the engine-driven old-age death write (T26 name already taken by a read).
    "death": "T28_death",
    # D99-D2/D3: courtship handshake writes.
    "propose_partnership": "T30_propose_partnership",
    "accept_partnership": "T29_partner",
    "decline_partnership": "T31_decline_partnership",
}

# D51 I5: declarative condition kind -> static read guard template (returns a row when unmet).
CONDITION_TEMPLATE_BY_KIND: dict[str, str] = {
    "at": "T22_condition_at",
    "item_at": "T23_condition_item_at",
    "item_owned": "T24_condition_item_owned",
    "debt_amount": "T25_condition_debt_amount",
}

# Kinds whose template carries an optimistic version guard (empty result => Conflict).
_VERSION_GUARDED = {
    "move",
    "arrive",
    "speak",
    "improv",
    "knows_about",
    "update_task",
    "idle",
    "reflect",
    "task_claim",
    "item_claim",
    "drop_item",
    "use_item",
    "transfer_gold",
    "transfer_item",
    "character_tick",
    "death",
    "propose_partnership",
    "accept_partnership",
    "decline_partnership",
}

# Kinds that take a per-agent lease (agent-scoped writes).
# character_tick is deliberately absent: it runs every tick for every agent, so it must not
# mutate the L4 think clock or require a per-turn agent lease.
_LEASE_GUARDED = {
    "move",
    "arrive",
    "speak",
    "improv",
    "knows_about",
    "idle",
    "reflect",
    "change_relation",
    "transfer_item",
    "drop_item",
    "use_item",
    "transfer_gold",
    "propose_partnership",
    "accept_partnership",
    "decline_partnership",
}

_GUARD_BY_KIND = {
    "move": ("Agent", "agent"),
    "arrive": ("Agent", "agent"),
    "speak": ("Agent", "agent"),
    "improv": ("Agent", "agent"),
    "knows_about": ("Agent", "agent"),
    "update_task": ("Task", "task_key"),
    "idle": ("Agent", "agent"),
    "reflect": ("Agent", "agent"),
    "task_claim": ("Task", "task_key"),
    "item_claim": ("Item", "item_key"),
    "drop_item": ("Item", "item_key"),
    "use_item": ("Item", "item_key"),
    "transfer_gold": ("Agent", "agent"),
    "transfer_item": ("Item", "item_key"),
    "character_tick": ("Agent", "agent"),
    "death": ("Agent", "agent"),
    "propose_partnership": ("Agent", "agent"),
    "accept_partnership": ("Agent", "agent"),
    "decline_partnership": ("Agent", "agent"),
}


class Writer:
    def __init__(self, driver: AsyncDriver, *, database: str = "neo4j") -> None:
        self._driver = driver
        self.database = database

    def _session(self) -> AsyncSession:
        """Private: the only mutation path. Callers use ``commit_turn``/``seal_tick``."""
        return self._driver.session(database=self.database)

    async def commit_turn(
        self,
        turn: ValidatedTurn,
        *,
        lease_owner: str = "",
        lease_ttl_ticks: int = 2,
        decision_id: str | None = None,
    ) -> WriteOutcome:
        async with self._session() as session:
            return await session.execute_write(
                self._commit, turn, lease_owner, lease_ttl_ticks, decision_id
            )

    async def seal_tick(self, tick: int) -> None:
        async with self._session() as session:
            await session.execute_write(self._seal, tick)

    @staticmethod
    async def _seal(tx: Any, tick: int) -> None:
        # D58-D2/INV-04: L5 guards ``w.tick <= $tick``; a lagging seal (e.g. an idempotent
        # replay) leaves the world cursor untouched instead of moving it backwards.
        await tx.run(write_query("L5_seal_tick"), tick=tick)

    async def _commit(
        self,
        tx: Any,
        turn: ValidatedTurn,
        lease_owner: str,
        lease_ttl_ticks: int,
        decision_id: str | None,
    ) -> WriteOutcome:
        # 1. Replay check (idempotency) first: a committed turn_id is a no-op regardless of
        #    graph_version (a retried request after a crash must not double-write).
        replay = await tx.run(write_query("G1_replay_check"), k=turn.turn_id)
        if await replay.single() is not None:
            version = await tx.run(write_query("G2_read_graph_version"))
            gv = (await version.single())["gv"]
            return WriteOutcome(turn_id=turn.turn_id, replayed=True, graph_version_after=int(gv))

        # 2. graph_version guard (C4). Turns after the first in a tick share the tick's snapshot.
        # The operator is selected from two static templates (never interpolated).
        guard_name = "G3_graph_version_eq" if turn.strict_graph_version else "G4_graph_version_ge"
        guard = await tx.run(write_query(guard_name), gv=turn.graph_version)
        if await guard.single() is None:
            # D70 R-b: name the guard that fired and the actual graph version, not just the
            # expected one. Diagnostic only; the transaction is still refused.
            current = await tx.run(write_query("G2_read_graph_version"))
            current_row = await current.single()
            actual_gv = int(current_row["gv"]) if current_row is not None else None
            raise Conflict(
                "graph_version mismatch: another turn committed since the snapshot",
                code=ErrorCode.E_STALE_SNAPSHOT,
                expected=turn.graph_version,
                actual=actual_gv,
                guard="G3" if turn.strict_graph_version else "G4",
                node="graph_version",
            )

        # 3. Per-agent lease guard (agent-scoped turns only).
        agent_scoped = any(a.kind in _LEASE_GUARDED for a in turn.actions)
        if agent_scoped:
            lease = await tx.run(
                write_query("L1_guard_lease"),
                agent_key=turn.agent_key,
                tick=turn.tick,
                lease_owner=lease_owner,
                lease_ttl_ticks=lease_ttl_ticks,
            )
            if await lease.single() is None:
                # D62-D2: read the committed lease holder in the same transaction so the
                # refusal names who holds the lease, not the worker that attempted it.
                lease_probe = await tx.run(write_query("G7_read_lease"), agent_key=turn.agent_key)
                lease_row = await lease_probe.single()
                lease_actual = lease_row["lease_owner"] if lease_row is not None else ""
                current_holder = lease_actual or None
                raise Conflict(
                    "agent lease held by another worker",
                    code=ErrorCode.E_LEASE_HELD,
                    expected=lease_owner or None,
                    actual=current_holder,
                    holder=current_holder,
                    guard="lease",
                    node=turn.agent_key,
                )

        # 4. Apply each action template in order (deterministic replay ordering).
        for idx, action in enumerate(turn.actions):
            await self._apply(tx, turn, action, idx)

        # 4b. Persist the think clock (M6-T1): activation reads last_think_tick, so it must move.
        # D49-K4: an engine arrival is not a model turn and must not start the arriving agent's
        # cooldown — the agent can act at its arrival tick.
        if agent_scoped and not any(a.kind == "arrive" for a in turn.actions):
            await tx.run(
                write_query("L4_think_clock"),
                agent_key=turn.agent_key,
                tick=turn.tick,
                think_every=turn.think_every,
            )

        # 5. Release the lease and record the writer.
        if agent_scoped:
            await tx.run(
                write_query("L2_release_lease"),
                agent_key=turn.agent_key,
                turn_id=turn.turn_id,
            )

        # 6. Append-only turn audit (unique turn_key is the replay backstop).
        await tx.run(
            write_query("L3_create_audit"),
            turn_key=turn.turn_id,
            audit_id=uuid7(),
            session_id=turn.session_id,
            tick=turn.tick,
            agent_key=turn.agent_key,
            decision_id=decision_id,
            created_at=monotonic_ms(),
        )

        # 7. Commit marker: bump the global graph_version.
        bumped = await tx.run(write_query("G5_bump_graph_version"))
        record = await bumped.single()
        assert record is not None
        return WriteOutcome(
            turn_id=turn.turn_id,
            graph_version_after=int(record["gv"]),
            events_created=len(turn.actions),
        )

    async def _apply(self, tx: Any, turn: ValidatedTurn, action: ValidatedAction, idx: int) -> None:
        template_name = TEMPLATE_BY_KIND.get(action.kind)
        if template_name is None:
            # Declared but unsupported kinds (e.g. assert_fact, promote_fact) are refused
            # with a typed error before any parameter binding, never ParameterMissing.
            raise TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)
        params = self._params(turn, action, idx)
        # D98-D6: commit-time dead-agent guard (race-safe backstop beside the validators).
        # Skipped for the engine death write itself and for ambient beats (no Agent actor).
        if action.kind not in {"death", "ambient_beat"}:
            actor_key = turn.agent_key
            if action.kind in {"player_speak", "player_introduce"}:
                bound_agent_key = action.params.get("bound_agent_key")
                if isinstance(bound_agent_key, str) and bound_agent_key:
                    actor_key = bound_agent_key
            await self._guard_agent_alive(tx, actor_key, role="act")
            direct_targets: list[str] = []
            if action.kind == "speak":
                raw_targets = action.params.get("targets")
                if isinstance(raw_targets, (list, tuple)):
                    direct_targets.extend(
                        str(target) for target in raw_targets if isinstance(target, str) and target
                    )
                target_key = action.params.get("target_key")
                if isinstance(target_key, str) and target_key:
                    direct_targets.append(target_key)
            elif action.kind == "player_speak":
                target_key = action.params.get("target_key")
                if isinstance(target_key, str) and target_key:
                    direct_targets.append(target_key)
            elif action.kind in {"transfer_gold", "transfer_item"}:
                to_key = action.params.get("to_key")
                if isinstance(to_key, str) and to_key:
                    direct_targets.append(to_key)
            elif action.kind in {
                "propose_partnership",
                "accept_partnership",
                "decline_partnership",
            }:
                target_key = action.params.get("target_key")
                if isinstance(target_key, str) and target_key:
                    direct_targets.append(target_key)
            for target in dict.fromkeys(direct_targets):
                if target != actor_key:
                    await self._guard_agent_alive(tx, target, role="be targeted")
        # D23-T2: a SUCCESS closure is allowed only when the debt it depends on is settled. The
        # guard is a separate read in the same transaction, so a stale task version below still
        # surfaces as E_STALE_SNAPSHOT rather than being misclassified as an illegal transition.
        if action.kind in {"speak", "player_speak"}:
            actor_key = (
                turn.agent_key
                if action.kind == "speak"
                else str(action.params.get("bound_agent_key") or turn.agent_key)
            )
            target_key = str(action.params.get("target_key") or "")
            if not target_key and action.kind == "speak":
                targets = action.params.get("targets") or []
                if isinstance(targets, (list, tuple)) and targets:
                    target_key = str(targets[0])
            # D95-D2.2: a broadcast appended speak (no addressee, e.g. WAIT/MOVE_TO + dialogue)
            # has no named target to co-location-guard; a named listener keeps the T26 guard.
            if action.kind == "player_speak" or target_key:
                guard = await tx.run(
                    read_query("T26_speak_target_present"),
                    agent_key=actor_key,
                    target_key=target_key,
                    tick=turn.tick,
                )
                if await guard.single() is None:
                    raise Conflict(
                        "speech target is no longer co-located at this tick",
                        code=ErrorCode.E_TARGET_LEFT,
                        policy=ConflictPolicy.REGENERATE,
                        expected="co_located",
                        actual="target_left",
                        guard="speak_target_present",
                        node=target_key or None,
                    )
        if action.kind == "update_task" and action.params.get("requires_settled"):
            guard = await tx.run(
                write_query("T12_task_settled_guard"), task_key=action.params.get("task_key")
            )
            if await guard.single() is not None:
                raise Conflict(
                    "task closure requires a settled dependency",
                    code=ErrorCode.E_TASK_ILLEGAL_TRANSITION,
                    policy=ConflictPolicy.REJECT,
                    expected="settled",
                    actual="unsettled",
                    guard="task_settled_guard",
                    node=str(action.params.get("task_key") or ""),
                )
            # D51 I5: the task's committed condition is the canonical closure guard (legacy
            # deliver_item/location is compiled to item_at at seed). Each static template
            # self-filters by condition_kind and returns a row only when the condition is unmet.
            task_key = action.params.get("task_key")
            for condition_kind, guard_template in CONDITION_TEMPLATE_BY_KIND.items():
                condition_guard = await tx.run(
                    read_query(guard_template), task_key=task_key, tick=turn.tick
                )
                if await condition_guard.single() is not None:
                    raise Conflict(
                        "task closure requires the task condition to be met",
                        code=ErrorCode.E_TASK_REQUIREMENT_UNMET,
                        policy=ConflictPolicy.REJECT,
                        expected="met",
                        actual="unmet",
                        guard=f"condition_{condition_kind}",
                        node=str(task_key or ""),
                    )
        result = await tx.run(write_query(template_name), **params)
        found = False
        record: Any = None
        async for row in result:
            found = True
            record = row
        if action.kind in _VERSION_GUARDED and not found:
            # D70 R-b: per-node CAS detail (node label/key + actual stored version) so a rejection
            # record names the guard that fired instead of a generic message.
            guard_label, guard_field = _GUARD_BY_KIND.get(action.kind, (None, None))
            node_key = (
                turn.agent_key
                if guard_field == "agent"
                else str(params.get(guard_field or "", "") or "")
            )
            actual_version: Any = None
            if guard_label is not None and node_key:
                probe = await tx.run(
                    write_query("G6_read_node_version"),
                    node_key=node_key,
                    node_label=guard_label,
                )
                probe_row = await probe.single()
                if probe_row is not None:
                    actual_version = probe_row.get("version")
            raise Conflict(
                f"optimistic version guard failed for {action.kind}",
                code=ErrorCode.E_STALE_SNAPSHOT,
                expected=params.get("expected_version"),
                actual=actual_version,
                guard="node_cas",
                node=node_key or None,
            )
        if (
            action.kind in {"item_claim", "use_item"}
            and found
            and record is not None
            and record.get("ok") is False
        ):
            raise Conflict(
                f"{action.kind} requires the actor to be co-located with the item",
                code=ErrorCode.E_NOT_CO_LOCATED,
                policy=ConflictPolicy.REJECT,
                expected="co_located",
                actual="not_co_located",
                guard="colocation",
                node=str(action.params.get("item_key") or ""),
            )
        if action.kind == "transfer_gold" and found and record is not None:
            status = str(record.get("status") or "OK")
            if status == "E_NOT_CO_LOCATED":
                raise Conflict(
                    "gold transfer requires a co-located recipient",
                    code=ErrorCode.E_NOT_CO_LOCATED,
                    policy=ConflictPolicy.REJECT,
                    expected="co_located",
                    actual="not_co_located",
                    guard="colocation",
                    node=str(action.params.get("to_key") or ""),
                )
            if status == "E_GOLD_INSUFFICIENT":
                raise Conflict(
                    "gold transfer exceeds the payer balance",
                    code=ErrorCode.E_GOLD_INSUFFICIENT,
                    policy=ConflictPolicy.REJECT,
                    expected=action.params.get("amount"),
                    actual=record.get("gold"),
                    guard="gold_balance",
                    node=turn.agent_key,
                )
        if (
            action.kind in {"propose_partnership", "accept_partnership", "decline_partnership"}
            and found
            and record is not None
        ):
            status = str(record.get("status") or "OK")
            if status != "OK":
                if status == "E_AGENT_DEAD":
                    code = ErrorCode.E_AGENT_DEAD
                    reason = "ineligible"
                    message = "courtship target is dead"
                elif status == "E_NOT_CO_LOCATED":
                    code = ErrorCode.E_NOT_CO_LOCATED
                    reason = "ineligible"
                    message = "courtship requires both agents at the same location"
                elif status == "E_NO_PROPOSAL":
                    code = ErrorCode.E_NO_PROPOSAL
                    reason = "ineligible"
                    message = "no open courtship proposal within the courtship window"
                elif status.startswith("E_COURTSHIP_INELIGIBLE"):
                    code = ErrorCode.E_COURTSHIP_INELIGIBLE
                    parts = status.split(":", 1)
                    reason = parts[1] if len(parts) == 2 and parts[1] else "ineligible"
                    message = f"courtship ineligible: {reason}"
                else:
                    code = ErrorCode.E_COURTSHIP_INELIGIBLE
                    reason = status
                    message = f"courtship ineligible: {status}"
                raise Conflict(
                    message,
                    code=code,
                    policy=ConflictPolicy.REJECT,
                    expected="eligible",
                    actual=status,
                    guard=f"courtship:{reason}",
                    node=str(action.params.get("target_key") or ""),
                )
        if action.kind == "create_task" and not found:
            # T15 MATCHes the assignee Agent before MERGE-create: no row means an unknown
            # assignee, which is refused typed instead of silently auditing a no-op write.
            raise TurnRejected(ErrorCode.E_REF_UNKNOWN_AGENT)
        if action.kind == "ambient_beat" and not found:
            # T16 MATCHes the beat's Location before MERGE-create: no row means the fixture
            # location does not exist, refused typed instead of auditing an empty write.
            raise TurnRejected(ErrorCode.E_REF_UNKNOWN_NODE)

    @staticmethod
    async def _guard_agent_alive(tx: Any, key: str, *, role: str) -> None:
        """D98-D6: refuse an action by/against a dead agent (race-safe commit-time backstop).

        Reads the committed Agent via the static ``agent_core`` query (no new Cypher files). A
        missing row or a non-Agent key (planner/world/player:* keys) passes untouched.
        """
        result = await tx.run(read_query("agent_core"), agent_key=key, neighbour_cap=0)
        row = await result.single()
        if row is None:
            return
        try:
            node = row["agent"]
        except (KeyError, TypeError):
            return
        if node is None:
            return
        status: Any = None
        getter = getattr(node, "get", None)
        if callable(getter):
            status = getter("status", None)
        else:
            try:
                status = node["status"]
            except (KeyError, TypeError):
                status = None
        if status is not None and str(status) == "dead":
            raise Conflict(
                f"agent {key!r} is dead and can no longer {role}",
                code=ErrorCode.E_AGENT_DEAD,
                policy=ConflictPolicy.REJECT,
                expected="alive",
                actual="dead",
                guard="agent_alive",
                node=key,
            )

    @staticmethod
    def _death_params(turn: ValidatedTurn, raw: dict[str, Any]) -> dict[str, Any]:
        """Validate D98 ``death`` action params (summary + calendar thresholds for T28_death)."""
        summary_raw = raw.get("summary")
        if summary_raw is None:
            summary = "umiera z powodu starosci"
        elif not isinstance(summary_raw, str) or not summary_raw.strip() or len(summary_raw) > 400:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        else:
            summary = summary_raw
        defaults: dict[str, int] = {
            "ticks_per_day": TICKS_PER_DAY,
            "adult_age_days": ADULT_AGE_YEARS * DAYS_PER_YEAR,
            "elder_age_days": ELDER_AGE_YEARS * DAYS_PER_YEAR,
        }
        out: dict[str, Any] = {"summary": summary}
        for name, default in defaults.items():
            value = raw.get(name)
            if value is None:
                out[name] = default
                continue
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            out[name] = value
        return out

    @staticmethod
    def _courtship_params(turn: ValidatedTurn, action: ValidatedAction) -> dict[str, Any]:
        """Validate and normalise D99 courtship action params (T29/T30/T31)."""
        raw = action.params
        target_key = raw.get("target_key")
        if target_key is None or "target_key" not in raw:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(target_key, str) or not target_key:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(target_key)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
        if target_key == turn.agent_key:
            raise TurnRejected(ErrorCode.E_SELF_TARGET)
        summary_raw = raw.get("summary")
        if summary_raw is None:
            defaults = {
                "propose_partnership": "proponuje partnerstwo",
                "accept_partnership": "zawiera partnerstwo",
                "decline_partnership": "odrzuca propozycje partnerstwa",
            }
            summary = defaults[action.kind]
        elif not isinstance(summary_raw, str) or not summary_raw.strip() or len(summary_raw) > 400:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        else:
            summary = summary_raw
        return {
            "target_key": target_key,
            "summary": summary,
            "partner_min_affinity": PARTNER_MIN_AFFINITY,
            "partner_min_trust": PARTNER_MIN_TRUST,
            "courtship_window_ticks": COURTSHIP_WINDOW_TICKS,
            "adult_age_days": ADULT_AGE_YEARS * DAYS_PER_YEAR,
            "ticks_per_day": TICKS_PER_DAY,
        }

    @staticmethod
    def _speak_params(raw: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalise public/private speech scope for T2 (D59-D4)."""
        private = raw.get("private", False)
        if not isinstance(private, bool):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        visibility_raw = raw.get("visibility")
        if private:
            if visibility_raw is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
            if visibility_raw != "PRIVATE":
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            owner_id = raw.get("owner_id")
            if owner_id is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
            if not isinstance(owner_id, str) or not owner_id:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            return {"private": True, "visibility": "PRIVATE", "owner_id": owner_id}
        if visibility_raw is not None and visibility_raw != "PUBLIC":
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        return {"private": False, "visibility": "PUBLIC", "owner_id": None}

    @staticmethod
    def _player_speak_params(raw: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalise a ``player_speak`` action's params (D59-D2/D4)."""
        for name in (
            "player_key",
            "target_key",
            "bound_agent_key",
            "player_id",
            "player_name",
            "summary",
            "private",
            "visibility",
        ):
            if name not in raw or raw[name] is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)

        keys: dict[str, str] = {}
        for name in ("player_key", "target_key", "bound_agent_key"):
            value = raw[name]
            if not isinstance(value, str) or not value:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            try:
                validate_key(value)
            except ValueError:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
            keys[name] = value

        player_id = raw["player_id"]
        if not isinstance(player_id, str) or not 1 <= len(player_id) <= 128:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        player_name = raw["player_name"]
        if not isinstance(player_name, str) or not player_name.strip() or len(player_name) > 128:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        summary = raw["summary"]
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 400:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        private = raw["private"]
        if not isinstance(private, bool):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        visibility = raw["visibility"]
        if not isinstance(visibility, str) or visibility not in {"PUBLIC", "PRIVATE"}:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        target_key = keys["target_key"]
        if private:
            if visibility != "PRIVATE":
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            owner_id = raw.get("owner_id")
            if owner_id is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
            if not isinstance(owner_id, str) or not owner_id or owner_id != target_key:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        else:
            if visibility != "PUBLIC":
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            if raw.get("owner_id") is not None:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            owner_id = None

        location_key = raw.get("location_key")
        if location_key is not None:
            if not isinstance(location_key, str) or not location_key:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            try:
                validate_key(location_key)
            except ValueError:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None

        return {
            "player_key": keys["player_key"],
            "player_name": player_name,
            "player_id": player_id,
            "target_key": target_key,
            "bound_agent_key": keys["bound_agent_key"],
            "summary": summary,
            "location_key": location_key,
            "private": private,
            "visibility": visibility,
            "owner_id": owner_id,
        }

    @staticmethod
    def _change_relation_params(turn: ValidatedTurn, action: ValidatedAction) -> dict[str, Any]:
        """Validate and normalise a ``change_relation`` action's params (D38-T4/R7)."""
        raw = action.params
        target = raw.get("target_key")
        if target is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(target, str) or not target:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        if target == turn.agent_key:
            # C03: a self-loop is refused before any write (never MERGE-created).
            raise TurnRejected(ErrorCode.E_SELF_TARGET)
        out: dict[str, Any] = {"target_key": target}
        for name in ("trust_delta", "affinity_delta"):
            if name not in raw or raw[name] is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
            value = raw[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            delta = float(value)
            if not math.isfinite(delta) or delta < -1.0 or delta > 1.0:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            out[name] = delta
        # Reason is optional at the writer level (conflict_suite calls change_relation without
        # it); the S2 layer is responsible for requiring it.
        reason = raw.get("reason")
        if reason is not None and (not isinstance(reason, str) or len(reason) > 400):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        out["reason"] = reason
        return out

    @staticmethod
    def _relation_note_params(turn: ValidatedTurn, raw: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalise a ``relation_note`` action's params (D91-D5.2)."""
        target = raw.get("target_key")
        if target is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(target, str) or not target:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        if target == turn.agent_key:
            # C03: a self-loop is refused before any write (never MERGE-created).
            raise TurnRejected(ErrorCode.E_SELF_TARGET)
        out: dict[str, Any] = {"target_key": target}
        for name in ("trust_delta", "affinity_delta"):
            if name not in raw or raw[name] is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
            value = raw[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            delta = float(value)
            if not math.isfinite(delta) or delta < -1.0 or delta > 1.0:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            out[name] = delta
        reason = raw.get("reason")
        if reason is not None and (not isinstance(reason, str) or len(reason) > 400):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        out["reason"] = reason
        return out

    @staticmethod
    def _introduce_params(turn: ValidatedTurn, raw: dict[str, Any]) -> dict[str, Any]:
        """Validate D93-D4.2 ``introduce`` params (self name claim written by T25)."""
        name = raw.get("introduces_as")
        if name is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(name, str):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        stripped = name.strip()
        if not stripped or len(stripped) > 40:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        evidence = raw.get("evidence_event_id") or f"e_{turn.turn_id}:speak:0"
        if not isinstance(evidence, str) or not evidence:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        return {
            "introduces_as": stripped,
            "evidence_event_id": evidence,
        }

    @staticmethod
    def _player_introduce_params(turn: ValidatedTurn, raw: dict[str, Any]) -> dict[str, Any]:
        """Validate D94-D2 ``player_introduce`` params (per-observer claims written by T27)."""
        player_key = raw.get("player_key")
        if player_key is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(player_key, str) or not player_key:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(player_key)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
        name = raw.get("introduces_as")
        if name is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(name, str):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        stripped = name.strip()
        if not stripped or len(stripped) > 40:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        evidence = raw.get("evidence_event_id") or f"e_{turn.turn_id}:speak:0"
        if not isinstance(evidence, str) or not evidence:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        return {
            "player_key": player_key,
            "introduces_as": stripped,
            "evidence_event_id": evidence,
        }

    @staticmethod
    def _character_tick_params(raw: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalise a ``character_tick`` action's params (D39-T2, C3; D45 N2).

        D45 extends the required params with the ``social`` and ``purpose`` needs, both finite
        numbers in ``[0, 1]``; missing/None is ``E_SCHEMA_MISSING_FIELD``, bad/out-of-range is
        ``E_SCHEMA_TYPE``.
        """
        out: dict[str, Any] = {}
        for name, low, high in (
            ("mood", -1.0, 1.0),
            ("energy", 0.0, 1.0),
            ("mood_delta", -2.0, 2.0),
            ("social", 0.0, 1.0),
            ("purpose", 0.0, 1.0),
        ):
            if name not in raw or raw[name] is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
            value = raw[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            number = float(value)
            if not math.isfinite(number) or number < low or number > high:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            out[name] = number
        return out

    @staticmethod
    def _ambient_beat_params(turn: ValidatedTurn, raw: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalise an ``ambient_beat`` action's params (D46-T2, S2).

        The Event key is derived from the turn tick (``ambient:<tick>``), so a caller can never
        choose an arbitrary key; ``summary`` is the beat text (bounded at the fixture limit) and
        ``location_key`` must satisfy the global key grammar. Missing/None params are
        ``E_SCHEMA_MISSING_FIELD``; wrong types/bounds/key are ``E_SCHEMA_TYPE``.
        """
        for name in ("summary", "location_key"):
            if name not in raw or raw[name] is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        summary = raw["summary"]
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 120:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        location_key = raw["location_key"]
        if not isinstance(location_key, str) or not location_key:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(location_key)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
        return {
            "ambient_key": f"ambient:{turn.tick}",
            "tick": turn.tick,
            "summary": summary,
            "location_key": location_key,
        }

    @staticmethod
    def _create_task_params(raw: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalise a ``create_task`` action's params (D44-T3, A4)."""
        for name in ("task_key", "assignee", "title", "priority", "due_tick"):
            if name not in raw or raw[name] is None:
                raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)

        task_key = raw["task_key"]
        if not isinstance(task_key, str) or not task_key or len(task_key) > 80:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(task_key)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None

        assignee = raw["assignee"]
        if not isinstance(assignee, str) or not assignee:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(assignee)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None

        title = raw["title"]
        if not isinstance(title, str) or not title.strip() or len(title) > 80:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        priority = raw["priority"]
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        if priority < 0 or priority > 10:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        due_tick = raw["due_tick"]
        if isinstance(due_tick, bool) or not isinstance(due_tick, int) or due_tick < 0:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        if "created_by" in raw:
            created_by = raw["created_by"]
            if not isinstance(created_by, str) or not created_by:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        else:
            created_by = PLANNER_CREATED_BY

        description = raw.get("description")
        if description is not None and (not isinstance(description, str) or len(description) > 400):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)

        location_key = raw.get("location_key")
        if location_key is not None:
            if not isinstance(location_key, str) or not location_key:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            try:
                validate_key(location_key)
            except ValueError:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None

        if "confidence" in raw:
            confidence_raw = raw["confidence"]
            if isinstance(confidence_raw, bool) or not isinstance(confidence_raw, (int, float)):
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
            confidence = float(confidence_raw)
            if not math.isfinite(confidence) or confidence < 0.0 or confidence > 1.0:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        else:
            confidence = 1.0

        if "source" in raw:
            source = raw["source"]
            if not isinstance(source, str) or not source:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        else:
            source = "system"

        return {
            "task_key": task_key,
            "assignee": assignee,
            "title": title,
            "priority": priority,
            "due_tick": due_tick,
            "created_by": created_by,
            "description": description,
            "location_key": location_key,
            "confidence": confidence,
            "source": source,
        }

    @staticmethod
    def _name_hint(raw: dict[str, Any], field: str, fallback: str) -> str:
        """D73-D2: use an optional display-name hint, else fall back to the raw key."""
        value = raw.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip()
        return fallback

    @staticmethod
    def _move_params(turn: ValidatedTurn, action: ValidatedAction) -> dict[str, Any]:
        """Validate a D49 departure action (``to_key``, ``travel_ticks`` 1..10, ``path``)."""
        raw = action.params
        to_key = raw.get("to_key")
        if to_key is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(to_key, str) or not to_key:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(to_key)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
        if "travel_ticks" not in raw or raw.get("travel_ticks") is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        travel = raw["travel_ticks"]
        if isinstance(travel, bool) or not isinstance(travel, int) or not 1 <= travel <= 10:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        if "path" not in raw or raw.get("path") is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        path_raw = raw["path"]
        if isinstance(path_raw, (str, bytes)) or not isinstance(path_raw, (list, tuple)):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        path = [str(item) for item in path_raw]
        if len(path) < 2 or path[-1] != to_key:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        for item in path:
            try:
                validate_key(item)
            except ValueError:
                raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
        summary = raw.get("summary")
        if summary is None:
            to_label = Writer._name_hint(raw, "to_name", to_key)
            summary = EVENT_SUMMARY_TEMPLATES["writer_move"] % {"to_label": to_label}
        if not isinstance(summary, str) or not summary.strip():
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        return {
            "to_key": to_key,
            "travel_ticks": travel,
            "path": path,
            "summary": summary[:400],
        }

    @staticmethod
    def _arrive_params(turn: ValidatedTurn, action: ValidatedAction) -> dict[str, Any]:
        """Validate a D49 engine arrival action and derive the fixed arrival Event key."""
        raw = action.params
        to_key = raw.get("to_key")
        if to_key is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(to_key, str) or not to_key:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(to_key)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
        arrival_raw = raw.get("arrival_tick", turn.tick)
        if isinstance(arrival_raw, bool) or not isinstance(arrival_raw, int) or arrival_raw < 0:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        summary = raw.get("summary")
        if summary is None:
            to_label = Writer._name_hint(raw, "to_name", to_key)
            summary = EVENT_SUMMARY_TEMPLATES["writer_arrive"] % {"to_label": to_label}
        if not isinstance(summary, str) or not summary.strip():
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        return {
            "to_key": to_key,
            "summary": summary[:400],
            "arrive_event_key": f"e_move:{turn.agent_key}:{arrival_raw}:arrive",
            "arrival_tick": arrival_raw,
        }

    @staticmethod
    def _transfer_gold_params(turn: ValidatedTurn, action: ValidatedAction) -> dict[str, Any]:
        """Validate and normalise a ``transfer_gold`` action's params (D48-T2/E6)."""
        raw = action.params
        to_key = raw.get("to_key")
        if to_key is None or "to_key" not in raw:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        if not isinstance(to_key, str) or not to_key:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        try:
            validate_key(to_key)
        except ValueError:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE) from None
        if to_key == turn.agent_key:
            raise TurnRejected(ErrorCode.E_SELF_TARGET)
        if "amount" not in raw or raw["amount"] is None:
            raise TurnRejected(ErrorCode.E_SCHEMA_MISSING_FIELD)
        amount = raw["amount"]
        if isinstance(amount, bool) or not isinstance(amount, int):
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        if amount < 1 or amount > 1000:
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        summary = raw.get("summary")
        if summary is None:
            summary = EVENT_SUMMARY_TEMPLATES["writer_pay_gold"] % {"amount": amount}
        if not isinstance(summary, str) or not summary.strip():
            raise TurnRejected(ErrorCode.E_SCHEMA_TYPE)
        return {"to_key": to_key, "amount": amount, "summary": summary[:400]}

    @staticmethod
    def _bump_keys(turn: ValidatedTurn, action: ValidatedAction) -> list[tuple[str, str]]:
        """Every (label, key) whose version this action increments (for in-turn expectations)."""
        label, field = _GUARD_BY_KIND.get(action.kind, (None, None))
        bumps: list[tuple[str, str]] = []
        if label is not None and field is not None:
            key = turn.agent_key if field == "agent" else action.params.get(field, "")
            bumps.append((label, str(key)))
        if action.kind == "transfer_gold":
            recipient = action.params.get("to_key")
            if isinstance(recipient, str) and recipient:
                bumps.append(("Agent", recipient))
        if action.kind == "accept_partnership":
            target = action.params.get("target_key")
            if isinstance(target, str) and target:
                bumps.append(("Agent", target))
        return bumps

    def _params(self, turn: ValidatedTurn, action: ValidatedAction, idx: int) -> dict[str, Any]:
        params: dict[str, Any] = {
            "agent_key": turn.agent_key,
            "tick": turn.tick,
            "turn_id": turn.turn_id,
            "idx": str(idx),
            "event_id": uuid7(),
            "source": action.params.get("source", "llm"),
            "confidence": action.params.get("confidence", 1.0),
            "lease_owner": "",
        }
        params.update(action.params)
        # Templates reference optional fields; bind every one so a missing key can never raise
        # Neo.ClientError.Statement.ParameterMissing (audit: SPEAK_TO).
        for optional in (
            "location_key",
            "targets",
            "summary",
            "status",
            "progress",
            "from_status",
            "to_status",
            "task_key",
            "item_key",
            "to_key",
            "target_key",
            "stance",
            "trust_delta",
            "affinity_delta",
            "reason",
            "assignee",
            "title",
            "priority",
            "due_tick",
            "created_by",
            "description",
            "ambient_key",
            "to_expected_version",
            "amount",
            "ticks_per_day",
            "travel_ticks",
            "path",
            "arrive_event_key",
            "private",
            "visibility",
            "owner_id",
            "player_key",
            "player_name",
            "bound_agent_key",
            "player_id",
            "introduces_as",
            "evidence_event_id",
        ):
            params.setdefault(optional, None)
        # D38-T4: change_relation is required-param validated here (before any query runs) so
        # ParameterMissing can never escape as a commit failure. No expected_version guard is
        # added: T8 deltas commute, so there is no lost update by design.
        if action.kind == "speak":
            params.update(self._speak_params(action.params))
        if action.kind == "player_speak":
            params.update(self._player_speak_params(action.params))
        if action.kind == "introduce":
            params.update(self._introduce_params(turn, action.params))
        if action.kind == "player_introduce":
            params.update(self._player_introduce_params(turn, action.params))
        if action.kind == "change_relation":
            params.update(self._change_relation_params(turn, action))
        if action.kind == "relation_note":
            params.update(self._relation_note_params(turn, action.params))
        # D39-T2/D45: character_tick numeric params (mood/energy/mood_delta/social/purpose) are
        # validated here (before any query runs) so a missing/non-finite/out-of-range value is a
        # typed refusal, never ParameterMissing.
        if action.kind == "character_tick":
            params.update(self._character_tick_params(action.params))
        # D44-T3: create_task params are validated here (before any query runs) so a
        # missing/invalid value is a typed refusal, never ParameterMissing. MERGE-create has
        # no prior node version, so it is deliberately not version/lease/guard mapped.
        if action.kind == "create_task":
            params.update(self._create_task_params(action.params))
        # D46-T2: ambient beat params are validated here (before any query runs); the key is
        # derived from the turn tick so T16 MERGE-create is replay-idempotent per tick.
        if action.kind == "ambient_beat":
            params.update(self._ambient_beat_params(turn, action.params))
        if action.kind == "move":
            params.update(self._move_params(turn, action))
        if action.kind == "arrive":
            params.update(self._arrive_params(turn, action))
        if action.kind == "transfer_gold":
            params.update(self._transfer_gold_params(turn, action))
        # D98-D4: death params are validated here (before any query runs) so a bad/absent value
        # is a typed refusal, never ParameterMissing or an invalid T28 binding.
        if action.kind == "death":
            params.update(self._death_params(turn, action.params))
        if action.kind in {"propose_partnership", "accept_partnership", "decline_partnership"}:
            params.update(self._courtship_params(turn, action))
        # D23-T2: only a SUCCESS closure asks the task template to enforce the settlement predicate.
        params.setdefault("requires_settled", False)

        label, key_field = _GUARD_BY_KIND.get(action.kind, (None, None))
        if label is not None and key_field is not None:
            key = turn.agent_key if key_field == "agent" else action.params.get(key_field, "")
            # Multiple actions in one turn may guard the same node (e.g. WAIT + believes
            # KNOWS_ABOUT both bump Agent.version). Each preceding guarded action in this
            # turn increments that node's version exactly once, so advance the expectation
            # for later actions on the same (label, key).
            prior_bumps = 0
            for prior in turn.actions[:idx]:
                for prior_label, prior_key in self._bump_keys(turn, prior):
                    if prior_label == label and prior_key == key:
                        prior_bumps += 1
            params["expected_version"] = turn.expected_version(label, key) + prior_bumps
        if action.kind in {"transfer_gold", "accept_partnership"}:
            recipient_field = "target_key" if action.kind == "accept_partnership" else "to_key"
            recipient = str(action.params.get(recipient_field, ""))
            recipient_bumps = 0
            for prior in turn.actions[:idx]:
                for prior_label, prior_key in self._bump_keys(turn, prior):
                    if prior_label == "Agent" and prior_key == recipient:
                        recipient_bumps += 1
            params["to_expected_version"] = (
                turn.expected_version("Agent", recipient) + recipient_bumps
            )
        return params
