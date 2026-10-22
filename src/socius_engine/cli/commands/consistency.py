"""``socius consistency-check`` — run every SSoT invariant against a committed graph (M8-T1).

Executes the ``C01–C14`` checks from ``graph/cypher/checks`` plus trace-level checks (degraded
turns, digest presence), writes ``consistency.json`` and a short Markdown report, and exits
non-zero when anything is violated.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from ...config import get_settings
from ...domain import CHECKS
from ...graph import CHECK_QUERIES, GraphRepository, Neo4jConnection

__all__ = ["consistency_check", "run_checks", "RULES"]

console = Console()

# Rule id -> what a violation means (the name is what the report prints).
RULES: dict[str, str] = {
    "C01": "referential integrity (INV-01)",
    "C02": "no orphan facts (INV-02)",
    "C03": "no self-relationships (INV-03)",
    "C04": "monotonic tick (INV-04)",
    "C05": "one open LOCATION per alive agent (INV-05)",
    "C06": "predicate whitelist (INV-06)",
    "C07": "no duplicate open edges (INV-03)",
    "C08": "task assignee matches ASSIGNED_TO (INV-10)",
    "C09": "MA_DŁUG projection bijection (INV-11)",
    "C10": "no overlapping functional facts (INV-12)",
    "C11": "knowledge is temporally sound (INV-09)",
    "C12": "no visibility leakage / null visibility (INV-13)",
    "C13": "belief integrity (INV-14)",
    "C14": "contradictions are reviewed (INV-15)",
}


def _select_rules(rules: str | None) -> list[str]:
    if not rules:
        return [name for name in CHECK_QUERIES if name.split("_", 1)[0] in RULES]
    wanted = {r.strip().upper() for r in rules.split(",") if r.strip()}
    selected = [name for name in CHECK_QUERIES if name.split("_", 1)[0].upper() in wanted]
    unknown = wanted - {name.split("_", 1)[0].upper() for name in CHECK_QUERIES}
    if unknown:
        raise SystemExit(f"unknown rule(s): {', '.join(sorted(unknown))}")
    return selected


async def run_checks(repository: GraphRepository, names: list[str]) -> dict[str, list[dict]]:
    """Execute the named checks; return ``{rule_id: violating rows}``."""
    results: dict[str, list[dict]] = {}
    for name in names:
        results[name.split("_", 1)[0]] = await repository.run_check(name)
    return results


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
    import asyncio

    if fail_on not in {"any", "error"}:
        raise SystemExit("--fail-on must be 'any' or 'error'")
    names = _select_rules(rules)
    settings = get_settings()

    async def _main() -> dict[str, list[dict]]:
        conn = Neo4jConnection(
            settings.neo4j_uri,
            settings.neo4j_user,
            settings.neo4j_password,
            settings.neo4j_database,
        )
        async with conn:
            repo = GraphRepository(conn.driver, database=settings.neo4j_database)
            return await run_checks(repo, names)

    results = asyncio.run(_main())

    trace_findings: list[str] = []
    if run:
        path = Path(run)
        if not path.exists():
            raise SystemExit(f"trace not found: {path}")
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("degraded"):
                trace_findings.append(f"tick {record['tick_id']} is degraded")
            if not record.get("recorded_digest"):
                trace_findings.append(f"tick {record['tick_id']} has no digest (line {line_no})")

    violations = {rule: rows for rule, rows in results.items() if rows}
    payload = {
        "rules_run": len(results),
        "violations": {rule: len(rows) for rule, rows in results.items()},
        "failing_rules": sorted(violations),
        "details": violations,
        "trace_findings": trace_findings,
        "ok": not violations and not trace_findings,
    }

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "consistency.json").write_text(
        json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    lines = ["# Consistency report", "", f"Rules run: {len(results)}", ""]
    lines.append("| rule | description | violations |")
    lines.append("|---|---|---|")
    for rule, rows in sorted(results.items()):
        lines.append(f"| {rule} | {RULES.get(rule, '')} | {len(rows)} |")
    if trace_findings:
        lines.append("")
        lines.append("## Trace findings")
        lines.extend(f"- {item}" for item in trace_findings)
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    if json_out:
        console.print_json(json.dumps(payload, ensure_ascii=False))
    else:
        if payload["ok"]:
            console.print(f"[green]consistency ok[/] {len(results)} rules, 0 violations")
        else:
            for rule in payload["failing_rules"]:
                console.print(
                    f"[red]{rule}[/] {RULES.get(rule, '')}: {len(violations[rule])} row(s)"
                )
            for finding in trace_findings:
                console.print(f"[red]trace[/] {finding}")
        console.print(f"reports → {out_dir}/consistency.json, {out_dir}/report.md")

    if not payload["ok"]:
        raise SystemExit(5)


_ = CHECKS  # keep the canonical rule list importable for callers that want it
