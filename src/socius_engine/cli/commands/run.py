"""``socius run`` — headless tick loop.

M2 runs the deterministic no-op loop (``NullAdapter`` + WAIT fallback, no LLM/DB). Real inference
and graph commit are wired in M4/M5; the command and trace format stay stable.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console

from ...orchestrator import EventQueue, TickEngine
from ...simulation import NullAdapter
from ...telemetry import TraceWriter
from .common import load_world_fixture

__all__ = ["run"]

console = Console()


def run(
    scenario: str = typer.Option("demo", help="Scenario to run."),
    ticks: int = typer.Option(10, help="Number of ticks."),
    seed: int = typer.Option(42, help="Session seed (determinism)."),
    out: str = typer.Option("traces/", help="Trace output directory."),
    adapter: str = typer.Option("null", help="Environment adapter (M2: 'null')."),
) -> None:
    """Run the tick loop and write a JSONL trace."""
    if adapter != "null":
        raise SystemExit(
            f"adapter '{adapter}' not implemented (M2 supports 'null'); 'scripted' lands in M7"
        )

    fixture = load_world_fixture(scenario)
    agent_keys = [a.key for a in fixture.agents]

    env = NullAdapter()
    queue = EventQueue()
    out_dir = Path(out) / f"{scenario}-{seed}"
    trace = TraceWriter(out_dir / "trace.jsonl")
    engine = TickEngine(
        adapter=env,
        event_queue=queue,
        trace=trace,
        session_seed=seed,
        agents=agent_keys,
        session_id=f"run:{seed}",
    )

    async def _main():
        await env.initialize_world({}, seed=seed)
        return await engine.run(0, ticks)

    reports = asyncio.run(_main())
    trace.close()

    console.print(f"[green]run complete[/] {len(reports)} ticks → {out_dir}/trace.jsonl")
    last = reports[-1]
    console.print(
        f"final tick={last.tick_id} active={last.cognitive_active} degraded={last.degraded} "
        f"digest={last.deterministic_digest()[:16]}…"
    )
