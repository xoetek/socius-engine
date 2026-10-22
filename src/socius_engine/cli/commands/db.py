"""``socius db`` — low-level graph initialisation (migrations + seed)."""

from __future__ import annotations

import asyncio

import typer

from ...config import get_settings
from .common import init_and_seed

__all__ = ["app"]

app = typer.Typer(name="db", help="Graph schema and seed management.", no_args_is_help=True)


@app.command("init")
def db_init(
    scenario: str = typer.Option("demo", help="Seed scenario (M0: 'demo')."),
    seed: int = typer.Option(42, help="World seed."),
    reset: bool = typer.Option(False, "--reset", help="Wipe all nodes first."),
    force: bool = typer.Option(False, "--force", help="Overwrite a non-empty world."),
) -> None:
    """Apply migrations and seed the world; idempotent on re-run."""
    settings = get_settings()
    asyncio.run(init_and_seed(settings, scenario=scenario, seed=seed, reset=reset, force=force))


@app.command("reset")
def db_reset(
    scenario: str = typer.Option("demo", help="Scenario to reseed after the wipe."),
    seed: int = typer.Option(42, help="World seed."),
) -> None:
    """Delete every node and re-run migrations + seed from scratch."""
    settings = get_settings()
    asyncio.run(init_and_seed(settings, scenario=scenario, seed=seed, reset=True, force=False))
