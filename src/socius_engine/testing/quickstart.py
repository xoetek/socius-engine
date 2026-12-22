"""Quickstart snippet for the D54 adapter testing kit.

``QUICKSTART_SNIPPET`` is a self-contained, compile-checked Python example showing the
conformance runner, an engine tick under a ``deadline_ms`` budget, inspection of the D54
``external_events`` / ``adapter_failures`` report fields, and replaying recorded ingress.
"""

from __future__ import annotations

__all__ = ["QUICKSTART_SNIPPET"]

QUICKSTART_SNIPPET: str = '''"""Verify an adapter, run one tick with D54 failure semantics, then replay its ingress."""

import asyncio

from socius_engine.api import create_engine
from socius_engine.testing import AdapterSkeleton, run_adapter_conformance


async def main() -> None:
    # 1. Certify the adapter against the shared contract suite (never raises on failure).
    report = await run_adapter_conformance(AdapterSkeleton, name="skeleton")
    if not report.passed:
        report.raise_for_status()  # lists every failed check

    # 2. Create the public API engine with the adapter.
    adapter = AdapterSkeleton(
        external_events=[{"kind": "rumour", "summary": "A traveller arrives at dusk."}]
    )
    engine = await create_engine(adapter=adapter, scenario="demo", seed=42, mock=True)
    async with engine:
        # 3. Run one tick under an adapter-call budget (milliseconds).
        report = await engine.run_tick(deadline_ms=500)
        print(report.status, report.tick_id, report.deterministic_digest())

        # D54-R1: adapter-emitted external events are recorded on the report.
        for event in report.external_events:
            print(event.ordinal, event.event_id, event.payload.get("summary"))

        # D54-R3/R4: adapter failures are typed; timeouts are flagged and the tick still
        # completes (degraded fallbacks apply instead of aborting).
        for failure in report.adapter_failures:
            print(failure.phase, failure.error_type, failure.timeout, failure.reason)

        # 4. Replay a recorded tick without calling the adapter's drain_external_events by
        #    passing the recorded ingress back to run_tick (and recorded_decisions on the replay
        #    host):
        #    replay = await replay_engine.run_tick(
        #        report.tick_id,
        #        deadline_ms=500,
        #        recorded_external=report.external_events,
        #        recorded_decisions=recorded_decisions,
        #    )
        print([event.event_id for event in report.external_events])


asyncio.run(main())
'''
