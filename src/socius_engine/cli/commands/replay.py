"""``socius replay`` — read-only trace verification (M7-T2).

Recomputes each tick's ``deterministic_digest()`` from the recorded JSONL and compares it with the
recorded value. Any divergence (a mutated field) fails with a precise message and a non-zero exit.
Replay never writes to the graph and never dispatches unless ``--into-session`` is requested.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from ...domain import TickReport

__all__ = ["replay", "replay_trace", "ReplayMismatch"]

console = Console()


class ReplayMismatch(RuntimeError):
    def __init__(self, tick: int, recorded: str, recomputed: str) -> None:
        super().__init__(
            f"tick {tick}: digest mismatch (recorded {recorded[:16]}…, recomputed {recomputed[:16]}…)"
        )
        self.tick = tick
        self.recorded = recorded
        self.recomputed = recomputed


def replay_trace(
    path: Path,
    *,
    verify: bool = True,
    from_tick: int | None = None,
    to_tick: int | None = None,
) -> list[TickReport]:
    """Load a trace and (optionally) verify every record's digest. Read-only."""
    reports: list[TickReport] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            record = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ReplayMismatch(line_no, "-", "-") from exc
        report = TickReport.model_validate(record)
        if from_tick is not None and report.tick_id < from_tick:
            continue
        if to_tick is not None and report.tick_id > to_tick:
            continue
        if verify:
            recorded = str(report.recorded_digest or record.get("recorded_digest") or "")
            recomputed = report.deterministic_digest()
            if recorded and recorded != recomputed:
                raise ReplayMismatch(report.tick_id, recorded, recomputed)
        reports.append(report)
    return reports


def replay(
    trace: str = typer.Argument(..., help="Path to trace.jsonl"),
    verify_checksums: bool = typer.Option(
        True, "--verify-checksums/--no-verify", help="Recompute and compare per-tick digests."
    ),
    from_tick: int | None = typer.Option(None, "--from-tick", help="Start tick (inclusive)."),
    to_tick: int | None = typer.Option(None, "--to-tick", help="End tick (inclusive)."),
    into_session: bool = typer.Option(
        False, "--into-session", help="Allow re-running into a session (writes); off by default."
    ),
) -> None:
    """Replay a trace read-only and verify the digests."""
    path = Path(trace)
    if not path.exists():
        raise SystemExit(f"trace not found: {path}")
    if into_session:
        raise SystemExit("--into-session is not implemented (replay stays read-only)")

    try:
        reports = replay_trace(path, verify=verify_checksums, from_tick=from_tick, to_tick=to_tick)
    except ReplayMismatch as exc:
        console.print(f"[red]replay failed[/] {exc}")
        raise SystemExit(4) from exc

    committed = sum(1 for r in reports if r.status == "COMMIT")
    degraded = sum(1 for r in reports if r.degraded)
    console.print(
        f"[green]replay ok[/] {len(reports)} ticks ({committed} COMMIT, {degraded} degraded)"
        + (", digests verified" if verify_checksums else ", digest check skipped")
    )
