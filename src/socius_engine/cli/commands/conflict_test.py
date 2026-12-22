"""``socius conflict-test`` — the concurrency race suite (M3).

Requires Neo4j (via ``make up``); each scenario is run ``--repeat`` times against a freshly
seeded graph and asserts exactly-one-commit / no-lost-update / no-duplicate.
"""

from __future__ import annotations

import asyncio
from typing import Any

import typer
from rich.console import Console

from ...config import get_settings
from ...graph import MigrationRunner, Neo4jConnection
from .common import load_world_fixture

__all__ = ["conflict_test"]

console = Console()

# Each entry: (name, description). The actual scenarios live in tests/concurrency/.
SCENARIOS = {
    "move_lww": "two moves of one agent — exactly one commit wins",
    "task_claim": "two agents claim one task — single winner",
    "item_claim": "two agents take one item — single winner",
    "trust_delta": "two trust deltas commute — no lost update",
    "task_transition": "stale task transition — version guard",
    "replay": "replaying a turn id is a no-op",
}


def conflict_test(
    suite: str = typer.Option("all", help="Comma-separated scenario names, or 'all'."),
    seed: int = typer.Option(42, help="World seed."),
    repeat: int = typer.Option(20, help="Repeats per scenario."),
    out: str = typer.Option("traces/conflict-42", help="Output directory."),
    json_out: bool = typer.Option(False, "--json", help="Emit machine-readable JSON."),
) -> None:
    """Run the concurrency race suite (Neo4j required)."""
    from ...orchestrator.conflict_suite import run_suite

    names = (
        sorted(SCENARIOS) if suite == "all" else [s.strip() for s in suite.split(",") if s.strip()]
    )
    settings = get_settings()

    async def _run() -> dict[str, Any]:
        conn = Neo4jConnection(
            settings.neo4j_uri,
            settings.neo4j_user,
            settings.neo4j_password,
            settings.neo4j_database,
        )
        async with conn:
            await MigrationRunner(conn.driver).apply()
            fixture = load_world_fixture("demo")
            return await run_suite(conn.driver, names, seed=seed, repeat=repeat, fixture=fixture)

    results = asyncio.run(_run())
    for name in names:
        r = results[name]
        status = "ok" if r["failures"] == 0 else "FAIL"
        console.print(
            f"[{'green' if status == 'ok' else 'red'}]{status}[/] {name}: {r['failures']} anomalies / {r['runs']} runs"
        )
    if json_out:
        import json
        from pathlib import Path

        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / "concurrency.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2)
        )
    if any(r["failures"] for r in results.values()):
        raise SystemExit(8)
