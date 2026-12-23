"""Bounded adapter calls and recorded external ingress for one tick."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any, TypeVar
from uuid import UUID

from ..domain import (
    AdapterCallPhase,
    AdapterFailure,
    ExternalEventRecord,
    ObservationEvent,
)
from ..simulation import deterministic_uuid, monotonic_ms
from .tick_base import _TickEngineBase
from .tick_helpers import (
    _adapter_failure,
    _external_payload,
    _normalise_target_ids,
    _tick_occurred_at,
    _timeout_failure,
)

__all__ = ["TickIngressMixin"]

T = TypeVar("T")


class TickIngressMixin(_TickEngineBase):
    async def _adapter_call(
        self,
        phase: AdapterCallPhase,
        call: Callable[[], Awaitable[T]],
        *,
        deadline_at: int,
        failures: list[AdapterFailure],
    ) -> tuple[bool, T | None]:
        """D54-R3/R4: await one adapter call under the tick deadline; record typed failures.

        Never raises: a missing budget or a ``TimeoutError`` records a timeout entry, any other
        exception records a bounded typed entry, and the caller falls back to its graceful path.
        """
        remaining_ms = deadline_at - monotonic_ms()
        if remaining_ms <= 0:
            failures.append(_timeout_failure(phase))
            return False, None
        try:
            result = await asyncio.wait_for(call(), timeout=remaining_ms / 1000)
        except TimeoutError:
            failures.append(_timeout_failure(phase))
            return False, None
        except Exception as exc:
            failures.append(_adapter_failure(phase, exc))
            return False, None
        return True, result

    def _ingest_external_rows(
        self,
        tick_id: int,
        *,
        external_rows: Sequence[object],
        recorded_rows: Sequence[ExternalEventRecord | Mapping[str, Any]] | None,
    ) -> tuple[tuple[ExternalEventRecord, ...], int]:
        """D54-R1/R5: ingest external rows into the queue as deterministic recorded events."""
        replay = recorded_rows is not None
        source: Sequence[object] = recorded_rows if recorded_rows is not None else external_rows
        records: list[ExternalEventRecord] = []
        skipped = 0
        for ordinal, item in enumerate(source):
            try:
                record, event_payload = self._external_row(tick_id, ordinal, item, replay=replay)
                self.event_queue.ingest(
                    ObservationEvent(
                        event_id=record.event_id,
                        session_id=self.session_id,
                        tick_id=tick_id,
                        occurred_at=record.occurred_at,
                        kind="SYSTEM",
                        source="adapter",
                        actor_id=record.actor_id,
                        target_ids=record.target_ids,
                        location_id=record.location_id,
                        payload=event_payload,
                    )
                )
            except Exception:
                # A malformed row must never abort the tick; keep other valid rows and count it.
                skipped += 1
                continue
            records.append(record)
        return tuple(records), skipped

    def _external_row(
        self, tick_id: int, ordinal: int, item: object, *, replay: bool
    ) -> tuple[ExternalEventRecord, dict[str, Any]]:
        """Build the recorded event and its queued payload for one adapter row or replay item."""
        raw: Mapping[str, Any]
        if replay:
            if isinstance(item, ExternalEventRecord):
                return item, dict(item.payload)
            if not isinstance(item, Mapping):
                raise TypeError("recorded external event must be a record or mapping")
            if "event_id" in item or "occurred_at" in item:
                record = ExternalEventRecord.model_validate(dict(item))
                return record, dict(record.payload)
            raw = item
        else:
            if not isinstance(item, Mapping):
                raise TypeError("external event row must be a mapping")
            raw = item
        actor_raw = raw.get("agent_id")
        actor_text = str(actor_raw).strip() if actor_raw is not None else ""
        actor_id = actor_text or None
        summary = str(raw.get("summary") or "")
        target_ids = _normalise_target_ids(raw.get("target_ids"))
        location_raw = raw.get("location_id")
        location_text = str(location_raw).strip() if location_raw is not None else ""
        location_id = location_text or None
        # D58-D4: client ingress identity/idempotency. Adapter rows and legacy host callers have
        # neither, so their canonical payload (and deterministic event_id) is byte-identical.
        client_raw = raw.get("client_id")
        client_text = str(client_raw).strip() if client_raw is not None else ""
        client_id: str | None = client_text or None
        key_raw = raw.get("idempotency_key")
        key_text = str(key_raw).strip() if key_raw is not None else ""
        idempotency_key: str | None = key_text or None
        canonical_fields: dict[str, Any] = {
            "actor_id": actor_id,
            "location_id": location_id,
            "summary": summary,
            "target_ids": list(target_ids),
        }
        if client_id is not None:
            canonical_fields["client_id"] = client_id
        canonical_payload = json.dumps(
            canonical_fields,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        event_id = UUID(
            deterministic_uuid(self.session_id, str(tick_id), str(ordinal), canonical_payload)
        )
        payload, payload_sha256, payload_bytes, truncated = _external_payload(summary)
        record = ExternalEventRecord(
            ordinal=ordinal,
            event_id=event_id,
            tick_id=tick_id,
            occurred_at=_tick_occurred_at(tick_id),
            actor_id=actor_id,
            target_ids=target_ids,
            location_id=location_id,
            payload=payload,
            payload_sha256=payload_sha256,
            payload_bytes=payload_bytes,
            truncated=truncated,
            client_id=client_id,
            idempotency_key=idempotency_key,
        )
        return record, dict(payload)
