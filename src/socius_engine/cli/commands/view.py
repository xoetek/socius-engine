"""``socius view`` — read-only trace viewer (M7-T3).

Text renderer over ``trace.jsonl``: tick list and per-tick detail (agent action, attempts,
degraded flag, context tokens, latency, dispatch commands, graph version before/after).
Non-interactive by design, so it works in CI logs and over SSH.
"""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ...api.view import iter_trace_reports
from ...domain import TickReport

__all__ = ["view", "load_trace", "render_tick", "render_overview"]

console = Console()


def load_trace(path: Path) -> list[TickReport]:
    """Load a trace for callers that need the full list (streamed line by line, D58-D3)."""
    return list(iter_trace_reports(path))


def render_tick(report: TickReport, *, json_out: bool = False) -> None:
    if json_out:
        console.print_json(json.dumps(report.model_dump(mode="json"), ensure_ascii=False))
        return
    console.print(
        f"[bold]tick {report.tick_id}[/] status={report.status} degraded={report.degraded} "
        f"graph_version {report.graph_version_before}→{report.graph_version_after} "
        f"active={report.cognitive_active} deferred={report.deferred_turns} "
        f"({report.tick_duration_ms} ms)"
    )
    if report.agents:
        table = Table(show_header=True, header_style="bold")
        for column in ("agent", "action", "attempts", "degraded", "ctx", "decision"):
            table.add_column(column)
        for agent in report.agents:
            table.add_row(
                agent.agent_id,
                agent.action_type or "-",
                str(agent.attempts),
                "yes" if agent.degraded else "no",
                str(agent.context_tokens),
                (str(agent.decision_id)[:8] if agent.decision_id else "-"),
            )
        console.print(table)
    if report.commands:
        console.print("[bold]commands[/]")
        for command in report.commands:
            console.print(
                f"  {command.agent_id}: {command.action.type} (tx {command.commit_tx_id})"
            )
    if report.batch_ids:
        console.print(f"[dim]batch: {', '.join(report.batch_ids)}[/]")


def render_overview(reports: list[TickReport], *, limit: int | None = None) -> None:
    table = Table(show_header=True, header_style="bold")
    for column in ("tick", "status", "active", "degraded", "graph_version", "ms"):
        table.add_column(column, justify="right" if column != "status" else "left")
    shown = reports[-limit:] if limit else reports
    for report in shown:
        table.add_row(
            str(report.tick_id),
            report.status,
            str(report.cognitive_active),
            "yes" if report.degraded else "no",
            f"{report.graph_version_before}→{report.graph_version_after}",
            str(report.tick_duration_ms),
        )
    console.print(table)
    total = len(reports)
    commits = sum(1 for r in reports if r.status == "COMMIT")
    degraded = sum(1 for r in reports if r.degraded)
    console.print(f"[dim]{total} ticks · {commits} COMMIT · {degraded} degraded[/]")


def _overview_cells(report: TickReport) -> tuple[str, str, str, str, str, str]:
    return (
        str(report.tick_id),
        report.status,
        str(report.cognitive_active),
        "yes" if report.degraded else "no",
        f"{report.graph_version_before}→{report.graph_version_after}",
        str(report.tick_duration_ms),
    )


def _render_overview_stream(path: Path, *, from_tick: int | None, limit: int | None) -> None:
    """Render the overview from the bounded line stream (no whole-file load).

    Without ``--from-tick`` ``--limit N`` keeps the historical *last N ticks* meaning, streaming
    the file through a bounded ring buffer so memory stays O(N). With ``--from-tick N --limit M``
    it is a cursor read: the first M rows with ``tick_id >= N`` (reading stops after M rows).
    """
    table = Table(show_header=True, header_style="bold")
    for column in ("tick", "status", "active", "degraded", "graph_version", "ms"):
        table.add_column(column, justify="right" if column != "status" else "left")
    total = 0
    commits = 0
    degraded = 0
    rows: list[tuple[str, str, str, str, str, str]] = []
    if from_tick is None and limit is not None:
        tail: deque[tuple[str, str, str, str, str, str]] = deque(maxlen=max(0, limit))
        for report in iter_trace_reports(path):
            total += 1
            commits += report.status == "COMMIT"
            degraded += report.degraded
            tail.append(_overview_cells(report))
        rows = list(tail)
    else:
        for report in iter_trace_reports(path, from_tick=from_tick, limit=limit):
            total += 1
            commits += report.status == "COMMIT"
            degraded += report.degraded
            rows.append(_overview_cells(report))
    for row in rows:
        table.add_row(*row)
    console.print(table)
    console.print(f"[dim]{total} ticks · {commits} COMMIT · {degraded} degraded[/]")


def view(
    trace: str = typer.Argument(..., help="Path to trace.jsonl"),
    tick: int | None = typer.Option(None, "--tick", help="Render one tick in detail."),
    from_tick: int | None = typer.Option(
        None,
        "--from-tick",
        help="First tick to show (inclusive; cursor read of ticks >= N).",
    ),
    limit: int | None = typer.Option(
        None,
        "--limit",
        help=(
            "With --from-tick: read at most N rows from the cursor (stops reading). "
            "Without --from-tick: show only the last N ticks (bounded streaming tail)."
        ),
    ),
    json_out: bool = typer.Option(False, "--json", help="Emit JSON instead of a table."),
    tui: bool = typer.Option(
        False, "--tui", help="Accepted for compatibility; the renderer is text."
    ),
) -> None:
    """Render a trace read-only, streaming from a cursor (D58-D3)."""
    del tui  # a full-screen TUI is optional; the text renderer is the committed evidence
    path = Path(trace)
    if not path.exists():
        raise SystemExit(f"trace not found: {path}")
    if limit is not None and limit < 0:
        raise SystemExit("--limit must be >= 0")
    if from_tick is not None and from_tick < 0:
        raise SystemExit("--from-tick must be >= 0")

    if tick is not None:
        for report in iter_trace_reports(path, from_tick=tick):
            if report.tick_id == tick:
                render_tick(report, json_out=json_out)
                return
        raise SystemExit(f"tick {tick} not present in {path}")

    if json_out:
        if from_tick is None and limit is not None:
            tail_reports: deque[TickReport] = deque(maxlen=max(0, limit))
            for report in iter_trace_reports(path):
                tail_reports.append(report)
            selected = list(tail_reports)
        else:
            selected = list(iter_trace_reports(path, from_tick=from_tick, limit=limit))
        payload = [report.model_dump(mode="json") for report in selected]
        console.print_json(json.dumps(payload, ensure_ascii=False))
        return

    _render_overview_stream(path, from_tick=from_tick, limit=limit)
