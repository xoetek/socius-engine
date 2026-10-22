"""``socius init-world`` — scenario-level world initialisation (Makefile target ``init``)."""

from __future__ import annotations

import asyncio

import typer

from ...config import get_settings
from .common import init_and_seed

__all__ = ["init_world"]


def init_world(
    scenario: str = typer.Option("demo", help="Scenario to seed."),
    seed: int = typer.Option(42, help="World seed."),
    reset: bool = typer.Option(False, "--reset", help="Wipe all nodes first."),
    force: bool = typer.Option(False, "--force", help="Overwrite a non-empty world."),
) -> None:
    """Initialise the agent world: migrations + demo seed (idempotent)."""
    settings = get_settings()
    asyncio.run(init_and_seed(settings, scenario=scenario, seed=seed, reset=reset, force=force))
