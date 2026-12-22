"""Shared CLI helpers: fixture paths and the init/reset implementation."""

from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console

from ...config import Settings
from ...domain import WorldFixture
from ...graph import (
    MigrationRunner,
    Neo4jConnection,
    load_fixture,
    provision_role_users,
)
from ...graph.maintenance import reset_world, world_is_empty
from ...graph.resources import demo_fixture_path
from ...simulation.worldgen import generate_fixture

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


def scenario_path(scenario: str, *, seed: int = 42) -> Path:
    """Resolve a scenario name to a fixture path.

    ``demo`` is the tracked reference world; ``scale`` is a deterministic generated fixture
    (``generate_fixture(200, seed=seed, cognitive_ratio=0.05)``) written under
    ``scenarios/generated/``; anything else must be an existing JSON fixture path (relative to the
    current directory or the repository root).
    """
    if scenario == "demo":
        path = demo_fixture_path()
        if not path.exists():
            raise SystemExit(f"scenario file not found: {path}")
        return path
    if scenario == "scale":
        path = REPO_ROOT / "scenarios" / "generated" / f"scale-{seed}.json"
        fixture = generate_fixture(200, seed=seed, cognitive_ratio=0.05)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                fixture.model_dump(mode="json", by_alias=True), ensure_ascii=False, indent=1
            ),
            encoding="utf-8",
        )
        return path

    candidate = Path(scenario)
    if candidate.exists():
        return candidate
    repo_candidate = REPO_ROOT / scenario
    if repo_candidate.exists():
        return repo_candidate
    raise SystemExit(
        f"unknown scenario '{scenario}' (expected 'demo', 'scale', or an existing fixture path; "
        f"e.g. {REPO_ROOT / 'scenarios' / 'generated' / f'scale-{seed}.json'})"
    )


def load_world_fixture(scenario: str, *, seed: int = 42) -> WorldFixture:
    raw = json.loads(scenario_path(scenario, seed=seed).read_text(encoding="utf-8"))
    return WorldFixture.model_validate(raw)


async def _reset_graph(conn: Neo4jConnection) -> None:
    """Delete all nodes (data only); schema DDL stays and is reapplied idempotently."""
    await reset_world(conn.driver, database=conn.database)


async def _world_non_empty(conn: Neo4jConnection) -> bool:
    return not await world_is_empty(conn.driver, database=conn.database)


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

        await provision_role_users(
            conn.driver,
            read_user=settings.neo4j_read_user,
            read_password=settings.neo4j_read_password,
            write_user=settings.neo4j_write_user,
            write_password=settings.neo4j_write_password,
            database=settings.neo4j_database,
        )
        console.print(
            "[green]users[/] provisioned "
            f"reader={settings.neo4j_read_user}, writer={settings.neo4j_write_user}"
        )

        fixture = load_world_fixture(scenario, seed=seed)
        result = await load_fixture(conn.driver, fixture, database=settings.neo4j_database)
        console.print(
            "[green]seeded[/] "
            + ", ".join(f"{k}={v}" for k, v in result.as_dict().items())
            + f" (tick={fixture.world.tick}, seed={seed})"
        )
