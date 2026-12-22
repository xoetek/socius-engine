"""``socius consistency-check`` — the invariant sweep as a CLI (M8-T1).

Thin renderer over :class:`socius_engine.orchestrator.ConsistencyChecker`.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import typer
from rich.console import Console

from ...config import get_settings
from ...graph import GraphRepository, Neo4jConnection
from ...orchestrator.consistency import RULES, CheckReport, ConsistencyChecker

__all__ = ["consistency_check"]

console = Console()


def consistency_check(
    rules: str | None = typer.Option(None, "--rules", help="Comma-separated rule ids (C01,…)."),
    run: str | None = typer.Option(None, "--run", help="Trace path to cross-check (optional)."),
    json_out: bool = typer.Option(False, "--json", help="Print the report as JSON."),
    fail_on: str = typer.Option(
        "any", "--fail-on", help="'any' (default) or 'error' (same threshold today)."
    ),
    out: str = typer.Option("traces/consistency", help="Output directory for the reports."),
) -> None:
    """Run the invariant suite and write consistency.json + report.md."""
    if fail_on not in {"any", "error"}:
        raise SystemExit("--fail-on must be 'any' or 'error'")
    names = ConsistencyChecker.select_rules(rules)
    trace = Path(run) if run else None
    if trace is not None and not trace.exists():
        raise SystemExit(f"trace not found: {trace}")
    settings = get_settings()

    async def _main() -> CheckReport:
        conn = Neo4jConnection(
            settings.neo4j_uri,
            settings.neo4j_read_user,
            settings.neo4j_read_password,
            settings.neo4j_database,
        )
        async with conn:
            repo = GraphRepository(conn.driver, database=settings.neo4j_database)
            return await ConsistencyChecker(repo).run(names, trace=trace)

    report = asyncio.run(_main())
    report.write(Path(out))

    if json_out:
        console.print_json(json.dumps(report.to_json(), ensure_ascii=False))
    elif report.ok:
        console.print(f"[green]consistency ok[/] {len(report.violations)} rules, 0 violations")
    else:
        for rule in report.failing_rules:
            console.print(
                f"[red]{rule}[/] {RULES.get(rule, '')}: {len(report.violations[rule])} row(s)"
            )
        for finding in report.trace_findings:
            console.print(f"[red]trace[/] {finding}")
    console.print(f"reports → {out}/consistency.json, {out}/report.md")

    if not report.ok:
        raise SystemExit(5)
