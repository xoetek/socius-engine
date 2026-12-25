"""TickEngine trace integrity (D16 regression: the recorded digest must cover the record it is in).

The System-2 counters are part of ``TickReport.deterministic_digest()``. If ``run_tick`` stamps
``recorded_digest`` in the same ``model_copy`` that writes those counters, the digest is computed
from the pre-System-2 record and every tick with a narrator call or skip is persisted with a digest
replay can never reproduce (measured on the D16 B+S2 trace: tick 1, recorded ``409be7b0…`` vs
recomputed ``c84d44c5…``; zeroing ``system2_calls``/``system2_skipped`` reproduced the recorded
value exactly, so the ordering was the only cause).
"""

from __future__ import annotations

import json

from socius_engine.cli.commands.replay import replay_trace
from socius_engine.domain import TickReport
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter


class _CountingSynthesizer:
    """Minimal System-2 stand-in: one call and one skip, no inference, no repository."""

    def __init__(self) -> None:
        self.calls = 1
        self.skipped = 1
        self.committed: list[object] = []
        self.rejected: list[object] = []
        self.errors: list[object] = []
        self.last_error: str | None = None
        self.rejection_reasons: dict[str, int] = {}
        self.last_rejection: object | None = None
        self.last_committed: str | None = None

    def maybe_spawn(self, tick: int, *_args: object, **_kwargs: object) -> None:
        return None


async def test_recorded_digest_is_stamped_after_the_system2_counters(tmp_path):
    path = tmp_path / "trace.jsonl"
    trace = TraceWriter(path)
    engine = TickEngine(
        adapter=NullAdapter(),
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=["kael"],
        session_id="s",
        synthesizer=_CountingSynthesizer(),
    )
    try:
        await engine.run_tick(0)
    finally:
        trace.close()

    recorded = json.loads(path.read_text(encoding="utf-8").splitlines()[-1])

    # The ordering is only observable when a System-2 counter actually moved.
    assert recorded["system2_calls"] == 1
    assert recorded["system2_skipped"] == 1

    report = TickReport.model_validate(recorded)
    assert recorded["recorded_digest"] == report.deterministic_digest()
    assert replay_trace(path, verify=True)[0].tick_id == 0
