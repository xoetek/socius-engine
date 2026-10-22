"""``socius view`` — read-only trace viewer (M7-T3).

Text renderer over ``trace.jsonl``: tick list and per-tick detail (agent action, attempts,
degraded flag, context tokens, latency, dispatch commands, graph version before/after).
Non-interactive by design, so it works in CI logs and over SSH.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ...domain import TickReport

__all__ = ["view", "load_trace", "render_tick", "render_overview"]

console = Console()


def load_trace(path: Path) -> list[TickReport]:
    reports: list[TickReport] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            reports.append(TickReport.model_validate(json.loads(raw)))
    return reports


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


def view(
    trace: str = typer.Argument(..., help="Path to trace.jsonl"),
    tick: int | None = typer.Option(None, "--tick", help="Render one tick in detail."),
    limit: int | None = typer.Option(None, "--limit", help="Show only the last N ticks."),
    json_out: bool = typer.Option(False, "--json", help="Emit JSON instead of a table."),
    tui: bool = typer.Option(
        False, "--tui", help="Accepted for compatibility; the renderer is text."
    ),
) -> None:
    """Render a trace (read-only)."""
    del tui  # a full-screen TUI is optional; the text renderer is the committed evidence
    path = Path(trace)
    if not path.exists():
        raise SystemExit(f"trace not found: {path}")

    reports = load_trace(path)
    if tick is not None:
        selected = next((r for r in reports if r.tick_id == tick), None)
        if selected is None:
            raise SystemExit(f"tick {tick} not present in {path}")
        render_tick(selected, json_out=json_out)
        return

    if json_out:
        payload = [r.model_dump(mode="json") for r in (reports[-limit:] if limit else reports)]
        console.print_json(json.dumps(payload, ensure_ascii=False))
        return

    render_overview(reports, limit=limit)
