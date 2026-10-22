"""Shared CLI helpers: fixture paths and the init/reset implementation."""

from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console

from ...config import Settings
from ...domain import WorldFixture
from ...graph import MigrationRunner, Neo4jConnection, load_fixture

__all__ = [
    "REPO_ROOT",
    "WORLD_DIR",
    "console",
    "init_and_seed",
    "load_world_fixture",
    "scenario_path",
]

REPO_ROOT = Path(__file__).resolve().parents[4]
WORLD_DIR = REPO_ROOT / "world"

console = Console()


def scenario_path(scenario: str) -> Path:
    # M0 ships a single demo scenario; procedural worlds arrive in M6 (gen-world).
    if scenario == "demo":
        path = WORLD_DIR / "demo_v1.json"
    else:
        path = REPO_ROOT / "scenarios" / f"{scenario}.yaml"
        if path.exists():
            raise SystemExit(f"scenario '{scenario}' is a YAML scenario (not implemented until M6)")
        raise SystemExit(f"unknown scenario '{scenario}' (expected 'demo')")
    if not path.exists():
        raise SystemExit(f"scenario file not found: {path}")
    return path


def load_world_fixture(scenario: str) -> WorldFixture:
    raw = json.loads(scenario_path(scenario).read_text(encoding="utf-8"))
    return WorldFixture.model_validate(raw)


async def _reset_graph(conn: Neo4jConnection) -> None:
    """Delete all nodes (data only); schema DDL stays and is reapplied idempotently."""
    async with conn.session() as session:
        await session.run("MATCH (n) CALL { WITH n DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS")


async def _world_non_empty(conn: Neo4jConnection) -> bool:
    async with conn.session() as session:
        result = await session.run("MATCH (n:Entity) RETURN count(n) AS c LIMIT 1")
        record = await result.single()
        return bool(record and record["c"] > 0)


async def init_and_seed(
    settings: Settings,
    *,
    scenario: str,
    seed: int,
    reset: bool,
    force: bool,
) -> None:
    conn = Neo4jConnection(
        settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password, settings.neo4j_database
    )
    async with conn:
        if reset:
            console.print("[yellow]reset[/] deleting all nodes…")
            await _reset_graph(conn)
        elif not force and await _world_non_empty(conn):
            raise SystemExit("world already initialised; pass --reset or --force")

        runner = MigrationRunner(conn.driver, database=settings.neo4j_database)
        records = await runner.apply()
        for rec in records:
            console.print(
                f"[green]migration[/] {rec['id']} ({rec['statements']} stmt, {rec['duration_ms']} ms)"
            )
        if not records:
            console.print("[dim]migrations[/] up to date")

        fixture = load_world_fixture(scenario)
        result = await load_fixture(conn.driver, fixture, database=settings.neo4j_database)
        console.print(
            "[green]seeded[/] "
            + ", ".join(f"{k}={v}" for k, v in result.as_dict().items())
            + f" (tick={fixture.world.tick}, seed={seed})"
        )
